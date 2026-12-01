# 吴林岭论文终稿与核验

论文《考虑交通拥堵的城市路网最短路径分析》由吴林岭统稿。曾珊珊负责模拟路网和数据，罗永军负责算法与正确性验证，马心悦负责正式实验，蒋宇杰负责图表与汇报。

| 文件 | 内容 |
| --- | --- |
| [论文 PDF](report/考虑交通拥堵的城市路网最短路径分析.pdf) · [论文 Word](report/考虑交通拥堵的城市路网最短路径分析.docx) | 13 页终稿，含四张图、两张表及完整路线附录 |
| [论文图件](figures/) · [重绘脚本](prepare_paper_figures.py) | 图 1 至图 4 的 PNG、SVG 和论文排版脚本 |
| [核验摘要](verification/README.md) · [复算结果](verification/derived-results.json) | 正式实验计时、路线、节点扩展和新增分析的复核依据 |
| [汇报提纲与答疑](汇报提纲与答疑.txt) | 讲解顺序及答疑要点 |

论文引用马心悦 [2026 年 11 月 29 日的正式运行](../../member3/results/run_20261129_154628_541910/)。四张论文图从[蒋宇杰的原始脚本](../jiang-yujie/plotting.py)生成，沿用原路线、图例和统计量。排版调整包括删去图内重复的标题与说明，并调整一部分标签位置。原图、原表与图注见[蒋宇杰的交接目录](../jiang-yujie/)。

## 复现实验

从仓库根目录开始。实验使用 Python 3.12 和 NetworkX 3.7。重绘另需 Matplotlib 3.9.2 以及 Microsoft YaHei 或 SimHei 字体。

```sh
python -m pip install "networkx==3.7" "matplotlib==3.9.2"
cd member3
python -X utf8 -m unittest discover -s tests -v
python -X utf8 -m src.experiments
cd ..
python -X utf8 submissions/wu-linling/prepare_paper_figures.py --output-dir paper-figures
```

实验程序在 `member3/results/` 新建结果目录。重绘脚本读取论文引用的正式运行，输出到指定目录。通行时间是静态模拟路网的预计值，算法耗时是实际执行的计时值，会随运行环境变化。
