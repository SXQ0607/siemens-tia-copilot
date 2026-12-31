---
name: siemens-tia-copilot
display_name: 博途AI副驾·TIA直连
display_name_en: TIA Portal AI Copilot
description_zh: 让AI直接接入西门子博途(TIA Portal V17-V21)干活：一键体检接通、梯形图LAD块按需求生成、标签表CSV双向同步、离线交检与老工程文件识别。装好博途后一句话即用，主打工厂现场方便检查的梯形图。
description_en: "Drive Siemens TIA Portal (V17-V21) with AI: one-command environment doctor, LAD ladder block generation from plain requirements, tag table CSV sync, offline program lint and legacy project file identification. Built for factory engineers who verify logic in ladder diagrams."
category: 开发工具
version: 1.5.0
---

# 博途 AI 副驾 · TIA Copilot

*不是查资料，是直接在你装好博途的电脑上干活。*

## 你得到什么

| # | 能力 | 输入 | 输出 |
|---|---|---|---|
| 1 | **一键体检接通** | `python scripts/tia_detect.py` | 本机博途版本(V13-V21)/Openness用户组/PLCSIM状态 + 每项缺口的修复命令；`--fix` 提示加入 `Siemens TIA Openness` 组并提醒注销重登 |
| 2 | **梯形图块生成** | 一句话需求（如"电机启保停+急停+运行灯"）| 我写成 spec JSON → `python scripts/lad_gen.py spec.json -o fb.xml` 产出 PLCopenML LAD 块文件 → 你在博途"外部源文件/块文件"导入即见梯形图 |
| 3 | **标签表双向** | 博途导出 XML/CSV | `python scripts/tags_csv.py` 清洗、查重、按命名规范（I/Q/M/DB 前缀中文注释）重排，回填 |
| 4 | **离线交检 lint** | 博途 VCI 导出 / L5K / ST 文本 | `python scripts/vci_tools.py lint` 确定性检查（双线圈、急停链路、GOTO 滥用）+ 逐网络 diff + 标签提取，全程不装博途 |
| 5 | **老工程文件识别** | 任意 PLC 工程目录 | `python scripts/plc_peek.py` 按文件头识别 .zap/.smart/.dvp/GSDML/EDD 等格式并报告博途版本，接手杂盘先问它 |
| 6 | **版本升级向导** | `python scripts/upgrade_guide.py --from V13SP1 --to V21` | 逐级升级路线（不可跳级/不可降级）+ 每步注意事项（STARTDRIVE/HSP/Openness 程序集引用），10 个版本键 |
| 7 | **在线只读监控**（可选） | `python scripts/s7_read.py --ip IP --db 1 --offset 0 --size 4 --type real` | 用 python-snap7 只读读 S7 数据（bytes/u16/i16/real），只读不写；不装 snap7 也可 `--selftest` |
| 8 | **降级迁移包扫描**（离线） | `python scripts/migrate_scan.py <迁移包目录> --target V16` | 逐项判定 自动可迁/需复核/人工，列出需改写的版本头与命名空间（照 shutu 兼容矩阵）；升降级怎么接见 `docs/upgrade-downgrade.md` |

## 标准工作流（傻瓜式）

1. 先跑体检：`python scripts/tia_detect.py` → 全绿才继续；红了照 fixes 一条条修（最常见：加 Openness 组后**没注销重登**）。
2. 说需求，不要说格式。例：「S7-1500，两台泵一用一备，自动轮换，故障切换，要梯形图」。
3. 我产出：tag 表 CSV + LAD spec + 生成的 fb.xml + 导入路径指引（博途 → 外部源文件 → 添加块文件）。
4. 导入后在博途里编译；报错原文贴回来，我逐条修 spec 重生成。

## 边界（诚实声明）

- 需要本机装有 **TIA Portal V17 及以上**（Openness 随 STEP7 Professional 免费内置）；V15.1 及以下项目需先逐级升级（技能会给出升级路线）。
- LAD XML 按 PLCopen TC6 schema 生成并通过离线自检；**首次使用请先在测试工程导入验证**，不同博途小版本对 XML 细节容忍度有差异。
- 技能不直接写你的运行中 PLC：生成→导入→编译→下载 每一步都在博途界面由你确认（安全红线，永不绕过）。
- 三菱/欧姆龙/罗克韦尔直连不在本版本，见 Roadmap。

## 文件

- `scripts/tia_detect.py` 环境体检（无第三方依赖，纯标准库）
- `scripts/lad_gen.py` LAD 生成器（`--check` 自检 6 模板：启保停/定时/比较/计数/边沿/置位复位）
- `scripts/tags_csv.py` 标签表清洗/查重/规范化
- `scripts/vci_tools.py` 离线交检 lint / 逐网络 diff / 标签提取
- `scripts/plc_peek.py` 工程文件离线识别（magic bytes）
- `scripts/tia_mcp_server.py` MCP stdio server（7 工具暴露给任意 MCP 客户端，纯标准库）
- `scripts/upgrade_guide.py` 版本升级/兼容向导（--list / --from X --to Y / --check）
- `scripts/s7_read.py` S7 在线只读监控（python-snap7 可选依赖，只读不写）
- `scripts/tia_copilot_gui.py` 单机软件形态 · 本地面板（tkinter；`启动_本地面板.bat` 双击开）
- `scripts/migrate_scan.py` 降级迁移包离线兼容扫描（--target V16 / --check）
- `docs/upgrade-downgrade.md` 升降级接入指南（官方升级器 / shutu 迁移包管线 / Carlosm25 直读 .ap18）
- `docs/online-engines.md` 在线引擎接入（shutu 283 工具 / bulaofen 239 工具 / Czarnak 21 工具）
- `docs/shutu-capability-map.md` shutu 283 工具能力地图（14 类，对照本仓库 8 工具）
- `vendor/carlosm25_downgrader_tp_v16/` 第三方 MIT 参考实现（plf_kop.py / kop_lib.py）
- `examples/` 启保停 spec + 生成后的 FB 样例
- `reference/lad-spec-format.md` spec JSON 写法（AI 内部使用）
- `reference/checklist-12.md` 程序自检 12 项检查表
- `reference/version-matrix.md` 博途版本对照与升级路径（V13SP1→V21）
- `reference/lad-instruction-library.md` 梯形图指令速查（触点/定时/计数/数学/移位…）
- `reference/scl-library.md` SCL 常用模板
- `reference/hmi-driver-matrix.md` HMI 通讯驱动选型矩阵
- `reference/openness-limitations.md` Openness 已知限制与红线
- `tests/` 13 用例离线测试（python -m unittest discover -s tests -v）

## MCP 接入（可选）

支持 MCP 的客户端（Cursor / WorkBuddy 等）配置 stdio：

```json
{"mcpServers": {"siemens-tia-copilot": {"command": "python", "args": ["scripts/tia_mcp_server.py"]}}}
```

tools：`tia_detect` / `lad_gen` / `tags_csv` / `plc_peek` / `vci_tools` / `upgrade_guide` / `s7_read` / `migrate_scan`。

## 版本

- v1.0.0 首发：体检 + LAD 生成 + 标签表
- v1.1.0 增强：离线交检 lint/diff（vci_tools）+ 工程文件识别（plc_peek）+ 生成样例
- v1.2.0 MCP stdio server（工具一键接入）
- v1.3.0 LAD 模板 6 个 + 版本升级向导 + S7 只读监控 + 中文参考资料 5 篇（累计 7 篇）+ 13 用例测试与 CI
- v1.4.0 降级迁移包离线兼容扫描 + 升降级接入指南（docs/upgrade-downgrade.md）+ vendor 参考实现（Carlosm25 MIT）
- 规划中：更多 LAD 指令模板（数学/移位/转换）/ 在线只读报表 / 诊断缓冲区人话翻译（随完整版故障库提供）
