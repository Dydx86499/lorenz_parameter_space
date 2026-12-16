#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH=/home/vlm/anaconda3/bin:$PATH PYTHONDONTWRITEBYTECODE=1 HOME=$PWD/cache MPLCONFIGDIR=$PWD/../.mpl
mkdir -p cache figures
if [[ ! -e figures/plane.png || ${1:-} == --figures ]]; then python figures.py; fi
python build.py
python preview_math.py
bash render.sh cache/preview.docx
mv cache/preview.pdf main.pdf
pdfinfo main.pdf |grep Pages
pdftotext -layout main.pdf cache/text
pdftotext -bbox-layout main.pdf cache/boxes.html
