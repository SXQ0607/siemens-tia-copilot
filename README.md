# 博途 AI 副驾 · siemens-tia-copilot

**让 AI 直接接入西门子博途（TIA Portal V17–V21）干活——不是查资料，是产出能导入的工程物。**
面向工厂现场工程师：逻辑用**梯形图（LAD）**表达，方便肉眼检查；纯标准库 Python，离线可跑。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 它解决什么

| 现场痛点 | 本项目 | 工具 |
|---|---|---|
| Openness 环境难配（用户组/版本/注册表） | 一键体检 + 人话修复 | `scripts/tia_detect.py` |
| 描述需求 → 想要能看的梯形图 | LAD 生成器：spec JSON → PLCopenML XML → 博途导入即见网络图 | `scripts/lad_gen.py` |
| 标签表乱、地址冲突、重名 | 查重 / 字节区间重叠 / 规范排序 / 合并 | `scripts/tags_csv.py` |
| 一堆老工程文件不知道是什么 | .zap/.smart/.dvp/.project/L5K/GSDML… magic bytes 离线识别，不装任何 IDE | `scripts/plc_peek.py` |
| 程序交检、版本改了什么 | lint（双线圈/急停链路/GOTO…）+ 逐网络 diff + 标签提取 | `scripts/vci_tools.py` |

## 30 秒上手

```bash
python scripts/tia_detect.py            # 体检：装没装博途/版本/Openness用户组，红了给修法
python scripts/lad_gen.py --check       # 自检：3 个梯形图模板 → PLCopenML
python scripts/lad_gen.py examples/spec_motor_startstop.json -o fb.xml   # 生成启保停
python scripts/plc_peek.py <工程目录>    # 不认识的文件先问它
python scripts/vci_tools.py lint <程序>  # 离线交检
```

## 与 AI 客户端配合（MCP server / Agent 场景）

5 个工具已包成 **MCP stdio server**（纯标准库、零依赖），任何支持 MCP 的客户端（Cursor / WorkBuddy 等）填一条命令即可用：

```json
{"mcpServers": {"siemens-tia-copilot": {"command": "python", "args": ["<仓库路径>/scripts/tia_mcp_server.py"]}}}
```

暴露 5 个 tool：`tia_detect` / `lad_gen`（`check:true` 自检 或传 `spec`）/ `tags_csv` / `plc_peek` / `vci_tools`。
同样可全 CLI 驱动：需求 → Agent 写 spec → `lad_gen.py` → 导入博途编译 → 报错贴回 → Agent 修订重生成。
生成→导入→编译→下载每一步都在博途界面由**人确认**——本项目永不直连 CPU 写运行中程序（安全红线）。

## 集百家之长（借鉴声明，授权已逐一核对）

| 上游 | 授权 | 借鉴点 |
|---|---|---|
| [TIA_Portal_Openness_MCP](https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP) 583★ | MIT | doctor→预热→spec 生成的产品形态；LAD Part 注册表 |
| [tia-portal-mcp (Czarnak)](https://github.com/Czarnak/tia-portal-mcp) 186★ | MIT | LLM 工具收敛、在线读值边界 |
| [dsh-plc-decode](https://github.com/taoziliyouchong/dsh-plc-decode) | MIT | plc_peek 的文件头识别表思路 |
| [plc-st-review](https://github.com/HeytalePazguato/plc-st-review) | MIT | vci_tools 确定性 lint（无 LLM）思路 |
| [python-snap7](https://github.com/gijzelaerr/python-snap7) 891★ / [pycomm3](https://github.com/ottowayi/pycomm3) 534★ | MIT | Roadmap：S7/罗克韦尔在线只读通道 |
| 西门子官方 Openness/VCI 文档 | - | 版本矩阵 V13SP1+→V21 升级路径 |

TIA Portal、STEP 7 为 Siemens 商标；本项目与西门子无关联、不含任何西门子专有代码。

## 边界（诚实）

- 体检/导入类功能需要目标机装 **TIA Portal V17+**（Openness 随 STEP7 免费内置）；`plc_peek / vci_tools / tags_csv` 完全离线不依赖博途。
- PLCopenML 按 TC6 schema 生成并通过离线自检，不同博途小版本容忍度有差异：**先导入测试工程验证**。
- vci_tools 的 lint 当前覆盖 L5K/Codemaster 与 ST 通用规则，S7 VCI 导出格式随样例扩展中。

## Roadmap

- v1.1（已发布）离线交检 vci_tools（lint/diff/tags）+ 工程文件识别 plc_peek
- v1.2（已发布）MCP stdio server：5 个工具一键接入任意 MCP 客户端（`scripts/tia_mcp_server.py`）
- v1.3 项目版本升级向导（V13SP1→V20→V21 逐级路径 + 缺 Startdrive/HSP 排错）
- v1.4 在线只读监控（python-snap7 / pycomm3，读运行值出报表）
- v2.x 三菱 MC / 欧姆龙 FINS / 汇川 分市场适配
- 付费完整版（WorkBuddy 开放平台「博途 AI 副驾」）：故障案例库 + 诊断缓冲区人话翻译 + 维修工单输出

## License

MIT
