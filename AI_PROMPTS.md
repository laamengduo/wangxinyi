# Agent 交互日志

**团队名称：** 王心怡组  
**成员名单：** [填写成员1, 成员2, 成员3]  
**使用的 AI Coding Agent 工具：** Codex

---

## 本次 AI Agent 开发过程摘要

### 1. 需求确认

用户要求按 README 中的“进阶关卡”完成交付，将初始 Streamlit 模板升级为完整的
5G 信号可视化看板，并明确要求包含侧边栏联动筛选、RSRP 分级地图、3D 下载速率柱状地图、统计图表、README、截图、AI_PROMPTS 日志骨架、单元测试，以及本地 Git tag。

### 2. 环境核对

Codex 先检查当前目录状态，确认：

- `data/signal_samples.csv` 存在，包含 500 条样例数据。
- CSV 字段包含 `Latitude`、`Longitude`、`CellID`、`Band`、`RSRP_dBm`、`SINR_dB`、`TerminalType`、`Download_Mbps`。
- 初始 `app.py` 仍是比赛模板。
- 当前目录最初不是 Git 仓库。
- `pytest` 与 `streamlit` 需要通过 `requirements.txt` 安装。

### 3. 代码实现

Codex 将核心逻辑拆分为可测试函数：

- `load_signal_data`：读取 CSV 并校验字段。
- `validate_columns`：检查必需字段。
- `rsrp_color`：按固定规则输出 RSRP 颜色。
- `add_rsrp_colors`：为 pydeck 地图添加颜色列。
- `filter_signal_data`：根据 Band、TerminalType 和 RSRP 范围筛选。
- `summarize_by_band`：统计频段样本数量。
- `summarize_by_terminal`：统计终端类型数量和占比。
- `build_3d_deck`：构造 pydeck 3D 柱状地图。

页面实现包括侧边栏筛选器、关键指标卡、3D 地图、频段柱状图、终端类型占比图和筛选后明细表。

### 4. 测试与交付

Codex 新增 `tests/test_app.py`，覆盖数据加载、字段校验、RSRP 分级边界、筛选逻辑和统计汇总。随后运行测试、启动本地 Streamlit 应用，使用浏览器自动化等待地图和图表渲染后生成三张运行截图，并创建本地 Git tag。

实际执行中，单元测试已通过；本地 Streamlit 服务已成功启动；运行截图已保存至 `screenshots/overview.png`、`screenshots/filtered-map.png`、`screenshots/charts-table.png`。

---

## 完整交互记录说明

本文件保留团队信息占位，供最终提交前补充。若需要提交完整 Agent 对话导出，可在此文件后继续追加，或将导出文件放在项目根目录并在此处注明文件名。
