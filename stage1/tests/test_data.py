from review import *
from limits import scaled,shoot
import pytest

def test_main():
    a=read('reviewed')
    h=read('attempts')
    assert a.r.tolist()==list(grid()) and not a.r.duplicated().any()
    assert a.grid_ids.tolist()==list(grid().values())
    assert not h.duplicated(['r','attempt']).any()
    np.testing.assert_array_equal(h.groupby('r').cumcount(),h.attempt)
    for c in ['class_label','lyapunov_max','reason','period_peak_lag','step','transient','measurement']:
        pd.testing.assert_series_equal(a[c],h.drop_duplicates('r',keep='last')[c].reset_index(drop=True))
    assert a.reviewed_label.fillna(-1).isin([-1,0,1,2]).all()
    assert np.isfinite(a.lyapunov_max).all()
    assert a[a.reviewed_label.isna()].r.tolist()==read('unresolved').r.tolist()
    assert a.query('1==r or 23.79<=r<24.06').reviewed_label.isna().all()
    assert a.risk.sum()==54
    assert read('runs').n.sum()==17041
    assert a.loc[a.reviewed_label==1,'reviewed_period'].notna().eq(~a.loc[a.reviewed_label==1,'lag_conflict']).all()

def test_peaks():
    a=read('scan')
    with np.load(D/'maxima.npz') as p:
        o=p['offset']
        np.testing.assert_array_equal(a.r,p['r'])
        np.testing.assert_array_equal(a.peak_count,np.diff(o))
        z=p['peaks']
        assert np.isfinite(z).all() and z.shape==(o[-1],4)
        for i,r in enumerate(a.itertuples()):
            t=z[o[i]:o[i+1],0]
            assert (np.diff(t)>0).all()
            assert (t>=r.transient+r.measurement/2).all() and (t<=r.transient+r.measurement).all()

def test_selection_and_merge():
    a=read('reviewed')
    v=read('reviews')
    h=read('attempts')
    assert set(v.r)==set(a.r)
    assert set(read('edges').r)==boundary(a)|boundary(h[h.attempt==0])
    assert set(a.loc[a.initial_label.isna(),'r'])<=set(h[h.attempt==1].r)|set(read('regular').r)
    assert set(a.loc[(a.r<RH)&a.class_label.eq(2),'r'])<=set(read('extended').r)
    assert set(read('checks').r)==set(REPS)
    assert set(read('examples').r)==set(C['examples'])
    assert a.review_count.sum()==len(h)+len(v)-2*len(a)
    g=v.assign(y=v.class_label.fillna(-1)).groupby('r').y
    valid=(g.min()==g.max())&(g.min()>=0)&~a.set_index('r').risk
    np.testing.assert_array_equal(valid,a.reviewed_label.notna())
    np.testing.assert_allclose(a.reviewed_label,g.min().where(valid),equal_nan=True)
    for f in [v,h,read('initials'),read('verify21'),read('short')]:
        np.testing.assert_allclose(f.lyapunov_max,f[['block_1','block_2','block_3','block_4']].mean(axis=1),atol=1e-12)
        assert f.sample_interval.eq(.05).all() and f.renormalization_interval.eq(.1).all()

def test_merging_conflicts():
    a=read('scan').query('r==100').copy()
    v=pd.concat([a,a.assign(period_peak_lag=6.)])
    b=decisions(a,v)
    assert b.reviewed_label.item()==1 and b.reviewed_lag.isna().all() and b.reviewed_period.isna().all()
    for label in (2.,np.nan):
        assert decisions(a,pd.concat([a,a.assign(class_label=label)])).reviewed_label.isna().all()

def test_replay():
    a=read('attempts').query('attempt==0').set_index('r')
    for r in (.5,1,21,24.4,28,99.75,100,166.3,212,350):
        row,e=trial(r)
        assert row['class_label']==a.at[r,'class_label'] or r==1
        assert row['lyapunov_max']==pytest.approx(a.at[r,'lyapunov_max'],abs=1e-12)
        np.testing.assert_array_equal(e['states'][0],IC)

def test_benchmarks():
    s=read('spectra')
    assert len(s)==27 and s.error.max()<1e-8
    for (name,r),g in s.groupby(['mode','r']):
        tag='' if name=='base' else '_'+name
        f=np.load(D/f'qr_{r:g}{tag}.npz')
        assert f['t'][-1]==2000 and len(f['t'])==round(2000/g.qr_interval.iloc[0])
        assert g['T'].tolist()==C['checkpoints']
        rates=np.sort(f['log'].cumsum(axis=0)/f['t'][:,None],axis=1)[:,::-1]
        np.testing.assert_allclose(rates[np.searchsorted(f['t'],g['T'])],g[['l1','l2','l3']],atol=1e-12)
    assert s[s.r==28].l1.between(.85,.95).all()
    assert (s[s.r==350].l1.abs()<.01).all() and (s[s.r==350].l2<0).all()
    for _,q in read('short').groupby('r'):
        assert np.all(np.diff(q.max_error)<0)
    np.testing.assert_allclose(s.loc[s.r==.5,'l1'],(-11+np.sqrt(101))/2,atol=1e-9,rtol=0)

def test_aux():
    x=read('initials_reviewed')
    assert len(x)==150 and set(x.loc[x.r==24.4,'attractor'])=={'C+','C-','chaotic'}
    assert x[x.slow_spiral_warning].reviewed_label.isna().all()
    assert len(read('search21'))==484
    d=read('verify21')
    assert len(d)==86 and d[d.id<3].n.ge(8).all() and d[d.id>=40].n.eq(0).all()
    assert set(d[(d.id<3)|(d.id>=40)].class_label)=={0}
    assert set(zip(read('long').r,read('long').step))=={(r/100,h) for r in range(2300,2411) for h in (.005,.0025)}
    assert len(read('long'))==222
    assert shoot(13.926,1e-6,.5)>0>shoot(13.927,1e-6,.5)
    assert np.ptp(read('shoot').root)<1e-7
    u=np.array([.5,1.,.4])
    e=1/np.sqrt(350)
    scale=np.array([e,10*e**2,10*e**2])
    f=lorenz_rhs(0,(u+[0,0,10])/scale,param(350))
    np.testing.assert_allclose(scaled(0,u,e),scale*e*f)
    np.testing.assert_allclose(np.array([[.5,0,-1],[0,2,.8]])@scaled(0,u,0),0,atol=1e-14)
    assert read('large_r').iloc[0].drift2_50<1e-9

def test_report_tables():
    from report_cases import PERIOD_CASES
    import subprocess,sys
    subprocess.run([sys.executable,'tables.py','--check'],check=True)
    a=read('reviewed')
    assert a.reviewed_label.fillna(-1).value_counts().to_dict()=={0:1517,1:8088,2:7339,-1:97}
    assert a.assessment.value_counts().to_dict()==dict(retained=16944,unresolved=27,
        possible_long_transient=54,disagreement=6,inconclusive_check=10)
    assert int(a.review_count.sum())==1661 and (a.review_count>0).sum()==685
    assert a.peak_count.sum()==12504735
    assert a.loc[a.r>=215.4,'reviewed_label'].eq(1).all()
    assert a.query('99.525<=r<=100.794 and reviewed_label==1').shape[0]==1270
    assert a[a.r.isin([99.524,100.795,215.35])].reviewed_label.isna().all()
    assert a.query('145<r<166').reviewed_label.fillna(-1).value_counts().to_dict()=={1:3874,2:320,-1:5}
    assert a.query('210<=r<=215').reviewed_label.fillna(-1).value_counts().to_dict()=={1:73,2:914,-1:14}
    rs=sum(PERIOD_CASES,[])
    x=read('regular').set_index('r').loc[rs]
    y=a.set_index('r').loc[rs]
    assert (x.period_peak_lag==y.reviewed_lag).all()
    assert (x.period/y.reviewed_period-1).abs().max()==pytest.approx(1.70969e-5)
    w=read('long').pivot(index='r',columns='step',values='class_label')
    assert list(w[w.iloc[:,0]!=w.iloc[:,1]].index)==[23.79,23.82,23.89,23.91]
    assert read('extended').query("class_label==0").r.tolist()==[23.805,23.82,23.915]
    assert len(read('verify21'))==86
    assert read('sensitivity166').class_label.eq(2).all()
    assert read('rhythm').runs8.tolist()==[0,1,74,39,1]
    assert read('initials_reviewed').query('r==24.4').reviewed_label.value_counts().to_dict()=={0:3,2:4}

def test_recorded_trials():
    h=read('attempts')
    v=read('reviews')
    for name,d in v.groupby('source'):
        raw=read(name)
        sel=raw[raw.r.isin(grid())]
        assert len(d)==len(sel)
        columns=['r','step','transient','measurement','class_label','period_peak_lag','period','lyapunov_max']
        def order(x):return x[columns].sort_values(columns[:4]).reset_index(drop=True)
        pd.testing.assert_frame_equal(order(sel),order(d),check_dtype=False)
    assert len(h)+len(v)-len(grid())==18702
    assert len(h)+sum(len(read(n)) for n in ['regular','further','extended','edges','long','checks','examples','initials','search21','verify21','sensitivity166','short'])==19438
    assert set(read('regular').r)|set(h[h.attempt==1].r)==set(read('reviewed').query('boundary or representative or initial_unknown or below_hopf').r)
    for r in C['examples']:
        data=np.load(D/f'example_{r}.npz')
        np.testing.assert_array_equal(data['states'],data['drawing'][::5])
        assert len(data['log_stretches'])==13600

def test_files_and_pdf():
    import re,subprocess
    tex=Path('report/stage1.tex').read_text()
    for img in re.findall(r'\\pic(?:\[.*?\])?\{(.*?)\}',tex):
        assert Path(f'figures/{img}.png').stat().st_size>10000
    for file,n in [('report/stage1.pdf',20),('results/atlas.pdf',23)]:
        info=subprocess.check_output(['pdfinfo',file],text=True)
        assert int(re.search(r'Pages:\s+(\d+)',info).group(1))==n
    log=Path('report/stage1.log').read_text()
    assert all(x not in log for x in ['Overfull','Underfull','Missing character','undefined references','Warning:','LaTeX Error'])
    pdf=subprocess.check_output(['pdftotext','-layout','report/stage1.pdf','-'],text=True)
    assert all(x in pdf for x in ['99.525','100.794','0.903275','8088','7339','1517','9.5.6','9.5.5'])
