# 在线引擎接入（需 Windows + 已装 TIA Portal）

> 我们的 8 个脚本是**离线层**（不装博途也能跑）；要真开项目、改块、编译、升级、降级，用下面现成的开源引擎（都是 MIT）。
> 它们全都要 **Windows 专业版/企业版/教育版 + 已装 TIA Portal + 当前用户在 `Siemens TIA Openness` 用户组**——
> 本机实测 `tia_detect.py` = `no_tia`，所以这些在本机跑不起来，要装博途的机器。

## 1. 三个在线引擎对比（2027-01-01 取数）

| 引擎 | 工具数 | 协议/形态 | 支持版本 | 亮点 | 坑 |
|---|---|---|---|---|---|
| **枢途 shutu**（gitee.com/wangfeng233/shutu，v1.7.2，MIT，commit `8df53db`） | **283 个 MCP 工具** | .NET Framework 4.8 MCP（stdio 或 HTTP/SSE）+ WPF 操作台 | **V16–V21**（V21 有独立内核 exe） | 迁移包降级管线（导出→扫描→导入→对比）、硬件半自动重建、HMI/库/安全/驱动/OPC UA/Teamcenter 全覆盖；有安装包（Gitee Releases `枢途_x.x.x_安装程序.exe`） | 需要 Openness; 家庭版 Windows 不支持；工具多（283）初次看会晕——见 `docs/shutu-capability-map.md` |
| **bulaofen/TIA_Portal_Openness_MCP**（583★，MIT，v2.7.13） | **239 个工具** | 单个 exe（本地 `runtime/v21/TiaMcpServer.exe`）+ `tia` CLI（gen/patch/compile/export/import…） | V20 / V21 | exe 免编译；CLI 可直接 `tia gen spec.yaml`；**打开旧版本工程不做升级**（博途直接拒） | 只有 V20/V21；不含降级 |
| **Czarnak/tia-portal-mcp**（186★，MIT） | **21 个工具**（read-only 9 / read-write 21） | .NET 10 C#（要 build） | V21 / V21.1 | 生命周期 **`OpenWithUpgrade`**（Openness 直接升级）；writing 有 dry-run preview 机制 | 需 .NET 10 build；V21 专用 |

另：**西门子官方 TIA Portal Project Upgrader**（SIOS 109811744，2.0.5）是批量自动升级的官方工具（支持 V13SP1+ 项目、目标 V21，自动编译、可存 .zap），要 TIA V17+ + Openness 用户组。

### 1.1 枢途的「单机软件」形态（老板要的桌面版）

Gitee 最新 Release **v2.7.5**（2026-12）提供 Windows 安装程序（约 67MB；页面 24 个 Release 中仅 3 个带 exe）：
`https://gitee.com/zmx371525/shutu/releases/download/v2.7.5/枢途_2.7.5_安装程序.exe`
已下载到本机：`D:\个人本地工具库\枢途_v2.7.5\枢途_2.7.5_安装程序.exe`（连同 `SKILL.zip`）。

装好后它本身就是一个**桌面软件**（WPF）：连接/项目、变量表、程序块（含梯形图渲染预览）、编译/保存、下载与在线、交叉引用、工艺对象、HMI、VCI、AI 助手侧边栏（常驻 Agent，OpenAI/Anthropic 方言）——这就是"单独装在电脑上、连博途、在软件里操作"的形态，**不需要我们重写 GUI**。
我们这边的 `scripts/tia_copilot_gui.py`（`启动_本地面板.bat`）是轻量本地工具箱：离线 8 工具按钮 + 一键调起枢途。

## 2. 怎么接（MCP 客户端一行的活）

**shutu（stdio 方式）**（装完安装包后，`TiaOpennessMcp.exe` 随 WPF 安装目录走）：

```json
{"mcpServers": {"shutu": {"command": "C:\\Program Files\\枢途\\Server\\TiaOpennessMcp.exe"}}}
```

> 也可以用 HTTP/SSE（`--url http://localhost:5180` 启动），细节看 shutu README。

**bulaofen**（`TiaMcpServer.exe` 支持 MCP stdio；按其 README v2.0 也支持 `tia …` 命令行）：

```json
{"mcpServers": {"tia-portal": {"command": "C:\\tools\\openness_mcp\\runtime\\v21\\TiaMcpServer.exe"}}}
```

**Czarnak**：clone 后 `dotnet build`（.NET 10），按其 README 配置 MCP host，启动只读模式默认 9 工具，需要 `read-write`/`full` 才开放写工具与 `OpenWithUpgrade` 等生命周期。

## 3. 怎么和我们仓库配合（三层）

```
源项目/目标项目（高/低版本 TIA，Windows）
   │  ① shutu / bulaofen 的 MCP 或 CLI：导出迁移包（manifest.json + blocks/tags/udts）
   ▼
我们：scripts/migrate_scan.py <packageDir> --target V16    ← 离线，先看哪些自动可迁/需复核/人工
   │  ② 目标端 shutu `tia_import_plc_migration_package`（或用它的 WPF「降级迁移」页一键 10 步）
   ▼
低版本 TIA 项目（编译 + 对比报告）
```

**升级**：官方 Project Upgrader 批量升；或 Czarnak `OpenWithUpgrade`。
**降级**：shutu 迁移包管线（实测 V18→V16 53/53、V21→V20、V20→V18 全绿）——不要走“改文件版本标记”那条已被证伪的路（见 `docs/upgrade-downgrade.md` §1）。

## 4. 边界（照实说）

- 在线引擎的 HMI / 安全 F 块 / know-how 保护块 / 工艺对象：要么人工，要么明确不做（shutu 的降级迁移规划 §1.3 已划清）。
- 本机实测没有 TIA（`python scripts/tia_detect.py` → `status: no_tia`）→ 以上都需要在装了 TIA 的机器上验证。
- 各引擎的许可证均为 MIT（保留原版权声明）；本仓库只提供接线说明与离线扫描层，不复制其源码（Carlosm25 的两个 Python 文件除外，见 `vendor/`）。
