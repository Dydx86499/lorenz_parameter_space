import sys,subprocess
import joblib
import pytest
from sklearn.metrics import confusion_matrix, f1_score, r2_score
from design import *
from evaluate import predict,subsets,window
from fresh import trial

def test_independent_points():
    g=read('fresh')
    d=read('fresh_integrations')
    expected=set(range(2475,3500000,5000))|set(range(980225,1020000,500))
    assert len(g)==len(expected)==780 and set(ticks(g.r))==expected
    assert expected.isdisjoint(ticks(source().r))
    assert len(d)==1560 and not d.duplicated(['r','step']).any()
    assert d.transient.eq(400).all() and d.measurement.eq(960).all()
    assert d.sample_interval.eq(.05).all() and d.renormalization_interval.eq(.1).all()
    assert set(d.step)=={.00125,.0025}
    for h,k in [(.0025,'coarse_label'),(.00125,'fine_label')]:
        part=d[d.step==h].sort_values('r')
        np.testing.assert_array_equal(part.r,g.r)
        np.testing.assert_array_equal(part.class_label,g[k])
        if h==.00125:np.testing.assert_array_equal(part.lyapunov_max,g.exponent)
    scored=g.coarse_label.eq(g.fine_label)&~g.r.between(23.79,24.06,inclusive='left')
    assert g.status.eq('verified').equals(scored)
    assert g.label.equals(g.fine_label.where(scored))
    assert g[~scored].r.tolist()==[99.5225]
    assert g.groupby('scheme').label.count().to_dict()==dict(regular=700,local=79)
    long=read('fresh_long')
    assert long.r.tolist()==[24.2475] and long.class_label.eq(2).all()
    assert long.measurement.eq(4800).all() and long.transient.eq(1200).all()

@pytest.mark.parametrize('r',[24.2475,99.5225,100.0225])
def test_recompute_fresh(r):
    a=read('fresh_integrations')
    for h in C['steps']:
        x=trial(r,h)
        b=a[(a.r==r)&(a.step==h)].iloc[0]
        assert x['reason']==b.reason and abs(x['lyapunov_max']-b.lyapunov_max)<1e-12

def test_model_inputs():
    r,y,z=data()
    ids=json.loads((M/'parameters.json').read_text())
    assert ids==dict(reg=1,rf=1,svm=2)
    q=read('fresh')
    x=predict(q.r.to_numpy())
    for c in x:np.testing.assert_allclose(x[c],q[c],atol=1e-13)
    t=read('final_selection')
    for m in TASKS:
        model=joblib.load(M/(m+'.joblib'))
        assert model.n_features_in_==1
        assert t.loc[(t.model==m)&t.chosen,'value'].unique().tolist()==[ids[m]]
        assert model.class_weight is None if m!='reg' else not hasattr(model,'classes_')
        if m=='svm':
            assert model.C==10 and model.gamma==1/8
            np.testing.assert_array_equal(model.support_vectors_[:,0],r[model.support_])
        else:
            assert model.n_estimators==160 and model.min_samples_leaf==1
            assert model.random_state==20261213
    a=np.load(M/'baselines.npz')
    for k,v in [('r',r),('label',y),('exponent',z)]:np.testing.assert_array_equal(a[k],v)

def test_all_scores():
    b,c,d,e=[read(n) for n in ['metrics','confusion','per_class','regression']]
    valid=read('fresh').query("status=='verified'")
    diag=read('diagnostics')
    lo,hi=window(source())
    assert (lo,hi)==(99.525,100.794)
    count=0
    for src,folded in [(diag,True),(valid,False)]:
        for s,g in src.groupby('scheme'):
            for name,a in subsets(g,lo,hi,folded):
                if not len(a):continue
                count+=1
                def part(df,m):return df[(df.scheme==s)&(df.subset==name)&(df.model==m)]
                labels=np.unique(a.label)
                for m in CLASSIFIERS:
                    key=part(b,m).iloc[0]
                    assert key.n==len(a) and key.correct==(a.label==a[m]).sum()
                    assert key.accuracy==pytest.approx(key.correct/key.n)
                    assert key.macro_classes==len(labels)
                    assert key.macro_f1==pytest.approx(f1_score(a.label,a[m],labels=labels,average='macro'))
                    cm=confusion_matrix(a.label,a[m],labels=[0,1,2])
                    np.testing.assert_array_equal(part(c,m).iloc[:,-3:],cm)
                    assert key.periods==cm[1].sum()==key.found+key.missed
                    assert key.found==cm[1,1] and key.false_alarm==cm[:,1].sum()-key.found
                    for row in part(d,m).itertuples():
                        k=row.label
                        assert row.support==cm[k].sum() and row.predicted==cm[:,k].sum()
                        if row.support:assert row.recall==pytest.approx(cm[k,k]/row.support)
                        if row.predicted:assert row.precision==pytest.approx(cm[k,k]/row.predicted)
                for m in ['reg','linear']:
                    v=part(e,m).iloc[0]
                    err=a[m]-a.exponent
                    assert v.n==len(a)
                    assert v.mae==pytest.approx(abs(err).mean())
                    assert v.rmse==pytest.approx(np.sqrt((err**2).mean()))
                    if len(a)>1:assert v.r2==pytest.approx(r2_score(a.exponent,a[m]))
    assert len(b)==3*count and len(c)==len(d)==9*count and len(e)==2*count

def test_narrow():
    a=read('oof')
    w=a[a.r.between(99.525,100.794)]
    assert w.label.eq(1).all() and len(w)==4*1270
    for s,totals in zip(SCHEMES,[[1270]*3,[794,794,1123],[0]*3,[0]*3]):
        g=w[w.scheme==s]
        assert [g[m].eq(1).sum() for m in CLASSIFIERS]==totals
    raw=source().query('99.525<=r<=100.794')
    assert raw.reviewed_lag.value_counts().to_dict()=={3:816,6:353,12:82,24:18,48:1}
    for row in read('window_peaks').itertuples():
        q=w[(w.scheme==row.scheme)&w.r.between(row.lo,row.hi)]
        assert row.n==len(q) and row.missed==sum(q[row.model]!=1)
    g=a.query("scheme=='block2' and 98<=r<=102")
    assert (g[CLASSIFIERS]==2).all().all() and g.label.eq(1).sum()==1314
    assert len(read('diagnostics').query("scheme=='block2' and window and not near_boundary"))==1075

def test_tables():
    subprocess.run([sys.executable,'tables.py','--check'],check=True)
