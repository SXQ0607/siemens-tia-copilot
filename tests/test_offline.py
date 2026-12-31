#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""离线自动化测试套件（纯 Python 标准库，unittest）。

跑法（在仓库根目录）：
    python -m unittest discover -s tests -v

原则：
  * 每个用例都用 subprocess 拉起 scripts/ 下真实脚本，带 timeout，断言真实输出；
  * 临时文件一律落在 tempfile 临时目录，不往仓库里写任何垃圾；
  * 不联网、不依赖 TIA Portal / Openness，Linux / Windows 均可跑。

对齐的真实脚本行为（写测试时实测，不是猜测）：
  * lad_gen --check：全部模板 xml_ok 才打印 SELFCHECK PASS，rc=0；
  * tags_csv check：有冲突 rc=1，无冲突 rc=0，明细为 JSON；
  * vci_tools lint：有高/中/低 findings 时 rc=1，全通过 rc=0；
  * plc_peek：存在 unknown 格式时 rc=1；JSON 由 --json 输出；
  * tia_mcp_server.py：换行分隔 JSON-RPC，stdout 逐条响应，notification 不响应。
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
EXAMPLES_DIR = REPO_ROOT / "examples"
DEFAULT_TIMEOUT = 60


def child_env():
    """子进程统一用 UTF-8 输出，避免 Windows CI（默认 cp1252）打印中文崩溃。"""
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def run_script(script_name, *args, stdin_text=None, timeout=DEFAULT_TIMEOUT):
    """以当前解释器运行 scripts/<script_name>，返回 CompletedProcess。"""
    cmd = [sys.executable, str(SCRIPTS_DIR / script_name)]
    cmd.extend(str(a) for a in args)
    return subprocess.run(
        cmd,
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        cwd=str(REPO_ROOT),
        env=child_env(),
    )


class ScriptTestCase(unittest.TestCase):
    """公共基类：每个用例一个独立临时目录，用完自动清理。"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="tia_copilot_test_")
        self.addCleanup(tmp.cleanup)
        self.tmp_path = Path(tmp.name)


class LadGenTests(ScriptTestCase):
    """scripts/lad_gen.py：LAD(PLCopenML) 生成器。"""

    def test_check_selfcheck_pass(self):
        p = run_script("lad_gen.py", "--check")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("SELFCHECK PASS", p.stdout)
        self.assertNotIn("SELFCHECK FAIL", p.stdout)
        # 内置模板逐个数出 CHECK 行，且每个都必须 xml_ok（模板扩容后数量只增不减，故断言 >= 3）
        check_lines = [ln for ln in p.stdout.splitlines() if ln.startswith("CHECK ")]
        self.assertGreaterEqual(len(check_lines), 3, p.stdout)
        for ln in check_lines:
            self.assertIn(": xml_ok ", ln)
            self.assertNotIn("xml_bad", ln)

    def test_generate_example_spec_to_temp_xml(self):
        out_xml = self.tmp_path / "fb_motor_out.xml"
        p = run_script(
            "lad_gen.py",
            EXAMPLES_DIR / "spec_motor_startstop.json",
            "-o",
            out_xml,
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(p.stdout.startswith("OK "), p.stdout)
        self.assertTrue(out_xml.is_file(), "应生成输出 XML")

        # 产出必须是良构 XML，且结构符合预期（1 个 POU、2 个网络）
        tree = ET.parse(str(out_xml))
        root = tree.getroot()
        # 兼容带/不带 xmlns 命名空间的根标签写法（脚本可能注册默认命名空间）
        self.assertEqual(root.tag.rsplit("}", 1)[-1], "project")
        pous = [e for e in root.iter() if e.tag.rsplit("}", 1)[-1] == "pou"]
        self.assertEqual(len(pous), 1)
        self.assertEqual(pous[0].attrib.get("name"), "FB_Motor")
        compile_units = [e for e in root.iter() if e.tag.endswith("compileUnit")]
        self.assertEqual(len(compile_units), 2)

    def test_unknown_operator_fails_loudly(self):
        # 未知元件必须显式报错（非 0 退出），不得静默产出半成品。
        spec = {
            "name": "FB_Bad",
            "blocks": [{"name": "FB_Bad", "block_type": "FB", "networks": [
                {"title": "坏元件", "elements": [{"op": "no_such_op", "operand": "Q0.0"}]}]}],
        }
        spec_file = self.tmp_path / "bad_spec.json"
        out_xml = self.tmp_path / "bad_out.xml"
        spec_file.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        p = run_script("lad_gen.py", spec_file, "-o", out_xml)
        self.assertNotEqual(p.returncode, 0, "未知元件应返回非 0")
        self.assertIn("no_such_op", p.stderr + p.stdout)
        self.assertFalse(out_xml.exists())


class TagsCsvTests(ScriptTestCase):
    """scripts/tags_csv.py：标签表查重 / 地址冲突 / 规范化。"""

    DIRTY_CSV = (
        "name,dataType,logicalAddress,comment\n"
        "StartBtn,Bool,I0.0,启动按钮\n"
        "StartBtn,Bool,I0.1,重复名称样例\n"
        "MotorRun,Bool,Q0.0,电机运行\n"
        "SpeedSet,Int,MW10,速度设定\n"
        "SpeedSetB,Int,MW10,重复地址样例\n"
        "SpeedDInt,DInt,MD10,与MW10字节区间重叠\n"
        "StopBtn,Bool,I0.1,停止按钮\n"
    )

    CLEAN_CSV = (
        "name,dataType,logicalAddress,comment\n"
        "StartBtn,Bool,I0.0,启动按钮\n"
        "StopBtn,Bool,I0.1,停止按钮\n"
        "MotorRun,Bool,Q0.0,电机运行\n"
        "SpeedSet,Int,MW10,速度设定\n"
        "ActualSpeed,Int,MW12,速度反馈\n"
    )

    def _write(self, name, text):
        path = self.tmp_path / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_check_detects_duplicate_name_and_address_overlap(self):
        csv_file = self._write("dirty_tags.csv", self.DIRTY_CSV)
        p = run_script("tags_csv.py", "check", csv_file)
        # 真实行为：有冲突时 rc=1（0=无冲突，2=输入错），明细以 JSON 打印
        self.assertEqual(p.returncode, 1, p.stderr)
        report = json.loads(p.stdout)
        self.assertEqual(report["total"], 7)
        issues = report["issues"]
        joined = "\n".join(issues)
        # 应检出：重名、完全相同的地址重复、字/双字字节区间重叠
        self.assertTrue(any("名称重复" in i and "StartBtn" in i for i in issues), joined)
        self.assertTrue(any("地址重复" in i and "I0.1" in i for i in issues), joined)
        self.assertTrue(any("地址重复" in i and "MW10" in i for i in issues), joined)
        self.assertTrue(any("字节区间重叠" in i and "MW10" in i and "MD10" in i for i in issues), joined)
        self.assertGreaterEqual(len(issues), 4, joined)

    def test_check_clean_csv_returns_zero(self):
        csv_file = self._write("clean_tags.csv", self.CLEAN_CSV)
        p = run_script("tags_csv.py", "check", csv_file)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        report = json.loads(p.stdout)
        self.assertEqual(report["total"], 5)
        self.assertEqual(report["issues"], [], p.stdout)

    def test_norm_writes_sorted_output(self):
        csv_file = self._write("dirty_tags.csv", self.DIRTY_CSV)
        out_csv = self.tmp_path / "normed.csv"
        p = run_script("tags_csv.py", "norm", csv_file, "-o", out_csv)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("OK norm", p.stdout)
        self.assertTrue(out_csv.is_file())
        with open(out_csv, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 7)
        self.assertEqual(list(rows[0].keys()), ["name", "dataType", "logicalAddress", "comment"])
        addresses = [r["logicalAddress"] for r in rows]
        self.assertEqual(addresses, sorted(addresses), "地址列应已重排")


class VciToolsTests(ScriptTestCase):
    """scripts/vci_tools.py：离线 lint。"""

    def _write(self, name, text):
        path = self.tmp_path / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_lint_st_detects_repeated_assignment(self):
        # ST/SCL 文本：同一输出被反复赋值（故意埋的重复写线圈样本）。
        # 真实行为：ST 分支报「重复赋值」而非 L5K 的「双线圈」（见文件尾说明）。
        st_text = (
            'FUNCTION_BLOCK "FB_Motor"\n'
            "VAR\n"
            "    MotorRun : BOOL;\n"
            "END_VAR\n"
            "\n"
            '// 启动\n'
            'MotorRun := "StartBtn";\n'
            "// 停止优先\n"
            'MotorRun := NOT "StopBtn";\n'
            "// 自锁（同一线圈被第三次写入：故意埋的重复赋值样本）\n"
            'MotorRun := ("StartBtn" OR "MotorRun") AND NOT "StopBtn";\n'
            "\n"
            "END_FUNCTION_BLOCK\n"
        )
        st_file = self._write("motor.st", st_text)
        p = run_script("vci_tools.py", "lint", st_file)
        # 真实行为：检出重复赋值(findings) 时 rc=1
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("ST/SCL", p.stdout)
        self.assertIn("重复赋值", p.stdout)
        self.assertIn("MOTORRUN", p.stdout)

    def test_lint_l5k_detects_double_coil(self):
        # L5K(Codemaster ASCII) 文本：同一输出两处 OTE → 经典双线圈（真实「双线圈」检出路径）。
        l5k_text = (
            'Module MotorCtrl (Description:="offline test sample")\n'
            "\n"
            "Rung [1]:\n"
            "  XIC(StartBtn) OTE(MotorRun);\n"
            "Rung [2]:\n"
            "  XIC(AutoMode) OTE(MotorRun);\n"
            "  XIC(EStop_OK) OTE(AlarmLamp);\n"
            "\n"
            "EndModule\n"
        )
        l5k_file = self._write("motor.L5K", l5k_text)
        p = run_script("vci_tools.py", "lint", l5k_file)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("L5K", p.stdout)
        self.assertIn("双线圈", p.stdout)
        self.assertIn("MOTORRUN", p.stdout)

    def test_lint_clean_st_passes(self):
        st_text = (
            'FUNCTION_BLOCK "FB_Clean"\n'
            "VAR\n"
            "    Running : BOOL;\n"
            "END_VAR\n"
            'Running := "StartBtn" AND NOT "StopBtn";\n'
            "END_FUNCTION_BLOCK\n"
        )
        st_file = self._write("clean.st", st_text)
        p = run_script("vci_tools.py", "lint", st_file)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("未发现规则内问题", p.stdout)


class PlcPeekTests(ScriptTestCase):
    """scripts/plc_peek.py：工程文件格式离线识别。"""

    def test_fake_zap_zip_is_recognized_as_tia_portal(self):
        zap = self.tmp_path / "fake.zap"
        with zipfile.ZipFile(str(zap), "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("ProjectInfo.xml", "<ProjectInfo/>")
            zf.writestr("Motor.ap20", b"\x00\x01fake-main-entry")
            zf.writestr("SystemInformation.xml", "<System/>")
            # 注释（归档注释 + 额外说明条目）
            zf.comment = b"fake TIA Portal archive created by offline tests"
            zf.writestr("COMMENT.txt", "tests only, not a real project")
        self.assertTrue(zap.is_file())

        p = run_script("plc_peek.py", zap, "--json")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        results = json.loads(p.stdout)
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 1)
        item = results[0]
        self.assertEqual(item["file"], "fake.zap")
        self.assertEqual(item["format"], "tia-portal.ap20", item)
        self.assertIn("entries_sample", item)
        self.assertIn("Motor.ap20", item["entries_sample"])
        self.assertGreater(item["bytes"], 0)

    def test_unknown_text_file_reports_unknown(self):
        junk = self.tmp_path / "notes.txt"
        junk.write_text("just plain text, not a PLC project\n", encoding="utf-8")
        p = run_script("plc_peek.py", junk, "--json")
        # 真实行为：存在未知格式时 rc=1
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        results = json.loads(p.stdout)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["format"], "unknown")


class McpServerTests(ScriptTestCase):
    """scripts/tia_mcp_server.py：MCP stdio 协议握手（subprocess 管道，无网络）。"""

    core_tools = {"tia_detect", "lad_gen", "tags_csv", "plc_peek", "vci_tools"}

    def _mcp_exchange(self, messages, timeout=DEFAULT_TIMEOUT):
        payload = "".join(json.dumps(m) + "\n" for m in messages)
        p = run_script("tia_mcp_server.py", stdin_text=payload, timeout=timeout)
        responses = []
        for line in p.stdout.splitlines():
            line = line.strip()
            if line:
                responses.append(json.loads(line))
        return p, responses

    def test_initialize_and_tools_list(self):
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "ping"},
            {"jsonrpc": "2.0", "id": 4, "method": "no/such/method"},
        ]
        p, responses = self._mcp_exchange(messages)
        self.assertEqual(p.returncode, 0, p.stderr)
        by_id = {r.get("id"): r for r in responses}
        # 4 个带 id 的请求各一条响应；notification 不应有响应
        self.assertEqual(len(responses), 4, p.stdout)
        self.assertEqual(set(by_id.keys()), {1, 2, 3, 4})

        init_result = by_id[1]["result"]
        self.assertEqual(init_result["protocolVersion"], "2025-06-18")
        self.assertEqual(init_result["serverInfo"]["name"], "siemens-tia-copilot")
        self.assertIn("tools", init_result["capabilities"])

        tools = by_id[2]["result"]["tools"]
        names = [t.get("name") for t in tools]
        # 至少暴露 5 个核心工具，且名称不重复（后续版本只增不减，新增工具不破坏本用例）
        self.assertGreaterEqual(len(tools), 5, names)
        self.assertEqual(len(names), len(set(names)), names)
        self.assertTrue(self.core_tools <= set(names), names)
        for t in tools:
            self.assertTrue(t.get("description"), t.get("name"))
            self.assertEqual(t.get("inputSchema", {}).get("type"), "object", t.get("name"))

        self.assertEqual(by_id[3]["result"], {})
        self.assertEqual(by_id[4]["error"]["code"], -32601)

    def test_tools_call_lad_gen_selfcheck(self):
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "lad_gen", "arguments": {"check": True}}},
        ]
        p, responses = self._mcp_exchange(messages, timeout=90)
        self.assertEqual(p.returncode, 0, p.stderr)
        by_id = {r.get("id"): r for r in responses}
        self.assertIn(2, by_id, p.stdout)
        result = by_id[2]["result"]
        self.assertFalse(result.get("isError"), result)
        payload = json.loads(result["content"][0]["text"])
        self.assertEqual(payload.get("rc"), 0, payload)
        self.assertIn("SELFCHECK PASS", payload.get("output", ""))


class MigrateScanTests(ScriptTestCase):
    """scripts/migrate_scan.py：降级迁移包离线兼容扫描（纯离线，不碰 TIA）。"""

    SCL_V18 = ('<Document><Engineering version="V18" />'
               '<sw:Interface xmlns:sw="http://www.siemens.com/automation/Openness/SW/Interface/v4"/>'
               '</Document>')
    LAD_V18 = ('<Document><Engineering version="V18" /><Namespace/>'
               '<Interface xmlns="http://www.siemens.com/automation/Openness/SW/Interface/v4">'
               '<FlgNet xmlns="http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v4"/>'
               '</Interface></Document>')

    def _make_pkg(self, td, manifest, files):
        root = Path(td) / "pkg"
        for rel, content in files.items():
            f = root / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(content, encoding="utf-8")
        (root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        return root

    def test_selfcheck_pass(self):
        p = run_script("migrate_scan.py", "--check")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("SELFCHECK PASS", p.stdout)

    def test_v18_package_to_v16_auto_review_manual(self):
        manifest = {
            "formatVersion": 1, "source": {"tiaVersion": "18.0"},
            "artifacts": [
                {"kind": "block", "name": "FB_A", "language": "SCL", "path": "blocks/FB_A.xml"},
                {"kind": "block", "name": "OB1", "language": "LAD", "path": "blocks/OB1.xml"},
                {"kind": "block", "name": "F_X", "language": "SCL", "path": "blocks/F_X.xml", "isSafety": True},
            ],
            "excluded": [{"name": "FB_Secret", "reason": "knowhow"}],
        }
        with tempfile.TemporaryDirectory() as td:
            root = self._make_pkg(td, manifest, {
                "blocks/FB_A.xml": self.SCL_V18,
                "blocks/OB1.xml": self.LAD_V18,
                "blocks/F_X.xml": self.SCL_V18,
            })
            out = Path(td) / "report.json"
            p = run_script("migrate_scan.py", str(root), "--target", "V16", "--json", str(out))
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)   # 有 review/manual → rc 1
            rep = json.loads(out.read_text(encoding="utf-8"))
            st = {i["name"]: i["status"] for i in rep["items"]}
            self.assertEqual(st["FB_A"], "auto")
            self.assertEqual(st["OB1"], "needs_review")
            self.assertEqual(st["F_X"], "manual")
            self.assertEqual(rep["summary"]["excluded"], 1)
            codes = [f["code"] for i in rep["items"] if i["name"] == "OB1" for f in i["findings"]]
            self.assertIn("ENG_VERSION", codes)
            self.assertIn("STRIP_NAMESPACE", codes)
            self.assertIn("GRAPHIC_BLOCK", codes)

    def test_all_auto_exit_zero(self):
        manifest = {
            "formatVersion": 1, "source": {"tiaVersion": "18.0"},
            "artifacts": [
                {"kind": "block", "name": "FB_A", "language": "SCL", "path": "blocks/FB_A.xml"},
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            root = self._make_pkg(td, manifest, {"blocks/FB_A.xml": self.SCL_V18})
            p = run_script("migrate_scan.py", str(root), "--target", "V16")
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("auto=1", p.stdout)

    def test_missing_manifest_exit_two(self):
        with tempfile.TemporaryDirectory() as td:
            p = run_script("migrate_scan.py", td, "--target", "V16")
            self.assertEqual(p.returncode, 2, p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
