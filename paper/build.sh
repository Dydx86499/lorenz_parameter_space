#!/usr/bin/env bash
# Rebuild the current LaTeX paper. The original Word workflow lives in build-word.sh.
set -euo pipefail
cd "$(dirname "$0")"
if [[ "${1:-}" == --figures ]]; then
    PYTHONDONTWRITEBYTECODE=1 python3 figures.py
fi
mkdir -p cache
work=$(mktemp -d cache/xelatex.XXXXXXXX)
export MKTEXTFM=0
for pass in 1 2 3; do
    if ! xelatex -no-shell-escape -interaction=nonstopmode -halt-on-error \
        -file-line-error -output-directory="$work" main.tex > "$work/run.log" 2>&1; then
        tail -40 "$work/run.log" >&2
        exit 1
    fi
    if [[ $pass -ge 2 ]] && ! grep -Eq 'Rerun to get|Label\(s\) may have changed' "$work/main.log"; then
        break
    fi
done
if grep -E 'undefined (references|citations)|Missing character|Overfull \\[hv]box|Rerun to get|Label\(s\) may have changed' "$work/main.log"; then
    echo "请检查 $work/main.log，未替换原 PDF。" >&2
    exit 1
fi
cp "$work/main.log" cache/xelatex.log
mv "$work/main.pdf" main.pdf
rm -rf -- "$work"
if command -v pdfinfo >/dev/null; then pdfinfo main.pdf | grep -E 'Pages:|Page size:'; fi
