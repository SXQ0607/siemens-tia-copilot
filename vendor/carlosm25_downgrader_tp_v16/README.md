# vendor: carlosm25_downgrader_tp_v16

来源：https://github.com/Carlosm25/DOWNGRADER-TP-V16 （MIT，commit `6360d19`）

本目录原样收录其两个 Python 文件（未改动），用于「直接读 `.ap18` → 导出 V16 可导入的 SimaticML」路线参考：

| 文件 | 作用 |
|---|---|
| `plf_kop.py` | 读 `.ap18` 项目目录里的 `System\PEData.plf` / `PEData.idx`，导出 V16 格式的 LAD 块 XML / SCL / DB / UDT |
| `kop_lib.py` | 生成 V16 SimaticML LAD XML（Part 注册表：Contact/Coil/O/Sr/Ton/Ctu/Cmp…） |

上游 README 的边界（原样转述，未验证）：
- Beta，只实测过 V18 项目（只支持 LAD、OB1、Bool/Byte/Word/Int/Time + IEC TON；Real/DInt/String/数组/UDT 会报错）；
- 不迁移硬件组态/HMI/工艺对象/报警/库；F 块与 know-how 保护块未测试，**不要用于安全程序**；
- 需要低版本 Windows 机器上装目标版本 TIA Portal（V16）+ Openness 才能导入。

许可证见同目录 `LICENSE`（MIT，Copyright © 作者；保留原版权声明）。
