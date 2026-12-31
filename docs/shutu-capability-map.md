# shutu（枢途）283 个 MCP 工具 · 能力地图

> 来源：gitee.com/wangfeng233/shutu（MIT）commit `8df53db`（v1.7.2，2026-08-31），从 `TiaOpennessMcp/Tools.cs` 自动提取。
> 提取日期：2027-01-01。README 写“282 个工具”，实际 `Tools.cs` 里 `tools.Add(Tool(...))` 共 **283** 个。
> 这 283 个工具全部依赖 **TIA Portal Openness（Windows + 已装 TIA V16–V21）** 才能执行；离线能跑的是我们自己的 `migrate_scan.py` 那一层。

## 一、按类别总览

| 类别 | 工具数 | 代表工具 |
|---|---|---|
| 迁移/降级（v1.7 新增） | 5 | `tia_get_plc_program_inventory`、`tia_export_plc_migration_package`、`tia_scan_migration_compatibility`、`tia_import_plc_migration_package`、`tia_compare_plc_programs` |
| VCI 版本控制接口 | 4 | `tia_list_vci_workspaces`、`tia_vci_sync`、`tia_list_vci_workspace_mappings`、`tia_list_vci_workspace_languages` |
| HMI / WinCC | 44 | `tia_list_hmi_screens`、`tia_export_hmi_screen`、`tia_create_hmi_screen`、`tia_create_hmi_folder`、`tia_list_hmi_tags` |
| 库（全局/项目库） | 10 | `tia_open_library`、`tia_close_library`、`tia_save_library`、`tia_list_library_types`、`tia_list_library_languages` |
| 编译与诊断 | 5 | `tia_compile`、`tia_export_system_diagnostics`、`tia_import_system_diagnostics`、`tia_get_portal_diagnostics`、`tia_compile_technology_object` |
| 在线 / 监控 / 下载 | 12 | `tia_download`、`tia_upload`、`tia_online_state`、`tia_compare_online`、`tia_get_online_connection_parameters` |
| 硬件 / 网络 / 设备 | 35 | `tia_list_devices`、`tia_refresh_devices`、`tia_search_hardware`、`tia_add_device`、`tia_delete_device` |
| 程序块 / 源码 / LAD | 39 | `tia_create_data_block`、`tia_create_function_block`、`tia_create_organization_block`、`tia_create_lad_block`、`tia_import_block_xml` |
| 变量 / 标签 / UDT / 数据类型 | 20 | `tia_create_tag_table`、`tia_create_tag`、`tia_create_udt`、`tia_list_udts`、`tia_get_udt` |
| 交叉引用 | 1 | `tia_cross_references` |
| 安全 / 用户管理 | 21 | `tia_list_umac`、`tia_create_umac_user`、`tia_delete_umac_user`、`tia_set_umac_user_password`、`tia_activate_umac_user` |
| 多用户 / Teamcenter / 事务 | 17 | `tia_list_multiuser_projects`、`tia_connect_multiuser_server`、`tia_begin_exclusive_access`、`tia_end_exclusive_access`、`tia_get_teamcenter_info` |
| 驱动（SINAMICS）/ 工艺对象 | 8 | `tia_set_technology_parameter`、`tia_get_technology_parameter`、`tia_list_technology_parameters`、`tia_get_drive_bico_parameters`、`tia_get_drive_telegram_config` |
| 项目 / 会话 / 系统信息 / 其他 | 62 | `tia_open_project`、`tia_create_project`、`tia_attach`、`tia_reopen_project`、`tia_select_plc` |

## 二、对照：我们已有的 8 个离线工具 vs shutu 283 个在线工具

| 能力 | 我们（离线，不装博途可跑） | shutu（需 TIA Portal） |
|---|---|---|
| 环境体检 | `tia_detect.py` | `tia_get_tia_portal_version` / `tia_list_portal_events` 等 |
| LAD 生成 | `lad_gen.py`（6 模板 → PLCopenML XML） | 38 个「程序块/源码」工具（LAD 6 配方 + SD + SCL + 导入导出 + 批量创建） |
| 标签表 | `tags_csv.py`（check/norm/merge） | `tia_create_tag_table` / `tia_create_tag` / UDT 系列 |
| 工程文件识别 | `plc_peek.py` | —（需 TIA 进程内） |
| 程序交检 | `vci_tools.py`（lint/diff/tags） | `tia_compile` / 诊断导出 / `tia_cross_references` |
| 升级向导 | `upgrade_guide.py`（信息性） | `tia_compare_plc_programs` + 迁移包工具 |
| 只读监控 | `s7_read.py`（python-snap7） | 11 个在线/监控工具（`tia_online_state`、`tia_download`、`tia_compare_online`…） |
| 降级迁移扫描 | `migrate_scan.py`（离线扫描迁移包） | 5 个迁移工具（导出→扫描→导入→对比）+ `tia_rebuild_hardware` |
| 写入 / 编译 / 下载 / HMI / 库 / 安全 / 驱动 / OPC UA… | —（故意不做） | 其余 200+ 个工具全包 |

## 三、按类别完整清单

### 迁移/降级（v1.7 新增）（5）

| 工具 | 说明 |
|---|---|
| `tia_get_plc_program_inventory` | 只读枚举 PLC 程序构成（块/语言/know-how/安全疑似/变量表/UDT），返回 JSON，供迁移前预览。 |
| `tia_export_plc_migration_package` | 把当前（或指定）PLC 的全部程序工件一键导出为降级迁移包（manifest.json + blocks/tags/udts/hardware 子目录）。须在高版本源项目会话执行；know-how/安全块自动进排除清单。 |
| `tia_scan_migration_compatibility` | 离线扫描迁移包对目标版本的兼容性（不碰 TIA，可随时重跑）：版本头改写需求、命名空间降级风险、目标版本不支持的指令/类型。产出 scan-report.json/md。 |
| `tia_import_plc_migration_package` | 按 manifest 依赖序把迁移包导入当前（低版本）项目：XML 版本头自动改写为当前内核、SCL 块外部源兜底、逐项 ✓/✗ 报告。执行前请先打开目标项目并选中 PLC。 |
| `tia_compare_plc_programs` | 对比迁移包与当前项目选中 PLC 的程序差异（块存在性/语言一致性/变量表/UDT 数量），返回 JSON 判定（passed）。 |

### VCI 版本控制接口（4）

| 工具 | 说明 |
|---|---|
| `tia_list_vci_workspaces` | 列出版本控制接口（VCI）中已映射的工作区及其根路径（手册 5.14–5.15）。 |
| `tia_vci_sync` | 与版本控制系统同步（VCI 同步）。action=export（默认）把工作区导出/提交到外部版本控制系统；action=import 从外部版本控制系统导入/更新。workspaceName 为空时取第一个工作区。 |
| `tia_list_vci_workspace_mappings` | 列出 VCI 版本控制工作区的映射详细信息（本地路径→远程路径）。 |
| `tia_list_vci_workspace_languages` | 读取 VCI 版本控制工作区的语言设置。 |

### HMI / WinCC（44）

| 工具 | 说明 |
|---|---|
| `tia_list_hmi_screens` | 列出项目 HMI 设备中的所有画面（递归包含子文件夹）。deviceName 为空时遍历所有 HMI 设备。 |
| `tia_export_hmi_screen` | 把指定 HMI 画面导出为磁盘上的 .xml 文件（供分析/备份）。 |
| `tia_create_hmi_screen` | 在 HMI 设备中创建一个空白 HMI 画面（不含任何图形元素，可在 TIA Portal 中继续编辑）。 |
| `tia_create_hmi_folder` | 在 HMI 设备中创建一个画面用户文件夹（用于归类多个画面）。 |
| `tia_list_hmi_tags` | 列出 HMI 设备中的所有 HMI 变量表（仅列变量表名，递归包含子文件夹中的变量表；子文件夹中的变量表带文件夹路径前缀，如 文件夹A/表名）。 查看某张表内的变量请用 tia_list_hmi_table_tags。deviceName 为空时取第一个 HMI 设备。 |
| `tia_list_hmi_table_tags` | 列出指定 HMI 变量表中的所有变量（名称/数据类型/注释）。tableName 可带文件夹路径，如 文件夹A/表名，来自 tia_list_hmi_tags 的输出。 |
| `tia_create_hmi_tag` | 在指定的 HMI 变量表中创建一个 HMI 变量（WinCC 变量）。dataType 例如 Bool/Int/Real（可空，内部变量）；comment 注释（可空）。 |
| `tia_delete_hmi_tag` | 从指定的 HMI 变量表中删除一个 HMI 变量。 |
| `tia_import_hmi_tags_from_plc` | 从 PLC 变量批量导入为 HMI 外部变量：利用 HMI↔PLC 连接，把 PLC 变量（ControllerTags）逐个建成 HMI 变量并指向对应 PLC 变量。 |
| `tia_list_plc_alarm_textlists` | 列出当前 PLC 软件下的报警文本列表：系统报警文本列表与用户报警文本列表。 |
| `tia_get_hmi_unified_info` | 探测项目中 HMI Unified 设备的信息（类型、画面、变量表等，手册 5.13）。 |
| `tia_import_hmi_screen` | 从磁盘 XML 文件导入 HMI 画面到指定 HMI 设备。 |
| `tia_list_hmi_textlists` | 列出 HMI 设备中的所有文本列表。 |
| `tia_list_hmi_connections` | 列出 HMI 设备中的所有连接（HMI 到 PLC 的通信连接）。 |
| `tia_list_hmi_graphic_lists` | 列出 HMI 设备中的所有图形列表。 |
| `tia_list_hmi_vb_scripts` | 列出 HMI 设备中的所有 VB 脚本。 |
| `tia_list_hmi_cycles` | 列出 HMI 设备的画面/任务周期。 |
| `tia_list_library_alarm_textlists` | 列出全局库中的报警文本列表。 |
| `tia_create_hmi_tag_group` | 在指定 HMI 变量表中创建变量组。 |
| `tia_list_hmi_unified_alarm_classes` | 列出 HMI Unified 设备的报警类与日志配置。 |
| `tia_list_hmi_unified_data_logs` | 列出 HMI Unified 设备的数据日志配置。 |
| `tia_list_hmi_unified_system_variables` | 列出 HMI Unified 设备的系统变量。 |
| `tia_get_hmi_unified_plant_model` | 列出 HMI Unified 设备的工厂模型信息。 |
| `tia_list_hmi_unified_logging_tags` | 列出 HMI Unified 设备的日志变量标签(LoggingTags)。需 WinCC Unified 选件。 |
| `tia_get_hmi_unified_runtime_settings` | 读取 HMI Unified 设备的运行时设置(RuntimeSettings)。需 WinCC Unified 选件。 |
| `tia_list_hmi_unified_analog_alarms` | 列出 HMI Unified 设备的模拟量报警配置。需 WinCC Unified 选件。 |
| `tia_list_hmi_unified_discrete_alarms` | 列出 HMI Unified 设备的离散报警配置。需 WinCC Unified 选件。 |
| `tia_get_hmi_unified_script_dynamization` | 读取 HMI Unified 设备的脚本动态化配置。需 WinCC Unified 选件。 |
| `tia_export_hmi_data` | 导出 HMI 设备的某类数据到 XML：变量表(tagTable)/文本列表(textList)/图形列表(graphicList)/连接(connection)/周期(cycle)/VB脚本(vbScript)。 |
| `tia_import_hmi_data` | 从 XML 导入 HMI 设备的某类数据：变量表/文本列表/图形列表/连接/周期/画面(screen)。 |
| `tia_export_plc_alarm_classes` | 导出 PLC 报警类别(AlarmClass)到 XML 文件。 |
| `tia_import_plc_alarm_classes` | 从 XML 文件导入 PLC 报警类别(AlarmClass)。 |
| `tia_export_plc_alarm_texts` | 导出 PLC 报警文本到 XLSX。mode=list 导出报警文本列表，mode=instance 导出报警实例文本。languages 留空导出全部语言。 |
| `tia_import_plc_alarm_texts` | 从 XLSX 导入 PLC 报警文本。mode=list 导入报警文本列表，mode=instance 导入报警实例文本。 |
| `tia_add_hmi_control` | 在指定 HMI 画面新增控件（如 Button/IOField/Rectangle 等）。 |
| `tia_set_hmi_control_property` | 设置 HMI 控件属性（如 Left/Top/Width/Height/Text）。 |
| `tia_delete_hmi_control` | 删除 HMI 画面中的控件。 |
| `tia_generate_sivarc_screens` | 执行 SiVArc 画面自动生成。 |
| `tia_create_hmi_vb_script` | 创建 HMI VB 脚本。 |
| `tia_update_hmi_vb_script` | 更新 HMI VB 脚本源码。 |
| `tia_list_texts` | 列出项目多语言文本项（当前实现聚焦块 Comment/Title）。 |
| `tia_set_text` | 设置某个块的某种语言的文本值。 |
| `tia_export_texts` | 导出项目全部多语言文本为 XLSX。 |
| `tia_import_texts` | 从 XLSX 导入项目多语言文本。 |

### 库（全局/项目库）（10）

| 工具 | 说明 |
|---|---|
| `tia_open_library` | 打开一个全局库(.alxx)文件，用于复用其中保存的标准化块/类型。readWrite=true 以读写方式打开（可增删主副本）。 |
| `tia_close_library` | 关闭当前已打开的全局库。 |
| `tia_save_library` | 保存当前已打开的全局库（持久化主副本的增删改动）。targetDir 为空时直接 Save()；给定目录时另存（SaveAs）到该目录。 |
| `tia_list_library_types` | 列出全局库中的所有类型及其版本（需先调用 tia_open_library 打开全局库）。 |
| `tia_list_library_languages` | 列出当前已打开全局库支持的语言列表。 |
| `tia_update_library_type` | 用当前 PLC 软件中的指定类型更新全局库中的同名类型版本。 |
| `tia_cleanup_library` | 清理全局库中未使用的冗余内容。 |
| `tia_compare_library` | 比较当前打开的全局库与另一个库文件的差异。 |
| `tia_unify_project_library` | 将项目库与全局库进行统一（同步类型版本）。 |
| `tia_set_library_type_default_version` | 设置全局库中某个类型的默认版本。需先用 tia_open_library 打开全局库。 |

### 编译与诊断（5）

| 工具 | 说明 |
|---|---|
| `tia_compile` | 编译 PLC 软件或指定块，或编译整个项目。target 为空或 'software' 时编译当前选中的软件；填块名称编译该块；填 'project' 编译项目中所有设备的软件（PLC 与 HMI）。请查看返回的错误/警告。 |
| `tia_export_system_diagnostics` | 导出系统诊断设置到指定文件。 |
| `tia_import_system_diagnostics` | 从指定文件导入系统诊断设置。 |
| `tia_get_portal_diagnostics` | 读取 TIA Portal 诊断接口信息。 |
| `tia_compile_technology_object` | 单独编译指定的工艺对象。 |

### 在线 / 监控 / 下载（12）

| 工具 | 说明 |
|---|---|
| `tia_download` |  |
| `tia_upload` | 将 PLC 站上传到项目中。ipAddress 为目标 PLC 的 IP 地址。 |
| `tia_online_state` | 获取 PLC 的在线状态（离线/连接中/在线等）。deviceName 为空时使用当前选中的 PLC。 |
| `tia_compare_online` | 将离线 PLC 软件与所连接的在线 PLC 软件进行比较，返回差异树。 |
| `tia_get_online_connection_parameters` | 读取 PLC 的在线连接参数（接口地址、机架/槽等）。 |
| `tia_download_to_folder` | 将 PLC 系统软件下载到 Windows 文件夹（离线文件系统）。 |
| `tia_download_with_master_password` | 使用主密码将 PLC 安全配置下载到设备。 |
| `tia_set_block_download_password` | 为后续下载绑定块保护密码（下载时自动提供块保护密码）。也可改用 tia_download 的 password 参数。 |
| `tia_list_watch_force_tables` | 列出 CPU 的监视表(Watchtable)和强制表(Forcetable)访问规则。 |
| `tia_create_watch_table` | 创建监视表。若 CPU 或 TIA 版本不支持，将返回说明。 |
| `tia_delete_watch_table` | 删除指定监视表。 |
| `tia_add_watch_entry` | 向监视表新增一条条目。dataType/displayFormat 均可选。 |

### 硬件 / 网络 / 设备（35）

| 工具 | 说明 |
|---|---|
| `tia_list_devices` | 列出项目中所有设备（PLC/HMI 等，全树含用户组内的设备），按博途项目树层级缩进显示：组以 '[组] 名称' 行分节，设备行为 '- 名称 [CPU/面板型号] [类型]'（类型=PLC/HMI/DRIVE变频器代理/GSD外部站/DEV其他），缩进深度即所在组层级；用于确定 |
| `tia_refresh_devices` | 强制刷新设备列表：重新查询 TIA Portal 并返回最新设备（全树含用户组内设备）。当怀疑缓存已过期（如手动在项目里增删了设备、或在博途里把设备拖入/拖出组）时调用。 |
| `tia_search_hardware` | 按关键字搜索 TIA 硬件目录，返回匹配的 TypeIdentifier 与订货号。filter 为空时返回完整目录。 |
| `tia_add_device` | 将硬件目录中的某个条目添加到当前项目。typeIdentifier 直接取自 tia_search_hardware 的 TypeIdentifier 列（CreateWithItem 可识别，无需拼固件版本），name 为设备名称。 |
| `tia_delete_device` | 从项目中删除指定设备（含其 PLC/HMI 等）。 |
| `tia_plug_module` | 向设备的机架中插入一个模块（手册 5.9 PlugNew）。deviceName 为设备名；typeIdentifier 为模块订货号/类型标识符；moduleName 为模块名称。positionNumber 为插槽位置号，传 0 或省略则自动查找空闲槽位（推荐）。如果目标槽位 |
| `tia_create_subnet` | 创建一个子网（网络）。typeIdentifier 例如 System:Subnet.Ethernet / System:Subnet.Profibus / System:Subnet.Mpi（可空，默认 Ethernet）。 |
| `tia_list_subnets` | 列出项目中的所有子网及其网络类型。 |
| `tia_connect_interface_subnet` | 将设备网络接口连接到指定子网（把新建设备挂到 PROFINET/以太网）。需先存在该子网。 |
| `tia_get_opcua_config` | 读取当前 PLC 软件的 OPC UA 服务器配置实际情况：服务器接口/SIMATIC 接口及启用状态、引用命名空间、OPC UA 用户（来自 OpcUaProvider 与 OpcUaUserManagement）。 |
| `tia_create_opcua_user` | 创建 OPC UA 认证用户（位于 CPU 设备项的 OpcUaUserManagement）。userName/password 必填。 |
| `tia_set_opcua_interface_enabled` | 启用 / 停用某个 OPC UA 服务器接口（ServerInterface 或 SimaticInterface）。interfaceName 取自 tia_get_opcua_config 的接口名。 |
| `tia_list_hardware_config` | 列出项目所有设备的详细硬件配置树：机架/插槽/模块/订货号/地址/是否已插入。用于查看 IO 地址分配和模块布局。 |
| `tia_list_io_systems` | 列出项目中所有 PROFINET/Profibus IO 系统及其连接的 IO 设备。 |
| `tia_list_network_connections` | 列出项目中的所有网络连接（端口互连/网络接口）。 |
| `tia_get_opcua_security_info` | 读取 OPC UA 服务器的安全策略与证书配置详情。 |
| `tia_delete_opcua_user` | 删除指定的 OPC UA 认证用户。 |
| `tia_set_hardware_parameter` | 设置设备项的硬件属性（如 IP 地址、名称等）。 |
| `tia_delete_subnet` | 删除指定的子网。 |
| `tia_unplug_module` | 从设备机架中拔出（删除）指定插槽上的模块。 |
| `tia_move_device_item` | 将设备项从当前插槽移动到目标插槽。 |
| `tia_copy_device_item` | 将设备中指定插槽的模块复制到另一插槽。 |
| `tia_get_device_item_addresses` | 读取设备中所有模块的 IO 地址和 HW 标识符。 |
| `tia_list_module_channels` | 枚举设备中所有模块的 I/O 通道。 |
| `tia_list_port_interconnections` | 列出设备间的端口互连（网络拓扑连接）。 |
| `tia_set_profinet_device_name` | 设置 PROFINET 设备的设备名称。 |
| `tia_delete_opcua_interface` | 删除指定的 OPC UA 服务器接口。 |
| `tia_get_profinet_domain_settings` | 读取 PROFINET 域设置（安全域/实时域配置）。 |
| `tia_set_port_interconnection_property` | 设置端口到端口互连的某个可组态属性。 |
| `tia_export_cax` | 导出项目或设备的 CAx/AML 硬件组态数据（AML 文件）。scope=project 导出整个项目，scope=device 导出单个设备。 |
| `tia_import_cax` | 从 AML 文件导入 CAx/AML 硬件组态数据到项目。 |
| `tia_export_opcua_xml` | 以 OPC UA XML 格式导出 CPU 设备项的数据。需项目已配置 OPC UA 服务器接口。 |
| `tia_update_module_description` | 更新 CPU 设备项的模块描述（GSD 模块描述更新）。需要已安装 GSD 的设备。 |
| `tia_set_hardware_parameters` | 批量写入硬件参数（key=value 列表）。 |
| `tia_rebuild_hardware` | 按包内硬件快照在当前项目重建硬件：PLC 建站（固件自动降级重试）/插模块/子网重建；GSD 缺失、IO 系统/地址/PROFINET 名称等需人工项全部列入报告。 |

### 程序块 / 源码 / LAD（39）

| 工具 | 说明 |
|---|---|
| `tia_create_data_block` | 创建一个全局数据块(DB)。members 为静态变量列表，每项含 Name、Datatype、可选的 DefaultValue 与 Comment。 注意：本工具只能建全局 DB，FB 的背景数据块请用 tia_create_instance_db。 默认不自动编译（autoV |
| `tia_create_function_block` | 创建一个功能块(FB)，逻辑用 SCL 编写。sclSource 必须是完整的 SCL 源码，例如： 默认不自动编译（autoVerify 默认关闭）：批量生成时先建完所有块，最后统一调 tia_compile 一次即可——避免每建一块就编译一次导致生成很慢；如需单块即时校验，可 |
| `tia_create_organization_block` | 创建一个组织块(OB)，逻辑用 SCL 编写（例如主循环 OB1）。sclSource 为完整 SCL 源码，例如： 默认不自动编译（autoVerify 默认关闭）：批量生成时先建完所有块，最后统一调 tia_compile 一次即可——避免每建一块就编译一次导致生成很慢；如需 |
| `tia_create_lad_block` | 创建一个梯形图(LAD)块。按官方手册 FlgNet v4 架构，由 networks(网络数组)描述逻辑：每个网络是一串从左母线向右串联的元件。 元件类型(type)： - contact：触点。variant 可选 NO(常开,默认)/NC(常闭)/P(上升沿触点)/N(下降 |
| `tia_import_block_xml` | 导入一段自定义的博途 Openness(SimaticML) XML 来创建/更新块。当你需要完全控制块的 XML 结构（例如导出的模板）时使用它。 导入前会做 FlgNet 结构预检（UId 重号/重复接线/双电源线），问题在导入前就被拦截并给出定位，不必靠 TIA 报错来回试 |
| `tia_create_lad_block_sd` | 以 SD 文本通道创建 LAD 块（仅 V21+；V16~V20 请用 tia_create_lad_block）。参数与 tia_create_lad_block 完全同构（同一套 interface/networks 模型），但内部由 SdBuilder 序列化为 SIMAT |
| `tia_list_blocks` | 列出当前 PLC 软件下的所有程序块（含名称、类型与编程语言）。用于代码预览/梯形图页选择要查看的块。 |
| `tia_export_block` | 导出指定程序块的源文件（XML/SCL）。SCL 块返回含 SclSource 的 XML；LAD/FBD 块返回含 NetworkSource/FlgNet 的 XML（可供梯形图渲染）。导出前会自动激活中文，使 XML 中带中文注释。 |
| `tia_export_block_to_file` | 把指定程序块(含 FB/FC/OB、LAD/FBD/SCL 等所有类型)导出为磁盘上的 .xml 文件。只返回文件路径，不返回大段内容（避免中文乱码）。会递归查找用户文件夹内的块，并自动激活中文使导出的 XML 带中文注释。 默认导出到「文档/TiaOpennessExports |
| `tia_export_all_blocks` | 批量导出当前 PLC 软件下的所有程序块（递归包含用户文件夹中的块）为 .xml 文件到指定目录，自动激活中文使导出的 XML 带中文注释。 |
| `tia_import_block_from_file` | 从磁盘上的 Openness(SimaticML) XML 文件导入一个程序块（Override 覆盖同名块）。用于从备份/其它项目恢复块。 |
| `tia_export_sd` | 以 SIMATIC SD 纯文本格式导出指定程序块（仅 V21 内核支持，V20 及以下会返回提示）。SD 是 LAD/FBD/SCL 的统一文本表示（如 RUNG wire#powerrail / Contact() / Coil()），适合 Git 版本管理与 AI 读写。  |
| `tia_import_sd` | 从磁盘上的 SIMATIC SD 文本文件导入程序块（仅 V21 内核支持，V20 及以下会返回提示；同名块覆盖）。SD 格式与 tia_export_sd 导出的文件配套，用于文本化备份/恢复。 |
| `tia_create_block_sd` | 从 SD 源码文本直接创建/覆盖程序块（仅 V21 内核；无需 XML，AI 可直接编写 SD）。SD 是 LAD/FBD 的纯文本表示，语法要点： 标题/注释一律省略，网络标题用注释行 // Title: xx 代替（tia_export_sd 导出的 .s7dcl 带 MLC |
| `tia_delete_block` | 删除指定名称的程序块（递归查找用户文件夹）。 |
| `tia_create_block_group` | 在当前 PLC 软件下创建一个块用户文件夹（块组）。 |
| `tia_delete_block_group` | 删除指定名称的块用户文件夹（块组）。 |
| `tia_list_block_groups` | 列出当前 PLC 软件下的所有块用户文件夹（块组）。 |
| `tia_search_lad_recipe` | 查询 LAD 指令配方（库版本/背景DB数据类型/类型参数及其可换值集/输入输出引脚及其数据类型/能流进出）。数据来自 V16/V18/V20 官方 LAD 样本（352 条工艺/库指令）+ Wire 电源链能流分析 + TIA 官方手册管脚真值（docs.tia.siemens |
| `tia_lookup_lad_sample` | 查询官方 LAD 样例的完整 FlgNet XML（含 Part/Access/Wire/Labels 全文）。数据来自嵌入的 V16/V18/V20 官方 FB 导出（15 个 XML）已建立倒排索引。 用途：tia_create_lad_block 生成 XML 导入或编译失 |
| `tia_harvest_lad_pins` | 从当前项目所有程序块采集 LAD 指令引脚真值（指令名/引脚名/样例操作数），返回 TSV。用于补充内置配方库缺失的指令——把结果保存后可提交给开发者或在 tia_search_lad_recipe 查不到时作为参考。需已连接项目。 |
| `tia_protect_block` | 为指定程序块设置 know-how 保护（密码）。解除时需相同密码。 |
| `tia_unprotect_block` | 解除指定程序块的 know-how 保护（需正确密码）。 |
| `tia_list_technology_objects` | 列出当前 PLC 软件下的所有工艺对象（运动控制等，如轴 TO_Axis 等）。 |
| `tia_create_technology_object` | 创建工艺对象（指定类型标识、名称、版本并编译），可选在创建后批量应用参数模板。typeId 为工艺对象类型标识，name 为对象名，version 为版本（可空，默认 1.0，库元素不存在时自动回退默认版本），parameters 为创建后批量应用的参数模板（每行 '属性名=值' |
| `tia_get_block_attributes` | 读取指定程序块的详细属性：编号、编程语言、作者、版本、保护状态、各类日期、多语言注释与标题。 |
| `tia_set_block_comment` | 设置指定块的多语言注释。cultureName 指定目标语言（默认 zh-CN）。 |
| `tia_list_drive_objects` | 列出项目中的驱动对象（SINAMICS StartDrive / SINUMERIK）及其可用类型。 |
| `tia_delete_technology_object` | 删除指定的工艺对象。 |
| `tia_open_block_editor` | 在 TIA Portal 中启动指定块的编辑器（需图形界面模式 --with-ui）。 |
| `tia_list_external_sources` | 列出 PLC 软件中的所有外部源文件（ExternalSources）。 |
| `tia_update_plc_program` | 在线更新 PLC 程序（不停机更新）。 |
| `tia_create_prodiag_fb` | 创建 ProDiag 功能块（需安装 ProDiag 选件）。 |
| `tia_import_external_source` | 将外部源文件(.scl/.awl/.src 等程序源码)导入到 PLC 软件，并默认把源码编译生成块（DB/FB/FC/OB/UDT）。 典型用途：用 SCL 源批量建块。若只想建 FB 背景数据块，用更简单的 tia_create_instance_db。 注意（OB）：外部源 |
| `tia_delete_external_source` | 从 PLC 软件中删除指定的外部源文件。 |
| `tia_export_technology_object` | 导出指定工艺对象到磁盘 XML 文件。 |
| `tia_set_ob_priority` | 设置组织块(OB)的优先级。 |
| `tia_export_simatic_ml` | 将指定块的文档信息导出为 SimaticML 文件。 |
| `tia_list_system_blocks` | 枚举系统/关联块（库指令实例 DB 等，不在普通程序块枚举内；迁移导出漏掉它们会导致目标端 Missing instance DB）。可选 export=true 逐个导出到 文档\\TiaOpennessExports\\system_blocks 验证可导出性。 |

### 变量 / 标签 / UDT / 数据类型（20）

| 工具 | 说明 |
|---|---|
| `tia_create_tag_table` | 创建一张 PLC 变量表。 |
| `tia_create_tag` | 在指定变量表中创建一个 PLC 变量。dataType 例如 Bool/Int/Real/DWord/String/Time 等；address 例如 M0.0、I0.0、Q0.0（按德语助记符）。 |
| `tia_create_udt` | 创建一个用户数据类型(UDT)。sclSource 必须是完整的 SCL 类型源码，例如： 默认不自动编译（autoVerify 默认关闭）：批量生成时先建完所有块，最后统一调 tia_compile 一次即可——避免每建一块就编译一次导致生成很慢；如需单块即时校验，可显式传 a |
| `tia_list_udts` | 列出当前 PLC 软件下的所有用户数据类型(UDT)，含子文件夹中的类型。返回格式：'- 类型名'（根目录）或 '- 文件夹A/子文件夹B/类型名'（子文件夹）。tia_get_udt 等按名称操作的工具可传纯类型名（同名时取第一个匹配）或带文件夹路径的完整路径。 |
| `tia_get_udt` | 读取指定 UDT 的成员明细（成员名/数据类型/数组大小/初始值/注释），用于加载后编辑。返回结构化文本（@NAME/@VERSION/@MEMBER 行）。name 可为纯类型名或带文件夹路径（如 文件夹A/UDT1）。 |
| `tia_delete_udt` | 删除指定名称的用户数据类型(UDT)。name 可为纯类型名或带文件夹路径（如 文件夹A/UDT1）。 |
| `tia_delete_tag_table` | 删除指定名称的 PLC 变量表。tableName 可为纯表名或带文件夹路径（如 文件夹A/表名）。 |
| `tia_create_plc_constant` | 在指定变量表的用户常量中创建一个 PLC 常量。dataType 例如 Int/Real/String 等；value 为常量值。 |
| `tia_list_constants` | 列出指定变量表中的所有用户常量（名称 / 数据类型 / 值 / 注释）。 |
| `tia_delete_constant` | 从指定变量表中删除一个用户常量。 |
| `tia_list_tag_tables` | 列出当前 PLC 软件下的所有 PLC 变量表（TagTable），含子文件夹中的变量表。返回格式：'- 变量表名'（根目录）或 '- 文件夹A/子文件夹B/变量表名'（子文件夹）。tia_list_tags 等按名称操作的工具可传纯表名（同名时取第一个匹配）或带文件夹路径的完整 |
| `tia_list_tags` | 列出指定 PLC 变量表中的所有变量（名称 / 数据类型 / 地址 / 注释）。tableName 可为纯表名或带文件夹路径（如 文件夹A/表名）。 |
| `tia_delete_tag` | 从指定 PLC 变量表中删除一个变量。 |
| `tia_list_plc_controller_tags` | 列出通过 HMI 连接可引用的 PLC 变量（ControllerTags），用于『从 PLC 变量导入』前的预览。 |
| `tia_list_system_data_types` | 列出当前 PLC 软件支持的所有系统数据类型。 |
| `tia_export_tag_table` | 导出指定 PLC 变量表到磁盘 XML 文件。tableName 可为纯表名或带文件夹路径（如 文件夹A/表名）。 |
| `tia_import_tag_table` | 从磁盘 XML 文件导入 PLC 变量表。 |
| `tia_create_tag_group` | 在指定变量表中创建变量组。 |
| `tia_export_udt` | 导出指定 UDT 到磁盘 XML 文件。udtName 可为纯类型名或带文件夹路径（如 文件夹A/UDT1）。 |
| `tia_import_udt` | 从磁盘 XML 文件导入 UDT。 |

### 交叉引用（1）

| 工具 | 说明 |
|---|---|
| `tia_cross_references` | 获取 PLC 的交叉引用（谁引用了某对象、在哪里引用），用于程序分析、变更追踪。scope 为空或 software 时对整个 PLC 软件取交叉引用；填块名称则只分析该块（手册 5.11.2.8）。依赖项目已编译，未编译时可能返回空。 |

### 安全 / 用户管理（21）

| 工具 | 说明 |
|---|---|
| `tia_list_umac` | 列出 UMAC 用户管理下的本地项目用户、UMC 域用户、UMC 用户组、自定义/系统角色（来自 UmacConfigurator）。 |
| `tia_create_umac_user` | 创建本地项目用户（ProjectUser）。userName/password 必填；comment 可空；active=true 时创建后激活。 |
| `tia_delete_umac_user` | 删除指定本地项目用户。 |
| `tia_set_umac_user_password` | 为指定本地项目用户设置（重置）密码。 |
| `tia_activate_umac_user` | 激活 / 停用指定本地项目用户。active=true 激活，false 停用。 |
| `tia_create_umac_role` | 创建自定义角色（CustomRole）。roleName 必填，comment 可空。 |
| `tia_delete_umac_role` | 删除指定自定义角色。 |
| `tia_get_safety_info` | 读取当前 PLC 的 Safety（F 系统）配置状态：安全密码设置状态、登录状态、运行组列表。由 PlcSoftware 的 SafetyAdministration 服务提供。 |
| `tia_list_umac_functions` | 列出 UMAC 的所有功能权限（Functions）、系统角色与自定义角色。 |
| `tia_assign_umac_role` | 为指定本地项目用户分配角色（系统角色或自定义角色）。 |
| `tia_get_plc_access_level` | 读取 PLC 的访问级别和保护信息。 |
| `tia_get_umc_password_policy` | 读取 UMC 服务器的密码策略（最小长度/复杂度等）。密码策略通常由 UMC 服务器统一管理。 |
| `tia_set_safety_password` | 设置 Safety 安全离线程序密码。需 F-CPU 且已启用 Safety。 |
| `tia_revoke_safety_password` | 撤销 Safety 安全离线程序密码（需提供当前密码）。 |
| `tia_login_safety` | 登录到 Safety 安全离线程序（需提供当前密码）。 |
| `tia_logoff_safety` | 登出 Safety 安全离线程序。 |
| `tia_print_safety` | 生成 Safety 安全程序打印输出（PDF/XPS）。 |
| `tia_create_umc_user` | 创建 UMC 域用户。工厂方法在旧版本可能未公开。 |
| `tia_create_umc_user_group` | 创建 UMC 用户组。 |
| `tia_get_ncu_safety_info` | 读取 NCU Safety 信息。 |
| `tia_set_ncu_safety_param` | 设置 NCU Safety 参数（key=value 列表）。 |

### 多用户 / Teamcenter / 事务（17）

| 工具 | 说明 |
|---|---|
| `tia_list_multiuser_projects` | 列出当前连接的多用户（Multiuser）项目（需已连接多用户服务器）。 |
| `tia_connect_multiuser_server` | 连接到多用户服务器并列出其上的服务器项目（手册 5.19，需已连接多用户工程）。以反射方式驱动 ProjectServerComposition.Create，兼容版本差异。 |
| `tia_begin_exclusive_access` | 获取项目的独占访问权限（批量操作时锁定项目）。操作完成后必须调用 tia_end_exclusive_access 释放。 |
| `tia_end_exclusive_access` | 释放项目独占访问权限（与 tia_begin_exclusive_access 配对使用）。 |
| `tia_get_teamcenter_info` | 探测 Teamcenter Gateway（PLM 集成）的可用性与配置（手册 5.4）。 |
| `tia_submit_multiuser` | 提交当前多用户项目的更改到服务器。 |
| `tia_get_multiuser_lock_state` | 查询多用户项目中对象的锁定状态。 |
| `tia_begin_transaction` | 开始事务（在事务中执行批量操作保证一致性）。 |
| `tia_commit_transaction` | 提交当前事务。 |
| `tia_rollback_transaction` | 回滚当前事务。 |
| `tia_get_teamcenter_connection` | 探测 Teamcenter Gateway 的连接状态与可用类型。连接/签入签出等操作需安装选件包。 |
| `tia_connect_teamcenter` | 连接 Teamcenter。需要 Teamcenter Gateway。 |
| `tia_disconnect_teamcenter` | 断开 Teamcenter 连接。 |
| `tia_save_to_teamcenter` | 将当前项目保存到 Teamcenter。 |
| `tia_checkin_teamcenter` | 签入项目到 Teamcenter。 |
| `tia_checkout_teamcenter` | 自 Teamcenter 签出项目。 |
| `tia_search_teamcenter` | 在 Teamcenter 中搜索。 |

### 驱动（SINAMICS）/ 工艺对象（8）

| 工具 | 说明 |
|---|---|
| `tia_set_technology_parameter` | 为指定工艺对象设置一个属性/参数（通过 SetAttribute）。param 为属性名，value 为属性值。 |
| `tia_get_technology_parameter` | 读取指定工艺对象的一个参数值。 |
| `tia_list_technology_parameters` | 列出指定工艺对象的所有参数（属性）名称与当前值。 |
| `tia_get_drive_bico_parameters` | 读取驱动对象的 BICO 参数(互联参数)配置。需 StartDrive 选件包。 |
| `tia_get_drive_telegram_config` | 读取驱动对象的报文(Telegram)配置。需 StartDrive 选件包。 |
| `tia_get_drive_motor_encoder_config` | 读取驱动对象的电机/编码器配置。需 StartDrive 选件包。 |
| `tia_set_drive_parameter` | 写入驱动参数（key=value 列表）。需 StartDrive 选件。 |
| `tia_set_drive_telegram` | 设置驱动报文类型。 |

### 项目 / 会话 / 系统信息 / 其他（62）

| 工具 | 说明 |
|---|---|
| `tia_open_project` | 打开一个已有的博途(.ap1x)项目。随后需要调用 tia_select_plc 选择 PLC 或 tia_add_plc 添加 PLC。 |
| `tia_create_project` | 新建一个空的博途项目。 |
| `tia_attach` | 连接到当前正在运行的 TIA Portal 实例（而不是新启动一个）。 |
| `tia_reopen_project` | 关闭并重新打开当前项目，以恢复因硬件操作（插拔模块）损坏的 COM 设备树。当 SoftwareContainer 不可达导致 PLC 软件选中失败时，此工具可重建项目对象树。操作前会自动保存未保存的更改。 |
| `tia_select_plc` | 选择后续操作（建变量/建块/编译）所针对的 PLC 设备。 |
| `tia_save` | 保存当前项目。 |
| `tia_close` | 关闭项目并断开 TIA Portal 连接。 |
| `tia_get_project_info` | 读取当前项目的基本信息：名称、路径、版本、是否已修改、设备数量、当前选中的 PLC。 |
| `tia_set_interface_mode` | 设置设备网络接口的操作模式：IoController（主站）或 IoDevice（从站）。 |
| `tia_create_from_master_copy` | 从全局库的主副本创建对象到当前 PLC 软件。kind='block'(默认) 生成程序块；kind='type' 生成 UDT/类型。blockGroupName 非空时把块放到指定块用户文件夹。 |
| `tia_get_checksum` | 获取当前 PLC 软件的校验和（Checksum）。离线程序内容变化后校验和会随之改变，可用于运维判断是否需要重新下载。 |
| `tia_get_sivarc_info` | 探测当前项目的 SiVArc（画面自动生成）配置可用性（手册 5.18）。 |
| `tia_archive_project` | 归档（压缩）当前项目到指定目录，生成 .zap1x 文件。归档前会自动保存项目。 mode: compressed=压缩归档（默认）；discard=丢弃可恢复数据后压缩；none=不压缩。 |
| `tia_retrieve_project` | 检索（解压缩）一个已归档的项目(.zap1x)。检索后自动打开该项目。 |
| `tia_list_languages` | 列出项目配置的语言：编辑语言、参考语言、已激活语言列表。 |
| `tia_get_project_metadata` | 读取项目的元数据属性：作者、版权、系列(Family)、创建/修改时间、大小。这些属性在 Openness API 中为只读。 |
| `tia_get_styleguide_info` | 探测项目的样式指南规则集（命名规范/代码质量规则）可用性（手册 5.19）。 |
| `tia_get_test_info` | 探测项目的应用测试/系统测试用例可用性（手册 5.19）。 |
| `tia_get_certificate_info` | 列出项目中配置的通信证书（TLS / OPC UA 等）。 |
| `tia_get_web_server_info` | 探测 PLC Web 服务器配置与监视表/强制表信息。 |
| `tia_create_master_copy` | 将当前 PLC 软件中的指定块复制为全局库的主副本（需先 tia_open_library）。 |
| `tia_open_project_readonly` | 【当前不可用】以只读模式打开一个博途项目——TIA Openness V16~V21 均未提供项目级只读打开 API （Projects.Open 没有 OpenMode 重载），本工具会直接报错，不会静默降级为读写打开。请改用 tia_open_project（读写打开）。 |
| `tia_get_project_readonly` | 检测当前项目是否以只读模式打开。 |
| `tia_delete_master_copy` | 从全局库中删除指定的主副本。 |
| `tia_get_syslog_config` | 读取 PLC 的 Syslog 系统日志配置信息。 |
| `tia_get_tls_config` | 读取 PLC 的 TLS 通信安全配置信息。 |
| `tia_assign_pc_interface` | 读取/设置 PG/PC 接口配置。 |
| `tia_get_tia_portal_version` | 读取当前 TIA Portal 实例的版本信息。 |
| `tia_session_version` | 查询当前 MCP 会话已锁定的 Openness 内核版本、目标版本及服务端构建时间（不加载 Openness）。开局调用可确认服务端非旧版。 |
| `tia_get_redundancy_info` | 读取 PROFINET 冗余系统配置信息。 |
| `tia_list_portal_events` | 列出 TIA Portal / Project 支持的可订阅事件类型。 |
| `tia_import_certificate` | 导入证书文件到 CPU 设备项的本地证书库。 |
| `tia_export_certificate` | 导出 CPU 设备项上的指定证书到文件。先用 tia_get_certificate_info 查证书 ID。 |
| `tia_delete_certificate` | 删除 CPU 设备项上的指定证书。先用 tia_get_certificate_info 查证书 ID。 |
| `tia_create_sivarc_rule_group` | 创建 SiVArc 规则组。需要 SiVArc 选件。 |
| `tia_create_sivarc_rule` | 在规则组中新建 SiVArc 规则。 |
| `tia_set_web_server_config` | 写入 Web 服务器配置。propValues 使用 'k1=v1,k2=v2' 格式。 |
| `tia_set_web_server_user` | 创建/更新 Web 服务器用户。 |
| `tia_set_syslog_config` | 写入 Syslog 配置。propValues 使用 'k1=v1,k2=v2' 格式。 |
| `tia_set_tls_config` | 写入 TLS/证书相关配置。propValues 使用 'k1=v1,k2=v2' 格式。 |
| `tia_set_prodiag_property` | 设置 ProDiag-FB 属性（key=value 列表）。 |
| `tia_list_prodiag_supervisions` | 列出 ProDiag-FB 的 Supervisions。 |
| `tia_run_styleguide` | 执行样式指南检查。 |
| `tia_export_styleguide_rules` | 导出样式指南规则集。 |
| `tia_run_test` | 执行应用测试用例。 |
| `tia_export_test_results` | 导出应用测试结果。 |
| `tia_list_firewall_rules` | 列出 CPU 上的防火墙规则。 |
| `tia_set_firewall_rule` | 新增/更新防火墙规则（key=value 列表）。 |
| `tia_add_plc` |  |
| `tia_create_instance_db` | 为 FB 或系统/库指令创建背景数据块(Instance DB)。tia_create_data_block 只能建全局 DB，FB 调用所需的背景 DB 用本工具。 instanceOfName 为项目内 FB 名（如 ModbusRTU_Master）或系统类型名（如 TON |
| `tia_create_function` | 创建一个功能(FC)，逻辑用 SCL 编写。sclSource 必须是完整的 SCL 源码，例如： 默认不自动编译（autoVerify 默认关闭）：批量生成时先建完所有块，最后统一调 tia_compile 一次即可——避免每建一块就编译一次导致生成很慢；如需单块即时校验，可显 |
| `tia_plc_run` | 将 PLC 单独置为 RUN（手册 5.11.1.8 运行和停止 PLC）。与下载解耦，可在下载后或任意时刻单独切换运行模式。deviceName 为空时使用当前选中的 PLC。 |
| `tia_plc_stop` | 将 PLC 单独置为 STOP（手册 5.11.1.8 运行和停止 PLC）。与下载解耦，可在下载前或任意时刻单独切换运行模式。deviceName 为空时使用当前选中的 PLC。 |
| `tia_list_master_copies` | 列出当前全局库中的所有主副本（递归包含子文件夹），用于确认可实例化的块/类型名称。 |
| `tia_list_software_units` | 列出当前 PLC 软件下的所有软件单元（SoftwareUnit）。 |
| `tia_list_failsafe_units` | 列出 PLC 软件下的所有故障安全（F）单元。 |
| `tia_list_ccdx_transfer_areas` | 列出 PROFINET/Profibus IO 系统中的 CCDX 传输区（IO 通信区）。 |
| `tia_create_software_unit` | 创建一个软件单元(SoftwareUnit)。用于组织块的命名空间与归属。 |
| `tia_delete_software_unit` | 删除一个软件单元(SoftwareUnit)。 |
| `tia_create_force_table` | 创建强制表（每 CPU 通常只有一张）。 |
| `tia_force_variable` | 强制某个变量到指定值。 |
| `tia_unforce_variable` | 取消对某地址的强制。 |

