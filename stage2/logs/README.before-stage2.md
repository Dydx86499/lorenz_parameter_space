# 洛伦兹系统参数空间研究 · V3

依据 [任务书](prompt.md) 只完成第一阶段。研究固定 σ=10、b=8/3 时，改变 r 会怎样影响运动。后续阶段尚未启动。

* [20 页中文报告](stage1/report/stage1.pdf) · [TeX](stage1/report/stage1.tex) · [23 页图册](stage1/results/atlas.pdf)
* [全域图](stage1/figures/all.png) · [复核主表](stage1/results/reviewed.csv) · [未定点](stage1/results/unresolved.csv)
* [第一阶段复现与数据字典](stage1/README.md) · [配置](stage1/settings.yaml) · [测试](stage1/logs/tests.log)

17,041 个独立坐标中，1,517 个趋向平衡，8,088 个呈周期运动，7,339 个有混沌表现，97 个未定。样本间距有差异，数量比例不能当成区间长度。每条主轨迹从 (1,1,1) 重新开始。没有往返扫参或机器学习。

## 运行环境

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
