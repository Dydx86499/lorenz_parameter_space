import pytest,joblib
from sklearn.metrics import r2_score,confusion_matrix,f1_score
from scipy.spatial import cKDTree
from design import *

@pytest.fixture(scope='module')
def oof():
    return read('oof')

def test_train_records():
    a,b=read('fits'),read('choices')
    assert len(a)==573 and len(b)==132 and b.selected.sum()==33
    assert len(read('tuning'))==540
    assert a.model.value_counts().to_dict()==dict(svm=281,rf=191,reg=101)
    assert a[a.outer==-1].scheme.eq('spatial').all()
    assert (a.fit_s>0).all() and (a.post_s>=0).all()
    x,y,z=data()
    for (s,k,j),u in a.groupby(['scheme','outer','inner']):
        tr,va=split(s,k,j)
        assert u.train.eq(tr.sum()).all() and u.valid.eq(va.sum()).all()
        t=u[u.model=='svm']
        assert t.support.between(1,tr.sum()).all() and (t.iterations>0).all()
        for col in range(2):
            np.testing.assert_allclose(t['mean_'+KEY[col]],x[tr,col].mean(),rtol=1e-11)
            np.testing.assert_allclose(t['std_'+KEY[col]],x[tr,col].std(),rtol=1e-11)
    for (s,k,m),g in a.groupby(['scheme','outer','model']):
        q=b[(b.scheme==s)&(b.outer==k)&(b.model==m)]
        scores=[]
        for v,w in candidates(m):
            t=g[(g.inner>=0)&g.value.eq(v)&g.weight.eq(w)].sort_values('inner')
            assert set(t.inner)==set(range(5))-{k} and not t.inner.duplicated().any()
            avg=t.score.mean()
            assert np.isfinite(avg)
            assert q[(q.value==v)&(q.weight==w)]['mean'].item()==pytest.approx(avg)
            scores.append((avg if m=='reg' else -avg,0 if w=='uniform' else 1,v,w))
        val,wt=min(scores)[2:]
        assert g[g.inner==-1][['value','weight']].values.tolist()==[[val,wt]]
        assert q[q.selected][['value','weight']].values.tolist()==[[val,wt]]

def test_feature_and_final():
    x,y,z=data()
    with np.load(M/'reference.npz') as v:
        for name,correct in zip('xyz',[x,y,z]):np.testing.assert_array_equal(v[name],correct)
    params=json.loads((M/'parameters.json').read_text())
    b=read('choices')
    out=read('offgrid')
    assert len(out)==2200 and out[KEY].equals(points()[KEY])
    np.testing.assert_array_equal(out.label,read('independent').label)
    np.testing.assert_array_equal(out.exponent,read('independent').exponent)
    for m in C['models']:
        v,w=params[m]
        assert b[(b.outer==-1)&b.selected&(b.model==m)][['value','weight']].values.tolist()==[[v,w]]
        model=joblib.load(M/(m+'.joblib'))
        assert model.n_features_in_==2
        if m=='svm':
            pipeline=model
            scaler,svc=pipeline
            assert svc.gamma==v and svc.C==10 and svc.kernel=='rbf'
            np.testing.assert_allclose(scaler.mean_,x.mean(axis=0))
            np.testing.assert_allclose(scaler.scale_,x.std(axis=0))
            np.testing.assert_allclose(svc.support_vectors_,scaler.transform(x[svc.support_]))
            assert scaler.n_samples_seen_==len(y)
            np.testing.assert_allclose(svc.class_weight_,len(y)/(3*np.bincount(y)) if w=='balanced' else [1]*3)
        else:
            assert len(model.estimators_)==160 and model.min_samples_leaf==v
            assert model.random_state==SEED
            if m=='rf':assert model.class_weight==('balanced' if w=='balanced' else None)
            else:assert w=='uniform'
        np.testing.assert_allclose(model.predict(out[KEY].values),out[m],rtol=0,atol=1e-13)
        del model

def test_oof_coverage_and_baselines(oof):
    x,y,z=data()
    assert len(oof)==2*len(x) and not oof.duplicated(['scheme']+KEY).any()
    assert oof.notna().all().all()
    for s,g in oof.groupby('scheme'):
        np.testing.assert_array_equal(g[KEY].values,x)
        np.testing.assert_array_equal(g.label,y)
        np.testing.assert_array_equal(g.exponent,z)
        np.testing.assert_array_equal(g.fold,partition(s)[0])
        assert (g.distance>0).all()
    rng=np.random.default_rng(SEED)
    for (s,k),g in list(oof.groupby(['scheme','fold']))+[(('new',-1),read('offgrid'))]:
        t=split(s,k)[0] if k>=0 else np.ones(len(x),bool)
        u=ticks(x[t])
        rows=g.iloc[rng.choice(len(g),4,replace=False)]
        rows=pd.concat([rows,g[(g.sigma==10)&(g.r==100)]])
        for row in rows.itertuples():
            # Full distance enumeration, stable sort in sigma,r order.
            ds=((u-ticks([row.sigma,row.r]))**2*[1225,1]).sum(axis=1)
            pos=np.argsort(ds,kind='stable')[:4]
            assert ds[pos[0]]>0
            assert row.nearest==y[t][pos[0]]
            np.testing.assert_array_equal(x[t][pos[0]],[row.closest_sigma,row.closest_r])
            assert row.distance==pytest.approx(np.sqrt(ds[pos[0]])/3500000)
            assert row.idw==pytest.approx(np.average(z[t][pos],weights=1/ds[pos]))
    a=read('recheck')
    assert len(a)==3 and set(a.model)==set(C['models'])
    assert a.max_difference.max()<=1e-12 and a.n_query.eq(57099).all()

def test_boundaries_and_metrics(oof):
    diag=read('diagnostics')
    assert diag[oof.columns].equals(oof)
    x,y,z=data()
    coords=ticks(x)*[4,1]
    edge=np.zeros(len(y),bool)
    for i in range(3):
        sel=y==i
        edge[sel]=cKDTree(coords[~sel]).query(coords[sel],p=np.inf)[0]<=10000
    lag=pd.read_csv(P,usecols=['reviewed_label','reviewed_lag']).dropna(subset=['reviewed_label']).reviewed_lag.to_numpy()
    zoom=(abs(x[:,0]-10)<=1)&(abs(x[:,1]-100)<=7)
    three=zoom&(lag==3)&(y==1)
    assert three.sum()==63
    g=read('offgrid')
    tests=[]
    for s,h in diag.groupby('scheme'):
        for field,array in [('edge',edge),('zoom',zoom),('three',three)]:
            np.testing.assert_array_equal(h[field],array)
        tests.extend((s,n,h[t]) for n,t in [('all',np.ones(len(h),bool)),('edge',edge),('other',~edge),('zoom',zoom),('three',three)])
        tests.extend((s,'fold'+str(k),q) for k,q in h.groupby('fold'))
    tests.extend((s,'all',h) for s,h in g[g.status=='verified'].groupby('group'))
    metrics,regression,classes,matrix=[read(n) for n in ['metrics','regression','per_class','confusion']]
    assert len(metrics)==len(tests)*3 and len(regression)==len(tests)*2
    assert len(classes)==len(matrix)==len(tests)*9
    for s,area,t in tests:
        def part(a,m):return a[(a.scheme==s)&(a.subset==area)&(a.model==m)]
        for m in NAMES:
            r=part(metrics,m).iloc[0]
            assert r.n==len(t) and r.correct==t[m].eq(t.label).sum()
            assert r.accuracy==pytest.approx(r.correct/r.n)
            assert r.macro_classes==t.label.nunique()
            assert r.macro_f1==pytest.approx(f1_score(t.label,t[m],labels=np.unique(t.label),average='macro'))
            cm=confusion_matrix(t.label,t[m],labels=[0,1,2])
            np.testing.assert_array_equal(cm,part(matrix,m).iloc[:,-3:])
            assert r.periods==cm[1].sum()==r.found+r.missed
            assert r.found==cm[1,1] and r.false_alarm==cm[:,1].sum()-r.found
            for c in part(classes,m).itertuples():
                i=c.label
                assert c.support==cm[i].sum() and c.predicted==cm[:,i].sum() and c.tp==cm[i,i]
                if c.support:assert c.recall==pytest.approx(c.tp/c.support)
                if c.predicted:assert c.precision==pytest.approx(c.tp/c.predicted)
        for m in ['reg','idw']:
            r=part(regression,m).iloc[0]
            err=t[m]-t.exponent
            assert len(t)==r.n and r.mae==pytest.approx(err.abs().mean())
            assert r.rmse==pytest.approx(np.sqrt((err**2).mean()))
            assert r.r2==pytest.approx(r2_score(t.exponent,t[m]))

def test_example():
    from example import trace
    trace(show=False)
