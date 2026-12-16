"""Check the published LaTeX paper against V3 result files, without fitting any models."""
import csv
from collections import Counter
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parent
tex = (root / 'main.tex').read_text(encoding='utf-8')
pdf = root / 'main.pdf'

def rows(stage, name):
    path = root.parent / f'stage{stage}' / 'results' / (name + '.csv')
    with path.open(encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f)

def command(*args):
    return subprocess.check_output(args, text=True)

def table(key):
    body = tex.split(r'\begin{datatable}{' + key + '}', 1)[1]
    data = body.split(r'\end{datatable}', 1)[0].split(r'\midrule', 1)[1]
    return [[x.strip().replace('$', '').replace(r'\%', '%') for x in row.split('&')]
            for row in data.split(r'\\') if row.strip()]

def ratio(row):
    return f"{100 * float(row['accuracy']):.2f}%"

def index(stage, name):
    return {(r['scheme'], r['subset'], r['model']): r for r in rows(stage, name)}

def classes(label):
    return 3 if not label else int(float(label))

def endpoints(value):
    ends = list(map(float, value.split('～')))
    return ends[0], ends[-1]

scan = {float(r['r']): r for r in rows(1, 'reviewed')}
assert len(scan) == 17041
assert Counter(classes(r['reviewed_label']) for r in scan.values()) == dict(enumerate([1517,8088,7339,97]))
assert Counter(classes(scan[i/20]['reviewed_label']) for i in range(7001)) == dict(enumerate([475,3236,3276,14]))
assert [classes(scan[i]['reviewed_label']) for i in (99,100,101)] == [2,1,2]
spectrum = [r for r in rows(1, 'spectra') if r['mode']=='base' and float(r['T'])==2000]
assert max(float(r['error']) for r in spectrum) < 2e-10
assert table('qr') == [[f"{float(r['r']):g}"] + [f"{float(r[k]):.4f}" for k in ('l1','l2','l3')] for r in spectrum]
initial = {int(r['id']): r for r in rows(1, 'initials') if float(r['r'])==24.4}
assert [r[1] for r in table('initial')] == [f"{float(initial[i]['lyapunov_max']):.4f}" for i in [0,1,3,6]]
assert len(table('doubling')) == 5
for span, count, lag, sample, period in table('doubling'):
    lo, hi = endpoints(span)
    segment = [r for x,r in scan.items() if lo <= x <= hi]
    assert len(segment) == int(count)
    assert all(classes(r['reviewed_label'])==1 and float(r['reviewed_lag'])==int(lag) for r in segment)
    assert f"{float(scan[float(sample)]['reviewed_period']):.4f}" == period
print('表 1–3 已与指数谱、初值实验和单参数复核结果核对，窗口共 1270 个周期点。')

counts = Counter()
below = 0
for r in rows(3,'reviewed'):
    counts[classes(r['reviewed_label'])] += 1
    below += (r['below_hopf_chaos']=='True')
assert counts == dict(enumerate([20333,107093,158948,667])) and below==1024
common = list(rows(3,'overlap'))
assert len(common)==7001 and all(r['raw_match']=='True' for r in common)
assert sum(r['final_match']=='False' for r in common)==5
runs = list(rows(3,'peak_runs'))
for sigma, three, four in table('bands'):
    for lag, span in [(3,three),(4,four)]:
        run = max((r for r in runs if r['lag'] and float(r['sigma'])==float(sigma) and float(r['lag'])==lag), key=lambda r:int(r['n']))
        assert endpoints(span)==(float(run['lo']),float(run['hi']))
print('表 4 已与周期段核对。双参数共 287041 点，公共坐标 7001 个。')

m, reg = index(2,'metrics'), index(2,'regression')
schemes = ['random','block1','block2','block5']
for scheme, (_,score,a,b,mae) in zip(schemes, table('one'), strict=True):
    assert score == ratio(m[scheme,'all','rf'])
    assert [a,b] == [m[scheme,'window',model]['found'] for model in ('rf','svm')]
    assert mae == f"{float(reg[scheme,'all','reg']['mae']):.4f}"
assert ratio(m['block2','base','rf'])=='96.41%'
assert m['block2','all','rf']['correct']=='15043'
assert [m[k,'all','rf']['correct'] for k in ['regular','local']]==['697','79']
print('表 5 已与单参数测试和回归误差核对。已检查原网格子集和两组独立测试点。')

m = index(4,'metrics')
for model, whole, local, fresh in zip(('nearest','rf','svm'), table('two'), table('local'), table('fresh'), strict=True):
    block = m['spatial','all',model]
    assert whole[1:]==[ratio(m['random','all',model]),ratio(block),block['found'],block['false_alarm']]
    assert local[1:]==[m['random','zoom',model]['found'],m['spatial','zoom',model]['found'],ratio(m['spatial','zoom',model])]
    assert fresh[1:]==[m[k,'all',model][field] for k in ('global','window') for field in ('correct','found')]
edge = m['spatial','edge','svm']
assert (edge['found'],edge['periods'])==('8056','22697')
print('表 6–8 已与双参数全域、窗口和独立新点的分类结果核对。')

text = command('pdftotext','-layout',str(pdf),'-')
pages = text.rstrip().split('\f')
assert len(pages)==10 and all(page.strip().splitlines()[-1].strip()==str(i) for i,page in enumerate(pages,1))
assert '结束语' in pages[-1] and '参考文献' in pages[-1]
assert all(x not in text for x in ['??','�','预报'])
assert tex.count(r'\bibitem{')==7 and tex.count(r'\begin{datatable}')==8
assert all((root/'figures'/f'{name}.png').is_file() for name in re.findall(r'^\\fig(?:\[.*?\])?\{(\w+)\}',tex,re.M))
assert sum(row.split()[2]=='image' for row in command('pdfimages','-list',str(pdf)).splitlines()[2:])==11
fonts = command('pdffonts',str(pdf)).splitlines()[2:]
assert fonts and all(f.split()[-5]=='yes' for f in fonts)
print('PDF 共 10 页，页码连续。已检查 11 幅图、8 张表、7 条文献及字体嵌入。')
