"""Independently enumerate closed buffer rectangles, audit all assignments."""
from design import *

def enumerate_blocks(x):
    a=np.arange(24,65)/4
    b=np.arange(7001)/20
    group=np.full((len(a),len(b)),-1)
    permitted=np.ones((5,len(a),len(b)),bool)
    for i in range(-3,6):
        for j in range(-4,11):
            s,r=10+i*1.25,100+j*25
            k=(i+2*j)%5
            tests=np.ix_((a>=s-.625)&(a<s+.625),(b>=r-12.5)&(b<r+12.5))
            assert np.all(group[tests]==-1)
            group[tests]=k
            permitted[k][np.ix_(abs(a-s)<=1.125,abs(b-r)<=17.5)]=False
    assert group.min()==0
    i=np.rint(x[:,0]*4).astype(int)-24
    j=np.rint(x[:,1]*20).astype(int)
    return group[i,j],permitted[:,i,j]

def audit():
    save(source(),'selection')
    x,y,z=data()
    ii=blocks(x)
    scheme,allowed=enumerate_blocks(x)
    f,g=partition('spatial')
    assert np.array_equal(scheme,f) and np.array_equal(allowed,g)
    rows=[]
    p=D/'membership.tmp'
    p.write_text('')
    for s in SCHEMES:
        f,g=partition(s)
        if s=='random':
            for k in range(3):assert np.ptp(np.bincount(f[y==k]))<=1
        for k in range(K):
            tr,te=split(s,k)
            a=pd.DataFrame(x,columns=KEY)
            a[['i','j']]=ii
            a['scheme']=s
            a['fold']=k
            a['role']=np.select([tr,te],['train','test'],default='guard')
            for j in [-1]+[h for h in range(K) if h!=k]:
                fit,q=split(s,k,j)
                assert not (fit&q).any()
                if j!=-1:
                    assert not ((fit|q)&~tr).any()
                    a['inner'+str(j)]=np.select([fit,q,tr],['train','valid','inner_guard'],default=a.role)
                else:a['inner'+str(k)]='skipped'
                # Divide ticks by the two guards using integer multiples of 1/50000.
                zguard=ticks(x)*[10,1]
                min_d=cKDTree(zguard[fit]).query(zguard[q],p=np.inf)[0].min()/50000
                assert min_d>0 and (s=='random' or min_d>1)
                counts=np.bincount(y[q],minlength=3)
                assert counts.min()>0 and len(np.unique(y[fit]))==3
                rows.append(dict(scheme=s,outer=k,inner=j,train=fit.sum(),valid=q.sum() if j>=0 else 0,
                                 test=te.sum(),guard=(~tr&~te).sum(),inner_guard=(tr&~fit&~q).sum(),
                                 min_guard_distance=min_d,n0=counts[0],n1=counts[1],n2=counts[2]))
            a[KEY+['i','j','scheme','fold','role']+[f'inner{j}' for j in range(5)]].to_csv(
                p,index=False,mode='a',header=not p.stat().st_size)
            print(s,k,flush=True)
    p.replace(D/'membership.csv')
    v=pd.DataFrame(rows)
    save(v,'folds')
    print(v.to_string(index=False))
    print('central rectangle example')
    tr,te=split('spatial',0)
    u=x[tr]
    print('nearest sigma within expanded r',abs(u[abs(u[:,1]-100)<=17.5,0]-10).min())
    print('nearest r below and above within expanded sigma',u[(abs(u[:,0]-10)<=1.125)&(u[:,1]<100),1].max(),
          u[(abs(u[:,0]-10)<=1.125)&(u[:,1]>100),1].min())

if __name__=='__main__':audit()
