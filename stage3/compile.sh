set -eu
source env.sh
cd report
for i in 1 2; do
  (date -Is; echo 'xelatex -interaction=nonstopmode -halt-on-error stage3.tex'; /usr/bin/time -v xelatex -interaction=nonstopmode -halt-on-error stage3.tex) >"../logs/compile$i.log" 2>&1
done
pdfinfo stage3.pdf > ../logs/pdfinfo.txt
pdffonts stage3.pdf > ../logs/fonts.txt
