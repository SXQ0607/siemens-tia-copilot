#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tia_copilot_gui.py — 博途 AI 副驾 · 本地面板（tkinter 单文件小软件）

两种形态：
  * 单机软件形态 = 本面板（离线 8 工具一键跑）+ 外接在线层（枢途 shutu / bulaofen 的 exe，需装 TIA）
  * 智能体形态   = scripts/tia_mcp_server.py（MCP stdio 8 工具）+ SKILL.md（技能说明）

用法:
  python scripts/tia_copilot_gui.py          # 开窗
  python scripts/tia_copilot_gui.py --selftest  # 无头自检：装窗后立刻关，不阻塞

纯标准库；Windows 直接双机跑。Linux 无 GUI 时请用 CLI。
"""
import os
import subprocess
import sys
import threading
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable

# 在线层：常见安装路径（枢途 WPF 安装包）
SHUTU_CANDIDATES = [
    r"C:\Program Files\枢途\TiaOpennessWpf.exe",
    r"C:\Program Files\枢途\枢途.exe",
    r"C:\Program Files (x86)\枢途\TiaOpennessWpf.exe",
]


def run_cli(script, *args, timeout=180):
    """跑 scripts/ 下的一个工具，返回 (rc, text)."""
    cmd = [PY, os.path.join(HERE, script)] + list(args)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           timeout=timeout, cwd=ROOT)
        out = (p.stdout or "").rstrip()
        err = (p.stderr or "").rstrip()
        text = out + (("\n[stderr]\n" + err) if err else "")
        return p.returncode, text
    except Exception as e:  # noqa: BLE001
        return -1, f"[调用失败] {e}"


def find_shutu():
    for c in SHUTU_CANDIDATES:
        if os.path.exists(c):
            return c
    return None


def main():
    selftest = "--selftest" in sys.argv[1:]
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, scrolledtext
    except Exception as e:  # noqa: BLE001
        print("tkinter 不可用（无 GUI 环境？）：", e)
        return 2

    win = tk.Tk()
    win.title("博途 AI 副驾 · 本地面板（离线 8 工具 + 在线层入口）")
    win.geometry("860x620")

    top = tk.Frame(win)
    top.pack(fill="x", padx=10, pady=8)
    tk.Label(top, text="博途 AI 副驾 · 本地面板", font=("Microsoft YaHei", 14, "bold")).pack(anchor="w")
    tk.Label(top, text="离线层：不装博途也能跑；在线层（真连博图）：用外接引擎（枢途/bulaofen，需 TIA Portal V16–V21）"
             ).pack(anchor="w")

    out = scrolledtext.ScrolledText(win, height=22, font=("Consolas", 10))
    out.pack(fill="both", expand=True, padx=10, pady=6)
    out.insert("end", "点上面按钮运行；输出会显示在这里。\n")
    out.configure(state="disabled")

    def show(title, rc, text):
        def _do():
            out.configure(state="normal")
            out.insert("end", f"\n>>> {title}（rc={rc}）\n{text}\n")
            out.see("end")
            out.configure(state="disabled")
        win.after(0, _do)

    def run_async(title, script, *args, timeout=180):
        def worker():
            rc, text = run_cli(script, *args, timeout=timeout)
            show(title, rc, text or "(无输出)")
        threading.Thread(target=worker, daemon=True).start()

    # ---------------- 离线层按钮 ----------------
    f1 = tk.LabelFrame(win, text="离线层（不装博途）")
    f1.pack(fill="x", padx=10, pady=4)

    def btn(parent, text, cmd):
        b = tk.Button(parent, text=text, command=cmd, relief="groove", padx=6, pady=3)
        b.pack(side="left", padx=4, pady=4)
        return b

    btn(f1, "环境体检", lambda: run_async("环境体检", "tia_detect.py"))
    btn(f1, "LAD 6 模板自检", lambda: run_async("lad_gen --check", "lad_gen.py", "--check"))
    btn(f1, "升级路线 V13SP1→V21",
        lambda: run_async("upgrade_guide", "upgrade_guide.py", "--from", "V13SP1", "--to", "V21"))
    btn(f1, "S7 只读自检", lambda: run_async("s7_read --selftest", "s7_read.py", "--selftest"))
    btn(f1, "迁移包扫描自检", lambda: run_async("migrate_scan --check", "migrate_scan.py", "--check"))

    def pick_peek():
        d = filedialog.askdirectory(title="选一个 PLC 工程目录")
        if d:
            run_async("plc_peek " + d, "plc_peek.py", d, "--json")

    def pick_tags():
        f = filedialog.askopenfilename(title="选标签表 CSV", filetypes=[("CSV", "*.csv"), ("All", "*.*")])
        if f:
            run_async("tags_csv check " + os.path.basename(f), "tags_csv.py", "check", f)

    def pick_lint():
        f = filedialog.askopenfilename(title="选程序文件（ST/L5K/VCI 导出）", filetypes=[("All", "*.*")])
        if f:
            run_async("vci_tools lint " + os.path.basename(f), "vci_tools.py", "lint", f)

    def pick_scan():
        d = filedialog.askdirectory(title="选迁移包目录（含 manifest.json）")
        if d:
            run_async("migrate_scan " + d, "migrate_scan.py", d, "--target", "V16")

    f1b = tk.Frame(win)
    f1b.pack(fill="x", padx=10)
    btn(f1b, "识别工程文件…", pick_peek)
    btn(f1b, "标签表检查…", pick_tags)
    btn(f1b, "程序 lint…", pick_lint)
    btn(f1b, "迁移包扫描…(→V16)", pick_scan)

    # ---------------- 在线层按钮 ----------------
    f2 = tk.LabelFrame(win, text="在线层（连真博图 · 需 TIA Portal + Openness 用户组）")
    f2.pack(fill="x", padx=10, pady=4)

    def open_shutu():
        p = find_shutu()
        if p:
            try:
                subprocess.Popen([p])
                return
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("启动失败", str(e))
                return
        messagebox.showinfo(
            "未找到枢途",
            "未在本机常见路径找到枢途（TiaOpennessWpf.exe）。\n\n"
            "请到 D:\\个人本地工具库\\枢途_v2.7.5\\ 双击\n『枢途_2.7.5_安装程序.exe』安装\n"
            "（安装包已下载好）。装好后它自带 283 个 MCP 工具 + 内置 AI 助手面板，\n"
            "直接连博途干活。")

    btn(f2, "打开枢途（安装包已备好）", open_shutu)
    btn(f2, "在线引擎接入说明",
        lambda: webbrowser.open("file:///" + os.path.join(ROOT, "docs", "online-engines.md").replace("\\", "/")))
    btn(f2, "GitHub 仓库",
        lambda: webbrowser.open("https://github.com/SXQ0607/siemens-tia-copilot"))

    # ---------------- 底部 ----------------
    bottom = tk.Frame(win)
    bottom.pack(fill="x", padx=10, pady=6)
    tk.Label(bottom, text="MCP/Skill 形态：tia_mcp_server.py（8 工具 stdio）+ SKILL.md；在线 283 工具的 MCP：枢途 TiaOpennessMcp.exe"
             ).pack(anchor="w")

    if selftest:
        win.after(400, win.destroy)
    win.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
