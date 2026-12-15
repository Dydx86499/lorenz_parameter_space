# 第一阶段 · 加热越强，运动越乱吗？

[报告](report/stage1.pdf) · [源文档](report/stage1.tex) · [图册](results/atlas.pdf) · [复核数据](results/reviewed.csv) · [分岔图](figures/all.png) · [测试](logs/tests.log)

本目录只处理第一阶段。以下路径相对本目录。输入为 [配置](settings.yaml) 中的方程参数、初值、整数网格定义和数值约定，实际坐标由程序生成。参考教材和 V2 文件的只读指纹见 [references.sha256](logs/references.sha256)。[manifest.sha256](manifest.sha256) 包含 V3 任务书、代码、配置、测试、数据、图、报告和日志的 SHA-256。报告第 20 页列出教材对应题号。

## 复现与检查

在本目录运行，环境说明见 [上级说明](../README.md)。

~~~bash
bash reproduce.sh --verify
bash reproduce.sh --fresh
~~~

第一行只校验现有文件并运行测试。第二行从头运行，重写同名输出。直接用 bash reproduce.sh 可恢复经验证的主扫描分批缓存。每批最多 768 个坐标，按任务书、设置、扫描及共用源码和批文件内容联合校验，再检查坐标顺序。其余步骤重新执行。缓存只用于计算，不作为发布数据。若只需重新编译现有表和图，运行 bash compile.sh。修改环境或平台后应使用 --fresh。不同浮点运算可能改变个别长期轨迹、最终方向或临界点判别，回归断言和报告文字针对本次环境。

* [start.sh](start.sh) 记录环境，运行 20 项先导测试，随后启动 [scan.py](scan.py)。主扫描与完整谱共用 32 进程池，BLAS 每进程单线程。[aux.sh](aux.sh) 运行 [limits.py](limits.py)、[probes.py](probes.py)、[transients.py](transients.py)。首次实验在先导测试通过后并发运行主扫描与辅助计算，复现脚本按顺序运行以减少峰值资源。各命令、墙钟时间、退出状态见 logs。主扫描含谱 167.19 秒，辅助探针 34.18 秒，暂态 77.62 秒，主复核 77.98 秒，报告代表点补核 5.17 秒。重叠耗时不可相加当作总耗时。
* [review.py](review.py) 计算短时误差、重选复核位置、合并证据。[report_cases.py](report_cases.py) 对三张周期表的 15 个代表点逐一检查，已有 7 个常规复核，另 8 个复核后合入 regular 和 reviews。报告代表点表是常规复核的子集。两步日志的复核次数分别为 1,653 和最终 1,661。
* [figures.py](figures.py)、[detail.py](detail.py)、[panels.py](panels.py)、[spectrum_panels.py](spectrum_panels.py) 生成 figures/ 和图册。detail 也计算两对相邻轨迹分离。[tables.py](tables.py) 从结果表生成 report/ 下引用的表格。TeX 需连同这些表和 figures/ 使用。编译两遍后执行最终检查。
* [tests/](tests/) 核验数学实现、异常输入、三类和未定、时间计量、主网格、所有峰记录、复算、数据合并、报告数字和 PDF。先导 20 项通过。第一次全表测试 [26 通过、1 失败](logs/tests-first.log)，源于 CSV 分块推断将最后一批单独的网格编号 0 读成整数。显式读取文本后 [27 项通过](logs/tests-after-reader-fix.log)，未改动分类判据。加入报告表格、积分记录和成品检查后 [30 项通过](logs/tests.log)。初绘图时字体缓存不可写，改用本目录缓存并重新生成图册。pandas 拼表的 FutureWarning 涉及后续版本空列类型推断，已按当前固定版本逐表核对。

## 主数据

* [reviewed.csv](results/reviewed.csv) 每行一个 r，已排序。grid_ids 为 0 至 5 号网格归属，按配置顺序，多重归属用加号连接。读表时建议显式设 dtype={'grid_ids':str}。initial_label、initial_reason、initial_lyapunov 为初算。class_label、reason、attractor、classification_status 等为主扫描含重算的最后一次自动结论。reviewed_label 才是最终判定，0 为稳定平衡，1 为周期，2 为混沌表现，空白为未定。不能用 0 填空。lyapunov_max 保留主扫描最后一次测量，step、transient、measurement 标明其条件。四段指数为 block_1 至 block_4。只对 reviewed_label 非空且指数有限的 16,944 行保留后续使用资格。
* peak_count 为计量后半段峰数。period_peak_lag 为自动返回峰数，period 为返回时间中位数。最终周期用 reviewed_lag 与 reviewed_period。periodicity_metric 为首个通过的误差或未通过时的最小有效误差。未检出有效比较时留空。平衡分支看 attractor。transient_duration 只在已达到平衡邻域且之后未离开时记录。
* [attempts.csv](results/attempts.csv) 有 17,155 行，包括 17,041 次初算、84 次常规重算、30 次进一步重算。attempt 从 0 起。[scan.csv](results/scan.csv) 是逐点最后一次。[maxima.npz](results/maxima.npz) 按 scan 顺序保存 12,504,735 个后半段峰，含达到平衡后的微小数值波动，画平衡时采用理论高度。数组 peaks 的列为 t,x,y,z。第 i 行取 peaks[offset[i]:offset[i+1]]，i 从 0 起。
* [reviews.csv](results/reviews.csv) 按 source 跟踪 18,588 条主坐标审查记录，含 scan 本身。与 attempts 合看时只加上 source 不为 scan 的行，总计 18,702 次。review_count 为各点初算之外的次数。685 个不同坐标接受过额外计算。另有 736 次 RK4 辅助或独立检查，含 150 次多初值、484 次搜索、86 次验证、9 次短时对照和 7 次网格外探针。共 19,438 次正式 RK4 计算，不含预热、测试回放和 DOP853。三组谱各用三种设置，9 次积分各取三个时刻。
* 边界取初算与含重算标签变化两侧及端点并集。boundary、representative、initial_unknown、below_hopf 记录重叠条件。regular、edges、extended、further、long、checks、examples、sensitivity166 对应同名 CSV，后两类探针表中网格外坐标不并入主数据。相同初值的独立重跑保留，但不作为新坐标。[runs.csv](results/runs.csv) 按复核类别和周期峰数分割连续点列，未定点打断连续性。
* [unresolved.csv](results/unresolved.csv) 包含全部 97 个未定坐标。assessment 按顺序记录 unresolved 主扫描未定、possible_long_transient 预设风险、disagreement 明确类别冲突、inconclusive_check 复核证据不足，其余为 retained。risk、conflict、unclear_check 可重叠。lag_conflict 只处理周期峰数分歧。

## 专项资料

* spectra.csv 与 qr_*.npz 给出三项指数、时间、各列对数增长和累计谱。half_interval 与 tighter 分别只改 QR 间隔和容差。short.csv 中 max_error 为前 1 时间单位每 0.05 的最大坐标误差范数。
* [atlas.pdf](results/atlas.pdf) 每页一个参数。example_*.npz 保留每 0.05 的 states、额外每 0.01 的 drawing、每 0.1 的 log_stretches 和步内定位的全部 peaks。时间序列和相图在 r≤22 从 0 开始，其他从 400 开始。投影与三维图显示 60 时间单位。图册的相邻峰高和节奏统计取 400 至 1360。
* initials_reviewed.csv 保留 150 条辅助轨迹，编号 0 至 6 的构造见报告第 12 页。精确霍普夫位置两条近支螺旋单列警告。search21、verify21 给出暂态搜索、40 组明显候选与 3 组近支对照的双步长结果。separation 中 first 为首次采到距离至少为 1 的时间，inf 指未达到。long 中 rate_end 为最后 1000 的指数，last_outside 为最后在两个非零平衡点邻域外的记录时刻。
* shoot.csv 给出回程投影变号及零点，large_r.csv 为相同缩放初值的极限比较，inf 表示极限系统。rhythm.csv 为节奏统计。图册、其他初值、同宿起点、缩放起点均不增加主坐标数。
