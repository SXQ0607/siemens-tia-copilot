---
name: siemens-tia-copilot
display_name: 博途AI副驾·TIA直连工作台
display_name_en: TIA Portal AI Copilot
description_zh: 让AI直接接入西门子博途(TIA Portal V17-V21)干活：一键体检接通、梯形图LAD块按需求生成、标签表CSV双向同步、程序自检对照检查表、诊断缓冲区人话解读。装好博途后一句话即用，主打工厂现场方便检查的梯形图。
description_en: Drive Siemens TIA Portal (V17-V21) with AI: one-command environment doctor, LAD ladder block generation from plain requirements, tag table CSV sync, program self-check against industry review sheets, and diagnostic buffer translation. Built for factory engineers who verify logic in ladder diagrams.
category: 开发工具
version: 1.0.0
---

# 博途 AI 副驾 · TIA Copilot

*不是查资料，是直接在你装好博途的电脑上干活。*

## 你得到什么

| # | 能力 | 输入 | 输出 |
|---|---|---|---|
| 1 | **一键体检接通** | `python scripts/tia_detect.py` | 本机博途版本(V13-V21)/Openness用户组/PLCSIM状态 + 每项缺口的修复命令；`--fix` 提示加入 `Siemens TIA Openness` 组并提醒注销重登 |
| 2 | **梯形图块生成** | 一句话需求（如"电机启保停+急停+运行灯"）| 我写成 spec JSON → `python scripts/lad_gen.py spec.json -o fb.xml` 产出 PLCopenML LAD 块文件 → 你在博途"外部源文件/块文件"导入即见梯形图 |
| 3 | **标签表双向** | 博途导出 XML/CSV | `python scripts/tags_csv.py` 清洗、查重、按命名规范（I/Q/M/DB 前缀中文注释）重排，回填 |
| 4 | **程序自检** | 块清单或导出程序 | 对照行业检查表（双线圈/未定义掉电保持/急停未硬接/定时器漏复位等 12 项）出整改清单 |
| 5 | **诊断缓冲区翻译** | 博途诊断缓冲区文本 | 每条报警 → 人话原因 + 现场处置动作（内置 200+ 常见码规则，与变频器故障库交叉引用） |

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
- `scripts/lad_gen.py` LAD 生成器（`--check` 自检 3 模板）
- `scripts/tags_csv.py` 标签表清洗/查重/规范化
- `reference/lad-spec-format.md` spec JSON 写法（AI 内部使用）
- `reference/checklist-12.md` 程序自检 12 项检查表

## 版本

- v1.0.0 首发：体检 + LAD 生成 + 标签表 + 自检 + 诊断翻译
