set -eu
source env.sh
cd report
for i in 1 2; do
  (date -Is; echo 'xelatex -interaction=nonstopmode -halt-on-error stage1.tex'; /usr/bin/time -v xelatex -interaction=nonstopmode -halt-on-error stage1.tex) >"../logs/compile$i.log" 2>&1
done
pdfinfo stage1.pdf > ../logs/pdfinfo.txt
pdffonts stage1.pdf > ../logs/fonts.txt
