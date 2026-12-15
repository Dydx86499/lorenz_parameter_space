"""Report results using saved predictions. Nothing in this module trains a model."""
import joblib
from sklearn.metrics import confusion_matrix
from design import *

def predict(q):
    a=np.load(M/'baselines.npz')
    r=a['r']
    if not np.isfinite(q).all() or q.min()<r.min() or q.max()>r.max():raise ValueError('expected r in [0,350]')
    p=baseline(r,a['label'],a['exponent'],q)
    for m in TASKS:
        p[m]=joblib.load(M/(m+'.joblib')).predict(q[:,None])
    return p

def fresh():
    d=read('fresh_integrations')
    a,b=[d[d.step==h].sort_values('r').reset_index(drop=True) for h in C['steps']]
    assert a.r.equals(b.r) and a.r.is_unique and len(a)==780
    out=predict(b.r.to_numpy())
    risk=b.r.between(*C['risk'],inclusive='left')
    missing=a.class_label.isna()|b.class_label.isna()
    conflict=a.class_label.ne(b.class_label)&~missing
    valid=np.isfinite(b.lyapunov_max)
    status=np.select([risk,missing,conflict,~valid],['risk','unresolved','conflict','invalid'],default='verified')
    out=out.assign(scheme=b.group,coarse_label=a.class_label,fine_label=b.class_label,
                   coarse_reason=a.reason,fine_reason=b.reason,coarse_max=a.lyapunov_max,
                   exponent=b.lyapunov_max,risk=risk,status=status,label=b.class_label.where(status=='verified'))
    save(out,'fresh')
    print(pd.crosstab(out.scheme,out.status))
    return out[out.label.notna()]

def window(a):
    # Contiguous run containing r=100. Unresolved coordinates break a run.
    periodic=a.reviewed_label.eq(1)&a.eligible
    run=periodic.ne(periodic.shift()).cumsum()
    w=a[periodic & run.eq(run[a.r.eq(100)].item())]
    return w.r.min(),w.r.max()

def diagnostics(o):
    a=source()
    lo,hi=window(a)
    print('window',lo,hi)
    x=a[a.eligible].copy()
    x['distance']=np.inf
    for label in range(3):
        other=ticks(x.loc[x.reviewed_label!=label,'r'])
        q=ticks(x.loc[x.reviewed_label==label,'r'])
        i=np.clip(np.searchsorted(other,q),1,len(other)-1)
        x.loc[x.reviewed_label==label,'distance']=np.minimum(abs(other[i]-q),abs(other[i-1]-q))/UNIT
    x['near_boundary']=x.distance<=C['buffer']
    x['window']=x.r.between(lo,hi)
    d=o.merge(x[['r','reviewed_lag','distance','near_boundary','window','base']],on='r',validate='many_to_one')
    save(d,'diagnostics')
    rows=[]
    for name,g in d[d.window].groupby('scheme'):
        for m in CLASSIFIERS:
            for lag,s in g.groupby('reviewed_lag'):
                bad=s[s[m]!=1]
                rows.append(dict(scheme=name,model=m,lag=int(lag),lo=s.r.min(),hi=s.r.max(),n=len(s),
                                 found=len(s)-len(bad),missed=len(bad),first_miss=bad.r.min(),last_miss=bad.r.max()))
    save(pd.DataFrame(rows),'window_peaks')
    return d,lo,hi

def subsets(g,lo,hi,folded):
    yield 'all',g
    yield 'near100',g[g.r.between(99,101,inclusive='left')]
    yield 'window',g[g.r.between(lo,hi)]
    for left,right,_ in C['grid']['ranges'][1:]:
        yield f'r{left}_{right}',g[g.r.between(left,right)]
    if folded:
        yield 'base',g[g.base]
        for k,b in g.groupby('fold'):yield f'fold{k}',b
        for flag,name in [(True,'boundary'),(False,'interior')]:
            yield name,g[g.near_boundary==flag]
            yield 'window_'+name,g[g.window & (g.near_boundary==flag)]
        yield 'satellites',g[g.r.between(98,102)&~g.window]

def summarize(g,scheme,part,tables):
    y=g.label.to_numpy(int)
    for m in CLASSIFIERS:
        a=confusion_matrix(y,g[m],labels=[0,1,2])
        true=a.sum(axis=1)
        pred=a.sum(axis=0)
        tp=a.diagonal()
        den=true+pred
        f1=2*tp/np.maximum(den,1)
        key=dict(scheme=scheme,subset=part,model=m)
        tables['metrics'].append(dict(**key,n=len(g),correct=tp.sum(),accuracy=tp.sum()/len(g),
               macro_classes=int((true>0).sum()),macro_f1=f1[true>0].mean(),periods=true[1],
               found=tp[1],missed=true[1]-tp[1],false_alarm=pred[1]-tp[1]))
        for k in range(3):
            tables['per_class'].append(dict(**key,label=k,support=true[k],predicted=pred[k],tp=tp[k],
              precision=tp[k]/pred[k] if pred[k] else np.nan,recall=tp[k]/true[k] if true[k] else np.nan,
              f1=f1[k] if den[k] else np.nan))
            tables['confusion'].append(dict(**key,label=k,equilibrium=a[k,0],periodic=a[k,1],chaotic=a[k,2]))
    for m in ['linear','reg']:
        y=g.exponent.to_numpy()
        err=g[m].to_numpy()-y
        ss=((y-y.mean())**2).sum()
        tables['regression'].append(dict(scheme=scheme,subset=part,model=m,n=len(y),sd=y.std(),
            mae=abs(err).mean(),rmse=np.sqrt(np.mean(err**2)),r2=1-(err**2).sum()/ss if ss>0 and len(y)>1 else np.nan))

def run():
    o,lo,hi=diagnostics(read('oof'))
    a=fresh()
    tables={n:[] for n in ['metrics','confusion','per_class','regression']}
    for src,folded in [(o,True),(a,False)]:
        for s,g in src.groupby('scheme',sort=False):
            for p,b in subsets(g,lo,hi,folded):
                if not b.empty:summarize(b,s,p,tables)
    for n,rows in tables.items():
        df=pd.DataFrame(rows)
        save(df,n)
        if n in ('metrics','regression'):print(df[df.subset=='all'].round(5).to_string(index=False))

if __name__=='__main__':run()
