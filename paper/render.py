import os,sys
from ctypes import *
from pathlib import Path
lib=b'/usr/lib/libreoffice/program'
lo=CDLL(lib+b'/libmergedlo.so')
lo.libreofficekit_hook_2.argtypes=[c_char_p,c_char_p]
lo.libreofficekit_hook_2.restype=c_void_p
def call(obj,i,typ,*args):
    ptr=cast(obj,POINTER(POINTER(c_void_p)))[0][i]
    return CFUNCTYPE(typ,c_void_p,*([c_char_p]*len(args)))(ptr)(obj,*args)
# Match the template's 9 pt body instead of LibreOffice Math's 12 pt default.
profile=Path('cache/paper-profile').resolve()
(profile/'user').mkdir(exist_ok=True,parents=True)
config=['<oor:items xmlns:oor="http://openoffice.org/2001/registry">']
for path,values in [('',dict(BaseSize=9,IndexSize=70,LimitsSize=70)),
                    ('/Distance',dict(Horizontal=12,MatrixColumn=6,MatrixRow=5,
                                      Numerator=6,Denominator=6,BracketSpace=2))]:
    for prop,value in values.items():
        config.append(f'<item oor:path="/org.openoffice.Office.Math/StandardFormat{path}"><prop oor:name="{prop}" oor:op="fuse"><value>{value}</value></prop></item>')
(profile/'user/registrymodifications.xcu').write_text(''.join(config)+'</oor:items>')
kit=lo.libreofficekit_hook_2(lib,profile.as_uri().encode())
assert kit
for fn in sys.argv[1:]:
    p=Path(fn).resolve()
    doc=call(kit,2,c_void_p,p.as_uri().encode())
    if not doc:raise ValueError(call(kit,3,c_char_p))
    assert call(doc,2,c_int,p.with_suffix('.pdf').as_uri().encode(),b'pdf',None)
    call(doc,1,None)
os._exit(0)
