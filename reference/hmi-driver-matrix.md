# WinCC / 精智面板通讯驱动选型矩阵与 HMI 画面生成要点

> 来源：bulaofen0036-coder/TIA_Portal_Openness_MCP `docs/hmi-connection-driver-matrix.md`、`docs/HMI_Unified_画面生成规范与模板.md`、`docs/hmi-plc-tag-binding-and-addressing.md`（MIT）+ 公开资料，整理日期 2026-12-30；信息性参考，以西门子官方为准。

## 1. 先选屏：Unified 屏还是经典/精简/精智屏

| 屏类型 | 建连接 | 绑变量 | 画面生成 | 结论（上游实测） |
|---|---|---|---|---|
| **WinCC Unified**（如 MTP700 Unified Basic `6AV2 123-3GB32-0AW0`） | ✅ 可自动 | ✅ 可自动（V21 集成连接可按 PLC 符号；V20 用绝对地址） | ✅ 可自动套模板 | 想端到端全自动，**在 `AddDevice` 阶段就选 Unified 屏** |
| 经典 / 精简 / 精智（KTP Basic、TP/KTP Comfort） | V21 可用 `EnsureUnifiedHmiConnection`（硬件层，两端须同子网）；V20 只能博途界面手拉 | ⚠️ XML 导入只认绝对地址，符号绑定易被拒 | ❌ 画面 XML 导入很脆（`IOField.set_Visible` 等属性被拒） | 无法全自动；只能手建连接 / 导模板 |

## 2. 通讯驱动（CommunicationDriver）选型矩阵

按 PLC 设备 `TypeIdentifier` 里的订货号判断系列，写入 HMI 连接的驱动名（匹配子串即可）：

| PLC CPU 系列 | 典型订货号前缀 | CommunicationDriver 取值（包含子串） |
|---|---|---|
| S7-1500 | `6ES7 5xx-…` | `SIMATIC S7 1500` |
| S7-1200 | `6ES7 21x-…` | `SIMATIC S7 1200` |
| S7-300 | `6ES7 31x-…` | `SIMATIC S7 300/400` |
| S7-400 | `6ES7 41x-…` | `SIMATIC S7 300/400` |
| ET 200SP CPU | `6ES7 51x-…` | `SIMATIC S7 1500` |
| SoftPLC / S7-PLCSIM Advanced | 仿真目标 | `SIMATIC S7 1500` 或 `SIMATIC S7 1200`（看仿真 CPU 型号） |

> 订货号在 TIA 目录里常带空格（`6ES7 211-1BE40-0XB0`）。旧实现只匹配无空格的 `6ES721…` 会把 S7-1200 误判成 UNKNOWN，连接落到默认的 `SIMATIC S7 300/400`；上游已改为去空格后再匹配，并需重新编译可执行文件。

## 3. 连接关键参数

| 字段 | 取值规则 |
|---|---|
| `Partner` | PLC 设备名，与 `GetProjectTree` 的 Devices 节点名一致（如 `PLC_Main`） |
| `Station` | 多 CPU 项目里选 CPU 所在站 |
| `Node` | PROFINET 接口名，如 `PROFINET 接口_1` |
| `InitialAddress` | PLC PN 口 IP，如 `192.168.0.1` |
| `CommunicationDriver` | 见 §2 |

**根因速查（S7-1200 却显示 300/400）**：订货号带空格未被识别（换新可执行文件）；HMI 与 PLC 没连到同一 PN 子网（`ConnectDeviceNodesToProfinetSubnet` 或手拖）；安装语言导致枚举名写入失败（TIA 里手动选一次驱动）。

## 4. 红灯排查

| 现象 | 原因 | 处理 |
|---|---|---|
| 全部变量红 | 驱动落到 `SIMATIC S7 300/400`，实际是 1200/1500 | TIA 里把驱动切成匹配项，保存后读回 |
| 仅部分变量红 | 地址越界 / DB 编号或字节偏移错 / DB 被改成优化访问 | 核对 `DBn.DBW`、`DBD` 字宽与对齐；改回非优化 |
| 连接灰 | Partner / Station / Node 没配齐 | 重建连接或在 TIA 内补齐 |
| 连接建好但无值 | 不在同一子网、PLC 未编译、引用的 DB 不存在 | 补子网、编译 PLC 与 DB |

**自检 4 条**：① `DescribeObject(HmiConnection)` 读回驱动名含正确子串；② HMI 与 PLC PN 口同子网；③ PLC 编译通过、被引用的 DB 已存在并编译；④ HMI 接口 DB 用**非优化（Standard）**访问。

## 5. HMI ↔ PLC 变量绑定：默认绝对地址

| HMI Tag | 类型 | 绝对地址（`DB_HMI_Interface`，DB200） |
|---|---|---|
| `HMI_CmdEnable` / `CmdDisable` / `CmdReset` / `CmdApply` | Bool | `%DB200.DBX0.0` ~ `%DB200.DBX0.3` |
| `HMI_StatusActive` / `StatusError` / `StatusWarning` | Bool | `%DB200.DBX1.0` ~ `%DB200.DBX1.2` |
| `HMI_StepNo` | Int | `%DB200.DBW2` |
| `HMI_ValueSetpoint` / `ValueActual` | Real | `%DB200.DBD4` / `%DB200.DBD8` |
| `HMI_ValueOutput` | Real | `%DB200.DBD12` |
| `HMI_OutputMin` / `OutputMax` | Real | `%DB200.DBD16` / `%DB200.DBD20` |
| `HMI_CounterPreset` / `CounterValue` | DInt | `%DB200.DBD24` / `%DB200.DBD28` |

- 排布规则：Bool 按位（`.0`~`.7`）；Int 2 字节按字对齐；Real / DInt 4 字节按双字对齐；跨段留填充位。
- 写法区分：**绝对** = `%DB200.DBX0.0` 或 `DB200.DBX0.0`（`DB` 后紧跟数字）；**符号** = `DB_HMI_Interface.CmdEnable`（块名以字母/下划线开头）。旧实现把凡 `DB` 开头的都当绝对地址，已修，别再用旧可执行文件。
- 符号绑定不是错，只是默认不用：要跟随成员重命名、用优化访问 DB 时才走符号，且要求 PLC 端符号编译通过、HMI 端 PLC 名称与项目树一致。
- 非优化 DB 是硬前提：`MemoryLayout = Standard`、`dbNumber = 200`，先导入并编译 DB，再建 HMI 变量。

## 6. WinCC Unified 画面生成要点

**顺序**：`GetProjectTree` → `GetHmiProgramInfo` → `EnsureUnifiedHmiConnection` → `EnsureUnifiedHmiTagTable` → `EnsureUnifiedHmiTag` → `EnsureUnifiedHmiScreen` → `ApplyUnifiedHmiScreenDesignJson` → `BindUnifiedHmiTagDynamization` → `EnsureUnifiedHmiButtonAction` → `SaveProject`。

| 主题 | 规则 |
|---|---|
| `designJson` 契约 | 顶层 `screen`、`items`；颜色 `0xAARRGGBB`；控件公共字段 `type` / `name` / `left` / `top` / `width` / `height` |
| 常用控件 | `Rectangle`、`Text`、`Button`、`IOField`；同屏控件名唯一；画面宽高与模板一致 |
| 文字 | **必须用 `Text`（HmiText）**；`Rectangle` 没有 Text 属性，往矩形写文字会静默失败、标签空白。矩形只当状态灯/底衬/色块 |
| 按钮动作 | `set-bit`（`Down` 按下置位）、`reset-bit`（`Up` 松开复位）、`toggle-bit`（`Down` 或 `Up` 翻转）；事件另有 `Tapped`；属性路径点分写法如 `Font.Size`，不支持 `EventHandlers[0]` |
| 动态化 | 灯 `Lamp_Run`/`Lamp_Fault` → `BackColor` ← `HMI_StatusActive`/`HMI_StatusError`；`IO_*` 的 `ProcessValue` ← 对应 `HMI_Value*`；绑定在控件创建后做 |
| 模板 | 总览 1280×800；Dashboard / 控制条 / 参数 / 趋势 / 标签诊断 / 事件页 1024×768 |
| 视觉 | 顶栏深色底 + 白字；页面浅灰底、白色卡片、浅灰边框；按钮高 ≥42 px（关键 ≥48 px）；状态灯用浅绿/浅红/浅黄 + 深色字 |
| 多语言文本 | 控件里用 `"culture": "zh-CN"` 指定；目标语言须唯一，省略时优先中文 |
| 验收 | 画面设计应用无不可解释失败、控件可读回、变量可读回、按钮动作过 SyntaxCheck、动态化绑定成功 |

## 参考来源

| 来源 | 地址 | 许可 |
|---|---|---|
| 上游 HMI 驱动矩阵（屏类型边界、驱动子串、参数、错配表） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `docs/hmi-connection-driver-matrix.md` | MIT |
| 上游 Unified 画面规范（designJson、模板、按钮、动态化、视觉） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `docs/HMI_Unified_画面生成规范与模板.md` | MIT |
| 上游 HMI↔PLC 变量绑定（DB200 绝对地址表、符号/绝对判定） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `docs/hmi-plc-tag-binding-and-addressing.md` | MIT |
| 上游完整项目运行手册（HMI 生成 / 验收顺序） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `docs/full-project-generation-runbook.md` | MIT |
| Repsay/tia-portal-xml-generator（DB 非优化 `MemoryLayout.Standard`、Openness XML 生成思路） | https://github.com/Repsay/tia-portal-xml-generator  `README.md` | MIT |
| arkbsz/siemens-tia-skill-suite（WinCC 画面/变量/报警自动化工作流参考） | https://github.com/arkbsz/siemens-tia-skill-suite  `README.md` | MIT |
