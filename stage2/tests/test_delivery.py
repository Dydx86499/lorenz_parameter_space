"""Check the published pages against saved numerical evidence."""
import re
import subprocess
from design import ROOT, SRC, read, source, pd, np

def test_delivery_counts():
    pd.testing.assert_frame_equal(read('selection'),source())
    u=pd.read_csv(SRC,usecols=['step','measurement','transient','reviewed_label'])
    assert u.dropna().groupby(['step','transient','measurement']).size().to_dict()=={
        (.005,160,480):16889,(.0025,400,960):52,(.00125,800,1600):3}
    a=read('oof').query("scheme=='block2'")
    assert a.loc[(a.reg-a.exponent).abs().idxmax(),'r']==190.8
    assert (a.query("210<=r<=215").rf==2).all()
    assert a.query("210<=r<=215").label.eq(1).sum()==73
    b=read('fresh')
    assert b.groupby(['scheme','label']).size().to_dict()=={
        ('local',1):28,('local',2):51,('regular',0):48,('regular',1):325,('regular',2):327}
    g=b.query("status=='verified'")
    assert g[g.label!=g.rf].r.tolist()==[52.2475,206.2475,210.7475]
    assert g.rf.equals(g.nearest)
    np.testing.assert_allclose((b.r-b.closest_r).abs().groupby(b.scheme).median(),[.0005,.0025])
    assert len(g.query("scheme=='local' and 99.525<=r<=100.794"))==25

def test_compiled_report():
    folder=ROOT/'report'
    pdf=folder/'stage2.pdf'
    log=(folder/'stage2.log').read_text()
    assert not re.search(r'Warning|Overfull|Underfull|Missing character|^!',log,re.M)
    pages=subprocess.check_output(['pdftotext','-layout',pdf,'-'],text=True).strip().split('\f')
    assert len(pages)==17 and min(map(len,pages))>400
    compact=''.join(''.join(pages).split())
    for literal in ['只知道参数，能找到周期窗口吗','16829/16944','15043/16944',
                    '99.525','100.794','0.2383','0.2168','697/700','76/79','99.5225','0.790989']:
        assert literal in compact
    assert '??' not in compact
    fonts=subprocess.check_output(['pdffonts',pdf],text=True).splitlines()[2:]
    assert fonts and all(line.split()[-5]=='yes' for line in fonts)
    text=(folder/'stage2.tex').read_text()
    for img in ['window','groups','misses','bands','regression','fresh']:
        assert '{'+img+'}' in text and (ROOT/'figures'/(img+'.png')).stat().st_size>10000
    for path in re.findall(r'\\file\{((?:results/|\.\./stage1/)[^}]+)\}',text):
        assert (ROOT/path).is_file()
