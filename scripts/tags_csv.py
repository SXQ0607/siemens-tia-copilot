#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tags_csv.py — PLC 标签表清洗/查重/规范器
用法:
  python tags_csv.py check  tags.csv            # 查重+地址冲突+命名问题
  python tags_csv.py norm   tags.csv -o out.csv # 按命名规范重排+补列
  python tags_csv.py merge  a.csv b.csv -o m.csv --only-new
CSV 列(必需): name,dataType,logicalAddress,comment
退出码 0=OK 1=有冲突(明细打印) 2=输入错
"""
import sys, csv, argparse, re, json

COLS = ["name", "dataType", "logicalAddress", "comment"]
RE_ADDR = re.compile(r"^(?:[IQM](?:B|W|D)?\d+(?:\.\d+)?|DB\d+\.DB(?:X|W|D|B)?\d+(?:\.\d+)?|T\d+|C\d+|L\d+(?:\.\d+)?)$", re.I)

def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if rows and not set(COLS[:3]) <= set(rows[0].keys()):
        raise SystemExit(f"ERR 缺列，需要 {COLS}，实际 {list(rows[0].keys())}")
    return rows

def byte_range(addr):
    """返回 (起, 止, 是否位级). 位级(如 I0.1/DB1.DBX0.0)只有完全同位才算冲突；
    字/双字按宽度区间算重叠。"""
    a = addr.upper().replace(" ", "")
    m = re.match(r"^(IW|QW|MW|ID|QD|MD|DB\d+\.DB[XBWD]|I|Q|M|D)(\d+)(?:\.(\d+))?", a)
    if not m:
        return None
    base, num, bit = m.group(1), int(m.group(2)), m.group(3)
    if base.endswith("X") or bit is not None:      # 位访问
        return (num, num, True)
    if base in ("IW", "QW", "MW") or a.endswith("W"):
        return (num, num + 1, False)
    if base in ("ID", "QD", "MD") or a.endswith("D") or ".DBD" in a:
        return (num, num + 3, False)
    return (num, num, False)  # DBB / 单字节

def area_prefix(addr):
    a = addr.upper().replace(" ", "")
    m = re.match(r"^(IW|QW|MW|ID|QD|MD|DB\d+|I|Q|M|T|C)\d*", a)
    return m.group(1)[0] if m else a[0]

def check(rows):
    issues = []
    names = {}
    addrs = []
    for i, r in enumerate(rows, 2):
        n, ad = (r.get("name") or "").strip(), (r.get("logicalAddress") or "").strip()
        if not n: issues.append(f"行{i}: 名称为空")
        if n in names: issues.append(f"行{i}: 名称重复 [{n}] 与行{names[n]}")
        names[n] = i
        if ad and not RE_ADDR.match(ad): issues.append(f"行{i}: 地址格式可疑 [{ad}]")
        if ad: addrs.append((i, n, ad, byte_range(ad)))
    for x in range(len(addrs)):
        for y in range(x + 1, len(addrs)):
            i1, n1, a1, r1 = addrs[x]; i2, n2, a2, r2 = addrs[y]
            if not r1 or not r2: continue
            b1 = a1.upper().replace(" ", ""); b2 = a2.upper().replace(" ", "")
            if b1 == b2:
                issues.append(f"地址重复: 行{i1}[{n1}] ↔ 行{i2}[{n2}] {a1}")
                continue
            bit1, bit2 = r1[2], r2[2]
            if bit1 and bit2:
                continue  # 两个不同位 = 正常，不冲突（同位已在上面按全等捕获）
            # 位 vs 字/双字 或 字 vs 字：按字节区间重叠判
            if r1[0] <= r2[1] and r2[0] <= r1[1]:
                issues.append(f"字节区间重叠: 行{i1}[{n1}]{a1} ↔ 行{i2}[{n2}]{a2}（位访问与字访问混用需确认）")
    return issues

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c1 = sub.add_parser("check"); c1.add_argument("csv_file")
    c2 = sub.add_parser("norm"); c2.add_argument("csv_file"); c2.add_argument("-o", required=True)
    c3 = sub.add_parser("merge"); c3.add_argument("a"); c3.add_argument("b"); c3.add_argument("-o", required=True); c3.add_argument("--only-new", action="store_true")
    a = ap.parse_args()
    try:
        if a.cmd == "check":
            rows = load(a.csv_file)
            issues = check(rows)
            print(json.dumps({"total": len(rows), "issues": issues}, ensure_ascii=False, indent=1))
            return 1 if issues else 0
        if a.cmd == "norm":
            rows = load(a.csv_file)
            rows = sorted(rows, key=lambda r: (r.get("logicalAddress") or "zz"))
            with open(a.o, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=COLS); w.writeheader()
                for r in rows: w.writerow({k: (r.get(k) or "").strip() for k in COLS})
            print(f"OK norm {len(rows)} 行 -> {a.o}（建议先跑 check）")
            return 0
        if a.cmd == "merge":
            ra, rb = load(a.a), load(a.b)
            na = {r["name"] for r in ra if r.get("name")}
            new = [r for r in rb if r.get("name") and r["name"] not in na]
            out = (ra + new) if not a.only_new else new
            with open(a.o, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=COLS); w.writeheader()
                for r in out: w.writerow({k: (r.get(k) or "").strip() for k in COLS})
            print(f"OK merge: A {len(ra)} + B新增 {len(new)} -> {a.o}")
            return 0
    except SystemExit as e:
        print(e); return 2
    except FileNotFoundError as e:
        print("ERR 文件不存在:", e); return 2

if __name__ == "__main__":
    sys.exit(main())
