"""Populate the supplied DOCX template without rebuilding its styles or page geometry."""
from inspect_template import *
from pathlib import Path
from copy import deepcopy as cp
from PIL import Image
import itertools
W='{'+D.nsmap['w']+'}'
M='{'+D.nsmap['m']+'}'
R='{'+D.nsmap['r']+'}'
B=D.find(W+'body')
for p in P:B.remove(p)
def put(parent,tag,**kw):
    x=e.SubElement(parent,W+tag)
    for k,v in kw.items():x.set(W+k,str(v))
    return x
def simple(i):
    p=cp(P[i])
    for c in list(p):
        if c.tag!=W+'pPr':p.remove(c)
    for k in list(p.attrib):
        if k.endswith('Id'):del p.attrib[k]
    return p
def prop(p,tag,*keys,**kw):
    t=p.find(W+'pPr')
    prev=t.find(W+tag)
    if prev is not None:t.remove(prev)
    s=put(t,tag,**kw)
    t.remove(s)
    index=next((j for j,c in enumerate(t) if e.QName(c).localname not in keys),len(t))
    t.insert(index,s)
def keep(p):prop(p,'keepNext','pStyle')
def run(p,i,text,j=0,vert='',ital=False):
    x=cp(P[i].findall(W+'r')[j])
    r=x.find(W+'rPr')
    if vert:put(r,'vertAlign',val=vert)
    if ital:put(r,'i')
    t=x.find(W+'t')
    t.text=text;t.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
    p.append(x)
def content(p,s,i=8):
    for seg in re.split(r'(\[\d+\]|[_^]\{[^}]+\})',s):
        if not seg:continue
        if re.fullmatch(r'\[\d+\]',seg):run(p,i,seg,0,'superscript')
        elif seg.startswith(('_{','^{')):run(p,i,seg[2:-1],0,'subscript' if seg[0]=='_' else 'superscript')
        else:run(p,i,seg)
def plain(i,s):
    p=simple(i);run(p,i,s);B.append(p);return p
def equation(s):
    p=simple(8)
    prop(p,'ind','pStyle',firstLine='0')
    prop(p,'jc','pStyle','ind',val='center')
    m=e.SubElement(p,M+'oMath')
    def mr(par,t):
        if not t:return
        r=e.SubElement(par,M+'r')
        if t in ('max','min','ln','Re'):
            e.SubElement(e.SubElement(r,M+'rPr'),M+'sty').set(M+'val','p')
        rp=put(r,'rPr');put(rp,'rFonts',ascii='Cambria Math',hAnsi='Cambria Math')
        put(rp,'sz',val=18)
        el=e.SubElement(r,M+'t');el.text=t
    def parse(par,t):
        for part in re.split(r'(\{[^{}]+\|[^{}]+\}|.[_^]\[[^\]]+\]|\b(?:ln|Re)\b)',t):
            if not part:continue
            if part.startswith('{'):
                f=e.SubElement(par,M+'f')
                for side,sub in zip(['num','den'],part[1:-1].split('|')):parse(e.SubElement(f,M+side),sub)
            elif len(part)>=5 and part[1:3] in ('^[','_['):
                tag='Sup' if part[1]=='^' else 'Sub'
                x=e.SubElement(par,M+'s'+tag)
                mr(e.SubElement(x,M+'e'),part[0]);mr(e.SubElement(x,M+tag.lower()),part[3:-1])
            else:mr(par,part)
    if '√' in s:
        pre,suffix=s.split('√')
        parse(m,pre)
        radical=e.SubElement(m,M+'rad')
        e.SubElement(e.SubElement(radical,M+'radPr'),M+'degHide').set(M+'val','1')
        e.SubElement(radical,M+'deg')
        parse(e.SubElement(radical,M+'e'),suffix[1:-2])
        mr(m,suffix[-1])
    else:parse(m,s)
    B.append(p)
rels=e.fromstring(z.read('word/_rels/document.xml.rels'))
for r in list(rels):
    if r.get('Type').endswith('/image'):rels.remove(r)
pics={}
def figure(name,caption,width='181'):
    n=len(pics)+1;rid='rId'+str(40+n);path=Path('figures')/(name+'.png')
    pics['word/media/'+path.name]=path.read_bytes()
    e.SubElement(rels,rels[0].tag,Id=rid,Type=R[1:-1]+'/image',Target='media/'+path.name)
    p=cp(P[28])
    prop(p,'ind','pStyle','spacing',firstLine=0,left=0)
    keep(p);prop(p,'keepLines','pStyle','keepNext')
    cx=int(float(width)*12700)
    a,b=Image.open(path).size;cy=round(cx*b/a)
    for el in p.iter():
        if 'cx' in el.attrib:el.set('cx',str(cx));el.set('cy',str(cy))
        if R+'embed' in el.attrib:el.set(R+'embed',rid)
        if 'id' in el.attrib:
            el.set('id',str(n));el.set('name','图'+str(n));el.set('descr',caption)
    B.append(p)
    label=plain(83,'图'+str(n)+' '+caption)
    prop(label,'keepLines','pStyle')
nt=0
def table(title,widths,*rows):
    global nt
    nt+=1
    keep(plain(16,f'表{nt} '+title))
    x=cp(P[32])
    for tr in x.findall(W+'tr'):x.remove(tr)
    widths=[int(i) for i in widths.split()]
    assert sum(widths)<=3799
    x.find('.//'+W+'tblW').set(W+'w',str(sum(widths)))
    g=x.find(W+'tblGrid');g.clear()
    for w in widths:put(g,'gridCol',w=w)
    for j,row in enumerate(rows):
        tr=put(x,'tr')
        vals=row.split('/')
        assert len(vals)==len(widths)
        for w,value in zip(widths,vals):
            tc=cp(P[32][2 if j==0 else -1 if j==len(rows)-1 else 4][0])
            tc.find('.//'+W+'tcW').set(W+'w',str(w))
            tc.find('.//'+W+'t').text=value
            if j<len(rows)-1:keep(tc.find(W+'p'))
            tr.append(tc)
    B.append(x)
def bytesxml(d):return e.tostring(d,encoding='UTF-8',xml_declaration=True,standalone=True)
src=Path('paper.txt').read_text().splitlines()
title,abstract,kw=src[:3]
plain(0,title)
p=cp(P[1]);p.find('.//'+W+'t').text='学号：　　　　　　姓名：　　　　';B.append(p)
B.extend([cp(P[2]),cp(P[3])])
for i,s in [(4,abstract),(5,kw)]:
    p=cp(P[i])
    for r in p.findall(W+'r')[2:]:p.remove(r)
    p.findall(W+'r')[1].find(W+'t').text=s
    B.append(p)
single=cp(P[6])
sec=single.find('.//'+W+'sectPr')
even=cp(sec.findall(W+'footerReference')[-1])
even.set(W+'type','even')
sec.insert(5,even)
B.append(single)
refn=0
for line in src[3:]:
    s=line.strip()
    if not s:continue
    if s.startswith('# '): keep(plain(7,s[2:]))
    elif s.startswith('## '):keep(plain(24,s[3:]))
    elif s.startswith('='):equation(s[1:])
    elif s.startswith('@'):figure(*s[1:].split('|'))
    elif s.startswith('%'):table(*s[1:].split('|'))
    elif s=='结束语':keep(plain(87,s))
    elif s=='参考文献':keep(plain(90,s))
    elif s.startswith('~'):
        refn+=1;p=simple(92);run(p,92,'['+str(refn)+'] ');run(p,93 if '斯托加茨' in s else 92,s[1:],2)
        prop(p,'keepLines','pStyle')
        if refn<4:keep(p)
        B.append(p)
    elif s in ('COL','PAGE'):
        put(put(B[-1],'r'),'br',type='column' if s=='COL' else 'page')
    else:
        p=simple(8)
        if s.startswith(('以新点 (10.025','SVM 的惩罚','为何在很强','再增大 r','假设图8','后两行的指数','图3中，每个')):prop(p,'keepLines','pStyle')
        content(p,s);B.append(p)
for i,t in [(102,'联系电话：　　　　　　　　　'),(103,'邮        箱：　　　　　　　　　')]:plain(i,t)
B.append(cp(P[-1]))
changes={'word/document.xml':bytesxml(D),'word/_rels/document.xml.rels':bytesxml(rels)}
for n in ('header1','header2','header3'):
    h=xml(n)
    for t in h.iter(W+'t'):
        if t.text=='4':t.text='6'
    changes['word/'+n+'.xml']=bytesxml(h)
for n in ('footer1','footer2'):
    f=xml(n)
    for par in list(f)[1:]:f.remove(par)
    p=f[0]
    for el in list(p):
        if el.tag!=W+'pPr':p.remove(el)
    put(p.find(W+'pPr'),'jc',val='center')
    put(put(p,'r'),'fldChar',fldCharType='begin')
    put(put(p,'r'),'instrText').text=' PAGE '
    put(put(p,'r'),'fldChar',fldCharType='separate')
    run(p,92,'1',2)
    put(put(p,'r'),'fldChar',fldCharType='end')
    changes['word/'+n+'.xml']=bytesxml(f)
core=e.fromstring(z.read('docProps/core.xml'))
for t in list(core):core.remove(t)
e.SubElement(core,'{'+core.nsmap['dc']+'}title').text=title
changes['docProps/core.xml']=bytesxml(core)
for fn in ('docProps/app.xml','docProps/custom.xml'):
    root=e.fromstring(z.read(fn))
    for t in list(root):root.remove(t)
    changes[fn]=bytesxml(root)
with zipfile.ZipFile('main.docx','w',compression=zipfile.ZIP_DEFLATED) as out:
    for n in z.namelist():
        if not n.endswith('/') and not n.startswith('word/media/'):out.writestr(n,changes.get(n,z.read(n)))
    for n,val in pics.items():out.writestr(n,val)
print('DOCX:',len(pics),'figures',nt,'tables',refn,'references',len(B),'objects')
