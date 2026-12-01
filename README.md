# 城市交通路网最短路径研究

图论课程五人小组作业，研究交通拥堵和道路封闭下的最短预计通行时间，并比较 Dijkstra 与 A*。

## 当前进度

- 已完成任务书和分工、成员三实验准备工具，以及曾珊珊提交的 40 节点路网模型与数据初稿。
- 40 节点数据通过结构、随机速度序列、哈希、情景加载和独立最短时间核验。
- 40 节点数据及原始加载器已接入 `member3/data/city40/`，数据端三情景联调通过。
- 成员二的 Dijkstra 和 A* 已接入。14 个边界核验及 43 组查询的双算法正确性检查通过。正常基准道路序列和情景选路规则已复核，待组内共同确认冻结版本。
- 100、400、900、1600 节点规模数据已补齐并接入；40 组固定查询已生成并通过独立参考核验。
- 成员三已完成全量计时，86 个查询与算法组合通过正确性核验，共保存 2580 条原始计时记录。[查看正式结果](member3/results/run_20261129_154628_541910/)。

- 成员三的实验章节初稿已完成，涵盖实验环境、交通情景、路网规模、正确性核验、计时方法和结果分析。
- 蒋宇杰正在准备图表。图表完成并与实验记录核对后，马心悦再将实验初稿、图表和结果目录一并交给吴林岭整合。

## 正式实验结果

2026 年 11 月 29 日完成全量实验。40 节点路网在正常、拥堵和封路情景下的最短预计通行时间分别为 **193.2、205.2 和 202.8 秒**，三种情景的路线距离均为 2200 米。在 100、400、900、1600 节点的模拟路网中，A* 的配对加速比中位数为 **1.31～1.41 倍**。在 40 节点的三个情景中，A* 的耗时中位数均略高于 Dijkstra。

- 绘制路线可使用[查询结果](member3/results/run_20261129_154628_541910/query_results.csv)。
- 绘制对比图可使用[情景汇总](member3/results/run_20261129_154628_541910/scenario_summary.csv)、[规模汇总](member3/results/run_20261129_154628_541910/scale_summary.csv)和[加速比汇总](member3/results/run_20261129_154628_541910/speedup_summary.csv)。
- 复核可查看[实验环境](member3/results/run_20261129_154628_541910/environment.json)、[正确性记录](member3/results/run_20261129_154628_541910/validation.json)和[原始计时](member3/results/run_20261129_154628_541910/timing_raw.csv)。

## 目录

| 目录 | 内容 |
| --- | --- |
| `docs/` | 统一任务书、最初分工、数据检查结果 |
| `member3/` | 马心悦的实验工具、表头模板、接口约定、交接说明及操作指南 |
| `submissions/zeng-shanshan/` | 曾珊珊的原始交付压缩包、Word 初稿及解压后的项目 |
| `submissions/luo-yongjun/` | 成员二的算法章节 Word 初稿、可复现核验脚本及逐查询正确性记录 |

原始交付保持独立，不将参考 Dijkstra 当作罗永军的正式算法。成员三演练生成的结果保存在忽略上传的 `demo_results/`。

## 成员分工

| 成员 | 职责 |
| --- | --- |
| 曾珊珊 | 路网建模、数据、情景及数据加载 |
| 罗永军 | Dijkstra、A* 实现与正确性 |
| 马心悦 | 实验设计、核验、计时、汇总及结果分析 |
| 蒋宇杰 | 图表与最终汇报 |
| 吴林岭 | 组长、论文整合、复现与提交 |

## 成员二算法与核验

正式实现位于 `member3/src/algorithms.py`，通过现有 `src.team_api` 接入实验。两个入口均返回 `SearchResult`，道路通行时间以秒计。可从仓库根目录运行：

```sh
cd member3
python -X utf8 -m pip install -r requirements.txt
python -m examples.city40_search
python -m src.experiments --check
```

示例在正常情景求 N00 至 N39 的最短时间路线。全量核验覆盖三种情景和四种规模，将两种算法的结果逐一与 NetworkX 对照，并在 `member3/checks/` 保存当次日志。成员二归档的逐查询结果和基准道路复核见 `submissions/luo-yongjun/algorithm_validation.json`。

## 成员三演练

需要 Python 3.10 或以上版本。Windows 可将 `python3` 换为 `python`。

```sh
cd member3
python3 -X utf8 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
python3 -m src.experiments --mode demo --quick
```

这一步使用 `examples/demo_backend.py` 验证工作流程。输出标记为 `DEMO_ONLY`，不得用于论文性能比较。

40 节点数据端可单独核验：

```sh
python3 -m src.scenario_check
```

该命令生成 `member3/integration/city40-data-check.json`，只使用 NetworkX 进行数据核验，不生成两算法性能记录。组内确认冻结后，成员三可用 `python3 -m src.experiments --scope scenario` 试跑六个组合，再用 `python3 -m src.experiments` 执行全量计时。四种规模数据可运行 `python3 -m src.scale_check` 核验；记录位于 `member3/integration/scale-data-check.json`。

## 复核曾珊珊的现有数据

从仓库根目录执行：

```sh
cd submissions/zeng-shanshan/project
python3 -m src.validate_data
python3 -m src.validate_data --nodes data/sample/nodes.csv --roads data/sample/roads.csv --scenarios data/sample/scenarios.json
```

当前最短预计通行时间的独立数据核验结果：正常 193.2 秒、拥堵 205.2 秒、封路 202.8 秒；三种结果对应路径距离均为 2200 米。这些是输入数据的参考核验值，尚不能用于声明正式算法的运行效率。

## 待完成的交接

1. 蒋宇杰完成图表并准备汇报。马心悦对照同一次正式运行的结果，复核图中的数值、单位和图注。
2. 图表核对后，马心悦将实验章节初稿、图表和正式结果目录一并交给吴林岭整合。
3. 组内确认论文采用的数据、算法和情景版本。若这些内容或计时方法发生变化，重跑受影响的实验并更新对应图表。

## 结果口径

主目标是预计通行时间最短，单位秒；同时记录该路线距离（米）。算法耗时单位毫秒。交通情景采用静态模拟参数，不代表真实城市实测出行时间。

本仓库用于课程协作，尚未指定开源许可证。

## 成员四图表交接

蒋宇杰已交付四张图、两张表和图注，成员三已核对关键数值与路线。吴林岭可依据[交接说明](submissions/jiang-yujie/README.md)整合论文。

## 吴林岭论文终稿

[论文终稿与核验](submissions/wu-linling/README.md)包含 Word、PDF、论文图件、复现入口和汇报提纲。论文使用 11 月 29 日的正式运行数据，Windows 复现已逐条核对 86 个查询与算法组合。
