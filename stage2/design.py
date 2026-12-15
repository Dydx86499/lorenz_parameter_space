"""Stage 2 data, exact integer partitions and one-feature models."""
from pathlib import Path
from hashlib import sha256
import json
import numpy as np
import pandas as pd
import yaml
import sklearn
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.model_selection import StratifiedKFold
from sklearn.svm import SVC

ROOT=Path(__file__).resolve().parent
D=ROOT/'results'
M=ROOT/'models'
C=yaml.safe_load((ROOT/'settings.yaml').read_text())
K=C['folds']
TASKS=['reg','svm','rf']
CLASSIFIERS=['nearest','rf','svm']
SCHEMES=['random']+['block'+str(w) for w in C['widths']]
MAIN='block'+str(C['main_width'])
SRC=ROOT.parent/'stage1/results/reviewed.csv'
UNIT=10000

def ticks(r):
    a=np.asarray(r)*UNIT
    if not np.isfinite(a).all() or np.any(abs(a-a.round())>1e-7):
        raise ValueError('Coordinate off the 0.0001 lattice')
    return a.round().astype(np.int64)

def read(name):
    return pd.read_csv(D/(name+'.csv'),float_precision='round_trip')

def save(a,name):
    path=D/(name+'.csv')
    temp=path.with_suffix('.tmp')
    a.to_csv(temp,index=False)
    temp.replace(path)

def source():
    assert sha256(SRC.read_bytes()).hexdigest()==C['source_sha256']
    a=pd.read_csv(SRC,usecols=['r','sigma','b','reviewed_label','lyapunov_max','assessment','reviewed_lag'],
                  float_precision='round_trip')
    assert a.sigma.eq(10).all() and a.b.eq(C['b']).all()
    grid=set()
    for lo,hi,h in C['grid']['ranges']:
        grid.update(range(int(ticks(lo)),int(ticks(hi))+1,int(ticks(h))))
    assert len(a)==len(grid)==17041 and ticks(a.r).tolist()==sorted(grid)
    assert a.reviewed_label.dropna().isin([0,1,2]).all()
    a['eligible']=a.reviewed_label.notna() & np.isfinite(a.lyapunov_max)
    a['base']=ticks(a.r)%ticks(C['grid']['ranges'][0][2])==0
    return a

def data():
    a=source().query('eligible')
    return a.r.to_numpy(),a.reviewed_label.to_numpy(int),a.lyapunov_max.to_numpy()

def locations():
    points=[(g,(int(ticks(start))+i*int(ticks(step)))/UNIT)
            for g,(start,step,n) in C['new_points'].items() for i in range(n)]
    x={r for _,r in points}
    assert len(x)==len(points)==780 and x.isdisjoint(source().r)
    return points

def assignment(r,y,scheme):
    if scheme=='random':
        f=np.empty(len(r),int)
        cv=StratifiedKFold(K,shuffle=True,random_state=C['seed'])
        for j,(_,idx) in enumerate(cv.split(r,y)):
            f[idx]=j
        return f
    w=int(scheme[5:])*UNIT
    return ((ticks(r)+w//2)//w)%K

def allowed(r,f,k,scheme):
    if k==-1:
        return np.ones(len(r),bool)
    if scheme=='random':
        return f!=k
    w=int(scheme[5:])*UNIT
    # Distance to the closest segment centre in fold k. Endpoints included in embargo.
    delta=(ticks(r)-k*w+K*w//2)%(K*w)-K*w//2
    return abs(delta)>w//2+ticks(C['buffer'])

def split(r,f,scheme,k,j=-1):
    outer=allowed(r,f,k,scheme)
    train=outer & allowed(r,f,j,scheme)
    valid=outer & (f==j)
    test=f==k
    assert train.any() and (valid.any() or j==-1) and (test.any() or k==-1)
    assert not ((train&valid)|(train&test)|(valid&test)).any()
    return train,valid,test

def nearest(r,q):
    x,z=ticks(r),ticks(q)
    assert len(x)>0 and np.all(np.diff(x)>0)
    hi=np.clip(np.searchsorted(x,z),0,len(x)-1)
    lo=np.maximum(0,hi-1)
    return np.where(abs(z-x[lo])<=abs(x[hi]-z),lo,hi)

def baseline(r,y,z,q):
    ix=nearest(r,q)
    return pd.DataFrame(dict(r=q,closest_r=r[ix],nearest=y[ix],linear=np.interp(q,r,z)))

def estimator(kind,value):
    if kind=='svm':
        return SVC(C=C['svm_c'],gamma=1/(2*value**2),kernel='rbf',cache_size=C['svm_cache_mb'],
                   random_state=C['seed'])
    assert kind in ('reg','rf')
    cls=RandomForestRegressor if kind=='reg' else RandomForestClassifier
    return cls(n_estimators=C['rf_trees'],min_samples_leaf=int(value),random_state=C['seed'],n_jobs=1)

def key(*files):
    h=sha256((sklearn.__version__+np.__version__+pd.__version__).encode())
    for f in [ROOT/'settings.yaml',ROOT/'design.py',ROOT.parent/'prompt.md',SRC,*files]:
        h.update(Path(f).read_bytes())
    return h.hexdigest()

def cached(name,signature,make):
    p=ROOT/'cache'/(name+'.json')
    if p.exists():
        d=json.loads(p.read_text())
        if d['key']==signature and sha256(d['body'].encode()).hexdigest()==d['digest']:
            return json.loads(d['body'])
    v=make()
    body=json.dumps(v,allow_nan=False)
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(key=signature,body=body,digest=sha256(body.encode()).hexdigest())))
    tmp.replace(p)
    return v
