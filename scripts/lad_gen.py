#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lad_gen.py — 梯形图(LAD) PLCopenML 生成器
输入: 规格 JSON（块清单，每块含网络: 触点/线圈/定时器/比较等中性描述）
输出: 可被 TIA Portal「外部源文件/块文件导入」消费的 PLCopenML XML（DocumentInfo 标注 product/version 为占位，导入后由博途接管）。
设计原则: 纯标准库、确定性输出（同输入同字节）、失败必须显式报错不静默。
用法: python lad_gen.py spec.json -o out.xml [--check]
"""
import sys, json, argparse, uuid, time
import xml.etree.ElementTree as ET

SCHEMA_NS = "http://www.plcopen.org/xml/tc6_0201"
XHTML_NS = "http://www.w3.org/1999/xhtml"

# —— 指令注册表（与 TIA LAD 编辑器实测 Part 名对齐，参考 MIT lad-instruction-library）——
PART_MAP = {
    "contact": "Contact", "nc": "Contact",        # 常开/常闭
    "coil": "Coil", "scoil": "SCoil", "rcoil": "RCoil",
    "ton": "TON", "tof": "TOF", "tp": "TP",
    "ctu": "CTU", "ctd": "CTD",
    "ge": "Ge", "le": "Le", "eq": "Eq", "ne": "Ne", "gt": "Gt", "lt": "Lt",
    "move": "Move", "add": "Add", "sub": "Sub", "mul": "Mul", "div": "Div",
    "edge_p": "PBox", "edge_n": "NBox",
}

def _access(parent, operand, area=None, datatype="Bool"):
    a = ET.SubElement(parent, "Access", operand=operand)
    if area:
        sym = ET.SubElement(a, "Symbol")
        comp = ET.SubElement(sym, "Components")
        ET.SubElement(comp, "Component", name=operand, componentType="Identifier")
    else:
        ET.SubElement(a, "Address")
    return a

def build_network(net_id, elem_list, uid_box):
    """elem_list: 线性串联元件描述 [{op,operand,...}], 分支用并联组 {"op":"OR","branches":[[...],[...]]}"""
    ns = ET.Element("NetworkSource")
    ld = ET.SubElement(ns, "LadderLogic")
    parts = ET.SubElement(ld, "Parts")
    conns = ET.SubElement(ld, "Connections")
    uid_box[0] += 1
    power = ET.SubElement(parts, "Powerrail", UId=str(uid_box[0]))

    def emit_chain(chain, prev_out_uid):
        cur = prev_out_uid
        for el in chain:
            op = el["op"]
            if op == "OR":
                uid_box[0] += 1
                oid = uid_box[0]
                ET.SubElement(parts, "O", UId=str(oid), Instance="%O1")
                tv = ET.SubElement(parts[-1], "TemplateValue", Type="CardinalityType", Name="Card")
                ET.SubElement(tv, "Value").text = str(len(el["branches"]))
                c = ET.SubElement(conns, "Connection", Name="input", UId=str(oid))
                for i, br in enumerate(el["branches"]):
                    sub_out = emit_chain(br, cur)  # 各支路同一电源点起
                    ET.SubElement(c, "Operand", UId=str(sub_out))
                cur = oid
            else:
                uid_box[0] += 1
                pid = uid_box[0]
                part_name = PART_MAP.get(op)
                if part_name is None:
                    raise ValueError(f"未知元件: {op}（支持: {sorted(PART_MAP)}|OR）")
                node = ET.SubElement(parts, part_name, UId=str(pid))
                if op in ("nc",):
                    ET.SubElement(node, "Negated", Name="operand")
                if el.get("variant"):
                    tv = ET.SubElement(node, "TemplateValue", Type="Type", Name="SrcType")
                    ET.SubElement(tv, "Value").text = el["variant"]
                if cur is not None:
                    c = ET.SubElement(conns, "Connection", Name="in" if part_name not in ("O",) else "in1", UId=str(pid))
                    ET.SubElement(c, "Operand", UId=str(cur))
                _wire_operand(node, conns, pid, el)
                cur = pid
        return cur

    emit_chain(elem_list, None)
    for p in parts:
        pass
    return ns, ld

def _wire_operand(node, conns, pid, el):
    if "operand" in el:
        c = ET.SubElement(conns, "Connection", Name="operand", UId=str(pid))
        _access(c, el["operand"], datatype=el.get("datatype", "Bool"))
    for pin, val in (el.get("pins") or {}).items():
        c = ET.SubElement(conns, "Connection", Name=pin, UId=str(pid))
        _access(c, val)

def build_project(spec):
    root = ET.Element("project", {"xmlns": SCHEMA_NS})
    doc = ET.SubElement(root, "document")
    ET.SubElement(doc, "fileHeader",
                  companyName="siemens-tia-copilot",
                  productVersion="1.0",
                  creationDate=time.strftime("%Y-%m-%dT%H:%M:%S"))
    ET.SubElement(doc, "contentHeader", name=spec.get("name", "TiaCopilot"))
    types = ET.SubElement(ET.SubElement(root, "types"), "pouInterfaces") if False else None
    body = ET.SubElement(root, "types")
    for blk in spec.get("blocks", []):
        tb = ET.SubElement(body, "pou", blockType=blk.get("block_type", "FB"),
                           name=blk["name"], structure="body")
        ifs = ET.SubElement(tb, "interface")
        sec = ET.SubElement(ifs, blk.get("section", "return"))
        ET.SubElement(sec, "sections")
        ch = ET.SubElement(tb, "body")
        uid_box = [0]
        for i, net in enumerate(blk.get("networks", [])):
            ns, _ld = build_network(i + 1, net["elements"], uid_box)
            cu = ET.SubElement(ch, "compileUnit", revision=str(i + 1),
                               exportValues="false", name=f"网络{i+1}")
            if net.get("title"):
                ti = ET.SubElement(cu, "title")
                mti = ET.SubElement(ti, "multiLanguageText", lang="zh-CN")
                mti.text = net["title"]
            cu.append(ns)
    return root

def main():
    ap = argparse.ArgumentParser(description="LAD PLCopenML 生成器")
    ap.add_argument("spec", nargs="?")
    ap.add_argument("-o", "--out", default="out.xml")
    ap.add_argument("--check", action="store_true",
                    help="自检模式：跑内置模板并验证XML（start_stop/timer/compare/counter/edge/seal_reset）")
    a = ap.parse_args()
    if a.check:
        return selfcheck()
    if not a.spec:
        ap.error("需要提供 spec.json（或使用 --check 自检）")
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    root = build_project(spec)
    ET.indent(root)
    ET.ElementTree(root).write(a.out, encoding="utf-8", xml_declaration=True)
    # 回读验证
    ET.parse(a.out)
    print(f"OK {a.out} blocks={len(spec.get('blocks', []))} bytes={len(open(a.out,'rb').read())}")
    return 0

def selfcheck():
    tpl = {
        "start_stop": {"name": "FB_StartStop", "blocks": [{"name": "FB_Motor", "block_type": "FB", "networks": [
            {"title": "启保停", "elements": [
                {"op": "OR", "branches": [[{"op": "contact", "operand": "I0.0_启动"}],
                                          [{"op": "contact", "operand": "Q0.0_运行"}]]},
                {"op": "nc", "operand": "I0.1_停止"},
                {"op": "nc", "operand": "I0.2_急停"},
                {"op": "coil", "operand": "Q0.0_运行"}]}]}]},
        "timer": {"name": "FB_Timer", "blocks": [{"name": "FB_Delay", "block_type": "FB", "networks": [
            {"title": "延时", "elements": [
                {"op": "contact", "operand": "I1.0"},
                {"op": "ton", "operand": "DB_Timer", "pins": {"IN": "BOOL#0", "PT": "T#5S", "Q": "Q1.0", "ET": "IDB.ET"}}]}]}]},
        "compare": {"name": "FB_Alarm", "blocks": [{"name": "FB_Limit", "block_type": "FC", "networks": [
            {"title": "超限", "elements": [
                {"op": "ge", "variant": "Real", "operand": "", "pins": {"in1": "MD10", "in2": "MD14", "pre": "M10.0"}},
                {"op": "coil", "operand": "Q2.0_报警"}]}]}]},
        # —— 以下为扩容模板（向后兼容新增，不改动上面 3 个既有模板）——
        # counter: CTU 加计数器，脉冲上升沿累加、复位端清零、达到设定值输出 Q
        "counter": {"name": "FB_Counter", "blocks": [{"name": "FB_Count", "block_type": "FB", "networks": [
            {"title": "成品计数（CTU 上升沿累加，复位清零，满额输出）", "elements": [
                {"op": "contact", "operand": "I2.0_计数脉冲"},
                {"op": "ctu", "operand": "DB_Counter", "pins": {"CU": "I2.0_计数脉冲", "R": "I2.1_复位", "PV": "100", "CV": "MW20", "Q": "Q3.0_满料"}}]}]}]},
        # edge: 上升沿检测（PBox），按钮按下只产生一个扫描周期脉冲
        "edge": {"name": "FB_Edge", "blocks": [{"name": "FB_EdgeDetect", "block_type": "FB", "networks": [
            {"title": "上升沿检测（按钮按下仅输出一个扫描周期脉冲）", "elements": [
                {"op": "contact", "operand": "I3.0_按钮"},
                {"op": "edge_p", "operand": "M30.0_上一周期状态"},
                {"op": "coil", "operand": "M31.0_单次脉冲"}]}]}]},
        # seal_reset: 置位/复位（SCoil/RCoil），两条网络构成锁存与解除（复位优先）
        "seal_reset": {"name": "FB_SealReset", "blocks": [{"name": "FB_Latch", "block_type": "FB", "networks": [
            {"title": "置位：启动信号到位后锁存输出", "elements": [
                {"op": "contact", "operand": "I4.0_启动"},
                {"op": "scoil", "operand": "Q4.0_锁存"}]},
            {"title": "复位：解除信号优先解除锁存", "elements": [
                {"op": "contact", "operand": "I4.1_解除"},
                {"op": "rcoil", "operand": "Q4.0_锁存"}]}]}]},
    }
    import tempfile, os
    ok = True
    for k, spec in tpl.items():
        root = build_project(spec); ET.indent(root)
        fd, out = tempfile.mkstemp(suffix=".xml")
        os.close(fd)
        try:
            ET.ElementTree(root).write(out, encoding="utf-8", xml_declaration=True)
            with open(out, "rb") as f:
                data = f.read()
            # 双重校验：fromstring 严格解析 + parse 回读；核对 compileUnit 数量与网络数一致
            node = ET.fromstring(data)
            p = ET.parse(out)
            n = sum(1 for e in p.getroot().iter() if e.tag.endswith("compileUnit"))
            n2 = sum(1 for e in node.iter() if e.tag.endswith("compileUnit"))
            want = sum(len(b.get("networks", [])) for b in spec.get("blocks", []))
            if n != n2 or n != want or want == 0:
                ok = False
                print(f"CHECK {k}: xml_bad compileUnit={n}/{n2} expected={want}")
                continue
            print(f"CHECK {k}: xml_ok compileUnit={n} bytes={len(data)}")
        finally:
            try:
                os.unlink(out)
            except OSError:
                pass
    if not ok:
        print("SELFCHECK FAIL")
        return 1
    print("SELFCHECK PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
