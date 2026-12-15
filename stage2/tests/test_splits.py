"""Check membership by enumerating all segment edges (no modular distance)."""
from design import *
import pytest

def direct(r,f,s,k):
    if s=='random':return f!=k
    w=int(s[5:])*10000
    a=ticks(r)
    retain=np.ones(len(a),bool)
    for center in range(k*w,3500000+1,5*w):
        retain &= (a<center-w//2-1000)|(a>center+w//2+1000)
    return retain

@pytest.mark.parametrize('s',SCHEMES)
def test_roles(s):
    r,y,z=data()
    f=assignment(r,y,s)
    if s=='random':
        for i in range(3):assert np.ptp(np.bincount(f[y==i]))<=1
    g=read('membership').query('scheme==@s')
    counts=read('fold_sizes').query('scheme==@s')
    assert len(g)==len(r)*5
    assert len(counts)==25
    assert g[g.role=='test'].r.nunique()==len(r)
    for k in range(5):
        a=g[g.fold==k]
        np.testing.assert_array_equal(a.r,r)
        mask=direct(r,f,s,k)
        np.testing.assert_array_equal(a.role,np.select([mask,f==k],['train','test'],default='buffer'))
        assert not (mask&(f==k)).any()
        seen=np.zeros(len(r),int)
        for j in range(5):
            b=counts.query('outer==@k and inner==@j')
            role=a['inner'+str(j)]
            if k==j:
                assert role.eq('skipped').all()
                continue
            tr=mask & direct(r,f,s,j)
            val=mask & (f==j)
            seen+=val
            assert not (tr&val).any()
            assert set(y[tr])==set(y[val])=={0,1,2}
            np.testing.assert_array_equal(role,np.select([tr,val,mask,f==k],['train','valid','inner_buffer','test'],default='buffer'))
            assert b.train.item()==tr.sum() and b.valid.item()==val.sum()
            assert b.inner_buffer.item()==mask.sum()-tr.sum()-val.sum()
            assert b.test.item()==(f==k).sum() and b.buffer.item()==len(r)-mask.sum()-(f==k).sum()
        np.testing.assert_array_equal(seen,mask.astype(int))

def test_coverage():
    r,y,z=data()
    a=read('oof')
    assert len(a)==4*len(r) and not a.isna().any().any()
    for s in SCHEMES:
        g=a[a.scheme==s]
        np.testing.assert_array_equal(g.r,r)
        np.testing.assert_array_equal(g.label,y)
        np.testing.assert_array_equal(g.exponent,z)
        f=assignment(r,y,s)
        np.testing.assert_array_equal(g.fold,f)
        for k in range(5):
            b=g[g.fold==k]
            good=direct(r,f,s,k)
            x=ticks(r[good])
            q=ticks(b.r)
            right=np.searchsorted(x,q).clip(0,len(x)-1)
            left=(right-1).clip(0)
            ids=np.where(q*2<=x[left]+x[right],left,right)
            np.testing.assert_array_equal(b.closest_r,r[good][ids])
            np.testing.assert_array_equal(b.nearest,y[good][ids])
            np.testing.assert_allclose(b.linear,np.interp(q,x,z[good]),atol=1e-10)

def test_tuning():
    a,b=read('tuning'),read('final_selection')
    assert len(a)==720 and len(b)==45 and set(b.scheme)=={MAIN} and b.outer.eq(-1).all()
    size=read('fold_sizes')
    r,y,z=data()
    for (s,k,m),g in pd.concat([a,b]).groupby(['scheme','outer','model']):
        opts=C['svm_scales' if m=='svm' else 'rf_leaves']
        assert sorted(g.value.unique())==opts
        assert not g.duplicated(['value','inner']).any()
        assert set(g.inner)==set(range(K))-{k}
        means=g.groupby('value').score.mean()
        np.testing.assert_allclose(g['mean'],g.value.map(means))
        selected=means.idxmin() if m=='reg' else means.idxmax()
        assert g.chosen.equals(g.value==selected)
        for j,h in g.groupby('inner'):
            if k<0:
                line=size[(size.scheme==MAIN)&(size.outer==j)&(size.inner==-1)].iloc[0]
                assert h.valid.eq(line.test).all()
            else:
                line=size[(size.scheme==s)&(size.outer==k)&(size.inner==j)].iloc[0]
                assert h.valid.eq(line.valid).all()
            assert h.train.eq(line.train).all()

def test_independent_refit():
    # Rebuild the entire main fold 0 from coordinates, compare all three outputs.
    r,y,z=data()
    train=direct(r,None,'block2',0)
    g=read('oof').query("scheme=='block2' and fold==0")
    t=read('tuning').query("scheme=='block2' and outer==0 and chosen")
    for m in TASKS:
        v=t.loc[t.model==m,'value'].iloc[0]
        fit=estimator(m,v).fit(r[train,None],(z if m=='reg' else y)[train])
        np.testing.assert_allclose(fit.predict(g.r.to_numpy()[:,None]),g[m],rtol=0,atol=1e-13)
