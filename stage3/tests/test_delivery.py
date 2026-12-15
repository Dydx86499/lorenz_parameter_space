import re, subprocess
from stage3.sweep import ROOT

def test_pdf():
    d=ROOT/'report'
    assert not re.search(r'Warning|Overfull|Underfull|Missing character|^!',(d/'stage3.log').read_text(),re.M)
    pdf=d/'stage3.pdf'
    pages=subprocess.check_output(['pdftotext','-layout',pdf,'-'],text=True).strip().split('\f')
    assert len(pages)==15 and min(map(len,pages))>400
    text=''.join(''.join(pages).split())
    for s in ['287041','337177','20333','107093','158948','667','24.69995','214.70','215.40','8.79128','3.70650']:
        assert s in text
    assert '??' not in text
    fonts=subprocess.check_output(['pdffonts',pdf],text=True).splitlines()[2:]
    assert fonts and all(line.split()[-5]=='yes' for line in fonts)
    for n in ('map','exponent','onset','columns','windows','cuts'):
        assert (ROOT/'figures'/(n+'.png')).stat().st_size>10000
