#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""plc_peek.py — PLC 工程文件格式识别器（magic bytes，离线可用，不需要装任何 IDE）
支持识别: TIA Portal .zap/.ap / STEP7 Classic .zip / S7-200 SMART .smart /
Delta .dvp / 三菱 FX .gxw(GX Works2 zip) / CODESYS .project(zip) / OpenPLC / 通用 zip 判别。
用法:
  python plc_peek.py <file-or-dir> [--json] [--max 200]
退出码: 0=全部识别 1=有未知 2=输入错
借鉴: dsh-plc-decode(MIT) 的文件头表 + 自扩展。纯标准库。
"""
import sys, os, json, zipfile, argparse

MAGIC = [
    (b"SH3\x00", "siemens-s7-200-smart", ".smart 工程（POU/符号表嵌入式记录）"),
    (b"W\x01\x01\x00", "delta-wplsoft", ".dvp 台达工程"),
    (b"DEM\x00", "siemens-s200-lib", ".smartlib 库文件"),
    (b"PK\x03\x04", None, "ZIP 容器——需按内容细分"),
    (b"\x1f\x8b", "gzip", "gz 压缩包"),
    (b"%TSD-Header", "tia-export", "TIA 导出的文本格式"),
]

def sniff_zip(path):
    """zip 容器细分：看内部条目找指纹"""
    try:
        z = zipfile.ZipFile(path)
    except Exception:
        return "zip-corrupt", "损坏或非标准 zip", []
    names = z.namelist()
    head = names[:400]
    low = [n.lower() for n in head]
    joined = "\n".join(low)
    if "projectinfo" in joined or joined.endswith(".atindex") or any(n.startswith("additionalfiles/") for n in head):
        # TIA: .zap17/.zap20 或 .apr；内部有 *.apXX 主文件
        main = [n for n in names if n.endswith((".ap16", ".ap17", ".ap18", ".ap19", ".ap20", ".ap21", ".apr"))]
        v = ""
        if main:
            v = os.path.splitext(main[0])[1]  # .ap20
        return "tia-portal" + (v or ""), f"博途工程 zip（主文件 {main[:1] or '未明'}），条目 {len(names)}", names[:6]
    if any(n.lower().endswith(".exp") or "metainfos" in joined for n in head):
        return "codesys-v2-exp", "CODESYS V2 导出文件（.exp zip）", names[:6]
    if any("iec61131" in n.lower() or n.lower().endswith(".library") for n in head):
        return "codesys-v3", "CODESYS V3 工程/库（.project/.library zip）", names[:6]
    if any(n.lower().startswith("gxw") or "program.a" in joined for n in head):
        return "mitsubishi-gxw2", "三菱 GX Works2 工程（zip 容器）", names[:6]
    if "config" in joined and "ld" in joined:
        return "openplc-or-generic", "OpenPLC/通用 zip（含 config/ladder 线索）", names[:6]
    if any(n.lower().endswith(".l5k") or ".l5x" in joined for n in head):
        return "rockwell-l5k", "罗克韦尔 Studio 5000 导出（zip 内 L5K/L5X）", names[:6]
    if any(n.lower().endswith(".pdf") or n.lower().endswith(".docx") or "readme" in n.lower() for n in head[:30]):
        return "software-package", "非 PLC 工程（zip 软件包/文档类，如调试软件）", names[:6]
    if any(n.lower().endswith(".gcl") or "gcl" in joined for n in head[:30]):
        return "beijho-gcl", "贝加豪/国产 HMI 组态文件", names[:6]
    return "zip-unknown", f"未知 zip 工程（{len(names)} 条目）", names[:6]

def peek_one(path):
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        head = f.read(8)
    for magic, fmt, desc in MAGIC:
        if head.startswith(magic):
            if fmt is None:
                fmt, desc, sample = sniff_zip(path)
                if isinstance(sample, str): desc += " " + sample
                return {"file": os.path.basename(path), "bytes": size, "magic": "PK\\x03\\x04",
                        "format": fmt, "note": desc, "entries_sample": sample if isinstance(sample, list) else []}
            return {"file": os.path.basename(path), "bytes": size, "magic": repr(magic),
                    "format": fmt, "note": desc}
    ext = os.path.splitext(path)[1].lower()
    if ext == ".xml":
        with open(path, "rb") as f:
            t = f.read(3000).decode("utf-8", "replace")
        if "plcopen" in t:
            return {"file": os.path.basename(path), "bytes": size, "magic": "<xml>",
                    "format": "plcopen-xml", "note": "PLCopenML 块/源文件（博途可导入）"}
        if "ISO15745" in t or "GSDML" in t.upper():
            return {"file": os.path.basename(path), "bytes": size, "magic": "<xml>",
                    "format": "gsdml-device-desc", "note": "PROFINET IO 设备描述文件（博途硬件目录用）"}
        if "ISO15746" in t or "<ED>" in t:
            return {"file": os.path.basename(path), "bytes": size, "magic": "<xml>",
                    "format": "edd-descri", "note": "EDD/Descriptron 设备描述（Sopas 类工具用）"}
        if "profibus.com" in t or "ProgramInterface" in t:
            return {"file": os.path.basename(path), "bytes": size, "magic": "<xml>",
                    "format": "pft-pid", "note": "PI-Technologies 程序接口定义（.pid，SopasET 参数模板）"}
    return {"file": os.path.basename(path), "bytes": size, "magic": repr(head),
            "format": "unknown", "note": f"未识别（扩展名 {ext or '无'}）"}

def main():
    ap = argparse.ArgumentParser(description="PLC 工程文件格式识别（不需要 IDE）")
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max", type=int, default=200)
    a = ap.parse_args()
    files = []
    if os.path.isdir(a.path):
        for root, dirs, fs in os.walk(a.path):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git")]
            for f in fs:
                if os.path.splitext(f)[1].lower() in (".zap17", ".zap18", ".zap19", ".zap20", ".zap21",
                        ".ap16", ".apr", ".smart", ".smartlib", ".dvp", ".project", ".library",
                        ".exp", ".zip", ".l5k", ".gxw", ".gx3", ".hmismart", ".xml"):
                    files.append(os.path.join(root, f))
    elif os.path.isfile(a.path):
        files = [a.path]
    else:
        print("ERR 路径不存在:", a.path); return 2
    if not files:
        print("该目录无已知 PLC 工程扩展名文件"); return 0
    unknown = 0
    results = []
    for f in files[:a.max]:
        try:
            r = peek_one(f)
        except Exception as e:
            r = {"file": os.path.basename(f), "bytes": os.path.getsize(f),
                 "format": "error", "note": str(e)[:120]}
        if r["format"] == "unknown": unknown += 1
        results.append(r)
    if a.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
    else:
        for r in results:
            print(f"{r['format']:>18} | {r['bytes']/2**20:8.1f} MB | {r['file'][:46]:46} | {r['note'][:60]}")
        print(f"-- 共 {len(results)} 文件，未知 {unknown} --")
    return 1 if unknown else 0

if __name__ == "__main__":
    sys.exit(main())
