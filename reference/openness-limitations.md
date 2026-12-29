# Openness 已知限制与注意事项

> 来源：bulaofen0036-coder/TIA_Portal_Openness_MCP `手册/openness-limitations.md`、`docs/在线实时读值_使用指南.md`、`docs/version-control-git.md`、`README.zh-CN.md`（MIT）+ 西门子公开文档，整理日期 2026-12-30；信息性参考，以西门子官方为准。
> 上游的能力边界是对 TIA Portal V21.0 PublicAPI 的 XML 做静态核查（2026-05-09）并实测得出，换版本要重新核对。

## 1. 一句话边界

**Openness 是「工程组态 / 改项目」的 API，它眼里的对象是「我正在编辑的那个项目」，不是「正在运行的那台 CPU」。** 要运行时数据（当前值、运行模式、诊断缓冲），换通道：OPC UA、S7 协议、S7CommPlus 或面板。

| 想干的事 | 走哪条路 |
|---|---|
| 建项目、加硬件、建块/变量表/HMI 画面、编译、保存、归档 | Openness |
| 下载整个项目到 CPU、上下线、与在线 CPU 比较 | Openness（`DownloadProvider`、`OnlineProvider`、`CompareToOnline`） |
| 读实时变量值、CPU RUN/STOP、诊断缓冲、强制表下发 | **Openness 不行** → OPC UA / S7 / S7CommPlus（见 §5） |

## 2. 安装、权限、版本匹配

| 事项 | 要求 / 说明 |
|---|---|
| 管理员权限 | 安装 TIA / Openness 要管理员；建议程序装到程序目录，运行时用普通用户 |
| V13 SP1 | Openness 是随盘附加包 `Siemens_TIA_Openness_V13_SP1.exe`（DVD `Support` 目录），须先装完 TIA 再装 |
| V14 – V20 | Openness 随 TIA 安装部署，程序集在 `PublicAPI\<版本>\` |
| V21 | Openness 已内置并**重构**：程序集拆分、部分 API/枚举变更，旧应用与 Add-In 必须先迁移（官方 Migration Assistant） |
| 用户组 | Windows 当前用户必须属于本地组 `Siemens TIA Openness`，**加组后注销/重登**才生效（最常见的坑）。V21 有资料要求同时属于 `TIA Engineer` 与 `TIA Openness`，以 V21 自述文件为准 |
| 首次连接 | TIA 弹窗里要人工授权 Openness |
| 运行时 | 目标框架 .NET Framework 4.8（V17 起官方 DLL 以 4.8 编译；旧 4.6.1 客户端可直接跑，重编译须改 4.8） |
| 引用 DLL | `Copy Local = False`、不要装进 GAC、不要从用户目录动态加载；V20（单体 `Siemens.Engineering.dll`）与 V21（拆分 `Siemens.Engineering.Base/Step7/…`）的编译产物不能互换 |
| 版本对齐 | 用哪个 TIA 的 DLL 就连哪个 TIA；旧代 DLL 只在新版安装包仍附带时才免改可跑（如 V17 不带 V14 SP1、V18 不带 V15、V19 不带 V15.1；逐版以 `PublicAPI` 下实际子目录为准） |

## 3. 项目读写边界

| 场景 | 事实 |
|---|---|
| 读写权限 | Openness 本身没有「只读打开」开关；能打开就能改。只读是工具层策略（如上游 `--read-only`：放行读/导出/连接，拒绝改工程/编译/保存/下载） |
| 项目独占 | 同一个项目同一时间只能被一个 TIA 实例打开；要关掉别人的项目得显式允许（上游 `closeForeignProject=true`，默认拒绝） |
| 打开旧版本项目 | 默认不替你升级，旧版本项目会被直接拒绝；要用 `Projects.OpenWithUpgrade` 或先在 TIA 里升级。升级不可逆、另存副本 |
| 打开新版本项目 | 低版本 TIA 打不开高版本项目（项目不向下兼容） |
| 改完要保存 | 修改只在内存/会话里，`SaveProject` 才落盘；异常退出不保证回滚 |
| 导出块 | 块处于「不一致（未编译）」状态时拒绝导出：`The block is inconsistent. Compile the block prior to export.`；PLC 在线时导出不会替你断开在线，先离线 |
| 专有技术保护块 | 拒绝导出：`The block is know-how protected. Export is not possible.`，VCI 纳管结果里会明确列出 |
| 硬件组态 | VCI 不支持硬件对象（设备、模块、子网），`GetSupportedFileFormats` 直接返回不支持；硬件靠 `.ap2x` 归档或 CAx/AML |
| 只读校验 | 上游 `GetVersionControlStatus` 只读比对；任何写工程的操作先 `dryRun=true` 再 `false` |

## 4. 在线操作：Openness 能做什么

| 能力 | API 入口（上游封装） |
|---|---|
| 上线 / 下线 | `OnlineProvider.GoOnline` / `GoOffline` |
| 读连接状态 | `OnlineProvider.State` |
| 整包下载到 CPU | `DownloadProvider.Download(...)` |
| 下载前就绪检查 | 自建探针（上游 `CheckDownloadReadiness`） |
| 离线项目 vs 在线 CPU 比较 | `PlcSoftware.CompareToOnline()` |
| 设置 CPU 访问密码 | `OnlinePasswordConfiguration.SetPassword(SecureString)` |
| 读监控表当前值 | 上游用反射读 `PlcWatchTableEntry`（只读） |
| 改监控表「修改值」/ 强制表「强制值」的定义 | `PlcWatchTableEntry.ModifyValue`、`PlcForceTableEntry.ForceValue`（**只改表定义**） |

> 监控/强制表：Openness 只暴露表定义，没有「立刻下发修改 / 立刻强制」这种运行时命令；值在 TIA 在线且表的触发条件满足时才生效。要精确的运行时写入，走 OPC UA。

## 5. 在线操作：Openness 做不到（V21 PublicAPI 核查无此 API）

| 能力 | 搜过的关键字 | 替代方案 |
|---|---|---|
| 读 CPU 运行模式（RUN/STOP/STARTUP） | `CpuOperatingState`、`OperatingMode` 均无 | OPC UA 客户端；或看面板 |
| 改 CPU 运行模式（Run/Stop） | `RequestStateChange`、`Run()`、`Stop()` 均无 | OPC UA；或 TIA 界面手点 |
| 清除全部强制 / 取消强制 | `ClearForces`、`Unforce`、`RemoveForce` 均无 | 在项目里删强制表条目，再下载 |
| 读诊断缓冲区 / 故障缓冲 | `DiagnosticBuffer`、`FaultBuffer`、`DiagnosticEntry` 均无 | OPC UA `Server` 命名空间；或 S7 的 SZL 请求 |
| 按块选择性下载 | 有 `DownloadSelectionConfiguration`，但没有文档化的过滤 API | 只能整包下载，别靠反射硬探 |
| 读 CPU 诊断 LED、模块槽位健康 | 未暴露 | 现场看 / 其他通道 |
| 在线 PROFINET 节点发现扫描 | 只有项目硬件组态里的内容 | — |

> 用户要这些能力时应直说「Openness 不支持」，指向 OPC UA；**不要用反射拼假装能用的桩**。

## 6. 读实时值的三条正路（只读，不改 PLC）

| 通道 | 端口 | 前提 | 适合 |
|---|---|---|---|
| 经典 S7 协议 | 102 | CPU 勾选「允许来自远程对象的 PUT/GET 通信访问」；DB 必须**非优化**（M/I/Q 不受限） | 知道绝对地址、要快；`M0.0`、`MW12`、`DB10.DBD4:REAL`、`:DINT` 后缀指定有符号/浮点 |
| S7CommPlus + TLS | 102 | 仅 S7-1200/1500；**不需要** PUT/GET、不需要取消优化，优化 DB/背景 DB 可按符号名读；有访问密码就传 `password` | 按 `DB_Motor.Speed` 这类符号读 |
| OPC UA | 4840 | CPU 属性里激活 OPC UA 服务器；1200/1500 需 **SIMATIC OPC UA 运行许可证**；NodeId 用标准命名空间 `ns=3;s="DB"."Member"` 或服务器接口 `ns=4;i=13` | 结构体/数组、跨厂商 |

- 三个通道都在**不开项目**时可用；只有「把符号名翻成地址」这一步才需要项目。
- 上游读值工具只调读服务（S7 `ReadArea`/`GetCpuInfo`、OPC UA `Read`），从不调 `WriteArea`、从不强制、从不改运行模式，并带身份护栏（型号/身份串对不上就中止）。

## 7. VCI 版本控制接口（仅 V21 及以上）

| 项 | 说明 |
|---|---|
| 适用范围 | V21 才引入；V20 及以下没有这套接口 |
| 能管 | FC / FB / OB / DB、PLC 变量表、UDT（程序侧全部） |
| 不能管 | 硬件组态、专有技术保护块 |
| 流程 | 建工作区 → 整个工程自动纳管 → `ProjectToWorkspace` 导出 → 在你自己的 Git 工作树里 `git add/commit` → `GetVersionControlStatus` 看哪些块变了 |
| 三个坑 | ① 改完块要先**编译**才导得出（检测不受影响）；② `Unequal` 不等于内容真变（`git checkout/pull` 改时间戳也会判不等），提交前再看一眼 `git status`；③ 状态 `Equal` 的对象不能强制同步，工具会跳过 |
| 导出文件 | UTF-8 with BOM + CRLF；`.gitattributes` 写 `working-tree-encoding=UTF-8`、`eol=crlf`，再 `git config core.quotepath false` 中文块名才不乱码 |

## 8. 症状 → 处理 速查

| 症状 | 先查什么 |
|---|---|
| 连不上 TIA / 又报权限 | 用户组 `Siemens TIA Openness` 加了没注销重登；首次授权弹窗点了没；DLL `Copy Local` 是否误设 True |
| `FileLoadException`（尤其 V19→V21） | 引用/绑定重定向还指向旧版 DLL；把旧 `Siemens.Engineering` 塞进了 GAC（`gacutil /u` 移除）；V21 要求的两组没加 |
| 打不开旧工程 | 需 `OpenWithUpgrade` 或先在 TIA 升级；源项目低于 V13 SP1 要先过 V13 SP1 |
| 导不出块 | 未编译 / 专有技术保护 / PLC 在线未离线 |
| 导入 XML 失败 | 异常链尾段；`UId` 十进制、删 XML 注释、`& < >` 转义、`ProgrammingLanguage` 两层都要有 |
| 在线读不到值 | S7：PUT/GET、DB 非优化、地址类型后缀；OPC UA：服务器激活 + 许可证 + NodeId |

## 9. 本技能的红线

生成 → 导入 → 编译 → 下载，每一步都在博途界面由人确认；本技能**不直连写运行中的 PLC**、不下发强制、不改 CPU 运行模式。在线只读监控只走只读通道。

## 参考来源

| 来源 | 地址 | 许可 |
|---|---|---|
| 上游 Openness 能力边界（V21 PublicAPI 核查：能做/不能做/替代通道） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `手册/openness-limitations.md` | MIT |
| 上游在线实时读值指南（S7 / S7CommPlus / OPC UA 前提与只读保证） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `docs/在线实时读值_使用指南.md` | MIT |
| 上游 VCI 使用指南（V21+、覆盖范围、三个坑、Git 建议） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `docs/version-control-git.md` | MIT |
| 上游 README（安装、用户组、只读模式、V20/V21 引擎差异） | https://github.com/bulaofen0036-coder/TIA_Portal_Openness_MCP  `README.zh-CN.md` | MIT |
| 西门子 Openness 系统手册（安装要求、读取权限、长期稳定策略） | https://support.industry.siemens.com/cs/document/109826886 （V19/V20 版）；`109815199`（V18/V19 版） | © Siemens，公开文档 |
| Openness Migration Assistant 文档（V21 重构与迁移） | https://support.industry.siemens.com/cs/document/109998073 | © Siemens，公开文档 |
| siemens/tia-portal-openness-code-snippets（注册表定位 DLL、`Copy Local=False` 的加载契约） | https://github.com/siemens/tia-portal-openness-code-snippets  `README.md`、`src/.../Setup/OpennessAssemblyResolverSnippet.cs` | 源码段 MIT（© Siemens 2025–2026）；其余为 Siemens Royalty-free 许可 |
