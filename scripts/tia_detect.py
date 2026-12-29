#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tia_detect.py — 博途环境体检器（doctor）
探测本机 TIA Portal 安装/版本、Openness 可用性、用户组，输出人话修复指引。
退出码：0=就绪 1=需修复 2=未装博途。跨平台仅 Windows 有意义（非 Win 直接 rc=2）。
"""
import sys, os, json, glob

MIN_VER = 17          # Openness 自 V17 随 STEP7 免费内置
CANDIDATE_DIRS = [
    r"C:\Program Files\Siemens\Automation",
    r"C:\Program Files (x86)\Siemens\Automation",
    r"D:\Program Files\Siemens\Automation",
    r"F:\Program Files\Siemens\Automation",
]

def detect_installs():
    """返回 {版本: 路径} 如 {20: '.../Portal V20'}"""
    found = {}
    for base in CANDIDATE_DIRS:
        if not os.path.isdir(base):
            continue
        for p in glob.glob(os.path.join(base, "Portal V*")):
            try:
                v = int(os.path.basename(p).split("V")[-1])
                found[v] = p
            except ValueError:
                pass
    return found

def detect_registry(found):
    """注册表交叉核对 Openness 程序集是否到位（Siemens.Automation.Portal*)"""
    try:
        import winreg
    except ImportError:
        return {"ok": False, "note": "非Windows，跳过注册表核对"}
    hits = []
    for hive in (winreg.HKEY_LOCAL_MACHINE,):
        for sub in (r"SOFTWARE\Siemens\STEP7", r"SOFTWARE\WOW6432Node\Siemens\STEP7"):
            try:
                k = winreg.OpenKey(hive, sub)
                i = 0
                while True:
                    try:
                        name = winreg.EnumKey(k, i); i += 1
                        hits.append(name)
                    except OSError:
                        break
            except OSError:
                pass
    return {"ok": len(hits) > 0 or len(found) > 0, "keys": hits[:10]}

def check_openness_group():
    user = os.environ.get("USERNAME", "")
    try:
        import subprocess
        r = subprocess.run(["net", "localgroup", "Siemens TIA Openness"],
                           capture_output=True, text=True, timeout=15,
                           encoding="gbk", errors="replace")
        members = r.stdout.lower()
        in_group = user.lower() in members
        return {"group_exists": r.returncode == 0, "user": user, "in_group": in_group}
    except FileNotFoundError:
        return {"group_exists": False, "user": user, "in_group": False, "note": "net命令不可用"}

def check_plcsim():
    exe = glob.glob(r"C:\Program Files\Siemens\Automation\PLCSIM*\**\S7-PLCSIM.exe", recursive=False)
    return {"installed": len(exe) > 0, "paths": exe[:3]}

def main():
    if not sys.platform.startswith("win"):
        print(json.dumps({"status": "not_windows", "rc": 2}, ensure_ascii=False))
        return 2
    found = detect_installs()
    reg = detect_registry(found)
    grp = check_openness_group()
    sim = check_plcsim()
    fixes, rc = [], 0
    usable = {v: p for v, p in found.items() if v >= MIN_VER}
    if not found:
        fixes.append("未检测到 TIA Portal（扫描了 C:/D:/F: 常见 Program Files\\Siemens\\Automation）。技能需在装有博途 V17+ 的电脑运行；演示可先装 PLCSIM。")
        rc = 2
    elif not usable:
        fixes.append(f"已装版本 {sorted(found)} 均低于 V{MIN_VER}，Openness 不免费或不支持，请升级 V20/V21。")
        rc = 1
    if found and not grp["group_exists"]:
        fixes.append("本地组「Siemens TIA Openness」不存在：通常随 STEP7 V17+ 自动创建；缺失说明 Openness 组件未装，重装时勾选 Openness。")
        rc = max(rc, 1)
    if grp["group_exists"] and not grp["in_group"]:
        fixes.append(f"用户 {grp['user']} 不在「Siemens TIA Openness」组：执行  lusrmgr.msc  加入后**注销重登一次**（不重登组不生效，这是最常见卡点）。")
        rc = max(rc, 1)
    out = {"status": "ready" if rc == 0 else ("needs_fix" if rc == 1 else "no_tia"),
           "installs": found, "usable": usable, "openness_group": grp,
           "plcsim": sim, "registry": reg, "fixes": fixes, "rc": rc}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return rc

if __name__ == "__main__":
    sys.exit(main())
