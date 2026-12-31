#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""migrate_scan.py — 降级迁移包 · 离线兼容性扫描器（纯标准库，不碰 TIA）

用法:
  python scripts/migrate_scan.py <packageDir> --target V16
  python scripts/migrate_scan.py <packageDir> --target V16 --json scan-report.json --md scan-report.md
  python scripts/migrate_scan.py --check          # 内置样例自检

输入: 迁移包目录, 含 manifest.json
  {
    "formatVersion": 1,
    "source": {"tiaVersion": "18.0", ...},
    "artifacts": [
      {"kind": "block", "name": "FB_Valve", "language": "SCL",
       "path": "blocks/FB_Valve.xml", "alsoExported": ["blocks/FB_Valve.scl"],
       "knowhowProtected": false, "isSafety": false, "dependencies": ["UDT_Valve"]},
      {"kind": "udt", "name": "UDT_Valve", "path": "udts/UDT_Valve.xml"},
      {"kind": "tagTable", "name": "Default tag table", "path": "tags/Default.json"}
    ],
    "excluded": [{"name": "F_Cpu", "reason": "safety-program"}]
  }

规则来源（MIT，已注明出处）:
  * 版本头 / 命名空间改写表、<Namespace/> 剥离、ExtensionBlockName 去引号等
    照抄 枢途 shutu《docs/降级兼容矩阵.md》(gitee.com/wangfeng233/shutu, MIT) 的实测结论；
  * 文件级降级已被其 2026-08-29 实机证伪（改 PEData 版本标记 → 低版本报“项目损坏”）,
    故本工具只做“迁移包(导出→扫描→重建)”路线里的扫描环节。

退出码: 0=全部可自动迁移; 1=有 needs_review/manual 项; 2=输入错误。
"""
import argparse
import json
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 版本表：目标/源版本 → (Interface ns, FlgNet ns, StructuredText ns, Graph ns)
# 照抄 shutu《降级兼容矩阵.md》§1 表（V16/V18/V20/V21 实测，V17/V19 推断）
# ---------------------------------------------------------------------------
VERSION_NS = {
    "V16": {"Interface": 4, "FlgNet": 4, "StructuredText": 3, "Graph": 5},
    "V17": {"Interface": 5, "FlgNet": 4, "StructuredText": 3, "Graph": 5},
    "V18": {"Interface": 5, "FlgNet": 4, "StructuredText": 3, "Graph": 5},
    "V19": {"Interface": 5, "FlgNet": 5, "StructuredText": 4, "Graph": 5},
    "V20": {"Interface": 5, "FlgNet": 5, "StructuredText": 4, "Graph": 5},
    "V21": {"Interface": 5, "FlgNet": 5, "StructuredText": 4, "Graph": 6},
}
VALID_TARGETS = sorted(VERSION_NS)

RE_ENG = re.compile(r'<Engineering\b[^>]*\bversion\s*=\s*"(V\d+)"')
RE_NS = re.compile(r"/(Interface|FlgNet|StructuredText|Graph)/v(\d+)")
RE_NS_EMPTY = re.compile(r"<Namespace\s*/>|<Namespace>\s*</Namespace>")
RE_EXTBLOCK_QUOTED = re.compile(r"<ExtensionBlockName>\s*(?:&quot;|\")\s*[^<]+\s*(?:&quot;|\")\s*</ExtensionBlockName>")

GRAPH_LANGS = {"LAD", "FBD", "GRAPH"}


def _norm_ver(s):
    """'18.0' / 'V18' / '18' → 'V18'（识别不了返回 None）"""
    if not s:
        return None
    m = re.search(r"(\d+)", str(s))
    if not m:
        return None
    v = "V" + m.group(1)
    return v if v in VERSION_NS else None


def scan_xml_text(xml_text, target):
    """单块 XML → findings 列表。findings: [{code, msg, action}]"""
    tgt = target
    out = []
    # 1) Engineering 版本头
    m = RE_ENG.search(xml_text)
    src = m.group(1) if m else None
    if not src:
        out.append({"code": "NO_VERSION_HEADER", "msg": "未找到 <Engineering version=…> 版本头",
                    "action": "review"})
        return out, None
    if src not in VERSION_NS:
        out.append({"code": "UNKNOWN_VERSION", "msg": f"未知版本 {src}（不在版本表内）", "action": "review"})
        return out, src
    sv, tv = int(src[1:]), int(tgt[1:])
    if sv > tv:
        out.append({"code": "ENG_VERSION", "msg": f"Engineering {src} → {tgt}（头部改写）", "action": "rewrite"})
        # 2) 命名空间 URI 逐族比对
        seen = {}
        for fam, num in RE_NS.findall(xml_text):
            seen.setdefault(fam, set()).add(int(num))
        for fam in ("Interface", "FlgNet", "StructuredText", "Graph"):
            want = VERSION_NS[tgt][fam]
            for have in sorted(seen.get(fam, ())):
                if have != want:
                    out.append({"code": "NS_" + fam.upper(),
                                "msg": f"{fam} 命名空间 v{have} → v{want}",
                                "action": "rewrite"})
        # 3) <Namespace/> 空元素：V18+ 导出才有，导入 <V18 要剥（规则 4）
        if tv < 18 and RE_NS_EMPTY.search(xml_text):
            out.append({"code": "STRIP_NAMESPACE", "msg": "剥除 <Namespace/> 空元素（V18+ 导出才有）",
                        "action": "rewrite"})
        # 4) ExtensionBlockName 引号：V18+ 导出带引号，目标 <V18 去引号（规则 4b）
        if tv < 18 and RE_EXTBLOCK_QUOTED.search(xml_text):
            out.append({"code": "EXTBLOCK_UNQUOTE", "msg": "<ExtensionBlockName> 去引号",
                        "action": "rewrite"})
    elif sv == tv:
        out.append({"code": "SAME_VERSION", "msg": f"源=目标={tgt}，无需降级", "action": "noop"})
    else:
        out.append({"code": "UPGRADE", "msg": f"源 {src} < 目标 {tgt}：升级方向（高版本直接打开）",
                    "action": "upgrade"})
    return out, src


def scan_package(package_dir, target):
    package_dir = Path(package_dir)
    mf = package_dir / "manifest.json"
    if not mf.exists():
        raise FileNotFoundError(f"缺少 manifest.json: {mf}")
    data = json.loads(mf.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "artifacts" not in data:
        raise ValueError("manifest.json 缺少 artifacts 数组")

    items = []
    for a in data.get("artifacts", []):
        kind = (a.get("kind") or "").lower()
        name = a.get("name") or a.get("path") or "?"
        lang = (a.get("language") or "").upper()
        findings = []
        status = "auto"

        if a.get("isSafety"):
            findings.append({"code": "SAFETY_BLOCK", "msg": "安全程序（F 块）Openness 不支持创建", "action": "manual"})
            status = "manual"
        if a.get("knowhowProtected"):
            findings.append({"code": "KNOWHOW", "msg": "know-how 保护块无法导出源码", "action": "manual"})
            status = "manual"

        p = a.get("path")
        if kind == "block" and p:
            fp = package_dir / p
            if fp.exists():
                xml_text = fp.read_text(encoding="utf-8", errors="ignore")
                f2, _src = scan_xml_text(xml_text, target)
                findings.extend(f2)
            else:
                findings.append({"code": "MISSING_FILE", "msg": f"清单里的文件不存在: {p}", "action": "review"})
                status = "needs_review"

        # 语言风险：图形块（LAD/FBD/GRAPH）跨版本 schema 风险高 → 需人工确认（导入后须编译验证）
        if lang in GRAPH_LANGS:
            findings.append({"code": "GRAPHIC_BLOCK", "msg": f"{lang} 图形块：跨版本需 import 后编译验证",
                             "action": "review"})
            if status == "auto":
                status = "needs_review"

        for f in findings:
            if f["action"] == "manual":
                status = "manual"
            elif f["action"] == "review" and status == "auto":
                status = "needs_review"

        items.append({
            "name": name, "kind": kind, "language": lang, "path": p,
            "status": status, "findings": findings,
            "alsoExported": a.get("alsoExported") or [],
            "dependencies": a.get("dependencies") or [],
        })

    excluded = []
    for e in data.get("excluded", []):
        excluded.append({"name": e.get("name", "?"), "reason": e.get("reason", "excluded"), "status": "manual"})

    summary = {"auto": 0, "needs_review": 0, "manual": 0}
    for it in items:
        summary[it["status"]] = summary.get(it["status"], 0) + 1
    summary["excluded"] = len(excluded)
    return {
        "formatVersion": data.get("formatVersion", 1),
        "source": data.get("source", {}),
        "target": target,
        "summary": summary,
        "items": items,
        "excluded": excluded,
    }


def render_md(rep):
    L = []
    src = rep.get("source", {})
    L.append(f"# 迁移包兼容扫描报告（目标 {rep['target']}）")
    L.append("")
    L.append(f"- 源: {src.get('tiaVersion', '?')} / {src.get('projectName', '?')} / {src.get('deviceName', '?')}")
    s = rep["summary"]
    L.append(f"- 汇总: auto={s.get('auto', 0)}｜needs_review={s.get('needs_review', 0)}｜manual={s.get('manual', 0)}｜excluded={s.get('excluded', 0)}")
    L.append("")
    L.append("| 状态 | 名称 | 类型 | 语言 | 主要发现 |")
    L.append("|---|---|---|---|---|")
    for it in rep["items"] + rep["excluded"]:
        codes = "; ".join(f"{f['code']}:{f['msg']}" for f in it.get("findings", [])) or it.get("reason", "")
        L.append(f"| {it['status']} | {it['name']} | {it.get('kind', 'excluded')} | {it.get('language', '')} | {codes} |")
    return "\n".join(L) + "\n"


def selfcheck():
    # 内置样例：V18 导出的 SCL 块（Interface v4）+ LAD 块带 <Namespace/> + 一个 F 块
    scl = ('<Document><Engineering version="V18" />'
           '<sw:Interface xmlns:sw="http://www.siemens.com/automation/Openness/SW/Interface/v4">'
           '<sw:StructuredText xmlns:sw="http://www.siemens.com/automation/Openness/SW/StructuredText/v3"/></sw:Interface></Document>')
    lad = ('<Document><Engineering version="V18" /><Namespace/>'
           '<Interface xmlns="http://www.siemens.com/automation/Openness/SW/Interface/v4">'
           '<FlgNet xmlns="http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v4"/></Interface></Document>')
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        (p / "blocks").mkdir()
        (p / "blocks" / "FB_A.xml").write_text(scl, encoding="utf-8")
        (p / "blocks" / "OB1.xml").write_text(lad, encoding="utf-8")
        (p / "manifest.json").write_text(json.dumps({
            "formatVersion": 1, "source": {"tiaVersion": "18.0"},
            "artifacts": [
                {"kind": "block", "name": "FB_A", "language": "SCL", "path": "blocks/FB_A.xml"},
                {"kind": "block", "name": "OB1", "language": "LAD", "path": "blocks/OB1.xml"},
                {"kind": "block", "name": "F_CPU", "language": "SCL", "path": "blocks/F_CPU.xml", "isSafety": True},
            ],
            "excluded": [{"name": "FB_Secret", "reason": "knowhow"}],
        }, ensure_ascii=False), encoding="utf-8")
        rep = scan_package(p, "V16")
        st = {i["name"]: i["status"] for i in rep["items"]}
        assert st["FB_A"] == "auto", st
        assert st["OB1"] == "needs_review", st
        assert st["F_CPU"] == "manual", st
        codes = [f["code"] for f in rep["items"][1]["findings"]]
        assert "ENG_VERSION" in codes and "STRIP_NAMESPACE" in codes and "GRAPHIC_BLOCK" in codes, codes
    print("SELFCHECK PASS")
    return 0


def main():
    ap = argparse.ArgumentParser(description="迁移包离线兼容扫描器（照 shutu 降级兼容矩阵）")
    ap.add_argument("package", nargs="?", help="迁移包目录（含 manifest.json）")
    ap.add_argument("--target", default="V16", help="目标 TIA 版本，如 V16 / V18 / V20")
    ap.add_argument("--json", dest="json_out", help="输出 JSON 报告路径")
    ap.add_argument("--md", dest="md_out", help="输出 Markdown 报告路径")
    ap.add_argument("--check", action="store_true", help="内置样例自检")
    a = ap.parse_args()

    if a.check:
        return selfcheck()
    if not a.package:
        ap.print_help()
        return 2
    tgt = (a.target or "V16").upper()
    if tgt not in VERSION_NS:
        print(f"ERR 不支持的目标版本 {tgt}；可选 {VALID_TARGETS}")
        return 2
    try:
        rep = scan_package(a.package, tgt)
    except FileNotFoundError as e:
        print("ERR", e)
        return 2
    except (ValueError, json.JSONDecodeError) as e:
        print("ERR manifest 解析失败:", e)
        return 2

    s = rep["summary"]
    print(render_md(rep))
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    if a.md_out:
        Path(a.md_out).write_text(render_md(rep), encoding="utf-8")
    # 有 manual 或 needs_review 项 → 退出码 1（脚本化时可据此拦截）
    return 0 if (s.get("needs_review", 0) == 0 and s.get("manual", 0) == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
