"""Run in stage1. Only the reference inventory needs access to the old project."""
from hashlib import file_digest
from pathlib import Path

def record(path,files):
    with path.open('w',encoding='utf-8') as out:
        for f in sorted(set(files)):
            if not f.is_file():continue
            with f.open('rb') as src:
                print(file_digest(src,'sha256').hexdigest(),f,sep='  ',file=out)

old=Path('../../lorenz_parameter_space_v2')
book=Path('../../非线性动力学与混沌_330-378.pdf')
if book.exists() and old.exists():
    sources=[book,old/'README.md',old/'settings.yaml',old/'report/stage1.tex',old/'paper/main.pdf']
    for folder in [old,old/'src',old/'tests']:
        sources.extend(folder.glob('*.py'))
    record(Path('logs/references.sha256'),sources)
files=[Path('../README.md'),Path('../requirements.txt'),Path('../prompt.md'),Path('README.md'),Path('settings.yaml')]
for pattern in ['../src/*.py','*.py','*.sh','tests/*.py','report/*.tex','report/stage1.pdf',
                'report/stage1.log','results/*','figures/*.png','logs/*']:
    files.extend(Path('..').glob('src/*.py') if pattern.startswith('..') else Path('.').glob(pattern))
record(Path('manifest.sha256'),files)
