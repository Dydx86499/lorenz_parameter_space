# 第三阶段 · 周期带怎样穿过参数平面？

[15 页报告](report/stage3.pdf) · [原稿](report/stage3.tex) · [全域分类图](figures/map.png) · [指数图](figures/exponent.png) · [主表](results/reviewed.csv) · [配置](settings.yaml)

## 复现

在项目根目录执行。第一条核验并重测，第二条强制从方程重算，省略选项会复用输入及摘要匹配的批次。重算将覆盖同名输出和日志，需要保留原始记录时在 V3 副本中进行。

~~~bash
bash lorenz_parameter_space_v3/stage3/reproduce.sh --verify
bash lorenz_parameter_space_v3/stage3/reproduce.sh --fresh
~~~

Linux、Python 3.12.7、[固定版本](requirements.txt)，以及项目上层说明中的 XeLaTeX、字体、Poppler、GNU time 与 sha256sum。环境和第一阶段输入摘要见 [环境日志](logs/environment.log)。本机优先使用 /home/vlm/anaconda3/bin，可移植时据实修改 env.sh。源码从 V3 导入共用方程、判据、谱和峰值定位方法，无需旧版项目。主网格从方程重算，同坐标复核时读取第一阶段 reviewed.csv 中的初算和复核字段。

## 计算流程

- [sweep.py](sweep.py) 生成 41×7001 个独立坐标，初值 (1,1,1)，b=8/3。sigma 从 6 到 16 步长 0.25，r 从 0 到 350 步长 0.05。每个批次保存任务、输入、代码和内容联合摘要，检查坐标顺序。[fast.py](fast.py) 将同一 RK4 和变分子步写成标量，未启用快速浮点重排。与第一阶段数组程序在六组代表点上比较全部状态、指数增量与峰，逐项相同。
- [verify.py](verify.py) 按四邻域两侧、未定、局部稳定区混沌、高峰数、理论线邻域及代表点筛选。按类别用 20261213 加类别编号作种子，再各选 50 个对照。41 个 r=1 的点单列。两次之间有未定或冲突时做第三次。低参数区按初算选择双步长延长实验。[aux.py](aux.py) 单算 15 组谱及短时误差、七种起点和两条细截线。理论偏移用有理数精确计算后转浮点，相同参数去重。
- [analyze.py](analyze.py) 生成主表并统计，遵循任务书 §2、§6 和前版复核合并方法。第一阶段暂缓只在 sigma=10 且坐标相同时生效。两次延长观测不覆盖常规测量。初版汇总时整数和小数坐标合并有类型提示，显式统一浮点类型后重算，主表摘要未变。[figures.py](figures.py) 作图，[tables.py](tables.py) 生成原稿引用的七张表。单独编译时在本目录下执行 bash compile.sh。
- [初算](logs/initial.log) 60 进程 75.50 秒，[复核](logs/verify.log) 41.11 秒，[辅助](logs/aux.log) 24 进程 37.86 秒。首次辅助与主扫描有重叠，复现脚本顺序运行。[预检](logs/pilot.log) 21 项、[数据检查](logs/data_tests.log) 9 项均通过。最终命令和结果见[全套测试](logs/tests.log)，包括再次用第一阶段积分实现复算四处末次常规测量、独立检查边界、按所有周期段还原对应坐标、核验报告数字及字体。已逐页查看 PDF。完整文件摘要见 [manifest.sha256](manifest.sha256)，缓存和编译中间件除外。

## 结果字典

以下文件均在 [results](results/) 中。除谱增量以外使用 CSV，按 sigma、r 共同定位。类别 0、1、2 为平衡、周期、混沌表现。缺失表示未知或不适用。

| 文件 | 含义 |
|---|---|
| [initial.csv](results/initial.csv)、[selection.csv](results/selection.csv) | 初算与每个布尔选点条件，含重复条件。verify、extended 是去重标志 |
| [verification.csv](results/verification.csv)、[third.csv](results/third.csv)、[extended.csv](results/extended.csv) | 48708 次第二轮、1072 次第三轮、178 点双步长专项 356 次。均含时间设置、理由、峰和四段指数，专项另列末千指数 |
| [reviewed.csv](results/reviewed.csv)、[unresolved.csv](results/unresolved.csv) | 共 287041 行，未定 667 行。reviewed_label 是主类别，lyapunov_max 和 class_label 属于末次常规测量。label1 至 label5 及相应 exponent、lag 按初算、第二轮、第三轮、两步长专项排列。all_runs 是主实验积分次数，assessment 为复核去向。reviewed_lag 和 reviewed_period 为确认峰数与时间周期，52 个周期点峰数有冲突 |
| [overlap.csv](results/overlap.csv)、[overlap_differences.csv](results/overlap_differences.csv) | 与第一阶段重合 7001 行，后表列设置或状态有差异者。raw_match、raw_diff 比初算，same_setting 比主测量口径，final_match 比最终类别。后者为假共 5 行 |
| [periodic_runs.csv](results/periodic_runs.csv)、[peak_runs.csv](results/peak_runs.csv) | 连续周期段与按确认峰数细分的子段。lo、hi 为实测端点，width 为首末点差，lags 列所有已见峰数，问号表示冲突。sample_r、lag、period 是中间代表点及其峰数与周期 |
| [by_sigma.csv](results/by_sigma.csv)、[plane.csv](results/plane.csv)、[horizontal.csv](results/horizontal.csv) | 各列计数、比例、端点半权长度、全图面积和四条水平截面。tail_start 从顶部往下数到中断为止，first_chaos 仅在 19 至 32 搜索 |
| [spectra.csv](results/spectra.csv)、[benchmark_comparison.csv](results/benchmark_comparison.csv) | 15 组独立谱、短时误差和主测量。qr_*.npz 保存计量时间、按列记录的对数增量及累计后排序的谱 |
| [initial_states.csv](results/initial_states.csv)、[initial_summary.csv](results/initial_summary.csv) | 65 组参数各 7 个起点，26 组出现不同已定类别 |
| [cut_runs.csv](results/cut_runs.csv)、[cuts.csv](results/cuts.csv)、[cut_overlap.csv](results/cut_overlap.csv) | 804 次计算、402 个独立截线坐标、6 个同主网格重合点。confirmed、confirmed_lag 为双步长共同确认结果。未并入主表 |

主表平衡 20333、周期 107093、混沌表现 158948。仅 286374 个类别明确且指数有限的主点可进入第四阶段。其他起点、细截线、重算记录都不增加样本数。

首次全套测试中 30 项通过、1 项失败。[原记录](logs/tests_first.log) 显示 PDF 提取命令未指定标准输出，检查收到空文本。补上输出目标后重新执行，31 项全部通过。未改数据、判据或报告数字。
