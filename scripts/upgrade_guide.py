#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""upgrade_guide.py — 博途（TIA Portal）版本升级/兼容向导（纯标准库，离线信息性参考）

用法:
  python scripts/upgrade_guide.py --list                      # 列出支持的版本与逐级升级步骤
  python scripts/upgrade_guide.py --from V13SP1 --to V21      # 输出逐步升级路线与注意事项
  python scripts/upgrade_guide.py --check                     # 内置 2 组断言离线自检，打印 PASS

规则（写死在 build_route 中）:
  - 项目只能逐级向上打开升级：不可跳级（必须依次经过每个中间版本）、不可降级；
  - 每一步输出：当前版本 → 下一版本 → 注意事项（如要同版本 STARTDRIVE / 安装对应 HSP /
    升级后检查 Openness 程序集引用）；
  - 任何输出前先打印一行免责说明：信息性参考，以西门子官方文档为准。

维护指引: 新增版本只需在下方 VERSIONS 末尾追加一项，并在 ROUTES 追加对应 {from,to,notes} 步骤；
--check 会校验 VERSIONS 与 ROUTES 是否逐级对齐。
"""
import sys
import argparse

# —— 所有输出前的免责声明（任何输出前先打印这一行）——
DISCLAIMER = "信息性参考，以西门子官方文档为准"

# ============================================================================
# 数据区：VERSIONS（按升级先后顺序排列的受支持版本键）
#   新增版本：在列表末尾追加 {"key": "V22", "name": "TIA Portal V22", "desc": "..."}
# ============================================================================
VERSIONS = [
    {"key": "V13SP1", "name": "TIA Portal V13 SP1", "desc": "V13 系列的稳定服务包，升级链起点"},
    {"key": "V14SP1", "name": "TIA Portal V14 SP1", "desc": "Openness 程序集按版本目录分离"},
    {"key": "V15",    "name": "TIA Portal V15",    "desc": "工程库/全局库格式同步升级"},
    {"key": "V15.1",  "name": "TIA Portal V15.1",  "desc": "WinCC Unified 首次随版提供"},
    {"key": "V16",    "name": "TIA Portal V16",    "desc": "Openness API 16.0，部分旧接口过时"},
    {"key": "V17",    "name": "TIA Portal V17",    "desc": "自 V17 起 Openness 获官方正式支持"},
    {"key": "V18",    "name": "TIA Portal V18",    "desc": "中央用户管理(UMC)等安全增强"},
    {"key": "V19",    "name": "TIA Portal V19",    "desc": "信息安全/证书与通信加密增强"},
    {"key": "V20",    "name": "TIA Portal V20",    "desc": "新工程方式与工具链变更"},
    {"key": "V21",    "name": "TIA Portal V21",    "desc": "当前升级链最新版本"},
]

# ============================================================================
# 数据区：ROUTES（逐级升级步骤表，每个元素描述一条「当前版本 -> 下一版本」及该步注意事项）
#   from / to 必须与 VERSIONS 的顺序逐级对齐；notes 为仅该步特有的注意事项，
#   通用注意事项见 COMMON_STEP_NOTES（渲染时会自动拼到每一步里）。
# ============================================================================
ROUTES = [
    {"from": "V13SP1", "to": "V14SP1", "notes": [
        "V14 起 Openness 程序集按版本目录存放（...\\Portal V14\\PublicAPI\\V14），升级后需重新添加 TiaPortal.dll 等引用",
        "S7-1200 新固件需配套 V14 HSP，缺失会导致硬件组态无法升级",
    ]},
    {"from": "V14SP1", "to": "V15", "notes": [
        "V15 起工程库/全局库格式同步升级，团队共享库需一并迁移并回归验证",
        "离线仿真需安装同版本的 S7-PLCSIM V15",
    ]},
    {"from": "V15", "to": "V15.1", "notes": [
        "V15.1 项目不能回存为 V15，升级前务必归档 V15 基线项目（.zap）",
        "如使用 WinCC Unified（V15.1 首次随版提供），确认对应选件已同版本安装",
    ]},
    {"from": "V15.1", "to": "V16", "notes": [
        "V16 将 Openness API 升至 16.0，部分旧接口已标记过时，自定义 Openness 工具需回归编译",
        "核对 Openness 应用的目标 .NET Framework / .NET 版本与 V16 程序集一致",
    ]},
    {"from": "V16", "to": "V17", "notes": [
        "自 V17 起 Openness 获西门子官方正式支持，建议把自定义工具迁移到 V17 API 与文档体系",
        "V17 项目保护与安全设置更严格，升级后检查项目保护密码、证书与访问保护配置",
    ]},
    {"from": "V17", "to": "V18", "notes": [
        "V18 增强中央用户管理(UMC)，升级后检查用户/角色/权限配置是否完整迁移",
        "核对 S7-1500 固件版本与 V18 HSP 的匹配关系",
    ]},
    {"from": "V18", "to": "V19", "notes": [
        "V19 强化信息安全（TLS/证书），升级后检查 OPC UA 与安全通信配置",
        "Openness 程序集继续按 V19 版本目录引用，勿混用旧版本 DLL",
    ]},
    {"from": "V19", "to": "V20", "notes": [
        "V20 引入新的工程方式与工具链，传统 Openness 应用需完整回归测试",
        "确认 S7-PLCSIM V20 及仿真相关许可满足要求",
    ]},
    {"from": "V20", "to": "V21", "notes": [
        "升级前归档 V20 项目并记录固件/HSP 清单，便于回退与审计",
        "V21 的 Openness 程序集引用与 .NET 运行时需重新核验后重编译",
    ]},
]

# —— 每一步都必须提示的通用注意事项 ——
COMMON_STEP_NOTES = [
    "升级前先备份原项目（建议归档为 .zap），升到高版本后无法再用低版本打开",
    "安装目标版本 STEP 7 Professional（含 Openness）以及项目所用硬件的 HSP 支持包",
    "若项目含驱动组态，需安装与目标版本同版本的 STARTDRIVE",
    "升级后检查 Openness 程序集引用：TiaPortal.dll / Siemens.Engineering.* 必须指向目标版本安装目录",
]

# —— Openness 授权/兼容提示（每条路线与 --list 末尾都会打印）——
OPENNESS_HINT = (
    "Openness 随 STEP 7 Professional（TIA Portal 专业版）免费提供，无需单独购买授权；"
    "自 V17 起西门子官方正式支持 Openness；许可证向下兼容——新版 Openness 可对接同版本及受支持的旧版本博途，"
    "但旧版 Openness 程序集无法操作更高版本项目，升级博途后需同步更新并重编译 Openness 工具。"
)


def _keys():
    return [v["key"] for v in VERSIONS]


def normalize_version(v):
    """把用户输入归一化为版本键：'v13 sp1' / '13SP1' / 'TIA V13SP1' -> 'V13SP1'。"""
    if v is None:
        return ""
    s = str(v).strip().upper().replace(" ", "").replace("_", "").replace("-", "")
    if s.startswith("TIA"):
        s = s[3:]
    if s.startswith("PORTAL"):
        s = s[6:]
    if s and not s.startswith("V"):
        s = "V" + s
    return s


def _route_table():
    """返回 {from: {"to":..., "notes":[...]}}，并校验 ROUTES 与 VERSIONS 逐级对齐。"""
    keys = _keys()
    table = {}
    for i, step in enumerate(ROUTES):
        if i >= len(keys) - 1:
            raise ValueError("ROUTES 步骤数超出 VERSIONS 版本数，请检查数据表")
        if step["from"] != keys[i] or step["to"] != keys[i + 1]:
            raise ValueError("ROUTES[%d] 与 VERSIONS 顺序不一致: 期望 %s->%s, 实际 %s->%s"
                             % (i, keys[i], keys[i + 1], step["from"], step["to"]))
        table[step["from"]] = step
    if len(table) != len(keys) - 1:
        raise ValueError("ROUTES 未覆盖全部相邻版本，请检查数据表")
    return table


def build_route(src, dst):
    """计算逐级升级路线。返回步骤列表；已是目标版本返回 []；非法/降级抛 ValueError。"""
    keys = _keys()
    a, b = normalize_version(src), normalize_version(dst)
    if a not in keys:
        raise ValueError("不支持的起始版本: %r（支持: %s）" % (src, ", ".join(keys)))
    if b not in keys:
        raise ValueError("不支持的目标版本: %r（支持: %s）" % (dst, ", ".join(keys)))
    ia, ib = keys.index(a), keys.index(b)
    if ia == ib:
        return []
    if ib < ia:
        raise ValueError("不支持降级: %s -> %s（项目只能逐级向上升级，不能降级打开）" % (a, b))
    table = _route_table()
    steps = []
    for i in range(ia, ib):
        step = table[keys[i]]
        steps.append({
            "from": keys[i],
            "to": keys[i + 1],
            "notes": list(COMMON_STEP_NOTES) + list(step.get("notes", [])),
        })
    return steps


def render_list():
    """渲染 --list 文本。"""
    lines = [DISCLAIMER]
    lines.append("支持的博途(TIA Portal)版本（按升级顺序，共 %d 个）:" % len(VERSIONS))
    for i, v in enumerate(VERSIONS):
        lines.append("  [%d] %-7s %-20s %s" % (i, v["key"], v["name"], v.get("desc", "")))
    lines.append("逐级升级步骤（ROUTES）:")
    for step in ROUTES:
        lines.append("  %-7s -> %-7s  %d 条注意事项" % (step["from"], step["to"], len(COMMON_STEP_NOTES) + len(step.get("notes", []))))
    lines.append("规则: 只能逐级向上升级，不可跳级、不可降级；用 --from X --to Y 输出逐步路线。")
    lines.append("提示: " + OPENNESS_HINT)
    return "\n".join(lines)


def render_route(src, dst):
    """渲染 --from/--to 文本。参数/规则错误抛 ValueError。"""
    a, b = normalize_version(src), normalize_version(dst)
    steps = build_route(src, dst)
    lines = [DISCLAIMER]
    if not steps:
        lines.append("已是目标版本 %s，无需升级。" % a)
        lines.append("提示: " + OPENNESS_HINT)
        return "\n".join(lines)
    lines.append("升级路线: %s -> %s（共 %d 步，必须逐级升级；不可跳级、不可降级）" % (a, b, len(steps)))
    for idx, step in enumerate(steps, 1):
        lines.append("步骤 %d/%d: %s -> %s" % (idx, len(steps), step["from"], step["to"]))
        lines.append("  注意事项:")
        for note in step["notes"]:
            lines.append("    - " + note)
    lines.append("升级完成提示: 升级后用目标版本打开并执行一次完整编译，核对硬件/HSP/固件后再下载到设备。")
    lines.append("许可证提示: " + OPENNESS_HINT)
    return "\n".join(lines)


def selfcheck():
    """离线自检：2 组断言（路线展开正确性 / 规则拒绝与提示完整性），打印 PASS。"""
    keys = _keys()
    # —— 组 1：路线展开（逐级、不跳级、完整覆盖、别名归一化、同版本为空）——
    route = build_route("V13SP1", "V21")
    assert len(route) == len(keys) - 1 == len(ROUTES), "路线步数应等于版本数-1"
    for i, st in enumerate(route):
        assert st["from"] == keys[i] and st["to"] == keys[i + 1], "路线必须逐级相邻"
        assert st["notes"], "每步必须有注意事项"
        assert any("STARTDRIVE" in n for n in st["notes"]) and any("HSP" in n for n in st["notes"]) \
            and any("Openness 程序集引用" in n for n in st["notes"]), "通用注意事项缺失"
    assert route[0]["from"] == "V13SP1" and route[-1]["to"] == "V21"
    route_alias = build_route("v15.1", "TIA V17")  # 别名归一化 + 多步不跳级
    assert [(s["from"], s["to"]) for s in route_alias] == [("V15.1", "V16"), ("V16", "V17")]
    assert build_route("V15", "V15") == []
    txt = render_route("V13SP1", "V21")
    assert txt.startswith(DISCLAIMER), "任何输出前必须先打印免责说明"
    assert "步骤 1/9: V13SP1 -> V14SP1" in txt and "步骤 9/9: V20 -> V21" in txt
    print("CHECK route_expand: ok steps=%d V13SP1->V21 含别名/同版本用例" % len(route))

    # —— 组 2：规则拒绝（不可降级/不可识别/不可跳级结构）与 Openness 提示完整性 ——
    try:
        build_route("V21", "V13SP1")
        raise AssertionError("降级必须报错")
    except ValueError as e:
        assert "降级" in str(e)
    try:
        build_route("V12", "V16")
        raise AssertionError("未知起始版本必须报错")
    except ValueError as e:
        assert "不支持" in str(e)
    try:
        build_route("V16", "V12")
        raise AssertionError("未知目标版本必须报错")
    except ValueError as e:
        assert "不支持" in str(e)
    # 跳级请求会被展开为逐级步骤，不会出现「V13SP1 -> V21」直跳
    skip = build_route("V13SP1", "V16")
    assert len(skip) == 4 and skip[0]["to"] == "V14SP1" and skip[-1]["to"] == "V16"
    for kw in ("免费", "V17", "向下兼容"):
        assert kw in OPENNESS_HINT, "Openness 提示缺少关键信息: %s" % kw
    assert "Openness" in render_list()
    print("CHECK rules_reject: ok 降级/未知版本拒绝，跳级自动展开为逐级，Openness 提示完整")
    print("PASS")
    return 0


def main():
    ap = argparse.ArgumentParser(description="博途(TIA Portal) 版本升级/兼容向导（离线信息性参考）")
    ap.add_argument("--list", action="store_true", help="列出支持的版本与逐级升级步骤")
    ap.add_argument("--from", dest="src", metavar="VER", help="当前项目版本，如 V13SP1")
    ap.add_argument("--to", dest="dst", metavar="VER", help="目标版本，如 V21")
    ap.add_argument("--check", action="store_true", help="离线自检（2 组断言）")
    a = ap.parse_args()

    if a.check:
        return selfcheck()
    if a.list:
        print(render_list())
        return 0
    if a.src or a.dst:
        if not (a.src and a.dst):
            print(DISCLAIMER)
            print("错误: --from 与 --to 必须同时提供（或改用 --list / --check）", file=sys.stderr)
            return 2
        try:
            print(render_route(a.src, a.dst))
        except ValueError as e:
            print(DISCLAIMER)
            print("错误: %s" % e, file=sys.stderr)
            return 2
        return 0
    print(DISCLAIMER)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
