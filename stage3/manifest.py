"""Rebuild after all commands have closed their logs."""
from hashlib import file_digest
from pathlib import Path

paths={Path(p) for p in ('../README.md','../prompt.md','../requirements.txt',
                         '../stage1/results/reviewed.csv','README.md','requirements.txt',
                         'settings.yaml','report/stage3.pdf','report/stage3.log')}
paths.update(Path('../src').glob('*.py'))
for pattern in ('*.py','*.sh','tests/*.py','report/*.tex','figures/*.png',
                'results/*.npz','results/*.csv','logs/*'):
    paths.update(p for p in Path('.').glob(pattern) if p.is_file())
lines=[]
for p in sorted(paths):
    with p.open('rb') as f:
        lines.append(f"{file_digest(f,'sha256').hexdigest()}  {p}\n")
Path('manifest.sha256').write_text(''.join(lines))
print(len(lines),'files')
