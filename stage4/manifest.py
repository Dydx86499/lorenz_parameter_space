"""Rebuild after all commands have closed their logs."""
from hashlib import file_digest
from pathlib import Path

paths={Path(p) for p in ('../README.md','../prompt.md','../requirements.txt',
                         '../stage3/results/reviewed.csv','README.md','requirements.txt',
                         'settings.yaml','report/stage4.pdf','report/stage4.log')}
paths.update(Path('../src').glob('*.py'))
paths.update(Path('../stage3')/p for p in ('__init__.py','sweep.py','fast.py','settings.yaml'))
for pattern in ('*.py','*.sh','tests/*.py','report/*.tex','figures/*.png',
                'models/*','results/*.csv','logs/*'):
    paths.update(p for p in Path('.').glob(pattern) if p.is_file())
lines=[]
for p in sorted(paths):
    with p.open('rb') as f:
        lines.append(f"{file_digest(f,'sha256').hexdigest()}  {p}\n")
Path('manifest.sha256').write_text(''.join(lines))
print(len(lines),'files')
