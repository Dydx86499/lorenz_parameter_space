"""Four connected neighbors on the actual V3 grid. Preserve overlapping flags."""
from stage3.sweep import *

def select(a):
    assert a[KEY].equals(grid())
    y=a.class_label.fillna(-1).to_numpy().reshape(41,7001)
    edge=np.zeros_like(y,bool)
    edge[:-1]|=y[:-1]!=y[1:]
    edge[1:]|=y[:-1]!=y[1:]
    edge[:,:-1]|=y[:,:-1]!=y[:,1:]
    edge[:,1:]|=y[:,:-1]!=y[:,1:]
    flags=pd.DataFrame(dict(edge=edge.ravel(),weak=a.class_label.isna(),
            subcritical=(a.r<a.rH-1e-10)&a.class_label.eq(2),
            complex_cycle=a.period_peak_lag.gt(C['high_lag']),
            anchor=a.sigma.isin(C['validation_sigmas'])&a.r.isin(C['validation_r']),
            near_hopf=(a.r-a.rH).abs()<=C['near_hopf']+1e-10))
    flags.loc[a.r.eq(1),:]=False
    flags['control']=False
    for label in (0,1,2):
        eligible=a.index[a.class_label.eq(label)&~flags.any(axis=1)]
        ids=np.random.default_rng(C['audit_seed']+label).choice(eligible,C['audit_per_class'],replace=False)
        flags.loc[ids,'control']=True
    flags['verify']=flags.any(axis=1)
    flags['critical']=a.r.eq(1)
    mask=a.r.between(*C['onset'])
    flags['early']=a.index.isin(a[mask&a.class_label.eq(2)].groupby('sigma').head(2).index)
    flags['uncertain_low']=mask & a.class_label.isna()
    flags['fixed']=a.r.eq(C['fixed'])
    flags['extended']=flags.early|flags.uncertain_low|flags.fixed
    return pd.concat([a[KEY],flags],axis=1)

def run():
    a=read('initial')
    flags=select(a)
    print(flags.iloc[:,2:].sum())
    save(flags,'selection')
    trial(10.,28.)
    with ProcessPoolExecutor(C['workers'],mp_context=get_context('fork')) as pool:
        tasks=[(v.sigma,v.r,'long' if v.subcritical else 'verification',None) for v in flags[flags.verify].itertuples()]
        b=batches(pool,'verification',tasks,4096)
        h=a.merge(b,on=KEY,suffixes=('_a','_b'),validate='one_to_one')
        pts=h.loc[h.class_label_a.ne(h.class_label_b),KEY]
        batches(pool,'third',[(s,r,'third',None) for s,r in pts.values],1024)
        batches(pool,'extended',[(s,r,'extended',h) for s,r in flags.loc[flags.extended,KEY].values for h in C['long_steps']],200)

if __name__=='__main__':run()
