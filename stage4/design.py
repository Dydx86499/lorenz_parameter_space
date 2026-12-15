from pathlib import Path
import hashlib,json,yaml,time,os
from functools import lru_cache
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier,RandomForestRegressor
from sklearn.svm import SVC
from sklearn.metrics import f1_score,mean_absolute_error
from concurrent.futures import ProcessPoolExecutor,as_completed
from multiprocessing import get_context

ROOT=Path(__file__).resolve().parent
D=ROOT/'results'
M=ROOT/'models'
P=ROOT.parent/'stage3/results/reviewed.csv'
C=yaml.safe_load((ROOT/'settings.yaml').read_text())
K=C['folds']
KEY=['sigma','r']
SEED=C['seed']
SCHEMES=['random','spatial']
NAMES=['nearest','rf','svm']
def digest(f):
    with open(f,'rb') as u:return hashlib.file_digest(u,'sha256').hexdigest()
def read(n):return pd.read_csv(D/(n+'.csv'),float_precision='round_trip',low_memory=False)
def save(g,n):
    p=D/(n+'.csv')
    g.to_csv(p.with_suffix('.tmp'),index=False)
    p.with_suffix('.tmp').replace(p)
def ticks(a):
    x=np.asarray(a)*10000
    assert np.isfinite(x).all() and np.allclose(x,np.rint(x),rtol=0,atol=1e-6)
    return np.rint(x).astype(np.int64)

@lru_cache(None)
def source():
    assert digest(P)==C['source_sha256']
    a=pd.read_csv(P,usecols=KEY+['reviewed_label','lyapunov_max','assessment','b'],float_precision='round_trip')
    assert len(a)==287041 and a.b.eq(8/3).all()
    assert np.array_equal(ticks(a.sigma),np.repeat(np.arange(60000,160001,2500),7001))
    assert np.array_equal(ticks(a.r),np.tile(np.arange(0,3500001,500),41))
    a['eligible']=a.reviewed_label.notna()&np.isfinite(a.lyapunov_max)
    return a

@lru_cache(None)
def data():
    a=source().query('eligible')
    x=np.ascontiguousarray(a[KEY].values)
    y=a.reviewed_label.to_numpy(int)
    assert np.bincount(y).tolist()==[20333,107093,158948]
    return x,y,a.lyapunov_max.to_numpy()

def blocks(x):
    w=ticks(C['block_width'])
    return (ticks(x)-ticks(C['center'])+w//2)//w

@lru_cache(None)
def partition(s):
    x,y,z=data()
    if s=='random':
        f=np.empty(len(x),int)
        for k,(_,q) in enumerate(StratifiedKFold(K,shuffle=True,random_state=SEED).split(x,y)):f[q]=k
        return f,np.array([f!=k for k in range(K)])
    assert s=='spatial'
    b=blocks(x)
    f=(b[:,0]+2*b[:,1])%K
    allow=np.ones((K,len(x)),bool)
    # Nearby block centers suffice since the guard is less than half a block.
    w=ticks(C['block_width'])
    limit=w//2+ticks(C['guard'])
    assert (limit<w).all()
    delta=ticks(x)-ticks(C['center'])-b*w
    lower,upper=b.min(axis=0),b.max(axis=0)
    for i in [-1,0,1]:
        for j in [-1,0,1]:
            inzone=np.all(abs(delta-np.array([i,j])*w)<=limit,axis=1)
            # Only blocks intersecting the rectangle of study are test blocks.
            block=b+[i,j]
            inzone &= np.all((block>=lower)&(block<=upper),axis=1)
            allow[(f[inzone]+i+2*j)%K,inzone]=False
    return f,allow

def split(s,k=-1,j=-1):
    f,g=partition(s)
    tr=g[k].copy() if k>=0 else np.ones(len(f),bool)
    if j>=0:
        assert k!=j
        return tr&g[j],tr&(f==j)
    return tr,f==k

def candidates(m):
    opt=C['models'][m]
    return [(v,w) for w in (['uniform'] if m=='reg' else C['weights']) for v in opt['gamma' if m=='svm' else 'leaves']]

def fit(m,v,w,x,y):
    weight='balanced' if w=='balanced' else None
    assert x.shape[1]==2 and (m!='reg' or weight is None)
    if m=='svm':
        obj=make_pipeline(StandardScaler(),SVC(kernel='rbf',C=C['models'][m]['C'],gamma=float(v),
            class_weight=weight,random_state=SEED,cache_size=C['cache_mb']))
    else:
        cls=RandomForestRegressor if m=='reg' else RandomForestClassifier
        obj=cls(n_estimators=C['models'][m]['trees'],min_samples_leaf=int(v),n_jobs=1,
            random_state=SEED,**({} if m=='reg' else {'class_weight':weight}))
    return obj.fit(x,y)

def score(m,y,pred):
    return mean_absolute_error(y,pred) if m=='reg' else f1_score(y,pred,labels=[0,1,2],average='macro',zero_division=0)

def points():
    parts=[]
    for group,(a,b) in C['independent'].items():
        def line(k):
            start,step,n=k
            return (ticks(start)+ticks(step)*np.arange(n))/10000
        p=pd.MultiIndex.from_product([line(a),line(b)],names=KEY).to_frame(index=False)
        parts.append(p.assign(group=group))
    u=pd.concat(parts,ignore_index=True)
    assert len(u)==2200 and not u.duplicated(KEY).any() and u.merge(source()[KEY],on=KEY).empty
    return u
