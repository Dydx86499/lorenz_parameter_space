"""Plane, multistep evidence, independent restarts and resumable runs."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import time
import yaml
import numpy as np
import pandas as pd
from src.scan_integrator import ScanSettings
from stage3.fast import integrate_scan
from src.lorenz import LorenzParameters
from src.dynamics_classifier import classify
from src.stability import hopf_threshold

ROOT=Path(__file__).resolve().parent
D=ROOT/'results'
C=yaml.safe_load((ROOT/'settings.yaml').read_text())
I=C['integrator']
IC=C['initial_state']
B=C['b']
KEY=['sigma','r']

def axis(bounds):
    a,b,d=[round(k*10000) for k in bounds]
    assert d>0 and (b-a)%d==0
    return np.arange(a,b+1,d)/10000

def grid():
    return pd.MultiIndex.from_product([axis(b) for b in C['grid']],names=KEY).to_frame(index=False)

def trial(s,r,override=None,initial=IC):
    p=LorenzParameters(float(s),float(r),B)
    cfg=ScanSettings(**({k:I[k] for k in ScanSettings.__annotations__}|(override or {})))
    ev=integrate_scan(p,initial,cfg)
    row=classify(p,ev,cfg,C['criteria'])
    blocks=row.pop('lyapunov_blocks')
    return dict(sigma=s,r=r,rH=hopf_threshold(s,B),**vars(cfg),**row,
                **{f'block_{k}':v for k,v in enumerate(blocks,1)}),ev

def read(name):
    return pd.read_csv(D/(name+'.csv'),float_precision='round_trip',low_memory=False)

def save(data,name):
    path=D/(name+'.csv')
    data.to_csv(path.with_suffix('.tmp'),index=False)
    path.with_suffix('.tmp').replace(path)

def measure(job):
    s,r,kind,h=job
    cfg={'initial':{},'verification':C['verification'],'long':C['long'],'third':I['retries'][-1],
         'extended':dict(step=h,**C['extended'])}[kind]
    row,e=trial(s,r,cfg)
    if kind=='extended':row['last1000']=e['log_stretches'][-10000:].sum()/1000
    return row

def batches(pool,name,jobs,size):
    files=[ROOT/f for f in ('settings.yaml','sweep.py','fast.py','../prompt.md')]+sorted((ROOT.parent/'src').glob('*.py'))
    sig=sha256(b''.join(f.read_bytes() for f in files)).digest()
    start=time.monotonic()
    output=[]
    print(name,len(jobs),sig.hex(),flush=True)
    for i in range(0,len(jobs),size):
        tasks=jobs[i:i+size]
        path=ROOT/f'cache/{name}_{i}.csv'
        meta=path.with_suffix('.sha256')
        def checksum():return sha256(sig+repr(tasks).encode()+path.read_bytes()).hexdigest()
        if not (meta.exists() and path.exists() and meta.read_text()==checksum()):
            block=pd.DataFrame(pool.map(measure,tasks,chunksize=3 if name=='initial' else 1))
            block.to_csv(path,index=False)
            meta.write_text(checksum())
        block=pd.read_csv(path,float_precision='round_trip')
        assert list(block[KEY].itertuples(index=False,name=None))==[k[:2] for k in tasks]
        output.append(block)
        print(name,i+len(tasks),round(time.monotonic()-start,2),flush=True)
    result=pd.concat(output,ignore_index=True)
    save(result,name)
    return result

if __name__=='__main__':
    a=grid()
    assert len(a)==287041 and not a.duplicated().any()
    print('workers',C['workers'])
    trial(10.,28.)
    with ProcessPoolExecutor(C['workers'],mp_context=get_context('fork')) as pool:
        u=batches(pool,'initial',[(s,r,'initial',None) for s,r in a.itertuples(index=False,name=None)],8192)
    print(u.class_label.value_counts(dropna=False))
