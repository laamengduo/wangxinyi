# 5G 信号可视化看板

这是 “Code with AI” 海选赛进阶关卡交付版本。项目使用 Streamlit 读取
`data/signal_samples.csv`，将 500 条 5G 模拟路测数据展示为可交互的本地 Web
看板。

## 功能亮点

- 读取并校验 5G 信号样例数据，必需字段包括经纬度、小区、频段、RSRP、SINR、终端类型和下载速率。
- 侧边栏支持按 `Band`、`TerminalType` 和 `RSRP_dBm` 范围联动筛选。
- 3D pydeck 柱状地图按经纬度定位，柱高随 `Download_Mbps` 变化。
- RSRP 固定分级着色：绿色 `>-90 dBm`，橙色 `-110 到 -90 dBm`，红色 `<-110 dBm`。
- 主体区域包含关键指标卡、各频段样本数量图、终端类型占比图和筛选后明细表。
- 核心数据逻辑已拆分为可测试函数，并提供 pytest 单元测试。

## 运行方式

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

启动后浏览器会打开本地 Streamlit 页面。如果没有自动打开，可以访问终端显示的
`http://localhost:8501` 地址。

## 测试方式

```bash
python -m pytest -q
```

测试覆盖内容：

- CSV 加载和必需字段校验。
- RSRP 颜色分级边界。
- 侧边栏筛选逻辑。
- 频段统计和终端类型占比汇总。

## 交付状态

- 源代码：`app.py`
- 数据文件：`data/signal_samples.csv`
- 单元测试：`tests/test_app.py`
- 截图目录：`screenshots/`。本次自动浏览器截图已按用户要求跳过，启动应用后可手动保存 `overview.png`、`filtered-map.png`、`charts-table.png`
- AI Agent 交互摘要：`AI_PROMPTS.md`
- 本地 Git tag：`basic-done`、`advanced-done`

远端仓库地址尚未配置；如需提交到 GitHub 或 GitLab，请先添加 remote，再推送分支和 tag。
