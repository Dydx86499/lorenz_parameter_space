"""Stage 1. Independent restarts, deterministic grid, conservative labels."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from multiprocessing import get_context
import numpy as np
import pandas as pd
import yaml
from src.lorenz import LorenzParameters
from src.scan_integrator import ScanSettings, integrate_scan
from src.dynamics_classifier import classify
from src.lyapunov import LyapunovSettings, calculate_spectrum

C=yaml.safe_load(Path('settings.yaml').read_text())
D=Path('results')
I=C['integrator']
IC=C['initial_state']
def param(r):
    return LorenzParameters(C['grid']['sigma'],float(r),C['b'])

def trial(r,initial=IC,override=None):
    s=ScanSettings(**({k:I[k] for k in ScanSettings.__annotations__}|(override or {})))
    p=param(r)
    data=integrate_scan(p,initial,s)
    row=classify(p,data,s,C['criteria'])
    blocks=row.pop('lyapunov_blocks')
    return dict(r=r,**asdict(s),**row,**{f'block_{i+1}':v for i,v in enumerate(blocks)}),data

from src.stability import hopf_threshold
from hashlib import sha256
import time
RH=hopf_threshold(C['grid']['sigma'],C['b'])
REPS=sorted(set(C['examples']+C['other_checks']+[RH]))

def grid():
    ticks={}
    for i,(lo,hi,step) in enumerate(C['grid']['ranges']):
        for n in range(round(lo*10000),round(hi*10000)+1,round(step*10000)):
            ticks.setdefault(n,[]).append(str(i))
    return {n/10000:'+'.join(ticks[n]) for n in sorted(ticks)}

def primary(r):
    records=[]
    for k,cfg in enumerate([{}]+I['retries']):
        row,e=trial(r,IC,cfg)
        records.append(dict(attempt=k,**row))
        if row['class_label'] is not None or r==1:
            break
    p=e['peaks']
    return records,p[p[:,0]>=row['transient']+row['measurement']/2]

def fingerprint(*files):
    paths=[Path(s) for s in ['../prompt.md','settings.yaml','scan.py',*files]]
    paths+=sorted(Path('../src').glob('*.py'))
    return sha256(b''.join(f.read_bytes() for f in paths)).hexdigest()

def batch(pool,points,key,path):
    meta=path.with_suffix('.sha256')
    block=path.with_suffix('.csv')
    def digest():
        return sha256(key.encode()+block.read_bytes()+path.read_bytes()).hexdigest()
    if meta.exists() and path.exists() and block.exists() and meta.read_text()==digest():
        a=pd.read_csv(block,float_precision='round_trip')
        with np.load(path) as f:
            if f['r'].tolist()==points and a.r.unique().tolist()==points:
                return a,f['peaks']
    rows,peaks=zip(*pool.map(primary,points,chunksize=3))
    a=pd.DataFrame([row for history in rows for row in history])
    a.to_csv(block,index=False)
    p=np.concatenate(peaks)
    np.savez(path,r=points,peaks=p)
    meta.write_text(digest())
    return a,p

def spectra(arg):
    name,r,override=arg
    cfg=C['spectrum']|override
    cp=C['checkpoints']
    res=calculate_spectrum(param(r),IC,LyapunovSettings(**cfg),tuple(cp))
    t=res.time
    rates=res.ordered_spectrum
    tag='' if name=='base' else '_'+name
    np.savez_compressed(D/f'qr_{r}{tag}.npz',t=t,log=res.log_stretches,rates=rates)
    return [dict(mode=name,r=r,T=x,l1=a,l2=b,l3=c,total=a+b+c,error=abs(a+b+c+1+param(r).sigma+param(r).b),**cfg)
            for x,(a,b,c) in zip(t,rates) if x in cp]

def main():
    start=time.monotonic()
    key=fingerprint()
    coords=grid()
    assert len(coords)==17041
    trial(28)
    jobs=[(name,r,opt) for name,opt in ({'base':{}}|C['sensitivity_qr']).items() for r in C['benchmarks']]
    batches=[]
    print('scan',key,len(coords),'workers',C['workers'])
    with ProcessPoolExecutor(C['workers'],mp_context=get_context('fork')) as pool:
        futures=[pool.submit(spectra,arg) for arg in jobs]
        for i in range(0,len(coords),768):
            points=list(coords)[i:i+768]
            batches.append(batch(pool,points,key,Path(f'cache/b{i}.npz')))
            print(i+len(points),points[-1],time.monotonic()-start,flush=True)
        h=pd.concat([a for a,_ in batches],ignore_index=True)
        h.to_csv(D/'attempts.csv',index=False)
        a=h.drop_duplicates('r',keep='last').copy()
        a['grid_ids']=a.r.map(coords)
        a.to_csv(D/'scan.csv',index=False)
        print(a.attractor.value_counts(dropna=False),h.attempt.value_counts())
        p=np.concatenate([p for _,p in batches])
        np.savez_compressed(D/'maxima.npz',r=a.r.to_numpy(),offset=np.r_[0,a.peak_count.cumsum()],peaks=p)
        s=pd.DataFrame([row for f in futures for row in f.result()])
        s.to_csv(D/'spectra.csv',index=False)
        print(s.to_string(index=False))
if __name__=='__main__':main()
