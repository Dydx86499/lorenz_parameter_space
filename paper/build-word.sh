#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH=/home/vlm/anaconda3/bin:$PATH PYTHONDONTWRITEBYTECODE=1 HOME=$PWD/cache MPLCONFIGDIR=$PWD/../.mpl
mkdir -p cache figures
if [[ ! -e figures/plane.png || ${1:-} == --figures ]]; then python figures.py; fi
python build.py
python preview_math.py
bash render.sh cache/preview.docx
mkdir -p archive/word
mv cache/preview.pdf archive/word/main.pdf
pdfinfo archive/word/main.pdf |grep Pages
pdftotext -layout archive/word/main.pdf cache/text
pdftotext -bbox-layout archive/word/main.pdf cache/boxes.html
