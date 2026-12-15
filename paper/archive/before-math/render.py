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
kit=lo.libreofficekit_hook_2(lib,Path("cache/lokit").resolve().as_uri().encode())
assert kit
for fn in sys.argv[1:]:
    p=Path(fn).resolve()
    doc=call(kit,2,c_void_p,p.as_uri().encode())
    if not doc:raise ValueError(call(kit,3,c_char_p))
    assert call(doc,2,c_int,p.with_suffix('.pdf').as_uri().encode(),b'pdf',None)
    call(doc,1,None)
os._exit(0)
