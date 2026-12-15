"""Fully independent numerical evidence, kept outside the fitting path."""
from design import *
from stage3.sweep import trial,hopf_threshold,B
import stage3.sweep as base

def integrate(arg):
    name,s,r,h=arg
    cfg=C['long'] if h is None else dict(step=h,measurement=C['measurement'],transient=C['transient'])
    return dict(group=name,**trial(s,r,cfg)[0])

def run():
    pts=points()
    jobs=[(row.group,row.sigma,row.r,h) for row in pts.itertuples() for h in C['steps']]
    manifests=[digest(p) for p in [ROOT/f for f in ['../prompt.md','settings.yaml','design.py','fresh.py',
        '../stage3/sweep.py','../stage3/fast.py','../stage3/settings.yaml']]+sorted((ROOT.parent/'src').glob('*.py'))]
    trial(10.,28.)
    blocks=[]
    with ProcessPoolExecutor(24,mp_context=get_context('fork')) as pool:
        for i in range(0,len(jobs),400):
            b=jobs[i:i+400]
            p=ROOT/f'cache/fresh_{i}.csv'
            meta=p.with_suffix('.sha256')
            def checksum():return hashlib.sha256(repr((manifests,b,digest(p))).encode()).hexdigest()
            if not (p.exists() and meta.exists() and meta.read_text()==checksum()):
                pd.DataFrame(pool.map(integrate,b,chunksize=2)).to_csv(p,index=False)
                meta.write_text(checksum())
            a=pd.read_csv(p,float_precision='round_trip')
            assert list(a[['group',*KEY,'step']].itertuples(index=False,name=None))==b
            blocks.append(a)
            print('integrations',i+len(b),flush=True)
        a=pd.concat(blocks,ignore_index=True)
        save(a,'independent_runs')
        suspect=a[(a.r<a.rH-1e-10)&a.class_label.eq(2)][['group',*KEY]].drop_duplicates()
        checks=pd.DataFrame(pool.map(integrate,[(*v,None) for v in suspect.itertuples(index=False,name=None)]),columns=a.columns)
    save(checks,'long_checks')
    co,fi=[a[a.step==h].reset_index(drop=True) for h in C['steps']]
    assert co[KEY].equals(pts[KEY]) and fi[KEY].equals(pts[KEY])
    t=pts.merge(checks[KEY+['class_label','lyapunov_max','reason']].rename(columns={
        'class_label':'long_label','lyapunov_max':'long_exponent','reason':'long_reason'}),on=KEY,how='left',validate='1:1')
    t['long_run']=t.long_exponent.notna()
    t['coarse_label']=co.class_label
    t['fine_label']=fi.class_label
    t['coarse_exponent']=co.lyapunov_max
    t['exponent']=fi.lyapunov_max
    t['coarse_reason']=co.reason
    t['fine_reason']=fi.reason
    t['risk']=t.sigma.eq(10)&t.r.between(*base.C['risk'],inclusive='left')
    t['status']=np.select([t.risk,co.class_label.isna()|fi.class_label.isna(),co.class_label.ne(fi.class_label),
        t.long_run&t.long_label.ne(fi.class_label),~np.isfinite(t.exponent)],
        ['risk','unresolved','conflict','long_transient','invalid'],default='verified')
    t['label']=fi.class_label.where(t.status.eq('verified'))
    t['lag']=fi.period_peak_lag.where(t.label.eq(1)&co.period_peak_lag.eq(fi.period_peak_lag))
    save(t,'independent')
    save(t[t.label.isna()],'unresolved')
    print(pd.crosstab(t.group,t.status))
    print(pd.crosstab(t.group,t.label.fillna(-1)))
    print(t[t.long_run|t.label.isna()].to_string(index=False))
if __name__=='__main__':run()
