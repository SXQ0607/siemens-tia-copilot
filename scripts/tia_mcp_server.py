#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tia_mcp_server.py — 把 5 个离线脚本包成 MCP stdio server（纯标准库，零依赖）。

用法：
  python scripts/tia_mcp_server.py            # 作为 MCP server（stdio）被客户端拉起

协议：MCP stdio，换行分隔的 JSON-RPC 2.0。不支持 OpenAI function-calling 扩展，
只需把本脚本的 command 填进支持 stdio 的 MCP 客户端即可（Cursor / WorkBuddy 等）。
"""
import sys, os, json, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable or "python"

TOOLS = [
    {"name": "tia_detect",
     "description": "体检本机博途环境：TIA 版本(V13-V21)/Openness 用户组/PLCSIM，红了给修复建议（可加 fix=true 尝试修复）",
     "inputSchema": {"type": "object", "properties": {"fix": {"type": "boolean"}}, "additionalProperties": False}},
    {"name": "lad_gen",
     "description": "按需求 spec 生成 PLCopenML 梯形图(LAD) XML 块；也支持 check=true 跑内置 3 模板自检",
     "inputSchema": {"type": "object", "properties": {
         "spec": {"type": "object", "description": "LAD spec JSON（见 reference/lad-spec-format.md）"},
         "spec_path": {"type": "string"}, "check": {"type": "boolean"}}, "additionalProperties": False}},
    {"name": "tags_csv",
     "description": "标签表 CSV 检查/规范化/合并（子命令 check|norm|merge）",
     "inputSchema": {"type": "object", "properties": {
         "command": {"type": "string", "enum": ["check", "norm", "merge"]},
         "file": {"type": "string"}, "other": {"type": "string"},
         "out": {"type": "string"}, "only_new": {"type": "boolean"}}, "required": ["command", "file"]}},
    {"name": "plc_peek",
     "description": "离线识别 PLC 工程文件/目录格式（.zap/.smart/.dvp/.project/L5K/GSDML/EDD…magic bytes）并报告博途版本",
     "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}, "max": {"type": "integer"}}, "required": ["path"]}},
    {"name": "vci_tools",
     "description": "离线程序分析：lint（双线圈/急停链路/GOTO）/diff（逐网络差异）/tags（标签提取）",
     "inputSchema": {"type": "object", "properties": {
         "command": {"type": "string", "enum": ["lint", "diff", "tags"]},
         "file": {"type": "string"}, "other": {"type": "string"}}, "required": ["command", "file"]}},
]


def run_script(script, args, timeout=120):
    cmd = [PY, os.path.join(HERE, script)] + [str(a) for a in args]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        out = (p.stdout or "").strip()
        err = (p.stderr or "").strip()
        if p.returncode != 0 and not out:
            return {"error": "script rc=%d: %s" % (p.returncode, (err or "no output")[:2000])}
        return {"rc": p.returncode, "output": out[:20000], "stderr": err[:1000]}
    except subprocess.TimeoutExpired:
        return {"error": "script timeout after %ds" % timeout}
    except Exception as e:
        return {"error": str(e)}


def call_tool(name, a):
    a = a or {}
    if name == "tia_detect":
        return run_script("tia_detect.py", ["--fix"] if a.get("fix") else [])
    if name == "lad_gen":
        if a.get("check"):
            return run_script("lad_gen.py", ["--check"])
        if a.get("spec_path"):
            spec_path = a["spec_path"]
        elif a.get("spec") is not None:
            tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
            json.dump(a["spec"], tmp, ensure_ascii=False); tmp.close()
            spec_path = tmp.name
        else:
            return {"error": "need spec or spec_path or check=true"}
        outp = a.get("out") or os.path.join(tempfile.gettempdir(), "lad_out.xml")
        r = run_script("lad_gen.py", [spec_path, "-o", outp])
        r["out"] = outp
        try:
            with open(outp, "r", encoding="utf-8") as f:
                r["xml"] = f.read()[:20000]
        except Exception as e:
            r["read_error"] = str(e)
        return r
    if name == "tags_csv":
        cmd = a["command"]
        args = [cmd, a["file"]]
        if cmd == "norm": args += ["-o", a.get("out") or a["file"] + ".norm.csv"]
        if cmd == "merge":
            args += [a.get("other") or "", "-o", a.get("out") or a["file"] + ".merged.csv"]
            if a.get("only_new"): args.append("--only-new")
        return run_script("tags_csv.py", args)
    if name == "plc_peek":
        args = [a["path"], "--json"]
        if a.get("max"): args += ["--max", a["max"]]
        return run_script("plc_peek.py", args)
    if name == "vci_tools":
        args = [a["command"], a["file"]]
        if a["command"] == "diff": args.append(a.get("other") or "")
        return run_script("vci_tools.py", args)
    return {"error": "unknown tool %s" % name}


def send(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def handle(msg):
    method = msg.get("method")
    mid = msg.get("id")
    if method == "initialize":
        send({"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": (msg.get("params") or {}).get("protocolVersion") or "2025-06-18",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "siemens-tia-copilot", "version": "1.2.0"}}})
    elif method == "notifications/initialized" or (mid is None and method and method.startswith("notifications/")):
        pass
    elif method == "tools/list":
        send({"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}})
    elif method == "tools/call":
        p = msg.get("params") or {}
        res = call_tool(p.get("name"), p.get("arguments"))
        send({"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}], "isError": bool(isinstance(res, dict) and res.get("error"))}})
    elif method == "ping":
        send({"jsonrpc": "2.0", "id": mid, "result": {}})
    elif mid is not None:
        send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "Method not found: %s" % method}})


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        try:
            handle(msg)
        except Exception as e:
            if msg.get("id") is not None:
                send({"jsonrpc": "2.0", "id": msg.get("id"), "error": {"code": -32603, "message": str(e)}})


if __name__ == "__main__":
    main()
