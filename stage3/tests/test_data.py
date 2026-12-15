from stage3.sweep import *
from stage3.analyze import decide
import pytest
import subprocess,sys

@pytest.fixture(scope='module')
def m():return read('reviewed')

def test_roles(m):
    assert m[KEY].equals(grid())
    assert np.isfinite(m.lyapunov_max).all()
    assert m.reviewed_label.fillna(-1).value_counts().to_dict()=={-1:667,0:20333,1:107093,2:158948}
    assert m.all_runs.sum()==337177
    assert m[m.reviewed_label.isna()][KEY].reset_index(drop=True).equals(read('unresolved')[KEY])
    y=m.label1.fillna(-1)
    edge=np.zeros(len(m),bool)
    for k in KEY:
        for n in [-1,1]:
            v=y.groupby(m[k]).shift(n)
            edge|=v.notna()&v.ne(y)
    assert np.array_equal(edge & m.r.ne(1),m.edge)
    assert m[m.control].groupby('label1').size().tolist()==[50]*3
    assert m.verify.sum()==48708 and m.extended.sum()==178
    assert m.query("r==1 or risk or conflict or insufficient or late").reviewed_label.isna().all()
    assert m[m.below_hopf_chaos].subcritical.all()
    assert m[m.lag_conflict].reviewed_lag.isna().all()
    q=m[m.r.between(19,32)]
    idx=set(q[q.label1==2].groupby('sigma').head(2).index)|set(q.index[q.label1.isna()|q.r.eq(24.4)])
    assert idx==set(m.index[m.extended])

def test_evidence(m):
    a,b,c,d=[read(k) for k in ['initial','verification','third','extended']]
    assert len(c)==1072 and not d.duplicated(KEY+['step']).any()
    assert len(d)==356 and set(d.step)=={.005,.0025}
    for i,g in enumerate([a,b,c,d[d.step==.005],d[d.step==.0025]],1):
        assert not g.duplicated(KEY).any()
        assert np.isfinite(g.lyapunov_max).all()
        np.testing.assert_allclose(g.lyapunov_max,g.filter(regex='^block_').mean(axis=1),atol=1e-12)
        pair=m.merge(g,on=KEY,suffixes=('','_calc'),validate='1:1')
        assert len(pair)==len(g)
        np.testing.assert_array_equal(pair[f'label{i}'],pair.class_label_calc)
        np.testing.assert_array_equal(pair[f'exponent{i}'],pair.lyapunov_max_calc)
    final=pd.concat([a,b,c]).drop_duplicates(KEY,keep='last').sort_values(KEY)
    np.testing.assert_array_equal(m.lyapunov_max,final.lyapunov_max)
    y=m[['label1','label2','label3']]
    take=(m.r.ne(1)&m.class_label.notna()&y.nunique(axis=1).eq(1)&(~m.verify|y.count(axis=1).ge(2))
          &~m.stage1_hold&~m.late&~m.slow&~m.risk)
    np.testing.assert_array_equal(m.reviewed_label,m.class_label.where(take))

def test_bands(m):
    for f in ['periodic_runs','peak_runs']:
        g=read(f)
        assert (g.n==np.rint(20*(g.hi-g.lo))+1).all()
        ids=np.concatenate([np.arange(round((s-6)*4)*7001+round(lo*20),round((s-6)*4)*7001+round(hi*20)+1)
                            for s,lo,hi in g[['sigma','lo','hi']].values])
        np.testing.assert_array_equal(ids,m.index[m.reviewed_label==1])
        if f=='peak_runs':np.testing.assert_array_equal(m.reviewed_lag.iloc[ids],np.repeat(g.lag.values,g.n.values))
    a=read('by_sigma')
    assert (a[['eq','periodic','chaotic','unresolved']].sum(axis=1)==7001).all()
    np.testing.assert_allclose(a.filter(regex='_length$').sum(axis=1),350)
    assert read('plane').area.sum()==pytest.approx(3500)
    o=read('overlap')
    assert len(o)==7001 and o.raw_match.all() and o.raw_diff.eq(0).all()
    assert o.loc[~o.final_match,'r'].tolist()==[59.25,90.2,128.95,206.65,211.2]

def test_aux():
    a=read('cuts')
    assert len(a)==402 and a.confirmed.isna().sum()==4
    assert not a.duplicated(KEY).any()
    b=read('cut_runs')
    assert len(b)==804 and not b.duplicated(KEY+['step']).any()
    for k in ['class_label','period_peak_lag']:
        x,y=[b.loc[b.step==h,k].reset_index(drop=True) for h in C['cut_steps']]
        np.testing.assert_array_equal(x.where(x.eq(y)&a.confirmed.notna()),a.confirmed if k=='class_label' else a.confirmed_lag)
    u=read('cut_overlap')
    assert len(u)==6 and u.confirmed.eq(u.reviewed_label).all()
    np.testing.assert_array_equal(u.confirmed_lag,u.reviewed_lag)
    x=read('initial_states')
    assert len(x)==455 and x.groupby(KEY).id.nunique().eq(7).all()
    q=read('benchmark_comparison')
    assert len(q)==15 and q.sum_error.max()<1e-8 and q.error_fine.lt(q.error_initial).all()
    for t in q.itertuples():
        d=np.load(D/f'qr_{int(t.sigma)}_{int(t.r)}.npz')
        assert d['t'][-1]==500
        np.testing.assert_allclose(np.sort(d['log'].sum(axis=0)/500)[::-1],[t.l1,t.l2,t.l3])

@pytest.mark.parametrize('s,r',[(6,26.7),(10,100),(12,200),(16,350)])
def test_recheck(m,s,r):
    from src.scan_integrator import integrate_scan as original
    g=m[(m.sigma==s)&(m.r==r)].iloc[0]
    cfg=ScanSettings(**{k:g[k] for k in ScanSettings.__annotations__})
    p=LorenzParameters(float(s),float(r),B)
    row=classify(p,original(p,IC,cfg),cfg,C['criteria'])
    assert row['reason']==g.reason and abs(row['lyapunov_max']-g.lyapunov_max)<1e-13

def test_table_values():
    subprocess.run([sys.executable,'tables.py','--check'],check=True)
