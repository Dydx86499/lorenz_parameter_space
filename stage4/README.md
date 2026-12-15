# 第四阶段 · 把一块参数平面遮住，还能找到周期带吗？

[独立报告](report/stage4.pdf) · [TeX](report/stage4.tex) · [局部对照](figures/window.png) · [折外预测](results/oof.csv) · [配置](settings.yaml)

随机抽点时，最近点能找回窗口内全部 63 个已确认三峰点，分类森林能找回 62 个，支持向量机没有找回。整块留出时，三种方法都漏掉了窗口内 242 个周期点，其中包括这 63 个三峰点。此时全域得分最高的支持向量机答对了 254690 / 286374。窗口只有 242 / 2522 是周期，全部答混沌依然有 90.40% 正确率。

## 运行方法

在 Lorenz_Dynamics 项目根目录执行。首条核验交付并重跑测试，第二条从第三阶段主表及方程强制重算。省略选项可使用签名匹配的批次。重算会覆盖输出、模型与日志，建议在 V3 副本中运行。观察到的耗时记录来自本次完整运行，再次运行会因资源或缓存而变。报告的实测说明保留初次交付值，统计表会随重算生成。

~~~bash
bash lorenz_parameter_space_v3/stage4/reproduce.sh --verify
bash lorenz_parameter_space_v3/stage4/reproduce.sh --fresh
~~~

Linux、Python 3.12.7、[依赖版本](requirements.txt) 和项目上层说明中的中文字体、XeLaTeX、Poppler、GNU time、sha256sum，另用 flock。见 [环境与输入摘要](logs/environment.log)。[env.sh](env.sh) 优先使用本机 /home/vlm/anaconda3/bin，迁移可据实修改。训练及积分均使用 V3 内部程序。模型由 joblib 保存，请只载入来源可信且摘要核对通过的副本。

## 计算顺序

1. [design.py](design.py) 只从第三阶段 [复核主表](../stage3/results/reviewed.csv) 筛出 286374 个已定、指数有限的坐标。主表 SHA-256 为 76fdd4ddf1ba83eec12dbd39344c192c34e5085c871a7ebe68a5435d84f66618。特征顺序为 sigma、r。整数刻度为万分之一。种子 20261213。类别 0、1、2 依次为稳定平衡、周期、混沌表现。空白为未定或不适用。
2. [start.sh](start.sh) 先执行 [计时](timer.py) 和 [预检](tests/test_pilot.py)，再由 [guard.py](guard.py) 启动 [正式训练](train.py)。每次内折拟合的均值、方差与权重只来自该拟合子集。按内折等权平均宏 F1 最高或 MAE 最低选择，严格同分先等权再选小参数。每个算法选好再按外层训练范围重训。[baselines.py](baselines.py) 将平方距离乘以 3500000 的平方实现整数排序，第四近也用相同等距规则。外层预测汇总并写出后，才在全部主点上按整块五折选参并全量重训。
3. [audit.py](audit.py) 用 135 个完整矩形独立枚举每个位置的所属组与闭隔离带。[fresh.py](fresh.py) 对两个新点集合独立双步长积分，疑似局部稳定区混沌另作长时核查。共 4400 + 3 次，均不参与训练。本次这两项与训练并行，复现入口顺序执行。恢复说明见 [restart.md](logs/restart.md)，此前分组和积分记录的校验见 [recovery.log](logs/recovery.log)。
4. [recheck.py](recheck.py) 在外层结果固定后独立重建整块第 0 折，按选中参数分别重训三个模型，用样本权重显式实现类别平衡，对照 57099 个坐标。[evaluate.py](evaluate.py) 在预测后才读取峰数和真实邻近类别，生成诊断，载入最终模型预报全部新点。[example.py](example.py) 核对单个新点中的首棵树路径、160 棵树平均及三次两两决策。
5. [figures.py](figures.py) 作图，[tables.py](tables.py) 写出 TeX 表格，阶段目录下执行 bash compile.sh 可单独编译两遍。[自动测试](tests/) 另用共用积分实现复算四个新坐标，逐行核验内外折角色、选参和预测，独立计算分母、边界和指标。每次执行 --verify 都重新核对 [清单](manifest.sha256)，不依赖训练缓存。

## 文件字典

表均在 [results](results/) 下。scheme 中 random 为随机，spatial 为整块，global、window 为独立全域和窗口。fold 和 outer 从 0 到 4。outer 为 −1 表示最终阶段，inner 为 −1 表示重训。value 在森林中为最小叶样本数，在支持向量机中为 gamma。weight 中 uniform 为等权，balanced 为类别平衡，回归无权重。

| 文件 | 如何查 |
|---|---|
| [selection.csv](results/selection.csv)、[pilot.csv](results/pilot.csv) | eligible 标记两任务共用的样本。后者为计时小样，每个候选一行 |
| [membership.csv](results/membership.csv)、[folds.csv](results/folds.csv) | 每种方案、每个外折、每个有效坐标一行。role 为外折角色，inner0 至 inner4 为内折角色，skipped 表示本组已作外折。后者为 50 行计数，n0 至 n2 对应本层待验三类点数，min_guard_distance 为按两轴隔离宽度归一化的最小最大坐标差 |
| [outer_fits.csv](results/outer_fits.csv)、[outer_choices.csv](results/outer_choices.csv)、[oof.csv](results/oof.csv) | 外层及其内折拟合、候选汇总、两套逐点折外预报。label 和 exponent 为参考值，nearest、rf、svm 为分类，idw、reg 为回归。closest_sigma、closest_r 和 distance 定位最近训练点 |
| [fits.csv](results/fits.csv)、[tuning.csv](results/tuning.csv)、[choices.csv](results/choices.csv) | 含最终阶段的全部拟合、仅验证的分折得分、候选均值与样本标准差。selected 为采用项。fit_s 为训练秒数，post_s 包括预报、计分或保存。peak_process_kib 是工作进程截至该时刻的历史峰值 |
| [independent_runs.csv](results/independent_runs.csv)、[long_checks.csv](results/long_checks.csv)、[independent.csv](results/independent.csv)、[unresolved.csv](results/unresolved.csv) | 两步长证据、额外核验、合并筛查及未定子表。block_1 至 block_4 是按时间四等分的指数。仅 status 为 verified 计分，exponent 取小步长值 |
| [diagnostics.csv](results/diagnostics.csv)、[window.csv](results/window.csv)、[offgrid.csv](results/offgrid.csv) | 折外表增加 edge、zoom、three、各方法出错标记和有符号误差，第二表为窗口子集。第三表为全部独立点预报及参考证据 |
| [metrics.csv](results/metrics.csv)、[per_class.csv](results/per_class.csv)、[confusion.csv](results/confusion.csv)、[regression.csv](results/regression.csv) | 分类、逐类、混淆矩阵和回归。subset 的 all 为全组，edge、other 为近边界与其余，zoom 为主网格窗口，three 为其中三峰周期点，fold0 至 fold4 为逐折。矩阵每行一个真实类别，三列为预报。macro_classes 为真实出现的类数 |
| [模型](models/)、[图](figures/)、[报告](report/) | rf、svm、reg 三个 joblib，parameters.json 为选参，reference.npz 存两种简单对照所需的 x、y、z，即参数、类别、指数。图由同名脚本基于上述表生成 |

## 本次运行与核验

- [计时小样](logs/timer.log) 12 个进程，墙钟 10.94 秒。[正式训练](logs/train.log) 使用 48 个工作进程，每次核缓存上限 3072 MiB，墙钟 1 小时 21 分 27 秒。573 次正式拟合中有 281 次支持向量机、191 次分类森林、101 次回归森林。[约 3 秒一次的内存采样](logs/memory.csv) 以空白分列，进程 RSS 之和峰值 167.745 GiB，可能重复包含共享页。全机可用内存最低 257.204 GiB。独立新点计算和重算验证耗时另列。
- [分组核验](logs/audit.log) 与 [独立积分](logs/fresh.log) 完成。两种方案每点各有一条折外预测。两批新点分别有 1399 / 1400、799 / 800 个有效点。[重训验证](results/recheck.csv) 三项最大差异均为零。[单点路径](logs/example.log) 按最终模型还原两种森林和核分类器的实际预报。[折外预览](logs/partial.log) 在外层结果固定后读取，命令正文备份在 [partial_source.txt](logs/partial_source.txt)，正式报表以 [最终评分](logs/evaluate.log) 为准。
- [预检](logs/pilot.log) 6 项、[数据检查](logs/source_tests.log) 6 项、[预测检查](logs/predicted.log) 5 项分别通过。[最终全套](logs/tests.log) 20 项通过，0 项失败，已含上述测试和交付核对。另用 [milestones.py](milestones.py) 核验所有拟合签名和已保存的重训输出，见 [核查记录](logs/milestones.log)。可复用的正式缓存只在 cache/official 中，摘要与程序、输入、环境版本和实际坐标关联。独立积分缓存以 fresh_ 开头，单独校验。会话恢复时的早期检查失败、资源使用和处理过程见 [恢复记录](logs/restart.md)。
- [报告](report/stage4.pdf) 20 页。[两次编译后的记录](logs/compile2.log)、[字体](logs/fonts.txt)、[页数](logs/pdfinfo.txt) 已核对，逐页检查图表。V3 总入口更新后只同步了前三阶段清单中的上层 README 摘要。变更前的总入口和三份清单在 logs 内以 before-stage4 标识。
