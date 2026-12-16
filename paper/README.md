# 洛伦兹系统参数空间中的周期窗口与运动预测

[10 页论文](main.pdf) · [LaTeX 主文件](main.tex) · [可独立编译的源码包](latex-source.zip) · [核验记录](checks.log)

当前论文以 main.tex 为准，沿用四阶段实验的数据和判据。结构参考张德辰的 2023 年动力系统大作业，从引言和平衡点理论出发，接着分析数值实验、单参数和双参数预测，最后讨论局限与改进方向。

## 填写信息与编译

在 main.tex 开头的 StudentID、StudentName、PhoneNumber、EmailAddress 四个命令的末尾花括号中填写学号、姓名、联系电话和邮箱。邮箱中的下划线需写作 `\_`。预留栏目前为空。

使用 XeLaTeX 连续编译两次，或在本目录运行以下命令。首次编译的交叉引用会在后续编译中更新。

~~~bash
bash build.sh
~~~

源码包中含 main.tex、figures 下的 11 幅 PNG 图和编译脚本。上传到 Overleaf 后选择 XeLaTeX 编译器，主文件选 main.tex。文献已写在主文件末尾。独立编译不需要实验数据、Word 或 Python。

本机使用 TeX Live 2023，需安装中文排版、常用 LaTeX 宏包及相关字体。课程模板采用 A4 纸，左右边距 90 磅、上下边距 72 磅、双栏间距 35.4 磅。标题 18 磅，作者、单位和一级标题 10.5 磅，正文 9 磅、行距 18 磅，图表题 7.5 磅，表内 6.5 磅。正文按模板保留中文摘要和关键词，页脚使用连续页码。

源文件优先使用宋体、黑体、仿宋、Times New Roman 和 Cambria Math。本机缺少对应的 Windows 字体，随附 PDF 使用同字号的 Fandol 字体、TeX Gyre Termes 和 STIX Two Math。更换字体或填写资料后，换行和页数可能略有变化。

## 实验数据与核验

- 第 3 节前半部分使用第一阶段的复核表、指数谱、初值对照、暂态及峰值序列，对应图 1 至图 6、表 1 至表 3。
- 第 3 节后半部分使用第三阶段的参数平面、周期带和精细截线，对应图 7、图 8 和表 4。额外截线只用于核验分辨率。
- 第 4 节使用第二阶段的单参数测试与回归结果，对应图 9 和表 5。第四阶段的整块测试、近边界误判与独立新点对应图 10、图 11 和表 6 至表 8。

如需在完整 V3 仓库中复核表格和交付版 PDF，使用 Python 3.10 以上版本及 Poppler 命令行工具，在本目录执行下列命令。

~~~bash
python3 check_latex.py
sha256sum -c manifest.sha256
~~~

核验采用交付时的 10 页版式。需要从四阶段结果重新绘制图片时，可在装有 NumPy、pandas、Matplotlib 和中文字体的环境中运行 bash build.sh --figures。该选项会覆盖本目录的图件和 PDF。

## 早期 Word 稿

[原 Word 文档](main.docx) 和 [原 PDF 预览](archive/word/main.pdf) 保留供对照。paper.txt 与 build.py、check.py 用于早期 Word 稿。build-word.sh 仅供在原服务器重建旧稿，运行时会覆盖 main.docx 和旧版预览。编辑当前论文只需修改 main.tex。
