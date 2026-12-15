# 第二阶段 · 只知道 r，能找到周期窗口吗？

[17 页中文报告](report/stage2.pdf) · [TeX 源文档](report/stage2.tex) · [主窗口图](figures/window.png) · [任务书第 4、5、8 节](../prompt.md)

固定 σ=10，b=8/3，主初值 (1,1,1)。研究参数与有限时间运动类别、最大李雅普诺夫指数之间的关系。仅完成第二阶段。第一阶段数据网格和类别保持原样。

| 检验 | 计分点 | 最近点正确率 | 分类森林 | RBF 核 SVM | 插值 MAE | 回归森林 MAE |
|---|---:|---:|---:|---:|---:|---:|
| 随机缺点 | 16944 | 99.32% | 99.30% | 99.14% | 0.0219 | 0.0218 |
| 宽 1 | 16944 | 90.50% | 91.15% | 87.42% | 0.0934 | 0.0909 |
| **宽 2，主检验** | **16944** | **89.00%** | **88.78%** | **87.70%** | **0.2168** | **0.2383** |
| 宽 5 | 16944 | 86.27% | 86.56% | 86.03% | 0.2501 | 0.2698 |
| 全域独立点 | 700/700 | 99.57% | 99.57% | 98.43% | 0.0194 | 0.0231 |
| 局部独立点 | 79/80 | 100.00% | 100.00% | 96.20% | 0.0216 | 0.0214 |

主窗口为第一阶段从 r=100 向两侧连续采到的周期点列 [99.525,100.794]。全部 1270 点在随机遮挡时都被三种方法找回。整段遮住 [99,101) 并移走隔离带时，三者全部漏报，连离异类点超过 0.1 的 1075 个内部点也没有找回。观测到的端点不能当作精确分岔值。全域独立点与局部独立点到训练点的距离中位数分别只有 0.0025 和 0.0005。高分只说明邻居充分时的表现。

## 复现

从 Lorenz_Dynamics 根目录选择一条命令。校验不覆盖交付文件。完整计算和断点续算都会更新同名输出，保留原记录时可在 V3 副本中运行。

~~~bash
# 校验本次交付并重跑测试
bash lorenz_parameter_space_v3/stage2/reproduce.sh --verify
# 从第一阶段主表重新训练，重新积分独立点，评分、作图、编译、测试和制表
bash lorenz_parameter_space_v3/stage2/reproduce.sh --fresh
# 允许读取本阶段已有的有效批次
bash lorenz_parameter_space_v3/stage2/reproduce.sh
~~~

本次使用 Linux x86-64、Python 3.12.7。阶段依赖见 [requirements.txt](requirements.txt)，其中已包含上层固定版本。环境见 [logs/environment.log](logs/environment.log)。在其他机器上安装相同版本，准备 GNU time、sha256sum、XeLaTeX、ctex、Noto Serif/Sans CJK SC、Noto Sans CJK JP 和 Poppler 的 pdfinfo、pdffonts、pdftotext。入口 [env.sh](env.sh) 优先使用本机 /home/vlm/anaconda3/bin。模型按独立任务并行，24 个工作进程，每个数值库单线程。

[settings.yaml](settings.yaml) 集中保存参数。[design.py](design.py) 核验输入、生成坐标与分组、定义模型和对照。唯一训练资料为 [V3 第一阶段主表](../stage1/results/reviewed.csv)，SHA-256 为 03cf5573e4cbb77ce080ae7a9ead9a1b9722b7a8eae30ad6771176675e60bc25。全部 17041 点逐坐标与去重网格比对，主类别明确且指数有限的 16944 行进入两项任务。平衡 1517、周期 8088、混沌表现 7339。未定 97 行完整保留。训练只传入一列原始 r。分类与回归分开，随机种子 20261213。

[experiment.py](experiment.py) 按随机分层和宽 1、2、5 各做五折。整段检验内外层均含 0.1 隔离带的外边界。用整数刻度判端点和最近点平局。最近点等距取左，线性插值越界取端点。内层选择取四折宏 F1 均值最大或 MAE 均值最小，同分取配置中较早者。森林各 160 棵树，叶内最少样本 1、4、16，SVM 的 C=10，核宽依次为 0.1、0.5、2。外层合并后再按主方案五折选择，在全部有效点上重新拟合。共 720 次内层、60 次外层、45 次最终选择、3 次最终训练。试跑和复核另计。

[fresh.py](fresh.py) 用 [共用数值程序](../src/) 独立计算两组共 780 点，均与第一阶段全部坐标无重合。两种步长 0.0025、0.00125，均舍弃 400、计量 960。两次均明确且同类、通过风险筛查才打分，指数取小步长。区间 [23.79,24.06) 内没有新点。仅局部 r=99.5225 未定，两次最小返回误差 0.002280、0.002396 都在两条阈值之间。r=24.2475 另做一次长时复核，保持原评分。积分程序启动时另用 r=28 预热，不计作新坐标。新点从未参与训练和选参。

[evaluate.py](evaluate.py) 在模型固定后才合并预报和独立答案，重新识别主窗口，计算各区成绩。[figures.py](figures.py) 画图，[tables.py](tables.py) 生成报告引用的十张表，[compile.sh](compile.sh) 两轮编译。单独编译需先进入本阶段目录并执行 bash compile.sh。正式代码不依赖 V2。第一阶段的数值方法、旧版对照和教材出处见报告。

## 数据字典

下表链接为 [results](results/) 中的 CSV。行数不含表头。类别 0、1、2 依次对应平衡、周期、混沌表现。空白表示未定或不适用。方案 random、block1、block2、block5 是四套折外检验，regular 和 local 是两批独立新点。nearest、rf、svm 为最近点、分类森林、支持向量机。linear、reg 为线性插值、回归森林。

| 文件 | 行数 | 查询方法 |
|---|---:|---|
| [selection.csv](results/selection.csv) | 17041 | assessment 记录复核去向，eligible 指能否使用，base 标记基础网格 |
| [membership.csv](results/membership.csv) | 338880 | 用 scheme、fold、r 定位一轮一行。role 是外层角色，inner0 到 inner4 是各内层轮次的角色，skipped 为与外层同号的轮次 |
| [fold_sizes.csv](results/fold_sizes.csv) | 100 | inner=-1 为外层汇总，另列四次内层训练、验证、外层隔离与新增隔离数 |
| [tuning.csv](results/tuning.csv) | 720 | 每次内层拟合的分数 score、候选均值 mean 与是否选中 chosen |
| [final_selection.csv](results/final_selection.csv) | 45 | outer=-1，全量训练前按主方案五折重新选参 |
| [oof.csv](results/oof.csv) | 67776 | 每个有效点每种方案一行。label 和 exponent 是数值目标，closest_r 给出最近可用训练坐标，余列为五个预报 |
| [diagnostics.csv](results/diagnostics.csv) | 67776 | 追加峰数、至异类的最小距离、交界标记、主窗口和基础网格标记，仅事后使用 |
| [window_peaks.csv](results/window_peaks.csv) | 60 | 按方案、方法和一周期峰数统计主窗口找回、漏报及首末漏报位置 |
| [fresh_integrations.csv](results/fresh_integrations.csv) | 1560 | 每次独立积分的步长、时长、判据、峰、指数和四段证据 |
| [fresh_long.csv](results/fresh_long.csv) | 1 | 局部稳定区内疑似混沌点，舍去 1200、测量 4800，单独记录 |
| [fresh.csv](results/fresh.csv) | 780 | 两步长类别和理由、指数、预报及评分状态。仅 status=verified 可评分 |
| [metrics.csv](results/metrics.csv) | 264 | 分类样本数、正确数、正确率、宏 F1、宏平均类数、周期总数、找回、漏报和误报 |
| [per_class.csv](results/per_class.csv) | 792 | 每类实际数、预报数、正确数、精准率、召回率和 F1 |
| [confusion.csv](results/confusion.csv) | 792 | 行为真实类别，最后三列按 0、1、2 排列预报数量 |
| [regression.csv](results/regression.csv) | 176 | 样本数、指数标准差、MAE、RMSE 和决定系数，近常量子集需结合绝对误差 |

统计表按 scheme、subset、model 查询。all 表示该检验全体有效点，base 为基础网格，r98_102 等为含两端的加密区，near100 为 [99,101)，window 为主窗口，satellites 表示 [98,102] 内主窗口之外的全部有效点。boundary 表示到其他已定类别距离不超过 0.1，interior 表示其余点。区域有重叠，不能把各行相加。宏平均只对有真实样本的类取平均，局部成绩只与同一批题目比较。

[最终模型](models/) 含 rf.joblib、svm.joblib、reg.joblib、两种对照的 baselines.npz 和 parameters.json。两种森林的叶内最少样本均为 1，核宽为 2。折外成绩只能从对应折的预测复查。六张图分别展示[主窗口](figures/window.png)、[分组](figures/groups.png)、[峰数和漏报](figures/misses.png)、[全域与局部分类](figures/bands.png)、[指数对照](figures/regression.png)、[独立验证](figures/fresh.png)。

## 测试与记录

- [预检](logs/pilot.log) 9 项通过后启动正式实验。首次运行的[训练](logs/experiment.log)用时 115.82 秒，[独立积分](logs/fresh.log)用时 84.74 秒。两者并行，复现入口为便于核查按顺序执行。[评分](logs/evaluate.log)用时 2.81 秒。
- 首次[划分测试](logs/splits.log)启动太早，最终选参表尚未写出，6 项通过、1 项因缺文件失败。等训练结束后原样[重跑](logs/splits_recheck.log)，7 项全部通过。未改评分或选参规则。复现脚本在所有输出就绪后运行完整检查。
- [数值与建模检查](logs/numerical_tests.log) 24 项通过。用另一种逐段枚举方法核对隔离范围，重训主检验第 0 折的三个模型，重算 24.2475、99.5225、100.0225 两个步长，重建分类和回归成绩。[交付检查](logs/delivery.log) 2 项通过。[全套测试](logs/tests.log) 26 项通过、0 项失败。源代码见 [tests](tests/)。[第二轮编译](logs/compile2.log)无溢出、缺字或未解析引用。逐页查看了 PDF 的渲染图。
- [校验清单](manifest.sha256) 由 [manifest.py](manifest.py) 生成，覆盖主输入、任务书、共用源程序、配置、代码、报告、图、数据、模型、测试及日志。校验针对本次交付。重算时日志、时间戳和 PDF 字节可能改变。批次缓存只用于续算，读取前检查输入、配置、代码、数据摘要及坐标。缓存和编译中间文件不列入清单。
- 更新项目总说明时，仅同步第一阶段清单中该说明的摘要。原说明与原清单留在 [logs/README.before-stage2.md](logs/README.before-stage2.md) 和 [logs/stage1.before-stage2.sha256](logs/stage1.before-stage2.sha256)。第一阶段清单在同步前后均校验通过。第一阶段数值表、报告、程序保持不变。
