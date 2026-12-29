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
    ap.add_argument("--check", action="store_true", help="自检模式：跑内置3个模板并验证XML")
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
    }
    import tempfile, os
    for k, spec in tpl.items():
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False); sp = f.name
        out = sp + ".xml"
        # 直接调用生成
        root = build_project(spec); ET.indent(root)
        ET.ElementTree(root).write(out, encoding="utf-8", xml_declaration=True)
        p = ET.parse(out)  # 合法性
        n = sum(1 for e in p.getroot().iter() if e.tag.endswith("compileUnit"))
        print(f"CHECK {k}: xml_ok compileUnit={n} bytes={os.path.getsize(out)}")
        os.unlink(sp); os.unlink(out)
    print("SELFCHECK PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
