"""Retain all trials. Review decisions can abstain without deleting measurements."""
from scan import *
from scipy.integrate import solve_ivp
from src.lorenz import lorenz_rhs

def boundary(a):
    y=a.class_label.fillna(-1)
    return set(a.loc[y.ne(y.shift())|y.ne(y.shift(-1)),'r'])

def decisions(a,reviews):
    labs=reviews.groupby('r').class_label
    bad=reviews.class_label.isna().groupby(reviews.r).any()
    conflict=(labs.nunique()>1)
    base=a.set_index('r').class_label
    conflict=conflict|labs.first().ne(base.reindex(conflict.index))
    lags=reviews.query('class_label==1').groupby('r').period_peak_lag.nunique()
    b=a.copy()
    lo,hi=C['risk']
    b['risk']=(b.r>=lo)&(b.r<hi)
    b['conflict']=b.r.isin(conflict[conflict].index)&b.class_label.notna()
    b['unclear_check']=b.r.isin(bad[bad].index)
    b['lag_conflict']=b.r.isin(lags[lags>1].index)
    b['assessment']=np.select([b.class_label.isna(),b.risk,b.conflict,b.unclear_check],
        ['unresolved','possible_long_transient','disagreement','inconclusive_check'],'retained')
    b['reviewed_label']=b.class_label.where(b.assessment=='retained')
    b['reviewed_lag']=b.period_peak_lag.where(b.reviewed_label.eq(1)&~b.lag_conflict)
    b['reviewed_period']=b.period.where(b.reviewed_lag.notna())
    return b

def task(pair):
    r,setting=pair
    return trial(r,IC,setting)[0]

def independent():
    rows=[]
    for r in C['benchmarks']:
        t=np.arange(21)*.05
        sol=solve_ivp(lorenz_rhs,(0,1),IC,args=(param(r),),method='DOP853',rtol=1e-12,
                      atol=1e-14,max_step=.01,t_eval=t)
        assert sol.success
        for setting in [{},dict(step=.0025),I['retries'][1]]:
            row,e=trial(r,IC,setting)
            err=np.linalg.norm(e['states'][:len(t)]-sol.y.T,axis=1)
            rows.append(dict(max_error=err.max(),end_error=err[-1],**row))
    pd.DataFrame(rows).to_csv(D/'short.csv',index=False)

def read(name):
    return pd.read_csv(D/(name+'.csv'),float_precision='round_trip',dtype={'grid_ids':str})

def run():
    independent()
    a=read('scan')
    h=read('attempts')
    first=h[h.attempt==0]
    assert list(a.r)==list(grid())==list(first.r)
    rep=set(REPS)&set(a.r)
    edges=boundary(a)|boundary(first)
    un=set(first.loc[first.class_label.isna(),'r'])
    suspect=set(a.loc[(a.r<RH)&a.class_label.eq(2),'r'])
    reasons=dict(boundary=edges,representative=rep,initial_unknown=un,below_hopf=suspect)
    selected=set.union(*reasons.values())
    checks=[a.assign(source='scan')]
    for name in ('checks','long','examples'):
        g=read(name)
        checks.append(g[g.r.isin(a.r)].assign(source=name))
    with ProcessPoolExecutor(C['workers'],mp_context=get_context('fork')) as pool:
        def more(name,pts,cfg):
            rows=[]
            for j in range(0,len(pts),320):
                chunk=list(pool.map(task,[(r,cfg) for r in sorted(pts)[j:j+320]]))
                rows.extend(chunk)
                pd.DataFrame(chunk).to_csv(f'cache/{name}{j}.csv',index=False)
                print(name,len(rows),flush=True)
            if rows:
                g=pd.DataFrame(rows)
                g.to_csv(D/(name+'.csv'),index=False)
                checks.append(g.assign(source=name))
        more('regular',selected-set(h.loc[h.attempt==1,'r']),I['retries'][0])
        more('edges',edges,C['edge'])
        v=pd.concat(checks)
        more('extended',set(v.loc[(v.r<RH)&v.class_label.eq(2),'r']),C['extended'])
        v=pd.concat(checks)
        g=decisions(a,v)
        uncertain=g.conflict|g.unclear_check|g.lag_conflict
        fine=set(h.loc[h.attempt==2,'r'])|set(v.loc[v.measurement.eq(1600)&v.step.eq(.00125),'r'])
        more('further',set(g.loc[uncertain,'r'])-fine-{1},I['retries'][1])
        s=pd.DataFrame(pool.map(task,[(166.3,dict(step=step,transient=400.,measurement=4800.)) for step in C['steps166']]))
        s.to_csv(D/'sensitivity166.csv',index=False)
        checks.append(s.assign(source='sensitivity166'))
    v=pd.concat(checks,ignore_index=True)
    b=decisions(a,v)
    b['initial_label']=first.class_label.to_numpy()
    b['initial_reason']=first.reason.to_numpy()
    b['initial_lyapunov']=first.lyapunov_max.to_numpy()
    b['review_count']=b.attempt+b.r.map(v.r.value_counts())-1
    for k,points in reasons.items():b[k]=b.r.isin(points)
    b['sigma']=C['grid']['sigma']
    b['b']=C['b']
    b.to_csv(D/'reviewed.csv',index=False)
    b[b.reviewed_label.isna()].to_csv(D/'unresolved.csv',index=False)
    v.sort_values(['r','source']).to_csv(D/'reviews.csv',index=False)
    x=read('initials')
    mask=(abs(x.r-RH)<1e-10)&(x.id>=5)
    x['reviewed_label']=x.class_label.mask(mask)
    x['slow_spiral_warning']=mask
    x.to_csv(D/'initials_reviewed.csv',index=False)
    y=b.reviewed_label.fillna(-1)
    m=b.reviewed_lag.fillna(-1)
    bands=b.groupby((y.ne(y.shift())|m.ne(m.shift())).cumsum()).agg(
        lo=('r','min'),hi=('r','max'),n=('r','size'),label=('reviewed_label','first'),
        lag=('reviewed_lag','first'),p_min=('reviewed_period','min'),p_max=('reviewed_period','max'))
    bands.to_csv(D/'runs.csv',index=False)
    print(v.source.value_counts(),b.assessment.value_counts(),b.reviewed_label.value_counts(dropna=False))
    print('lag conflicts',b.loc[b.lag_conflict,'r'].tolist())
    print('all checks',b.review_count.sum(),'distinct',sum(b.review_count>0))
if __name__=='__main__':run()
