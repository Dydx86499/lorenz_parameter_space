set -eu
source env.sh
cd report
for i in 1 2; do
  (date -Is; echo 'xelatex -interaction=nonstopmode -halt-on-error stage2.tex'; /usr/bin/time -v xelatex -interaction=nonstopmode -halt-on-error stage2.tex) >"../logs/compile$i.log" 2>&1
done
pdfinfo stage2.pdf > ../logs/pdfinfo.txt
pdffonts stage2.pdf > ../logs/fonts.txt
