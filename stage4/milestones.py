"""Check all currently committed training rows and artifacts, including partial runs."""
from train import CACHE,signature,taskkey,label
from design import *
from collections import Counter

def inspect():
    x,y,z=data()
    sig=signature()
    count=Counter()
    byfold={}
    for marker in CACHE.glob('*.sha256'):
        p=marker.with_suffix('.json')
        assert digest(p)==marker.read_text(),p
        row=json.loads(p.read_text())
        s,k,j,m,v,w=(row[f] for f in ['scheme','outer','inner','model','value','weight'])
        assert (v,w) in candidates(m)
        assert s in SCHEMES and k in range(-1,K) and j in range(-1,K)
        assert k!=-1 or s=='spatial'
        assert taskkey((s,k,j,m,v,w))==p.stem
        if (s,k,j) not in byfold:
            train,query=split(s,k,j)
            byfold[s,k,j]=(label(x[query])+label(x[train]),train.sum(),query.sum())
        checksum,n,q=byfold[s,k,j]
        assert row['train']==n and row['valid']==q
        assert hashlib.sha256((sig+p.stem+checksum).encode()).hexdigest()==row['signature'],p
        if j==-1:
            output=M/(m+'.joblib') if k==-1 else p.with_suffix('.npy')
            assert digest(output)==row['output']
        else:assert np.isfinite(row['score'])
        count[s,m,'refit' if j==-1 else 'select']+=1
    for key in sorted(count):print(*key,count[key])
    print('verified',sum(count.values()),'signatures')
    return sum(count.values())
if __name__=='__main__':inspect()
