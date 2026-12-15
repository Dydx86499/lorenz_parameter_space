"""Native Office Math for the paper's display and inline notation."""
import re
from lxml import etree as etree
M='{http://schemas.openxmlformats.org/officeDocument/2006/math}'
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
FONT='Cambria Math'
TOKENS=re.compile(r'([a-zA-Z0-9σλεΔγ′ż\u0307₀₁₂₃₊₋{}\[\]^_.,+±×−√(＝＋≤≥≈≠＜＞)/]+)')
def ismath(s):
    return TOKENS.fullmatch(s) and s not in ('Lorenz','QR','SVM','DOP853') and re.search(r'[a-zA-ZσλεΔγż^]',s)
def canonical(s):
    s=s.translate(str.maketrans('＝＋＜＞','=+<>')).replace('ẋ','ẋ').replace('ẏ','ẏ').replace('ż','ż')
    s=re.sub(r'([_^])\{(.*?)\}',r'\1[\2]',s)
    for n,c in enumerate('₀₁₂₃₊₋'):
        s=s.replace(c,'_['+'0123+−'[n]+']')
    return s
def node(p,tag,v=None):
    r=etree.Element(M+tag)
    if p is not None:p.append(r)
    if v is not None:r.set(M+'val',str(v))
    return r

def run_properties(r,sz=18):
    pr=etree.SubElement(r,W+'rPr')
    f=etree.SubElement(pr,W+'rFonts')
    for k in ('ascii','hAnsi'):f.set(W+k,FONT)
    etree.SubElement(pr,W+'sz').set(W+'val',str(sz))
    return pr

def obj(tag,**props):
    el=node(None,tag)
    pr=node(el,tag+'Pr')
    for k,v in props.items():node(pr,k,v)
    run_properties(node(pr,'ctrlPr'))
    return el

def glyph(t,italic=False,normal=False):
    r=node(None,'r')
    if normal:node(node(r,'rPr'),'nor')
    else:node(node(r,'rPr'),'sty','i' if italic else 'p')
    run_properties(r)
    x=node(r,'t')
    x.text=t
    if t.strip()!=t:x.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
    return r

def delimit(a,b):
    return obj('d',begChr=a,endChr=b,grow=1)

class Expression:
    def __init__(self,text):
        self.text=canonical(text)
        self.i=0
    @property
    def here(self): return self.text[self.i:self.i+1]
    def take(self):
        c=self.text[self.i]
        self.i+=1
        return c
    def sequence(self,p,end=''):
        while self.here!=end:
            assert self.here,(self.text,end)
            a=self.atom()
            scripts={}
            while self.here in ('_','^'):
                key='sub' if self.take()=='_' else 'sup'
                assert self.take()=='['
                scripts[key]=node(None,key)
                self.sequence(scripts[key],']')
            if scripts:
                tag='s'+''.join(k.capitalize() for k in ('sub','sup') if k in scripts)
                wrapper=obj(tag)
                node(wrapper,'e').append(a)
                for k in ('sub','sup'):
                    if k in scripts:wrapper.append(scripts[k])
                a=wrapper
            p.append(a)
        if end:self.i+=1
    def atom(self):
        c=self.take()
        if c=='{':
            f=obj('f',type='bar')
            self.sequence(node(f,'num'),'|')
            self.sequence(node(f,'den'),'}')
            return f
        if c in ('(','[','‖'):
            end={'(':')','[':']','‖':'‖'}[c]
            el=delimit(c,end)
            self.sequence(node(el,'e'),end)
            return el
        if c=='√':
            el=obj('rad',degHide=1)
            node(el,'deg')
            base=node(el,'e')
            if self.here=='(':
                self.take()
                self.sequence(base,')')
            else:base.append(self.atom())
            return el
        if c=='∑':
            assert self.text[self.i:]=='_[k] ln g_[k]'
            self.i=len(self.text)
            n=obj('nary',chr='∑',limLoc='undOvr',supHide=1)
            node(n,'sub').append(glyph('k',True))
            node(n,'sup')
            parse(node(n,'e'),'ln g_[k]')
            return n
        if self.here=='\u0307':
            el=obj('acc',chr=self.take())
            node(el,'e').append(glyph(c,True))
            return el
        if c.isdigit():
            while self.here.isdigit() or self.here=='.':c+=self.take()
        for fn in ('max','exp','ln'):
            if self.text.startswith(fn,self.i-1):
                self.i+=len(fn)-1
                return glyph(fn,normal=True)
        if c=='　':return glyph('\u2003',normal=True)
        if c in '+−±' and self.here==']':return glyph(c,normal=True)
        if c==' ':return glyph('\u2009')
        # The differential in dr_H/dσ is upright. The parameter d remains italic.
        differential=c=='d' and self.text.startswith('{dr_') and self.text[self.i-2] in '{|'
        if differential or c in ('H','Δ'):return glyph(c,normal=True)
        return glyph(c,c.isalpha())

def parse(p,text):
    if text=='=':p.append(glyph(text,normal=True))
    else:Expression(text).sequence(p)

def system(p,rows,brace=True):
    if brace:
        d=delimit('{','')
        p.append(d)
        p=node(d,'e')
    matrix=node(p,'m')
    pr=node(matrix,'mPr')
    node(pr,'baseJc','center')
    node(pr,'plcHide',1)
    node(pr,'rSpRule',0)
    node(pr,'cGpRule',3)
    node(pr,'cGp',40)
    cols=node(pr,'mcs')
    for alignment in ('right','center','left'):
        col=node(node(cols,'mc'),'mcPr')
        node(col,'count',1)
        node(col,'mcJc',alignment)
    run_properties(node(pr,'ctrlPr'))
    for line in rows:
        row=node(matrix,'mr')
        left,right=line.split('=')
        for expr in (left,'=',right):parse(node(row,'e'),expr)

def display(p,lines):
    para=node(p,'oMathPara')
    node(node(para,'oMathParaPr'),'jc','center')
    m=node(para,'oMath')
    if len(lines)>1:
        system(m,lines,brace=lines[0].startswith(('ẋ','X′')))
    else:parse(m,lines[0])

def blocks(src):
    it=iter(src)
    for line in it:
        if not line.startswith('='):
            yield line
            continue
        s=line[1:].rstrip(',.')
        lines=[s]
        if s.startswith('ẋ'):
            lines.extend(next(it)[1:].rstrip(',.') for _ in range(2))
        elif s.startswith('a_[1]'):
            lines=s.split(',　')+[next(it)[1:].rstrip(',.')]
        elif s.startswith('r_[H]='):
            lines.append(next(it)[1:].rstrip(',.'))
        elif s.startswith('X′'):
            lines=s.split(',　')
        yield lines

def format_labels(run):
    """Keep small table, caption and abstract type sizes, styling only their symbols."""
    from copy import deepcopy
    t=run.find(W+'t')
    if t is None or not t.text:return
    parts=TOKENS.split(t.text)
    if not any(ismath(s) for s in parts):return
    def piece(s,formula=False,italic=False,index=False):
        new=deepcopy(run)
        text=new.find(W+'t')
        text.text=s
        text.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
        if formula:
            props=new.find(W+'rPr')
            f=props.find(W+'rFonts')
            f.attrib.clear()
            for name in ('ascii','hAnsi','eastAsia','cs'):f.set(W+name,'Times New Roman')
            if italic:
                idx=1+sum(c.tag in (W+'b',W+'bCs') for c in props)
                props.insert(idx,etree.Element(W+'i'))
            if index:etree.SubElement(props,W+'vertAlign').set(W+'val','subscript')
        run.addprevious(new)
    for s in parts:
        if not s:continue
        if not ismath(s):
            piece(s)
            continue
        for item in re.findall(r'_\[[^]]+\]|[a-zA-Zσλ]|[0-9.]+|.',canonical(s)):
            if item.startswith('_['):piece(item[2:-1],True,index=True)
            else:
                ital=item.isalpha()
                if item in '=+≤≥':item='\u202f'+item+'\u202f'
                piece(item,True,ital)
    run.getparent().remove(run)
