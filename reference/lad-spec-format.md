# LAD spec JSON 写法（技能内部格式说明）

`lad_gen.py` 的输入规格。一个 spec = 一个块文件（含多个 POU 可扩，当前每 spec 一 POU）。

```json
{
  "name": "FB_MotorDemo",
  "blocks": [{
    "name": "FB_Motor",
    "block_type": "FB|FC|OB",
    "section": "static",
    "networks": [
      {"title": "启保停", "elements": [
        {"op": "OR", "branches": [
          [{"op": "contact", "operand": "I0.0_启动"}],
          [{"op": "contact", "operand": "Q0.0_运行"}]]},
        {"op": "nc", "operand": "I0.1_停止"},
        {"op": "coil", "operand": "Q0.0_运行"}
      ]}
    ]
  }]
}
```

## 元件表

| op | 含义 | 关键字段 |
|---|---|---|
| contact / nc | 常开 / 常闭触点 | operand |
| coil / scoil / rcoil | 输出 / 置位 / 复位 | operand |
| ton/tof/tp | 定时器 | operand=背景DB, pins={IN,PT,Q,ET} |
| ctu/ctd | 计数器 | pins={CU/PV/CV} |
| eq/ne/gt/ge/lt/le | 比较 | variant=Int/Real/..., pins={pre,in1,in2} |
| move/add/sub/mul/div | 运算 | pins 按指令引脚 |
| edge_p/edge_n | 沿检测 | operand 出现两次 |
| OR | 并联分支组 | branches=[[链],[链]] |

链 = 串联元件数组，从左母线读到右。生成顺序即梯形图从左到右。
