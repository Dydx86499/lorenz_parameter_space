from design import *
import pytest
from audit import enumerate_blocks
from src.scan_integrator import integrate_scan,ScanSettings
from src.lorenz import LorenzParameters
from src.dynamics_classifier import classify

def test_every_role():
    x,y,z=data()
    pd.testing.assert_frame_equal(source(),read('selection'))
    m=read('folds')
    assert len(m)==50 and not m.duplicated(['scheme','outer','inner']).any()
    f,guard=enumerate_blocks(x)
    saved=pd.read_csv(D/'membership.csv',chunksize=len(x),float_precision='round_trip')
    counts={s:np.zeros(len(x),int) for s in SCHEMES}
    for frame in saved:
        s=frame.scheme.iloc[0]
        k=frame.fold.iloc[0]
        assert frame.scheme.eq(s).all() and frame.fold.eq(k).all()
        np.testing.assert_array_equal(frame[KEY].values,x)
        group,permit=partition(s) if s=='random' else (f,guard)
        tr=permit[k]
        te=group==k
        counts[s]+=te
        np.testing.assert_array_equal(frame.role,np.where(te,'test',np.where(tr,'train','guard')))
        for j in range(K):
            got=frame[f'inner{j}']
            if k==j:
                assert got.eq('skipped').all()
                a,v=tr,te
            else:
                a=tr&permit[j]
                v=tr&(group==j)
                np.testing.assert_array_equal(got,np.select([a,v,tr],['train','valid','inner_guard'],default=frame.role))
            assert not (a&v).any() and not (a&te).any()
            z=m[(m.scheme==s)&(m.outer==k)&(m.inner==(-1 if k==j else j))].iloc[0]
            assert z.train==a.sum() and z.test==te.sum()
            assert z.valid==(0 if k==j else v.sum())
            assert z.guard==(~tr&~te).sum() and z.inner_guard==(tr&~a&~v).sum()
            np.testing.assert_array_equal([z.n0,z.n1,z.n2],np.bincount(y[v]))
            assert z.min_guard_distance>(1 if s=='spatial' else 0)
    for t in counts.values():assert (t==1).all()

def test_independent():
    a,b,h=[read(k) for k in ['independent','independent_runs','long_checks']]
    expected={(6125+i*500,2500+5000*j) for i in range(20) for j in range(70)}
    expected|={(9025+i*100,93175+350*j) for i in range(20) for j in range(40)}
    assert set(map(tuple,ticks(a[KEY])))=={(10*s,10*r) for s,r in expected}
    assert len(a)==2200 and len(b)==4400 and len(h)==3
    assert not b.duplicated(KEY+['step']).any() and not a.duplicated(KEY).any()
    assert a[KEY].merge(source()[KEY],on=KEY).empty
    assert b.measurement.eq(960).all() and b.transient.eq(400).all()
    assert h.measurement.eq(4800).all() and h.transient.eq(1200).all() and h.step.eq(.0025).all()
    assert b.sample_interval.eq(.05).all() and b.renormalization_interval.eq(.1).all()
    for step,k in [(.0025,'coarse'),(.00125,'fine')]:
        g=b[b.step==step]
        np.testing.assert_array_equal(g[KEY],a[KEY])
        np.testing.assert_array_equal(g.class_label,a[k+'_label'])
        np.testing.assert_array_equal(g.lyapunov_max,a['exponent' if k=='fine' else 'coarse_exponent'])
    prob=b[b.class_label.eq(2)&(b.r<b.rH)][KEY].drop_duplicates()
    assert len(prob)==len(h.merge(prob,on=KEY))==3
    assert h.class_label.eq(2).all() and not a.risk.any()
    v=a.coarse_label.eq(a.fine_label)
    assert a.label.notna().equals(v) and a.status.eq('verified').equals(v)
    assert a.groupby('group').label.count().to_dict()==dict(window=799,**{'global':1399})
    assert a[~v][KEY].values.tolist()==[[14.125,242.5],[10.725,103.675]]
    assert a[~v][KEY].reset_index(drop=True).equals(read('unresolved')[KEY])

@pytest.mark.parametrize('s,r',[(14.125,242.5),(10.725,103.675),(6.125,27.5),(10.025,100.175)])
def test_independent_reintegration(s,r):
    cfg=yaml.safe_load((ROOT.parent/'stage3/settings.yaml').read_text())
    arg=LorenzParameters(s,r,8/3)
    b=pd.concat([read('independent_runs'),read('long_checks')])
    rows=b[(b.sigma==s)&(b.r==r)]
    assert len(rows)>=2
    for v in rows.itertuples():
        c=ScanSettings(**{k:getattr(v,k) for k in ScanSettings.__annotations__})
        e=integrate_scan(arg,[1.,1.,1.],c)
        d=classify(arg,e,c,cfg['criteria'])
        assert d['reason']==v.reason
        assert abs(d['lyapunov_max']-v.lyapunov_max)<1e-12
        np.testing.assert_allclose(d['lyapunov_blocks'],[v.block_1,v.block_2,v.block_3,v.block_4],atol=1e-12)
