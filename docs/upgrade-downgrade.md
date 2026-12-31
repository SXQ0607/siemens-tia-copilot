# 升降级与迁移包扫描（v1.4.0 新增）

> 结论先说：**升版本有官方全自动工具；降版本没有“改文件”捷径（已被实机证伪），
> 唯一可靠路线是“迁移包：全量导出 → 离线兼容扫描 → 低版本按依赖序重建 → 编译对比”——
> 界面上是一键，底层是一条管线。** 本仓库新加的是这条管线里**纯离线**的那一步
> （`scripts/migrate_scan.py`），其余步骤直接用现成的开源引擎。

## 1. 为什么不能“改文件降级”（实测证伪，不是猜）

枢途 shutu（MIT）在 2026-08-29 做过实机实验：把 V18 项目的版本标记全改到 V16 的“真值”
（扩展名、`ProjectCompatibilityVersion`、`<ProjectVersion>`、`PEData.plf/idx` 头部 int32[24]/[28]/[32]/[48]、
plf 内 983+52 处版本字符串），一共 6 种改写组合，**用 V16 Openness 打开全部报“项目损坏”**。
删掉 `PEData.idx` 则报“指定路径无效”（idx 必需、不可重建）。
→ **`PEData.plf/idx` 的内部记录结构按版本锁定**，文件级降级不可行；`.zapXX` 归档同理。
（数据来源：shutu `docs/降级兼容矩阵.md` §0 / `docs/PLC降级迁移规划.md` §1.0）

所以所谓“直接降级”，业内做法就是 **迁移包管线**（下面第 3 节）。

## 2. 现成能拿的引擎（都是 MIT，直接接）

| 用途 | 项目 | 形态 | 关键事实 |
|---|---|---|---|
| **升级**（批量全自动） | 西门子官方 **TIA Portal Project Upgrader**（SIOS 109811744，2.0.5） | 官方 GUI | 批量扫描文件夹→逐个升级→自动编译硬/软件→可存 .zap；支持 V13SP1+ 项目、目标 V21；需本机装 STEP7/WinCC V17+ |
| **升级**（Openness 内） | Czarnak/tia-portal-mcp（186★） | .NET 10 C#，MCP 21 工具 | 生命周期操作含 `OpenWithUpgrade`（Openness 的打开即升级） |
| **降级管线** | **枢途 shutu**（gitee.com/wangfeng233/shutu，v1.7.0） | net48 MCP（282 工具）+ WPF | 迁移包：`tia_export_plc_migration_package` → `tia_scan_migration_compatibility` → `tia_import_plc_migration_package` → 对比；实机 V18→V16 53/53、V20→V18、V21→V20 全绿；HMI/F 块/know-how 明确不迁（出清单） |
| **降级**（离线直读） | **Carlosm25/DOWNGRADER-TP-V16**（MIT） | Python + PowerShell | 不装 V18，直接读 `.ap18` 的 `PEData.plf/idx` 导出 V16 XML；**只支持 LAD / OB1 / 基础类型（Beta）**；已原样收入 `vendor/carlosm25_downgrader_tp_v16/` |
| 大头通用 | bulaofen0036/TIA_Portal_Openness_MCP（583★，239 工具） | exe + CLI，V20/V21 | 建项目/加硬件/生成 SCL.LAD.DB.UDT.HMI/编译/保存/VCI/在线读 S7；**打开旧版本工程不做升级**（博途直接拒） |
| 大头通用 | Tomoash/tia-portal-mcp（609 工具，V17–V21.1） | 开源 | 工具数最大 |

## 3. 迁移包（降级）管线四步

```
高版本 TIA ──导出──▶ 迁移包目录 ──离线扫描──▶ scan-report ──导入──▶ 低版本 TIA ──编译+对比──▶ 报告
   (源会话)         manifest.json + blocks/*.xml + tags/ + udts/     (目标会话，按依赖序: UDT→FB/FC→OB, DB 跟 FB)
```

迁移包 `manifest.json`（字段沿用 shutu 草案）：

```json
{
  "formatVersion": 1,
  "source": {"tiaVersion": "18.0", "projectName": "…", "deviceName": "…"},
  "artifacts": [
    {"kind": "block", "name": "FB_Valve", "language": "SCL", "path": "blocks/FB_Valve.xml",
     "alsoExported": ["blocks/FB_Valve.scl"], "knowhowProtected": false, "isSafety": false,
     "dependencies": ["UDT_Valve"]},
    {"kind": "udt", "name": "UDT_Valve", "path": "udts/UDT_Valve.xml"},
    {"kind": "tagTable", "name": "Default tag table", "path": "tags/Default.json"}
  ],
  "excluded": [{"name": "F_Cpu", "reason": "safety-program"}, {"name": "FB_Secret", "reason": "knowhow"}]
}
```

### 3.1 我们新加的离线扫描器：`scripts/migrate_scan.py`

```bash
python scripts/migrate_scan.py <迁移包目录> --target V16
python scripts/migrate_scan.py <迁移包目录> --target V16 --json scan-report.json --md scan-report.md
python scripts/migrate_scan.py --check     # 内置样例自检
```

- 纯标准库、纯离线，**不碰 TIA**；
- 逐项结论：`auto`（自动可迁）/ `needs_review`（需复核，导入后要编译验证）/ `manual`（人工） / excluded；
- 退出码：0=全部自动；1=存在 needs_review/manual；2=输入错（可直接接 CI 闸门）；
- 也挂进了 MCP server（第 8 个工具 `migrate_scan`）。

**扫描规则（照 shutu《降级兼容矩阵》§1 实测表）**

版本 → 命名空间版本表：

| 版本 | Interface | FlgNet | StructuredText | Graph |
|---|---|---|---|---|
| V16 | v4 | v4 | v3 | v5 |
| V17 | v5 | v4 | v3 | v5 |
| V18 | v5 | v4 | v3 | v5 |
| V19 | v5 | v5 | v4 | v5 |
| V20 | v5 | v5 | v4 | v5 |
| V21 | v5 | v5 | v4 | v6 |

单块 XML 需要做的改写（扫描器会逐条报 `ENG_VERSION` / `NS_xxx` / `STRIP_NAMESPACE` / `EXTBLOCK_UNQUOTE`）：
1. `<Engineering version>` → 目标版本；
2. Interface 命名空间降级（v5→v4，目标 V16）；
3. FlgNet 命名空间降级（v5→v4，源 V20/V21 → 目标 ≤V18）；
4. StructuredText 命名空间降级（v4→v3，目标 ≤V18）；
5. Graph 命名空间降级（v6→v5，源 V21 → 目标 ≤V20）；
6. 剥除 `<Namespace/>` 空元素（V18+ 导出才有，V16 导入器不认识）；
7. `<ExtensionBlockName>` 去引号（V18+ 导出带引号，目标 <V18）；
8. 按目标语言集剥离 `MultilingualTextItem` 文化。

扫描器判定规则：
- `isSafety` → manual（F 块 Openness 不支持创建）；
- `knowhowProtected` → manual（加密块不可导出源码）；
- 语言 ∈ {LAD, FBD, GRAPH} → needs_review（图形 schema 跨版本风险高，导入后必须编译验证）；
- 版本对无映射（源版本不在表内/无版本头）→ needs_review；
- SCL/DB/UDT/变量表 且版本头可改写 → auto。

### 3.2 已知落点（shutu 实测，供对标）

| 源 → 目标 | 导入 | 对比 | 编译 |
|---|---|---|---|
| V18 → V16 | ✅ | ✅ | 0 错（53/53，V16 实机） |
| V21 → V20 / V21 → V18 / V21 → V16 | ✅ | ✅ | ✅（库指令实例 DB 需按库类型补建） |
| V20 → V18 / V20 → V16 | ✅ | ✅ | ✅ |

## 4. 三层分工（本仓库定位）

1. **离线层**（本仓库 8 工具）：不装博途也能跑——体检/生成 LAD/标签表/文件识别/lint/升级路线/只读监控/**迁移包扫描**；
2. **迁移层**：`migrate_scan.py` + `vendor/carlosm25_downgrader_tp_v16/`（`.ap18` 直读参考实现）；
3. **在线层**（外接引擎，需 Windows + 已装 TIA）：shutu / bulaofen exe / Czarnak MCP —— 真实的导出/导入/编译/升级动作由它们做。

## 5. 来源与许可

- shutu（MIT，Copyright 2026 工业碳基生命体）：`docs/降级兼容矩阵.md`、`docs/PLC降级迁移规划.md`、`TiaOpennessMcp/Migration*.cs` 的版本表与实测结论；
- Carlosm25/DOWNGRADER-TP-V16（MIT，commit 6360d19）：`vendor/carlosm25_downgrader_tp_v16/`（保留 LICENSE）；
- 西门子 TIA Portal Project Upgrader 手册（SIOS 109811744）与 TIA Portal 兼容性文档。
