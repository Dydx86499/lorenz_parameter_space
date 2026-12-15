# 洛伦兹系统参数空间研究 · V3

已完成四阶段实验和课程论文。汇报尚未开展。

## 课程论文 · 洛伦兹系统参数空间中的周期窗口与运动预报

[Word 可编辑稿](paper/main.docx) · [10 页 PDF](paper/main.pdf) · [内容与图表来源](paper/README.md) · [实验任务书](prompt.md)

## 第四阶段 · 从两个参数预报运动和最大指数

* [20 页中文报告](stage4/report/stage4.pdf) · [TeX](stage4/report/stage4.tex) · [复现与数据字典](stage4/README.md) · [配置](stage4/settings.yaml) · [依赖](stage4/requirements.txt)
* [分块和隔离](stage4/figures/split.png) · [窗口对照](stage4/figures/window.png) · [分类](stage4/results/metrics.csv) · [回归](stage4/results/regression.csv) · [折外预测](stage4/results/oof.csv) · [独立新点](stage4/results/offgrid.csv) · [模型](stage4/models/) · [测试](stage4/logs/tests.log)

286,374 个有效点中，随机抽点时分类森林答对 98.96%。整块留出时，支持向量机全域正确率最高，为 88.94%。三种方法都漏掉了指定窗口内的 242 个周期点，其中包括 63 个三峰点。在 2,200 个独立新点中，全域 1,399 个和窗口 799 个可以评分，另有两点保留证据但不评分。

## 第三阶段 · 周期带在参数平面上怎样移动

* [15 页中文报告](stage3/report/stage3.pdf) · [TeX](stage3/report/stage3.tex) · [复现与数据字典](stage3/README.md) · [配置](stage3/settings.yaml) · [依赖](stage3/requirements.txt)
* [运动类型](stage3/figures/map.png) · [周期带](stage3/figures/windows.png) · [复核主表](stage3/results/reviewed.csv) · [连续峰数段](stage3/results/peak_runs.csv) · [未定点](stage3/results/unresolved.csv) · [测试](stage3/logs/tests.log)

41 列各 7,001 点，共 287,041 点。平衡 20,333 点，周期 107,093 点，混沌表现 158,948 点，未定 667 点。σ 从 10 变到 12 时，最长连续四峰段的观测范围由 r 的 148.45 至 166.05 移到 193.10 至 214.70。细截线、其他初值和重复测量独立保存。

### 校验与复算第三、四阶段

从项目根目录运行。前两条核验摘要并重跑测试，后两条依次从方程和上游主表完整重算。重算会覆盖同名数据、模型与日志，建议在 V3 副本中操作。

~~~bash
bash lorenz_parameter_space_v3/stage3/reproduce.sh --verify
bash lorenz_parameter_space_v3/stage4/reproduce.sh --verify
bash lorenz_parameter_space_v3/stage3/reproduce.sh --fresh
bash lorenz_parameter_space_v3/stage4/reproduce.sh --fresh
~~~

## 第二阶段 · 只用 r 预报运动和最大指数

* [17 页报告](stage2/report/stage2.pdf) · [TeX](stage2/report/stage2.tex) · [复现与数据字典](stage2/README.md) · [依赖](stage2/requirements.txt)
* [窗口对比图](stage2/figures/window.png) · [分类](stage2/results/metrics.csv) · [回归](stage2/results/regression.csv) · [独立新点](stage2/results/fresh.csv)

16,944 个有效主点中，随机森林在随机抽点时答对 99.30%，按宽度 2 整段留出时答对 88.78%。三种分类方法都漏掉了主窗口的 1,270 个周期点。780 个独立新点中 779 个可以评分。新坐标可能很靠近已知点。

从项目根目录执行以下命令。第一条校验并复测，第二条从第一阶段复核表完整重算，会更新第二阶段同名文件。

~~~bash
bash lorenz_parameter_space_v3/stage2/reproduce.sh --verify
bash lorenz_parameter_space_v3/stage2/reproduce.sh --fresh
~~~

## 第一阶段 · 固定 σ=10、b=8/3，研究改变 r 会怎样影响运动

* [20 页中文报告](stage1/report/stage1.pdf) · [TeX](stage1/report/stage1.tex) · [23 页图册](stage1/results/atlas.pdf)
* [全域图](stage1/figures/all.png) · [复核主表](stage1/results/reviewed.csv) · [未定点](stage1/results/unresolved.csv)
* [第一阶段复现与数据字典](stage1/README.md) · [配置](stage1/settings.yaml) · [测试](stage1/logs/tests.log)

17,041 个独立坐标中，1,517 个趋向平衡，8,088 个呈周期运动，7,339 个有混沌表现，97 个未定。样本间距有差异，数量比例不能当成区间长度。每条主轨迹从 (1,1,1) 重新开始。第一阶段没有往返扫参或机器学习。

## 共用环境与第一阶段复现

本次使用 Linux x86-64、Python 3.12.7、[固定版本依赖](requirements.txt)、XeLaTeX、ctex、Noto Serif CJK SC、Noto Sans CJK SC 和绘图用 Noto Sans CJK JP。另需 GNU time、sha256sum、Poppler 的 pdfinfo、pdffonts 和 pdftotext。工作区已有 Python 位于 /home/vlm/anaconda3/bin。迁移时可在独立环境安装 requirements.txt 中的版本，并调整 stage1/env.sh 中的 PATH。

在 Lorenz_Dynamics 根目录执行以下命令即可校验文件并重跑测试。

~~~bash
bash lorenz_parameter_space_v3/stage1/reproduce.sh --verify
~~~

从方程重新计算全部数据、作图并编译报告可运行以下命令。会更新同名文件，若需保留初次运行记录，可在 V3 副本中执行。

~~~bash
bash lorenz_parameter_space_v3/stage1/reproduce.sh --fresh
~~~

[src/](src/) 保存 V3 内部共用的方程、雅可比、平衡点、稳定性、RK4、分类与完整指数谱程序。方法来自 V2 的独立代码副本，运行不依赖旧版数据或程序。旧版和教材仅作背景阅读与文件校验。所有数值结果均在 V3 生成。
