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
| 项目从老版本升上来 | 逐级升级路线 + 每步注意（STARTDRIVE/HSP/Openness 程序集） | `scripts/upgrade_guide.py` |
| 想看一眼 PLC 里的运行值 | 只读监控：bytes/u16/i16/real，只读不写 | `scripts/s7_read.py`（可选装 python-snap7） |
| 项目要从高版本降回低版本 | **迁移包离线兼容扫描**：版本头/命名空间/安全块/know-how → 自动可迁 / 需复核 / 人工（规则照 shutu 兼容矩阵）；接线见 `docs/upgrade-downgrade.md` | `scripts/migrate_scan.py` |
| 现场查指令/版本/驱动/限制 | 7 篇中文参考资料（LAD/SCL 指令库、LAD spec 格式、12 项检查表、版本矩阵、HMI 驱动矩阵、Openness 限制） | `reference/*.md` |

## 两种形态

| 形态 | 怎么用 | 说明 |
|---|---|---|
| **单机软件**（电脑上双击） | 双击仓库根目录 `启动_本地面板.bat`（或 `python scripts/tia_copilot_gui.py`） | tkinter 面板：离线 8 工具一键按钮 + 「打开枢途」在线层入口（283 MCP 工具 + 内嵌 AI 助手，需装 TIA） |
| **智能体**（MCP / Skill） | 配 `mcpServers → scripts/tia_mcp_server.py`；把 `SKILL.md` 丢给任意支持 Skill 的客户端 | 8 个离线工具走 stdio MCP；重活接枢途/ bulaofen 的 MCP（见 `docs/online-engines.md`） |

> 在线层（真连博途）现成软件：**枢途 v2.7.5**（WPF 桌面 + 283 工具 MCP + 内置 AI 助手），安装包已下载在 `D:\个人本地工具库\枢途_v2.7.5\枢途_2.7.5_安装程序.exe`（67MB）。

## 30 秒上手

```bash
python scripts/tia_detect.py            # 体检：装没装博途/版本/Openness用户组，红了给修法
python scripts/lad_gen.py --check       # 自检：6 个梯形图模板 → PLCopenML（启保停/定时/比较/计数/边沿/置位复位）
python scripts/lad_gen.py examples/spec_motor_startstop.json -o fb.xml   # 生成启保停
python scripts/plc_peek.py <工程目录>    # 不认识的文件先问它
python scripts/vci_tools.py lint <程序>  # 离线交检
python scripts/upgrade_guide.py --from V13SP1 --to V21   # 升版本走哪条路、每步注意啥
python scripts/s7_read.py --selftest    # 在线只读解码自检（真连 PLC 用 --ip --db --offset --size）
python scripts/migrate_scan.py --check  # 迁移包扫描自检（降级：V18/V21 包 → V16 兼容判定）
python -m unittest discover -s tests -v # 全部离线测试（13 用例）
```

## 与 AI 客户端配合（MCP server / Agent 场景）

8 个工具已包成 **MCP stdio server**（纯标准库、零依赖），任何支持 MCP 的客户端（Cursor / WorkBuddy 等）填一条命令即可用：

```json
{"mcpServers": {"siemens-tia-copilot": {"command": "python", "args": ["<仓库路径>/scripts/tia_mcp_server.py"]}}}
```

暴露 8 个 tool：`tia_detect` / `lad_gen`（`check:true` 自检 或传 `spec`）/ `tags_csv` / `plc_peek` / `vci_tools` / `upgrade_guide` / `s7_read`（只读）/ `migrate_scan`（迁移包离线扫描）。
同样可全 CLI 驱动：需求 → Agent 写 spec → `lad_gen.py` → 导入博途编译 → 报错贴回 → Agent 修订重生成。
生成→导入→编译→下载每一步都在博途界面由**人确认**——本项目永不直连 CPU 写运行中程序（安全红线）。

## 集百家之长（借鉴声明，授权已逐一核对）

> ★ 数为 2026-12 抓取值，会随上游变化，以 GitHub 页面为准。

| 上游 | 授权 | 借鉴点 |
|---|---|---|
| [TIA_Portal_Openness_MCP](https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP) 583★ | MIT | 产品形态；LAD Part 注册表；LAD/SCL 指令库、版本矩阵、HMI 驱动矩阵、Openness 限制（中文化重编进 reference/） |
| [tia-portal-mcp (Czarnak)](https://github.com/Czarnak/tia-portal-mcp) 186★ | MIT | LLM 工具收敛、在线读值边界（只读） |
| [dsh-plc-decode](https://github.com/taoziliyouchong/dsh-plc-decode) | MIT | plc_peek 的文件头识别表思路 |
| [plc-st-review](https://github.com/HeytalePazguato/plc-st-review) | MIT | vci_tools 确定性 lint（无 LLM）思路 |
| [python-snap7](https://github.com/gijzelaerr/python-snap7) 891★ / [pycomm3](https://github.com/ottowayi/pycomm3) 534★ | MIT | s7_read 在线只读通道（可选依赖） |
| [siemens-tia-skill-suite](https://github.com/arkbsz/siemens-tia-skill-suite) 24★ / [tia-portal-xml-generator](https://github.com/Repsay/tia-portal-xml-generator) 23★ | MIT | skill 结构 / HMI XML 生成要点（reference 参考） |
| [Siemens Openness Code Snippets](https://github.com/siemens/tia-portal-openness-code-snippets) 77★ | MIT（源码段） | Openness API 方法名与版本要点（文档参考，未并入代码） |
| 西门子官方 Openness/VCI 文档 | - | 版本矩阵 V13SP1+→V21 升级路径 |
| CodeGeneratorOpenness / TiaUtilities / PLC-Studio / huahaizo / tiacommander | GPL / AGPL / 无证 / 专有 EULA | **未并入**（只学思路，不抄代码） |

TIA Portal、STEP 7 为 Siemens 商标；本项目与西门子无关联、不含任何西门子专有代码。

## 边界（诚实）

- 体检/导入类功能需要目标机装 **TIA Portal V17+**（Openness 随 STEP7 免费内置）；`plc_peek / vci_tools / tags_csv / upgrade_guide` 完全离线不依赖博途。
- `s7_read.py` 需要 `pip install python-snap7` + 能网络访问 PLC；**只读**，不提供任何写操作。
- PLCopenML 按 TC6 schema 生成并通过离线自检，不同博途小版本容忍度有差异：**先导入测试工程验证**。
- vci_tools 的 lint 当前覆盖 L5K/Codemaster 与 ST 通用规则，S7 VCI 导出格式随样例扩展中。
- 升级路线/版本说明为信息性参考，以西门子官方文档为准。

## Roadmap

- v1.1（已发布）离线交检 vci_tools（lint/diff/tags）+ 工程文件识别 plc_peek
- v1.2（已发布）MCP stdio server：工具一键接入任意 MCP 客户端（`scripts/tia_mcp_server.py`）
- v1.3（已发布）LAD 模板扩到 6 个（加计数/边沿/置位复位）+ 版本升级向导 `upgrade_guide.py` + 只读监控 `s7_read.py` + 中文参考资料 5 篇（累计 7 篇）+ 13 用例离线测试 + GitHub Actions CI
- v1.4（已发布）**降级迁移包离线兼容扫描** `migrate_scan.py`（版本头/命名空间改写判定 + 自动/复核/人工三态）+ 升降级接入指南 `docs/upgrade-downgrade.md` + vendor 参考实现（Carlosm25 MIT，读 `.ap18`）
- v1.5 更多 LAD 指令模板（数学/移位/转换）+ 在线只读报表输出 + 更多 VCI 导出样例
- v2.x 三菱 MC / 欧姆龙 FINS / 汇川 分市场适配（需实机验证）
- 付费完整版（WorkBuddy 开放平台「博途 AI 副驾」）：故障案例库 + 诊断缓冲区人话翻译 + 维修工单输出

## 文档

- `docs/upgrade-downgrade.md` — 升降级接入指南（官方升级器 / shutu 迁移包管线 / 文件级降级被证伪实测）
- `docs/online-engines.md` — 三个现成在线引擎（shutu 283 工具 / bulaofen 239 工具 exe / Czarnak 21 工具）怎么接
- `docs/shutu-capability-map.md` — shutu 283 个 MCP 工具能力地图（按 14 类，对照我们 8 离线工具）

## License

MIT
