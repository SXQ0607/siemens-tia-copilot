# TIA Portal 版本对照与升级路径（V13 SP1 → V21）

> 来源：bulaofen0036-coder/TIA_Portal_Openness_MCP docs (MIT) + 西门子公开文档，整理日期 2026-12-30；信息性参考，以西门子官方为准。

## 1. 版本一表通

| 版本 | 约发布年 | 工程 / 归档扩展名 | Openness 形态与 PublicAPI 目录 | .NET / 备注 |
|---|---|---|---|---|
| V13 SP1 | 2014 | `.ap13` / `.zap13` | 独立附加包 `Siemens_TIA_Openness_V13_SP1.exe`（产品 DVD `Support` 目录），装到 `PublicAPI\V13 SP1` | 手册要求 .NET 4.0（VS2010+），用户程序可 32/64/AnyCPU；须先装 TIA 再装它，需管理员。Openness「分代起点」 |
| V13 SP2 | 2017 | `.ap13` | 仍属 V13 SP1 这一代（目录沿用，以实际安装为准） | 老项目的落脚点：V14+ 不接受早于 V13 SP1 的项目 |
| V14 | 2016 | `.ap14` / `.zap14` | `PublicAPI\V14`，随 TIA 安装 | 取消「兼容模式」：打开旧项目即升级，原项目不动、副本另存 |
| V14 SP1 | 2017 | `.ap14` | `PublicAPI\V14 SP1`，API 有调整（如 `Projects.Open` 改签名） | 自 V17 起安装包不再附带 V14 SP1 的 DLL |
| V15 | 2017 | `.ap15` | `PublicAPI\V15` | 自 V18 起不再附带 V15 的 DLL |
| V15.1 | 2018 | `.ap15`（归档 `.zap15_1`） | `PublicAPI\V15.1` | V16/V17/V18 都还带着它的 DLL |
| V16 | 2019 | `.ap16` | `PublicAPI\V16`（同机附 V14 SP1 / V15 / V15.1） | WinCC Unified V16 登场；STEP 7 Safety、STEP 7、WinCC Advanced 同一 Setup 交付 |
| V17 | 2021 | `.ap17` | `PublicAPI\V17`（附 V15 / V15.1 / V16），DLL 以 .NET Framework 4.8 编译 | 旧 4.6.1 客户端可直接跑；重编译须改 4.8；V14 SP1 DLL 不再提供 |
| V18 | 2022 | `.ap18` | `PublicAPI\V18`（附 V15.1 / V16 / V17） | V15.1/V16/V17 写的程序「免改」可跑；默认启用密码策略，未受保护项目的 EFR 权限可见性有变 |
| V19 | 2023 | `.ap19` | `PublicAPI\V19` | 按跨版本提示写的程序不重编译也能在只装 V19 的机器跑；CAx/AML 命令行不再对用户开放 |
| V20 | 2024 | `.ap20` | `PublicAPI\V20`，单体 `Siemens.Engineering.dll`，`net48` | 上游实测：`.s7dcl/.s7res` 文本化块导出/导入（`ExportAsDocuments` 等）；可升级 V13 SP1–V19 项目 |
| V21 | 2025 | `.ap21` | `PublicAPI\V21\net48`，程序集拆分（`Siemens.Engineering.Base` / `.Step7` …） | Openness 重构，老应用/Add-In 必须迁移（官方 Migration Assistant，文档 109998073）；新增 VCI；只能直接升级 V14–V20 项目 |

## 2. Openness API 兼容性怎么理解

| 规律 | 说明 |
|---|---|
| 程序集位置 | 安装目录 `PublicAPI\<版本>\` 下的 `Siemens.Engineering*.dll`；XML 架构在 `PublicAPI\<版本>\Schemas\` |
| 注册表（V14 起） | `HKLM\SOFTWARE\Siemens\Automation\Openness\<xx.x>\PublicAPI`；V20/V21 示例：`...\PublicAPI\<程序集版本>\net48`，可用来自动生成 `app.config` 的 `codeBase` |
| 新版附带旧代 DLL | V16 附 V14 SP1/V15/V15.1；V17 附 V15/V15.1/V16；V18 附 V15.1/V16/V17（再往后同理保留近几代） |
| 旧程序免改运行 | 官方「长期稳定 API」策略：遵守跨版本编程提示、不重编译，旧版应用可在新版 TIA 上跑（V18 手册明确 V15.1/V16/V17 程序免改；V19 同理） |
| 要用新功能 | 必须换成新版 DLL 重新编译，个别情况要改代码 |
| 数据文件方向 | SimaticML 导出恒为「当前 DLL 版本」；导入支持本版本及受支持的早期版本。**V17 的 DLL 打不开 V18 的 XML** |
| V21 是断点 | 为满足网络安全要求 API 被重构、程序集拆分、部分 API/枚举变更 → 旧应用须用 Migration Assistant 迁移；V20（单体 DLL）与 V21（拆分 DLL）的编译产物不可互换 |
| 跨版本保命写法 | 路径/注册表/工程扩展名可配置；打开旧工程用 `Projects.OpenWithUpgrade`；不假设编译/比较/下载结果层级与顺序；Siemens DLL 一律 `Copy Local = False`，不进 GAC |

## 3. 项目升级路径（逐级，不可跳）

| 源项目 | 怎么走 | 说明 |
|---|---|---|
| V11 – V13（无 SP1） | → V13 SP1/SP2（建议打到该代最高 Update）→ V14–V20 → V21 | 直接用 V14+ 打开会报 `Upgrade project (0025:000219)`「需先升级到 V13 SP1」 |
| V13 SP1 / V13 SP2 | → V14–V20 任一版本（推荐 V20）→ V21 | V21 **不能**直接升级 V13 SP1/SP2 项目 |
| V14 – V20 | → V21 直接升级 | V20 可把 V13 SP1–V19 升到 V20；V21 只能把 V14–V20 升到 V21 |
| 从 V5.x / WinCC flexible / WinCC V7 迁移 | 先用迁移工具 + V20 或更早版本完成 | V21 不再支持直接迁移这类项目 |

- 升级**不可逆**：原项目保持不变，升级结果另存为新副本；V14 起没有「兼容模式打开」。
- 升级前建议在 V13 SP1/SP2 里各做一次「编译 → 硬件（完全重建）」+「编译 → 软件（全部重新编译）」。
- 同一大版本内升到 Update 免费，直接装该版本最高 Update，无需逐个装。
- 高版本项目低版本打不开（项目文件不向下兼容）；许可证向下兼容 ≠ 项目可降级。
- 可在同一台 PC 并存 V13 SP2 ～ V20 + V21（西门子 V21 安装条件原文：STEP 7 V21 可与 V13 SP2 到 V20、V5.6+ 并存），留出中转版本最省事。

## 4. 许可证（向下兼容）

| 规则 | 说明 |
|---|---|
| 新许可管旧版 | 官方：为 V21 买的许可证对所有较早版本（V11 起）有效；V16 发布说明同口径 |
| 不可反向 | V17 的许可能在 V16 用，但 V17 项目不能在 V16 打开 |
| Basic vs Professional | Basic 只覆盖 S7-1200 与 Basic 面板；S7-1500/300/400、Comfort/Advanced HMI、SCL/GRAPH、WinCC Professional 需 Professional 许可（具体以许可证文本为准） |
| 选件另买 | V16 起 Safety/STEP 7/WinCC 同一 Setup 交付，但 Safety 等选件许可仍单独购买 |
| Openness 本身 | 不单独收费，随 STEP 7/博途安装附带（V13 SP1 为随盘附加包） |

## 5. 升级卡住：缺件对照表

| 缺什么 | 典型提示 / 现象 | 处理 |
|---|---|---|
| Startdrive（SINAMICS G120/S120/V90…） | 「该项目由 V1x 创建…由于必需产品未安装，此时无法升级」，列表里出现旧版 `SINAMICS Startdrive Vxx 安装（必需）` | 在目标版本装**同版本** Startdrive（Update 级别对齐）；列表显示的是项目记录的旧版本，别按它装 |
| GSD / GSDML 文件 | 升级检查阶段报错，无法升级 | 在目标版本安装对应 GSD（西门子产品官网下载，第三方找厂商） |
| HSP 硬件支持包 | 多为「项目中的可选产品缺失」→ 可打开但编辑功能受限 | 目标版本安装对应 HSP（如 HSP0205 ET200SP IM PN ST V4.2） |
| HSP0185（V90 PN）特例 | ≤V15.1 且用了 HSP0185 的项目，V17 直接打开报 `Open project (0100:000500) / Upgrade failed` | 先升到 V16（打到最高 Update），再从 V16 升 V17 |
| S7-1200 CPU 固件 V1.0 | V14+ 不再支持组态该固件 | 先在 V13 SP1 里把 CPU 固件改成受支持版本 |
| WinCC Professional / Comfort 等选件 | 提示需安装其它产品 | 看「项目 → 项目历史 / 项目中的软件产品」，补装同版本选件 |
| 安全组态（V14 SP1 项目升 V20） | 提示项目包含安全组态、缺账户 | 把源项目当参考项目，整网复制设备到新项目再升级 |

## 6. WinCC 随版本要点

| 版本 | 要点 |
|---|---|
| V13 SP1 – V15.1 | WinCC Basic/Comfort/Advanced/Professional；面板以经典/精简/精智（KTP、TP、Comfort）为主 |
| V16 | WinCC Unified V16 随 TIA V16 登场（Unified Comfort Panel，如 MTP 系列） |
| V17 – V19 | WinCC Unified 继续演进，经典屏与 Unified 两条线并存 |
| V20 | 上游实测：经典屏的 HMI 连接 Openness 建不了（要在 TIA 网络视图手拉）；Unified 变量按绝对地址绑定 |
| V21 | 上游实测：经典屏也能在 V21 用 `EnsureUnifiedHmiConnection` 建连接（两端须同子网）；Unified 集成连接可按 PLC 符号绑定；新增 VCI（工程文本化进 Git） |

## 7. 动手前自检

1. 先确认源项目版本与扩展名，低于 V13 SP1 的先找 V13 SP1/SP2。
2. 在源版本里完整重建编译一次，再看「项目历史」列出缺的选件/HSP/GSD。
3. 目标版本与所有选件包版本号、Update 级别对齐；不要只装一半就开 TIA。
4. 每升一级另存副本，保留原始工程；Openness 侧用 `OpenWithUpgrade`，不要假设升级后的块结构不变。

## 参考来源

| 来源 | 地址 | 许可 |
|---|---|---|
| 上游仓库 README（V20/V21 双引擎、版本分支、S7DCL、VCI） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP （`README.zh-CN.md`、`docs/version-control-git.md`、`docs/使用说明与介绍.md`） | MIT |
| 西门子 Openness 系统手册（V17/V18、V18/V19、V19/V20 及 V13 SP1 版） | https://support.industry.siemens.com/cs/document/109798533 、`109815199`、`109826886`、`109477163` | © Siemens，公开文档 |
| 西门子 FAQ：V14 及以上如何升级旧项目（109476392） | https://support.industry.siemens.com/cs/document/109476392 | © Siemens，公开文档 |
| 西门子 FAQ：HSP0185 导致 V17 无法升级（109798474） | https://support.industry.siemens.com/cs/document/109798474 | © Siemens，公开文档 |
| 西门子中国：V21 安装必要条件、项目升级到 V20 常见问题 | https://wap.siemens.com.cn/download/materialaggregation_5806.html 、`https://ad.siemens.com.cn/Download/materialaggregation_3747.html` | © Siemens，公开文档 |
| Openness Migration Assistant 文档（109998073） | https://support.industry.siemens.com/cs/document/109998073 | © Siemens，公开文档 |
| siemens/tia-portal-openness-code-snippets（注册表/解析器写法、.NET 4.8 与 net48 目录） | https://github.com/siemens/tia-portal-openness-code-snippets （`README.md`、`src/.../Setup/OpennessAssemblyResolverSnippet.cs`） | 源码段 MIT（© Siemens 2025–2026，须保留版权声明）；其余为 Siemens Royalty-free 许可 |
| arkbsz/siemens-tia-skill-suite（兼容 V16–V21、识别 `.ap16`–`.ap21`） | https://github.com/arkbsz/siemens-tia-skill-suite （`README.md`） | MIT |
