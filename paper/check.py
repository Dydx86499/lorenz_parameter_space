"""Read the delivered Word tables and compare to archived experiment rows."""
from inspect_template import *
import pandas as pd, numpy as np, subprocess
from pathlib import Path
def read(i,name,**kw):return pd.read_csv(f'../stage{i}/results/{name}.csv',low_memory=False,**kw)
out=zipfile.ZipFile('main.docx')
assert out.testzip() is None
for part in out.namelist():
    if part.endswith(('.xml','.rels')):e.fromstring(out.read(part))
for k in ['styles','numbering','fontTable','theme/theme1','settings']:assert out.read('word/'+k+'.xml')==z.read('word/'+k+'.xml')
doc=e.fromstring(out.read('word/document.xml'))
norm=lambda x:''.join(t.text or '' for t in x.iter('{*}t'))
def sizes(p):
    return [s.get('{'+D.nsmap['w']+'}val') for s in p.findall('./{*}r/{*}rPr/{*}sz')]
for k in ('pgSz','pgMar','cols','docGrid'):
    assert [a.attrib for a in doc.iter('{*}'+k)]==[a.attrib for a in D.iter('{*}'+k)]
body=doc.find('{*}body')
assert sizes(body[0])==['36'] and sizes(body[1])==['21','21']
assert set(sizes(body[4]))==set(sizes(body[5]))=={'18'}
for p in body.findall('{*}p'):
    st=p.find('{*}pPr/{*}pStyle')
    if st is not None and st.get('{'+D.nsmap['w']+'}val')=='3' and sizes(p):
        assert set(sizes(p))==({'15'} if re.match('图[0-9]+ ',norm(p)) else {'18'})
assert len(doc.findall('.//{*}drawing'))==11
assert len(doc.findall('.//{*}oMath'))>=18
assert all(k not in norm(body) for k in ['xxxx','布尔网络','张德辰','XXX','XGBoost','键入文字'])
print('Template geometry, grid, columns, font table, styles, headings and type sizes matched. Word math objects:',len(doc.findall('.//{*}oMath')))
tables=[[[norm(tc).replace('−','-') for tc in tr.findall('{*}tc')] for tr in t.findall('{*}tr')[1:]] for t in body.findall('{*}tbl')]
assert len(tables)==7
a=read(1,'reviewed')
b=read(3,'reviewed',usecols=['reviewed_label','below_hopf_chaos'])
assert len(a)==17041 and len(b)==287041
assert a.reviewed_label.fillna(3).value_counts().sort_index().tolist()==[1517,8088,7339,97]
assert b.reviewed_label.fillna(3).value_counts().sort_index().tolist()==[20333,107093,158948,667]
assert b.below_hopf_chaos.sum()==1024
u=read(3,'overlap',usecols=['raw_match','final_match'])
assert len(u)==7001 and u.raw_match.all() and (~u.final_match).sum()==5
q=read(1,'spectra')
np.testing.assert_allclose(q[(q['T']==2000)&(q['mode']=='base')][['r','l1','l2','l3']],np.array(tables[0],float),atol=.00005)
q=read(1,'initials').query("r==24.4").set_index('id').loc[[0,1,3,6]]
np.testing.assert_allclose(q.lyapunov_max,[float(x[1]) for x in tables[1]],atol=.00005)
for rng,lag,r,t in tables[2]:
    ends=list(map(float,rng.split('～')))
    g=a[a.r.between(ends[0],ends[-1])]
    assert g.reviewed_lag.eq(int(lag)).all()
    assert abs(g[g.r==float(r)].reviewed_period.item()-float(t))<=.00005
q=read(3,'peak_runs')
for s,*spans in tables[3]:
    for lag,rng in zip([3,4],spans):
        g=q[(q.sigma==float(s))&(q.lag==lag)].sort_values('n').iloc[-1]
        np.testing.assert_allclose([g.lo,g.hi],list(map(float,rng.split('～'))))
q=read(2,'metrics').set_index(['scheme','subset','model'])
for scheme,(_,score,f1,f2) in zip(['random','block1','block2','block5'],tables[4]):
    assert score==f"{100*q.loc[scheme,'all','rf'].accuracy:.2f}%"
    assert int(f1)==q.loc[scheme,'window','rf'].found and int(f2)==q.loc[scheme,'window','svm'].found
q=read(4,'metrics').set_index(['scheme','subset','model'])
for m,row,win in zip(['nearest','rf','svm'],tables[5],tables[6]):
    for i,s in enumerate(['random','spatial'],1):
        assert row[i]==f"{q.loc[s,'all',m].accuracy*100:.2f}%"
        assert int(win[i])==q.loc[s,'zoom',m].found
    assert int(row[3])==q.loc['spatial','all',m].found
    assert win[3]==f"{q.loc['spatial','zoom',m].accuracy*100:.2f}%"
    assert q.loc['spatial','zoom',m].missed==242 and q.loc['spatial','three',m].missed==63
print('All 7 tables checked against source rows. Counts, overlapping coordinates and local misses verified.')
text=subprocess.check_output(['pdftotext','-layout','archive/word/main.pdf','-'],text=True)
pages=text.strip().split('\f')
assert len(pages)==10
for i,g in enumerate(pages,1):
    t=''.join(g.split())
    assert '2026年动力系统课程论文' in t and t.endswith(str(i)) and '�' not in t and '□' not in t
assert '参考文献' in pages[-1] and '结束语' in pages[-1]
assert all(x in text for x in ['287041','286374','16944','90.40%','88.94%','3.625','10.033','1.5807'])
fonts=subprocess.check_output(['pdffonts','archive/word/main.pdf'],text=True).splitlines()[2:]
assert all(i.split()[-5]=='yes' for i in fonts)
print('10 PDF pages, continuous page numbers, all fonts embedded. References and conclusion on page 10.')
from math_layout import M,W,canonical,blocks,TOKENS,ismath
def math_string(el):
    """Read back equations from their Word structures, including signs and scripts."""
    tag=e.QName(el).localname
    if tag=='r':return el.findtext(M+'t')
    inner=lambda key:math_string(el.find(M+key))
    attr=lambda key:el.find(M+tag+'Pr/'+M+key).get(M+'val')
    if tag=='d':
        return attr('begChr')+inner('e')+attr('endChr')
    if tag=='acc':return inner('e')+attr('chr')
    if tag=='rad':return '√('+inner('e')+')'
    if tag=='f':return '{'+inner('num')+'|'+inner('den')+'}'
    if tag in ('sSub','sSup','sSubSup'):
        return inner('e')+''.join(op+'['+inner(k)+']' for k,op in [('sub','_'),('sup','^')] if el.find(M+k) is not None)
    if tag=='nary':return attr('chr')+'_['+inner('sub')+']'+inner('e')
    return ''.join(math_string(k) for k in el if not k.tag.endswith('Pr'))
def compact(s):
    return ''.join(canonical(s).replace('√r','√(r)').split())
def read_equation(m):
    rows=m.findall('.//'+M+'mr')
    if not rows:return [compact(math_string(m))]
    return [compact(math_string(row)) for row in rows]
lines=Path('paper.txt').read_text().splitlines()[3:]
expected=[[compact(s) for s in group] for group in blocks(lines) if isinstance(group,list)]
displayed=doc.findall('.//'+M+'oMathPara/'+M+'oMath')
assert [read_equation(m) for m in displayed]==expected
inline=doc.findall('.//'+W+'p/'+M+'oMath')
expected_inline=[compact(t) for line in lines if not line.startswith(('#','%','~','@','=')) for t in TOKENS.split(line) if ismath(t)]
assert [compact(math_string(m)) for m in inline]==expected_inline
assert all(r.find(W+'rPr/'+W+'sz').get(W+'val')=='18' and
           r.find(W+'rPr/'+W+'rFonts').get(W+'ascii')=='Cambria Math' for r in doc.iter(M+'r'))
assert [len(mat.findall(M+'mr')) for mat in doc.iter(M+'m')]==[3,3,3,2]
assert [d.find(M+'dPr/'+M+'begChr').get(M+'val') for d in doc.iter(M+'d') if d.find('.//'+M+'m') is not None]==['{','{']
assert all(m.getparent().find(M+'oMathParaPr/'+M+'jc').get(M+'val')=='center' for m in displayed)
assert not any(s in text for s in ['¿','alignl','alignr','\u0338'])
assert all(s in text for s in ['≠','∑','√','∂','Δ','‖','≤','≥','±','≈'])
print(f'Word equations matched the manuscript: {len(displayed)} displays and {len(inline)} inline expressions. PDF math symbols checked.')
