import subprocess,re
from design import *
from tables import generate
from PIL import Image

def test_typeset_tables():
    generate(check=True)

def test_pdf():
    d=ROOT/'report'
    assert not re.search(r'Warning|Overfull|Underfull|Missing character|^!',(d/'stage4.log').read_text(),re.M)
    pdf=d/'stage4.pdf'
    pages=subprocess.check_output(['pdftotext','-layout',pdf,'-'],text=True).strip().split('\f')
    assert len(pages)>=10 and min(map(len,pages))>300
    text=''.join(''.join(pages).split())
    for s in ['287041','286374','20333','107093','158948','667','1399','799','281','191','101','573','57099']:
        assert s in text
    for r in read('metrics').itertuples():
        if not r.subset.startswith('fold'):
            assert f'{r.correct}/{r.n}' in text
            assert f'{r.accuracy*100:.2f}' in text and f'{r.macro_f1:.4f}' in text
    for r in read('regression').itertuples():
        if not r.subset.startswith('fold'):
            assert f'{r.mae:.4f}' in text and f'{r.rmse:.4f}' in text
    assert '??' not in text
    fonts=subprocess.check_output(['pdffonts',pdf],text=True).splitlines()[2:]
    assert fonts and all(line.split()[-5]=='yes' for line in fonts)
    for n in ('split','classify','wrong','regression','errors','window','new'):
        with Image.open(ROOT/'figures'/(n+'.png')) as im:
            assert im.width>1600 and im.height>900
            im.verify()
        assert '{'+n+'}' in (d/'stage4.tex').read_text()

def test_report_examples():
    a=pd.read_csv(P,usecols=['step','measurement','transient','reviewed_label','lyapunov_max'])
    assert np.isfinite(a.lyapunov_max).all()
    assert a.dropna().groupby(['step','transient','measurement']).size().to_dict()=={
      (.005,160,480):238292,(.0025,400,960):46593,(.00125,800,1600):465,(.0025,1200,4800):1024}
    w=read('window')
    s=w[w.scheme=='spatial']
    assert len(s)==2522 and s[NAMES].eq(2).all().all()
    assert s[s.label==1].groupby('fold').size().to_dict()=={0:172,1:55,4:15}
    assert s[s.three].fold.eq(0).all()
    assert s[s.three].groupby('sigma').r.agg(['min','max','size']).values.tolist()==[
        [93.15,93.85,15],[96.55,97.25,15],[100,100.75,16],[103.6,104.4,17]]
    u=w[(w.scheme=='random')&w.three]
    assert u[u.wrong_rf][KEY].values.tolist()==[[10.25,104.4]]
    assert not u.wrong_nearest.any() and u.wrong_svm.all()
    d=read('diagnostics')
    for name,expected in [('spatial',[16,348.9]),('random',[15.5,328.4])]:
        h=d[d.scheme==name]
        for col in ('error_idw','error_reg'):
            assert h.loc[h[col].abs().idxmax(),KEY].tolist()==expected
    b=read('offgrid')
    bb=b[b.status.eq('verified')]
    np.testing.assert_allclose(bb.groupby('group').distance.median(),[.0125,.0075],atol=1.e-6)
    assert bb[bb.group=='window'].svm.eq(2).all()
    assert read('recheck').max_difference.eq(0).all()
