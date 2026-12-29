# 梯形图（LAD）指令速查

> 来源：bulaofen0036-coder/TIA_Portal_Openness_MCP `docs/lad-instruction-library.md`、`docs/basic-plc-template-library.md`（MIT）+ 西门子公开指令文档，整理日期 2026-12-30；信息性参考，以西门子官方在线帮助为准。
> 「XML Part」列是上游 PLCopenML/SimaticML 生成器里的注册表名（`templates/lad-recipes` 同源），自己手写 XML 或给 AI 下指令时可直接引用。

## 1. 先分段，再画网络

| 段类型 | 干什么 |
|---|---|
| 使能与联锁 | 急停、模式、互锁条件 |
| 输入预处理 | 模拟量缩放、滤波 |
| 命令处理 | 启停命令、置位/复位 |
| 工艺主逻辑 | 步序、定时、计数 |
| 输出映射 | 命令输出、报警输出 |
| 诊断 | 状态字、错误码 |

> 一个网络只做一件事；单网络元件超过 30 个就拆（现场拿不到源码时靠肉眼查图）。

## 2. 触点、线圈、置位复位

| 指令 | XML Part | 一句话用途 | S7-1200 / 1500 备注 |
|---|---|---|---|
| `-| |-` 常开触点 | `Contact` | 操作数为 1 时导通 | 引脚 `in` / `out` / `operand`；两代都支持 |
| `-|/|-` 常闭触点 | `Contact` + 操作数取反 | 操作数为 0 时导通 | 停止、急停、安全信号按常闭约定画 |
| `-( )-` 输出线圈 | `Coil` | RLO=1 写 1，每个扫描周期都重写 | 同一操作数多处线圈＝双线圈，后面的覆盖前面 |
| `-(S)-` 置位线圈 | `SCoil` | RLO=1 时置 1 并保持 | 与 `-(R)-` 成对用；谁后执行谁优先 |
| `-(R)-` 复位线圈 | `RCoil` | RLO=1 时清 0 并保持 | 停止优先就把复位放在置位之后 |
| `-(P)-` / `-(N)-` | 见官方 | RLO 出现上升沿/下降沿时，本支路 RLO 输出一个周期脉冲 | 操作数是边沿存储位（Bool），别拿它当输出位 |
| 并联（OR）分支 | `O`（`Card` 控制输入数） | 多个条件并起来 | 也可直接画并联支路 |
| RLO 取反 `-|NOT|-` | 见上游样例 v2 | 把左边逻辑结果取反 | 等价于整条支路取反 |

## 3. 边沿检测

| 指令 | XML Part | 用途 | 备注 |
|---|---|---|---|
| 上升沿 `-|P|-` / P 盒 | `PBox` | 信号 0→1 的瞬间输出一个周期脉冲 | 上游 XML 要求「同一操作数两份 Access/UId」（被检位 + 沿存储位）；存储位不能放 FC 的 Temp |
| 下降沿 `-|N|-` / N 盒 | `NBox` | 信号 1→0 的瞬间输出一个周期脉冲 | 同上 |
| `P_TRIG` / `N_TRIG` | 见官方 | 对 RLO 做沿检测的盒指令 | 1500/1200 均有，按固件核对 |

## 4. 定时器（IEC）

| 助记 | XML Part | 一句话用途 | 关键引脚 | 备注 |
|---|---|---|---|---|
| `TON` | `TON` | 通电延时：IN 持续为 1 达 PT 后 Q=1 | IN, PT, Q, ET | 1200/1500 均支持；IN 变 0 则 Q 回 0、ET 清零 |
| `TOF` | `TOF` | 断电延时：IN 变 0 后 Q 再保持 PT | IN, PT, Q, ET | 1200/1500 均支持 |
| `TP` | `TP` | 单脉冲：IN 上升沿起输出固定宽度 PT 的脉冲 | IN, PT, Q, ET | 脉冲期间 IN 再变化不影响 |
| `TONR` | 见官方 | 保持型通电延时：ET 累计，需复位 | IN, R, PT, Q, ET | 1200/1500 均支持 |
| `RT` | 见官方 | 复位定时器（清 ET） | 定时器实例 | 按固件确认 |

**实例放哪**（上游实测经验）：优先放 **FB 的 Static 段**，类型 `TON_TIME` / `TOF_TIME` / `TP_TIME`；也可建独立全局 DB，LAD 里用 `<Instance Scope="GlobalVariable">` 引用。**FC 的 Temp 区不能放 IEC 定时器实例**（F-CPU 尤其不行）。时间写法：`T#3S`、`T#500MS`、`T#1M30S`。

## 5. 计数器（IEC）

| 助记 | XML Part | 一句话用途 | 关键引脚 | 备注 |
|---|---|---|---|---|
| `CTU` | `CTU` | 增计数：CU 每个上升沿 +1，到 PV 时 Q=1 | CU, R, PV, Q, CV | 必须留复位路径（R），否则计满不清 |
| `CTD` | `CTD` | 减计数：CD 每个上升沿 −1，减到 0 时 Q=1 | CD, LD, PV, Q, CV | LD=1 装载 PV |
| `CTUD` | `CTUD` | 增减计数：CU 加、CD 减 | CU, CD, R, LD, PV, QU, QD, CV | 背景类型如 `CTU_DINT`、`CTU_INT`（按计数范围选） |

## 6. 比较

| 指令 | XML Part | 用途 | 备注 |
|---|---|---|---|
| `==` | `Eq` | 等于 | 模板值 `SrcType` = Int / DInt / Real …；引脚 `pre` / `in1` / `in2` / `out` |
| `<>` | `Ne` | 不等于 | 同上 |
| `>` | `Gt` | 大于 | 同上 |
| `>=` | `Ge` | 大于等于 | 同上 |
| `<` | `Lt` | 小于 | 同上 |
| `<=` | `Le` | 小于等于 | 同上 |

备注：1200/1500 的比较指令以「比较触点」形式串在梯级里；Real 比较别直接判相等，用 `ABS(a−b) < 死区`。更宽类型（LReal/LInt 等）随 CPU 固件而定，见官方。

## 7. 数学运算

| 指令 | XML Part | 用途 | 备注 |
|---|---|---|---|
| `ADD` | `Add` | 加（可多输入，`Card` 控制） | 引脚 `en` / `eno` / `in1` / `in2` / `out`；ENO=0 表示结果无效（溢出等） |
| `SUB` | `Sub` | 减 | 上游 XML 经验：建议加 `DisabledENO="true"`，别让 ENO 把后级 EN 断开 |
| `MUL` | `Mul` | 乘 | `Card=2` 为两输入 |
| `DIV` | `Div` | 除 | 整数除法截断取整；除数 0 时 ENO=0，先判 0 再除 |
| `MOD` | `Mod` | 取余 | 整数类型（Int/DInt） |
| `ABS` | `Abs` | 绝对值 | 引脚 `en` / `eno` / `in` / `out` |
| `NEG` | `Neg` | 取负号 | 同上 |
| `CALC` | `Calc` | 一个盒里写多操作数混合表达式 | 模板值 `Card`、`SrcType`、`<Equation>`；密集网络比串 ADD/SUB 紧凑 |
| `LIMIT` | 见官方 | 限幅：MN ≤ IN ≤ MX，否则输出边界 | 1200/1500 均有 |
| `MIN` / `MAX` | 见官方 | 取小 / 取大 | 1200/1500 均有 |
| `INC` / `DEC` | 见官方 | 自增 1 / 自减 1 | 整数类型 |

## 8. 逻辑运算

| 指令 | 用途 | 备注 |
|---|---|---|
| 串联 = AND，并联 = OR | 位逻辑组合 | LAD 的基本画法，不额外占指令框 |
| `AND` / `OR` / `XOR` 盒 | 字逻辑：对 Byte/Word/DWord 按位与/或/异或 | 可多输入，输出 `OUT`；1200/1500 均有 |
| `SET_BF` / `RESET_BF` | 位域批量置位 / 复位 | 一次操作连续多个位，起始位 + 长度 |
| `-(S)-` / `-(R)-` | 单个位保持置位 / 复位 | 见 §2 |

## 9. 移位与循环

| 指令 | 用途 | 备注 |
|---|---|---|
| `SHL` | 左移 N 位，低位补 0 | `IN` / `N` / `OUT`；Int/DInt 等整数类型，Real 不能移 |
| `SHR` | 右移 N 位 | 有符号类型（Int/DInt）为算术右移，保留符号位 |
| `ROL` / `ROR` | 循环左移 / 循环右移 | 移出的位回填到另一端 |
| 移位位数 | `N` 大于数据类型位宽时 | 结果按在线帮助（移位型通常为 0），程序里别依赖越界行为 |

## 10. 转换、搬运、缩放

| 指令 | XML Part | 用途 | 备注 |
|---|---|---|---|
| `CONV` | `Convert` | 数据类型转换 | 模板值 `SrcType` / `DestType`；也可直接写 `INT_TO_REAL` 这类 |
| `ROUND` / `CEIL` / `FLOOR` / `TRUNC` | 见官方 | 四舍五入取整 / 向上 / 向下 / 截断 | Real→DInt/Int 时选，别指望隐式转换 |
| `NORM_X` | 见官方 | 把 AI 原始值标准化到 0.0~1.0 | 0~27648 → 0.0~1.0 |
| `SCALE_X` | 见官方 | 把 0.0~1.0 缩放到工程量 | 与 NORM_X 成对用 |
| `MOVE` | `Move` | 传送（复制值） | `Card=1`；同类型直接写，跨类型用 CONV |
| `SCATTER` / `GATHER` | `SCATTER` / `GATHER` | 把多个标量打包进数组 / 把数组拆成多个标量 | 1200/1500 可用性随固件，见官方 |
| `SERIALIZE` / `DESERIALIZE` | `Serialize` / `Deserialize` | 结构体/数组 ↔ 字节流 | 字节级，通讯打包用；可用性见官方 |

## 11. 程序控制

| 指令 | 用途 | 备注 |
|---|---|---|
| `LABEL` | 跳转标号 | 与 JMP 同块内配对，名字唯一 |
| `JMP` | RLO=1 时跳到标号（条件跳转） | 只能在本块内跳；向前跳=跳过一段，向后跳=循环（别死循环） |
| `JMPN` | RLO=0 时跳到标号 | 与 JMP 相反的条件，按固件核对 |
| `RET` | RLO=1 时提前结束当前块返回 | 用在块尾部前面做早退 |
| `CALL` | 调用 FC / FB / 系统块 | FB 要背景 DB；多重背景用 Static 里的背景数组；上游 `BuildFlgNetCallXml` + `lad_call_recipes.json` 出调用网络 |

> 安全程序（F-CPU）对跳转、边沿、定时器放置有额外限制，安全块里照搬前先查安全编程手册。

## 12. 生成 XML 时的坑（上游实测）

| 坑 | 规则 |
|---|---|
| `<FlgNet>` 里 `UId` | 必须是十进制 |
| XML 注释 `<!-- -->` | 全部删掉，导入会报错 |
| `&` `<` `>` | 在 `<Text>` / 注释里必须转义 |
| `<ProgrammingLanguage>` | 块层与每个 CompileUnit 都要有 |
| 定时器实例 | 用 `Instance Scope="GlobalVariable"` 或 FB Static，不要塞 FC Temp |
| 导入失败 | 看异常链尾段（上游 `UnwrapImportError`），先核对 Part 名和模板值 |

## 参考来源

| 来源 | 地址 | 许可 |
|---|---|---|
| 上游 LAD 指令库（Part 名、引脚、模板值、XML 注意事项） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `docs/lad-instruction-library.md` | MIT |
| 上游 PLC 模板说明（导入顺序、SCL/LAD 分工） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `docs/basic-plc-template-library.md` | MIT |
| 上游已验证 LAD XML 样例 | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `tools/tiaportal-mcp/skill/lad-cookbook/` | MIT |
| 西门子 S7-1200/1500 指令帮助与系统手册（指令是否存在、引脚定义以它为准） | https://support.industry.siemens.com/cs/ww/zh/ps （TIA Portal 在线帮助 / S7-1200、S7-1500 系统手册） | © Siemens，公开文档 |
