from design import *
from train import taskkey

def neighbors(x,q):
    # Multiply D by 3,500,000. Integer squared distances avoid tie drift.
    unit=350//10
    assert C['scale']==[10,350]
    tr=ticks(x)*[unit,1]
    query=ticks(q)*[unit,1]
    assert len(tr)>=4 and np.all(np.lexsort((tr[:,1],tr[:,0]))==np.arange(len(tr)))
    tree=cKDTree(tr)
    _,u=tree.query(query,k=min(6,len(tr)))
    d2=((tr[u]-query[:,None,:])**2).sum(axis=2)
    order=np.lexsort((u,d2),axis=1)[:,:4]
    ix=np.take_along_axis(u,order,axis=1)
    dist=np.take_along_axis(d2,order,axis=1)
    if len(tr)>6:
        for j in np.flatnonzero(d2[:,-1]==dist[:,3]):
            inside=np.array(tree.query_ball_point(query[j],np.sqrt(dist[j,3])+.00001))
            ds=((tr[inside]-query[j])**2).sum(axis=1)
            pos=np.lexsort((inside,ds))[:4]
            ix[j],dist[j]=inside[pos],ds[pos]
    assert (dist>0).all()
    return ix,dist

def baseline(x,y,z,q):
    ix,d=neighbors(x,q)
    vals=pd.DataFrame(q,columns=KEY)
    vals[['closest_sigma','closest_r']]=x[ix[:,0]]
    vals['distance']=np.sqrt(d[:,0])/3500000
    vals['nearest']=y[ix[:,0]]
    vals['idw']=np.average(z[ix],axis=1,weights=1./d)
    return vals

def combine(rows):
    x,y,z=data()
    out=[]
    for s in SCHEMES:
        for k in range(K):
            tr,te=split(s,k)
            a=baseline(x[tr],y[tr],z[tr],x[te])
            a=a.assign(scheme=s,fold=k,label=y[te],exponent=z[te])
            for row in rows[(rows.scheme==s)&(rows.outer==k)&(rows.inner==-1)].itertuples():
                key=taskkey((s,k,-1,row.model,row.value,row.weight))
                p=ROOT/'cache'/'official'/(key+'.npy')
                assert digest(p)==row.output
                a[row.model]=np.load(p)
            out.append(a)
    g=pd.concat(out).sort_values(['scheme']+KEY)
    assert len(g)==2*len(x) and not g.duplicated(['scheme']+KEY).any()
    assert g.notna().all().all() and set(C['models']).issubset(g)
    save(g,'oof')
