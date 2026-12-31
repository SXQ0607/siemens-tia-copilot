# 更新日志

本项目的所有重要变更都记录在此文件。

格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.5.0] - 2027-01-01

### Added

- `scripts/tia_copilot_gui.py`：**单机软件形态**——tkinter 本地面板（纯标准库）：离线 8 工具一键按钮（体检 / LAD 自检 / 升级路线 / S7 自检 / 迁移扫描 / 选目录识别工程 / 选文件标签检查 / lint）+「打开枢途」在线层入口。
- `启动_本地面板.bat`：Windows 双击启动（优先系统 Python 3.10，本机实测 WorkBuddy 内置 3.13 无 tkinter，3.10 有 tk 8.6）。
- README 新增「两种形态」表：单机软件（面板 + 枢途 WPF）／智能体（MCP + Skill）。

### Changed

- `docs/online-engines.md`：补充枢途最新 Release v2.7.5（2026-12，安装程序 67MB，下载落在 `D:\个人本地工具库\枢途_v2.7.5\`）。

## [1.4.1] - 2027-01-01

### Added

- `docs/shutu-capability-map.md`：shutu 283 个 MCP 工具能力地图（从 `Tools.cs` 自动提取，14 类：HMI 44、程序块 39、硬件网络 35、变量 20、安全 21、多用户/Teamcenter 17、迁移 5、VCI 4、库 10…），并给出与本仓库 8 个离线工具的能力对照。
- `docs/online-engines.md`：三个开源在线引擎（shutu / bulaofen / Czarnak）对比与 MCP 接入方式、三层配合流程、边界。

## [1.4.0] - 2027-01-01

### Added

- `scripts/migrate_scan.py`：**降级迁移包离线兼容扫描器**（纯标准库、不碰 TIA）。输入迁移包目录（`manifest.json` + 块 XML）与目标版本（V16–V21），逐项判定 `auto`（自动可迁）/ `needs_review`（导入后须编译验证）/ `manual`（安全块、know-how、excluded）；自动列出需要改写的版本头 / 命名空间（Interface / FlgNet / StructuredText / Graph）/ `<Namespace/>` 剥离 / `<ExtensionBlockName>` 去引号。版本表与规则照抄 枢途 shutu《降级兼容矩阵》（MIT，实测数据）。支持 `--json` / `--md` 报告与 `--check` 自检。
- `docs/upgrade-downgrade.md`：升降级接入指南——升级用官方 TIA Portal Project Upgrader 或 Czarnak `OpenWithUpgrade`；降级走“迁移包：导出→扫描→重建→对比”管线（shutu 实机 V18→V16 53/53 等），并附文件级降级被证伪的实测记录。
- `vendor/carlosm25_downgrader_tp_v16/`：第三方 MIT 参考实现（`plf_kop.py` / `kop_lib.py`，读 `.ap18` → V16 XML，仅 LAD/OB1/基础类型，Beta），保留原 LICENSE 与说明。
- `scripts/tia_mcp_server.py`：MCP 工具 7 → 8（新增 `migrate_scan`）。
- `tests/test_offline.py`：新增 `MigrateScanTests`（V18→V16 样例、全自动包、缺 manifest 报错）。

## [1.3.2] - 2027-01-01

### Fixed

- `SKILL.md` frontmatter 的 `description_en` 含未加引号的 `AI: one-command` 冒号，平台开包解析报 `yaml: line 5: mapping values are not allowed in this context`（2027-01-01 开放平台上传回读原文）→ 改为双引号标量，`yaml.safe_load` 通过。

### Changed

- `scripts/tia_mcp_server.py`：`serverInfo.version` 同步为 `1.3.2`（此前停留在 `1.3.0`，与项目版本不一致）。
- `README.md`：中文参考资料数量由 5 篇修正为 **7 篇**（v1.0.0 起已有 `lad-spec-format.md`、`checklist-12.md`，v1.3.0 又增 5 篇，原文漏计前 2 篇）；「集百家之长」星数表加注取数日期（2026-12）。
- `SKILL.md`：`version` 升到 `1.3.2`，版本段参考资料数同步。
- 仓库：补打 `v1.0.0` tag（此前从 v1.1.0 才有）。

### Added

- `.github/workflows/release.yml`：GitHub Release 自动发布（`v*` tag 触发或手动 `workflow_dispatch`，遍历所有 tag，缺失 Release 的逐个补建，已有则跳过）。

## [1.3.1] - 2026-12-30

### Changed

- `display_name` 去掉「台」字：`博途AI副驾·TIA直连工作台` → `博途AI副驾·TIA直连`（平台命名纪律：带「台」字 0 成交）。

## [1.3.0] - 2026-12-30

### Added

- `scripts/lad_gen.py` 模板扩容：`--check` 现覆盖 6 个模板——启保停 / 定时器 / 比较 / 计数 CTU / 上升沿 / 置位复位（新增 counter、edge、seal_reset），XML 校验改为 ET.fromstring+ET.parse 双解析并核对 compileUnit 数。
- `scripts/upgrade_guide.py`：博途版本升级/兼容向导（`--list` / `--from V13SP1 --to V21` / `--check`），10 个版本键、逐级展开、禁止降级、每步注意事项（STARTDRIVE/HSP/Openness 程序集引用）。
- `scripts/s7_read.py`：S7 在线**只读**监控（`python-snap7` 为可选依赖）：bytes/u16/i16/real 解码，`--selftest` 离线单测；未装依赖给安装命令（exit 3），永不提供写操作。
- `scripts/tia_mcp_server.py`：MCP 工具扩到 7 个（新增 `upgrade_guide`、`s7_read`），serverInfo 1.3.0。
- 5 篇中文参考资料（吸收 MIT 上游公开文档，注明来源）：`reference/version-matrix.md`、`lad-instruction-library.md`、`scl-library.md`、`hmi-driver-matrix.md`、`openness-limitations.md`。
- 离线自动化测试套件 `tests/test_offline.py`（13 用例，纯标准库 unittest）+ GitHub Actions CI（`.github/workflows/ci.yml`：Ubuntu/Windows × Python 3.10/3.12）。
- 社区文件：`CHANGELOG.md`、`CONTRIBUTING.md`。

### Fixed

- `tags_csv.py` 地址正则锚点修复（`^I|Q|M…` → 完整分组，地址格式校验此前基本失效）。
- `vci_tools.py` 入参文件存在性检查（原空循环改为真校验，缺文件 exit 2）。
- `tia_mcp_server.py` 强制 stdout/stdin UTF-8，避免非 UTF-8 Windows 管道下中文描述编码崩溃。

## [1.2.0] - 2026-12-30

### Added

- `scripts/tia_mcp_server.py`：把 5 个离线脚本封装为 MCP stdio server（`tia_detect` / `lad_gen` / `tags_csv` / `plc_peek` / `vci_tools`），换行分隔 JSON-RPC 2.0，纯标准库、零依赖，可直接接入 Cursor / WorkBuddy 等支持 stdio 的 MCP 客户端。
- README / SKILL 补充 MCP 接入配置与 Roadmap 更新。

## [1.1.0] - 2026-12-30

### Added

- `scripts/vci_tools.py`：离线程序分析器（不需要安装任何 IDE/PLC）
  - `lint`：确定性静态检查（双线圈、急停链路、重复赋值、GOTO、绝对地址等）；
  - `diff`：两个版本程序逐网络对比，输出人话摘要；
  - `tags`：从 L5X / L5K / CSV 提取标签清单。
- `scripts/plc_peek.py`：PLC 工程文件格式离线识别（magic bytes + zip 内容细分），覆盖 TIA `.zap`/`.ap*`、S7-200 SMART `.smart`、台达 `.dvp`、三菱 GX Works2、CODESYS、L5K/L5X、GSDML/EDD 等。
- `examples/`：启保停 LAD spec（`spec_motor_startstop.json`）与生成样例（`fb_motor.xml`）。
- `reference/`：LAD spec JSON 写法说明与 PLC 程序自检 12 项检查表。
- README 增补「集百家之长」上游借鉴与授权声明。

### Changed

- 对齐 SKILL.md 能力声明与实际已交付工具，补充 `.gitignore`。

## [1.0.0] - 2026-12-30

### Added

- `scripts/tia_detect.py`：博途环境一键体检（TIA 版本 / Openness 用户组 / PLCSIM / 注册表），输出人话修复指引；`--fix` 给出加组与注销重登提示。
- `scripts/lad_gen.py`：梯形图（LAD）PLCopenML 生成器，spec JSON → 可导入博途的 XML；`--check` 内置模板自检；未知元件显式报错。
- `scripts/tags_csv.py`：标签表 CSV 查重 / 地址冲突（字/双字按字节区间重叠判）/ 规范化排序（`norm`）/ 合并（`merge`）。
- MIT 许可证、`SKILL.md` 技能说明与 `README.md`。

[Unreleased]: https://github.com/SXQ0607/siemens-tia-copilot/compare/v1.2.0...HEAD
[1.2.0]: https://github.com/SXQ0607/siemens-tia-copilot/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/SXQ0607/siemens-tia-copilot/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/SXQ0607/siemens-tia-copilot/releases/tag/v1.0.0
