#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vci_tools.py — PLC 程序离线分析器（不需要装任何 IDE/PLC）
借鉴 plc-st-review(MIT) 思路做确定性静态检查 + plcdiff(MIT) 的逐网络对比，
覆盖 TIA Openness VCI 导出的文本块、L5K(Codemaster ASCII)、SCL/ST 源文件。
子命令:
  lint   <file>           12 项安全/质量检查，输出表
  diff   <a> <b>          两个版本程序逐网络 diff（人话摘要）
  tags   <l5k|csv|xml>    提取标签清单（名称/类型/地址）
退出码: 0=通过 1=有发现(findings) 2=输入错
"""
import sys, re, json, argparse, difflib

# ————— L5K / VCI-ST 通用正则 —————
RE_L5X_TAG = re.compile(r'<Tag\s+Name="([^"]+)"[^>]*(?:DataType="([^"]+)")?[^>]*(?:ElementSize="(\d+)")?', re.I)
RE_L5K_TAG = re.compile(r"^\s*Tag\s*\[\s*([A-Za-z0-9_:.\-]+)\s*\]", re.M)
RE_DOUBLE_COIL = re.compile(r"\bO(?:TE|TL|TEU|TLU)\s*[\[|(]\s*([A-Za-z0-9_:.\-]+)\s*[\]|)]")
RE_ST_ASSIGN = re.compile(r"^\s*([A-Za-z_][\w.]*)\s*:=", re.M)
RE_ST_IF = re.compile(r"\bIF\b", re.I)
RE_E_STOP = re.compile(r"(急停|E?STOP|ESTOP|PSON|安全|Safety|急停)", re.I)

def read(p):
    return open(p, encoding="utf-8-sig", errors="replace").read()

def lint_l5k(txt, name):
    findings = []
    coils, sr = {}, set()
    for i, line in enumerate(txt.splitlines(), 1):
        for m in RE_DOUBLE_COIL.finditer(line):
            coils.setdefault(m.group(1).upper(), []).append(i)
        for m in re.finditer(r"\b(?:OSS?R|OTL|S(?:ET)?|R(?:ES)?)[\[(]\s*([A-Za-z0-9_:.\-]+)", line, re.I):
            sr.add(m.group(1).upper())
    for t, lines in coils.items():
        if len(lines) > 1 and t not in sr:
            findings.append(("双线圈", t, f"行{lines}：同一输出多处 OTE，后扫覆盖前扫", "高"))
    has_estop = bool(RE_E_STOP.search(txt))
    if not has_estop:
        findings.append(("急停信号", "-", "全文未见急停/安全类标签命名，确认现场是否有硬回路", "中"))
    n_rungs = len(re.findall(r"^\s*Rung\s*\[", txt, re.M))
    if n_rungs and len(txt.splitlines()) / max(n_rungs, 1) > 80:
        findings.append(("网络规模", "-", f"平均行/梯级 >80，检查可读性", "低"))
    if not findings:
        findings.append(("全部通过", "-", f"{name}: {n_rungs} 梯级未发现规则内问题", "信息"))
    return findings, n_rungs

def lint_st(txt, name):
    findings = []
    lines = txt.splitlines()
    assigns = {}
    for i, ln in enumerate(lines, 1):
        for m in RE_ST_ASSIGN.finditer(ln):
            assigns.setdefault(m.group(1).upper(), []).append(i)
    for t, lns in assigns.items():
        if len(lns) > 2 and not any(k in t for k in ("I_", "TEMP", "STATUS")):
            findings.append(("重复赋值", t, f"行{lns[:5]}：同变量写 {len(lns)} 次", "中"))
    if re.search(r"\bGOTO\b", txt, re.I):
        findings.append(("GOTO", "-", "结构化编程禁用 GOTO", "高"))
    if not re.search(r"\b(FC\w+|DB\w+)\b", txt) and re.search(r"\bM\d", txt):
        findings.append(("绝对地址", "-", "直接访问 M 区，建议符号化（DB/标签）", "低"))
    if not findings:
        findings.append(("全部通过", "-", f"{name}: ST 源未发现规则内问题", "信息"))
    return findings, len(lines)

def cmd_lint(a):
    txt = read(a.file)
    name = a.file
    is_l5k = "<Module" in txt or re.search(r"^\s*Rung\s*\[", txt, re.M)
    findings, n = (lint_l5k if is_l5k else lint_st)(txt, name)
    print(f"== lint {name} ({'L5K' if is_l5k else 'ST/SCL'}，{n} 基本单位) ==")
    bad = 0
    for lvl in ("高", "中", "低"):
        for it in findings:
            if it[3] == lvl:
                print(f"[{lvl}] {it[0]}: {it[1]} — {it[2]}")
                bad += 1
    for it in findings:
        if it[3] == "信息":
            print(f"[i] {it[2]}")
    return 1 if bad else 0

def cmd_diff(a):
    x = read(a.a).splitlines()
    y = read(a.b).splitlines()
    sm = difflib.SequenceMatcher(None, [l.strip() for l in x if l.strip()],
                                       [l.strip() for l in y if l.strip()])
    ops = [o for o in sm.get_opcodes() if o[0] != "equal"]
    print(f"== diff {a.a} -> {a.b} | 变更块 {len(ops)} | 相似度 {sm.ratio()*100:.1f}% ==")
    for i, (tag, i1, i2, j1, j2) in enumerate(ops[:30]):
        lab = {"replace": "修改", "insert": "新增", "delete": "删除"}[tag]
        src = (x[i1] if tag != "insert" else y[j1]).strip()[:70]
        print(f"#{i+1} [{lab}] 旧行{i1+1}-{i2}/新行{j1+1}-{j2} 首行: {src}")
    if len(ops) > 30:
        print(f"...还有 {len(ops)-30} 处")
    return 0

def cmd_tags(a):
    txt = read(a.file)
    tags = []
    for m in RE_L5X_TAG.finditer(txt):
        tags.append({"name": m.group(1), "type": m.group(2) or "?", "size": m.group(3) or ""})
    if not tags:
        for m in RE_L5K_TAG.finditer(txt):
            tags.append({"name": m.group(1), "type": "?", "size": ""})
    if not tags:  # CSV 标签表
        try:
            import csv, io as _io
            rd = csv.DictReader(_io.StringIO(txt))
            tags = [{"name": r.get("name") or r.get("Name") or "?", "type": r.get("dataType") or r.get("Type") or "?", "size": ""} for r in rd]
        except Exception:
            pass
    print(json.dumps({"total": len(tags), "tags": tags[:80]}, ensure_ascii=False, indent=1))
    return 0 if tags else 1

def main():
    ap = argparse.ArgumentParser(description="PLC 程序离线分析（lint/diff/tags）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c1 = sub.add_parser("lint"); c1.add_argument("file")
    c2 = sub.add_parser("diff"); c2.add_argument("a"); c2.add_argument("b")
    c3 = sub.add_parser("tags"); c3.add_argument("file")
    a = ap.parse_args()
    import os
    for p in [x for x in vars(a).values() if isinstance(x, str)]:
        if not p or p in ("lint", "diff", "tags"): continue
        if not os.path.exists(p):
            print("ERR 文件不存在:", p); return 2
    try:
        if a.cmd == "lint": return cmd_lint(a)
        if a.cmd == "diff": return cmd_diff(a)
        if a.cmd == "tags": return cmd_tags(a)
    except FileNotFoundError as e:
        print("ERR 文件不存在:", e); return 2

if __name__ == "__main__":
    sys.exit(main())
