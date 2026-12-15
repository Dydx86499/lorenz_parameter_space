"""Frozen predictions and diagnostic subsets. Never imported by training."""
from design import *
from scipy.ndimage import maximum_filter
from sklearn.metrics import confusion_matrix
from baselines import baseline
import joblib

def diagnostics():
    o=read('oof')
    assert digest(P)==C['source_sha256']
    grid=pd.read_csv(P,usecols=KEY+['reviewed_lag','reviewed_label'],float_precision='round_trip')
    raw=grid.reviewed_label.fillna(-1).to_numpy().reshape(41,7001)
    hit=np.zeros_like(raw,dtype=bool)
    d=ticks(C['boundary'])//np.array([2500,500])
    for i in range(3):
        other=(raw>=0)&(raw!=i)
        hit|=(raw==i)&maximum_filter(other,size=tuple(d*2+1),mode='constant',cval=False)
    grid['edge']=hit.ravel()
    grid['zoom']=grid.sigma.between(*C['window'][0])&grid.r.between(*C['window'][1])
    grid['three']=grid.zoom&grid.reviewed_lag.eq(3)&grid.reviewed_label.eq(1)
    g=o.merge(grid,on=KEY,how='left',validate='m:1')
    assert g.label.equals(g.reviewed_label.astype(int))
    g=g.drop(columns='reviewed_label')
    for name in NAMES:g['wrong_'+name]=g[name].ne(g.label)
    for name in ['idw','reg']:g['error_'+name]=g[name]-g.exponent
    save(g,'diagnostics')
    save(g[g.zoom],'window')
    return g

def independent():
    g=read('independent')
    xy=points()[KEY]
    assert xy.equals(g[KEY])
    q=xy.to_numpy()
    with np.load(M/'reference.npz') as f:
        out=baseline(f['x'],f['y'],f['z'],q)
    for name in C['models']:
        model=joblib.load(M/(name+'.joblib'))
        out[name]=model.predict(q)
        del model
    d=g.merge(out,on=KEY,validate='1:1')
    assert len(d)==2200
    save(d,'offgrid')
    return d[d.status.eq('verified')].rename(columns={'group':'scheme'})

def subsets(d):
    for s,g in d.groupby('scheme'):
        yield s,'all',g
        if s in SCHEMES:
            for tag,mask in [('edge',g.edge),('other',~g.edge),('zoom',g.zoom),('three',g.three)]:
                yield s,tag,g[mask]
            for k,a in g.groupby('fold'):yield s,'fold'+str(k),a
def summarize(g,scheme,part,tables):
    y=g.label.to_numpy(int)
    for m in NAMES:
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
    for m in ['idw','reg']:
        y=g.exponent.to_numpy()
        err=g[m].to_numpy()-y
        ss=((y-y.mean())**2).sum()
        tables['regression'].append(dict(scheme=scheme,subset=part,model=m,n=len(y),sd=y.std(),
            mae=abs(err).mean(),rmse=np.sqrt(np.mean(err**2)),r2=1-(err**2).sum()/ss if ss>0 and len(y)>1 else np.nan))

def run():
    tables={k:[] for k in ['metrics','regression','per_class','confusion']}
    for d in [diagnostics(),independent()]:
        for s,region,g in subsets(d):
            assert len(g)>0
            summarize(g,s,region,tables)
    for n,rows in tables.items():
        a=pd.DataFrame(rows)
        save(a,n)
        if n in ('metrics','regression'):print(a[~a.subset.str.startswith('fold')].round(6).to_string(index=False))
if __name__=='__main__':run()
