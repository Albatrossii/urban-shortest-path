# 论文结果核验摘要

正式运行见 [run_20261129_154628_541910](../../../member3/results/run_20261129_154628_541910/)。提交时已将本地正式归档与 GitHub 核对，六份 CSV 逐字节一致，两个 JSON 的解析内容一致。

- 正式记录共 43 组查询、86 个查询与算法组合，每组合 30 轮计时，共 2580 条原始计时记录。终检通过 14 个自动测试和 57 项实验内检查。Windows 复现的 86 条记录与正式运行的路线、距离、预计通行时间和扩展节点数逐条一致。
- 正常、局部拥堵和封路情景的最短预计通行时间分别是 193.2、205.2 和 202.8 s，路线距离均是 2200 m。三条路线可在 [query_results.csv](../../../member3/results/run_20261129_154628_541910/query_results.csv) 中按 `city_Q01` 查阅。
- 表 1 依据 [scenario_summary.csv](../../../member3/results/run_20261129_154628_541910/scenario_summary.csv)，表 2 依据 [scale_summary.csv](../../../member3/results/run_20261129_154628_541910/scale_summary.csv) 和 [speedup_summary.csv](../../../member3/results/run_20261129_154628_541910/speedup_summary.csv)。两张表的所有数据格均已核对，附录 A 的完整路线与正式记录相符。
- [复算结果](derived-results.json)列出按道路和情景配置复算的成本、逐查询性能例外，以及等成本但路线不同的查询。
