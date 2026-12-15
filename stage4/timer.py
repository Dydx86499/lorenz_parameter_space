from design import *
import resource

def job(arg):
    m,v,w=arg
    x,y,z=data()
    tr,va=split('random',0,1)
    rng=np.random.default_rng(SEED)
    train=np.sort(rng.choice(np.flatnonzero(tr),C['pilot_size'],replace=False))
    val=np.flatnonzero(va)[::12]
    t=time.monotonic()
    obj=fit(m,v,w,x[train],(z if m=='reg' else y)[train])
    t1=time.monotonic()
    pred=obj.predict(x[val])
    assert np.isfinite(pred).all() and obj.n_features_in_==2
    return dict(model=m,value=v,weight=w,n=len(train),q=len(val),fit_s=t1-t,predict_s=time.monotonic()-t1,
        support=obj[-1].n_support_.sum() if m=='svm' else 0,pid=os.getpid(),rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

if __name__=='__main__':
    print(C)
    print(source().assessment.value_counts(),points().group.value_counts())
    for s in SCHEMES:
        for k in range(5):
            tr,te=split(s,k)
            print(s,k,tr.sum(),te.sum(),[split(s,k,j)[0].sum() for j in range(K) if k!=j])
    with ProcessPoolExecutor(12,mp_context=get_context('fork')) as pool:
        a=pd.DataFrame(pool.map(job,[(m,v,w) for m in C['models'] for v,w in candidates(m)]))
    print(a.to_string(index=False))
    save(a,'pilot')
