# SCL 常用模板片段（S7-1200 / S7-1500）

> 来源：bulaofen0036-coder/TIA_Portal_Openness_MCP `docs/scl-instruction-library.md`、`docs/basic-plc-template-library.md`（MIT）+ 西门子公开 SCL 文档，整理日期 2026-12-30；信息性参考，以西门子官方在线帮助为准。
> 示例变量名都是占位：`#x` 是本块局部变量，`"x"` 是全局符号（DB、I/O、全局常量）。

## 1. 什么时候用 SCL、什么时候留 LAD

| 场景 | 建议 |
|---|---|
| 起保停、联锁、急停链路 | LAD（现场肉眼查图） |
| 数学公式、模拟量缩放、滤波、循环/查表、字符串、诊断报文 | SCL（字符串函数 S7-1500 完整支持，S7-1200 视固件，见官方） |
| 状态机多分支（步序） | 两边都行：LAD 用比较+置位，SCL 用 `CASE` |

含算术/比较/函数/`CASE` 的 FC/FB，上游一律写成完整 `.scl` 外部源（**UTF-8 带 BOM**），走 `ImportPlcExternalSource` → `GenerateBlocksFromExternalSource` → 编译诊断，别用只认简单表达式的 JSON DSL 硬拼。

## 2. 运算符与字面量速查

| 类别 | 写法 |
|---|---|
| 赋值 | `#Out := #A + #B - #C;`（LAD 写 `=`，SCL 写 `:=`） |
| 比较 / 位逻辑 | `=` `<>` `>` `>=` `<` `<=`；`AND` `OR` `XOR` `NOT` |
| 算术 | `+` `-` `*` `/` `MOD`（取余）`**`（幂） |
| 常量与注释 | `TRUE` / `FALSE`；`T#3S`、`T#500MS`；`16#FF`；`'abc'`；单行 `// ...`，块 `(* ... *)` |

## 3. 控制流模板

```scl
IF #Enable AND NOT #Fault THEN #Run := TRUE;
ELSIF #Pause THEN #Run := FALSE;
ELSE #Run := FALSE; END_IF;
CASE #Mode OF
    0: #SP := 0.0;
    1: #SP := #SP_Manual;
    2: #SP := #SP_Auto;
ELSE #SP := 0.0;              // 兜底：未知模式回安全值
END_CASE;
FOR #i := 0 TO 9 BY 1 DO #Sum := #Sum + #Buffer[#i]; END_FOR;
WHILE #Counter < #Preset DO #Counter := #Counter + 1; END_WHILE;   // 条件须在循环体内可变
// 另有 EXIT; CONTINUE; RETURN; 与 REPEAT … UNTIL 条件 END_REPEAT; 循环次数要设上限，否则扫描看门狗超时
```

## 4. FB / FC 声明骨架

```scl
FUNCTION_BLOCK "FB_Pump"
{ S7_Optimized_Access := 'TRUE' }        // 还要被 HMI/S7 按绝对地址读就改 'FALSE'
VERSION : 0.1
VAR_INPUT
    Cmd_Run : Bool;  SP : Real;
END_VAR
VAR_OUTPUT
    Run : Bool;  Fault : Bool;
END_VAR
VAR_IN_OUT
    PV : Real;                           // 传引用，可写回调用方
END_VAR
VAR_STATIC
    tonStart : TON_TIME;                 // 定时器/边沿/计数实例只能放 Static 或全局 DB
    rtrigRun : R_TRIG;                   // 多重背景示例：pumps : Array[0..3] of "FB_Pump";
END_VAR
VAR_TEMP
    tmpDiff : Real;                      // 每周期清零，不保持
END_VAR
BEGIN
    // 程序体
END_FUNCTION_BLOCK
```

```scl
FUNCTION "FC_Scale" : Void
VERSION : 0.1
VAR_INPUT
    RawAI : Int;
END_VAR
VAR_OUTPUT
    Eng : Real;
END_VAR
BEGIN
    #Eng := SCALE_X(MIN := 0.0, VALUE := NORM_X(MIN := 0, VALUE := #RawAI, MAX := 27648), MAX := 100.0);
END_FUNCTION
```

| 块类型 | 有记忆吗 | 实例 | 说明 |
|---|---|---|---|
| `FB` | 有（Static 保持） | 每个实例一个背景 DB（单背景/多重背景） | 泵、阀这类重复设备做成 FB，用多重背景省 DB |
| `FC` | 无（只有 Temp） | 不需要实例 | 纯计算/缩放；FC 里不能放定时器、边沿、计数器实例 |

## 5. 定时器、边沿、计数器实例调用

```scl
// 定时器：实例在 FB 的 Static 或全局 DB 中
#ton1 (IN := #Cmd_Run, PT := T#3S);    #Run := #ton1.Q;  #Elapsed := #ton1.ET;
#tof1 (IN := #Cmd_Run, PT := T#1S);    #HoldOn := #tof1.Q;
#tp1  (IN := #Trigger, PT := T#500MS); #Pulse := #tp1.Q;
#tonr1(IN := #Run, R := #Cmd_Clear, PT := T#10M);  #Done := #tonr1.Q;
// 边沿（R_TRIG / F_TRIG，实例必须 Static 不能放 Temp）
#rtrigStart(CLK := #Cmd_Start);  IF #rtrigStart.Q THEN #PulseCount := #PulseCount + 1; END_IF;
// 计数器
#ctu1 (CU := #Cmd_Inc, R := #Cmd_Clear, PV := #Preset);   #Value := #ctu1.CV;  #Done := #ctu1.Q;
#ctd1 (CD := #Cmd_Dec, LD := #Cmd_Load, PV := #Preset);
#ctud1(CU := #Cmd_Inc, CD := #Cmd_Dec, R := #Reset, LD := #Load, PV := #Preset);
// 读 #ctud1.QU / #ctud1.QD / #ctud1.CV
```

## 6. 类型转换、缩放、限幅

| 用途 | 写法 |
|---|---|
| 整型 ↔ 浮点 | `INT_TO_REAL(#x)`、`REAL_TO_INT(#x)`、`DINT_TO_REAL(#x)`、`REAL_TO_DINT(#x)` |
| 取整 | `ROUND`（四舍五入）、`TRUNC`（截断）、`CEIL`、`FLOOR` |
| 标准化 / 反标准化 | `NORM_X(MIN, VALUE, MAX)` → 0.0~1.0；`SCALE_X(MIN, VALUE, MAX)` → 工程量 |
| 转字符串 | `DINT_TO_STRING(#Step)`、`CONCAT(IN1 := 'STEP=', IN2 := ...)`（S7-1500 完整支持） |

```scl
#Limited := LIMIT(MN := 0.0, IN := #Engineering, MX := 100.0);          // 限幅；ABS(#x) 求绝对值
IF ABS(#SP - #PV) <= #Deadband THEN #Reached := TRUE; END_IF;          // REAL 判等用死区
IF #Divisor <> 0 THEN #Q := #A / #Divisor; ELSE #Q := 0.0; END_IF;     // 先判 0 再除
```

## 7. 数组与循环模板

```scl
// 求和 / 平均（下标 0..9）
#Sum := 0.0;  FOR #i := 0 TO 9 DO #Sum := #Sum + #Buffer[#i]; END_FOR;  #Avg := #Sum / 10.0;
#Max := #Buffer[0];  FOR #i := 1 TO 9 DO IF #Buffer[#i] > #Max THEN #Max := #Buffer[#i]; END_IF; END_FOR;  // 找最大值
// 每周期最大变化量的斜坡限速（受扫描周期影响）
IF #Target > #Current + #RampUp THEN       #Current := #Current + #RampUp;
ELSIF #Target < #Current - #RampDown THEN  #Current := #Current - #RampDown;
ELSE                                      #Current := #Target;
END_IF;
```

## 8. 常见坑

| 坑 | 正确做法 |
|---|---|
| 定时器/边沿/计数实例放 `VAR_TEMP` | 放 `VAR_STATIC` 或全局 DB；Temp 每周期清零，行为随机 |
| 在 FC 里要「记住上次状态」 | FC 只有 Temp，改 FB 或把状态放全局 DB |
| 用优化访问 DB 给 HMI 按 `%DBx.DBDy` 读 | 该 DB 要非优化（`MemoryLayout = Standard`）；上游 `DB_HMI_Interface` 就这么要求 |
| `CASE` 没写 `ELSE` | 必须兜底，模式值越界时输出不可控 |
| `WHILE` 条件不随循环体变化 | 必写死循环、看门狗超时 |
| REAL 直接 `=` 判等、不判 0 就除 | 用死区比较；除前判 0；整数除法是截断 |

## 参考来源

| 来源 | 地址 | 许可 |
|---|---|---|
| 上游 SCL 指令库与 PLC 模板说明（控制流、IEC 定时器/计数器、缩放、数组、FC/FB 走外部 SCL） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `docs/scl-instruction-library.md`、`docs/basic-plc-template-library.md` | MIT |
| 上游 SCL 样例 | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `templates/plc/scl-examples/` | MIT |
| 西门子 S7-1200/1500 SCL 说明与指令帮助（固件支持范围以它为准） | https://support.industry.siemens.com/cs/ww/zh/ps （TIA Portal 在线帮助 / S7-1200、S7-1500 系统手册） | © Siemens，公开文档 |
