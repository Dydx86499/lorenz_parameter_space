import pytest
from design import *
from baselines import baseline,neighbors
from train import pick

def test_source():
    x,y,z=data()
    assert x.shape==(286374,2) and np.isfinite(z).all()
    assert np.array_equal(x,source().query('eligible')[KEY].values)
    assert points().group.value_counts().to_dict()=={'global':1400,'window':800}
    assert ticks(points()[KEY]).shape==(2200,2)

def test_blocks():
    b=blocks([[9.375,87.5],[10.625,112.5],[10,100],[9.3749,87.4999]])
    np.testing.assert_array_equal(b,[[0,0],[1,1],[0,0],[-1,-1]])
    x=data()[0]
    tr,te=split('spatial',0)
    assert not tr[(abs(x[:,0]-10)<=1.125)&(abs(x[:,1]-100)<=17.5)].any()
    assert te[(abs(x[:,0]-10)<=.625)&(x[:,1]>=87.5)&(x[:,1]<112.5)].all()
    for s in SCHEMES:
        f,a=partition(s)
        assert np.all(np.bincount(f)>0)
        for k in range(K):
            tr,te=split(s,k)
            assert not (tr&te).any()
            for j in range(K):
                if j==k:continue
                t,u=split(s,k,j)
                assert not ((t&u)|((t|u)&~tr)).any()
                assert (np.bincount(data()[1][u],minlength=3)>0).all()

def test_tie():
    x=np.array([[6,10],[6,15],[6,20],[6,25],[6,30],[6.25,20],[6.5,20]])
    y=np.arange(len(x))
    a=baseline(x,y,y,[[6,17.5],[6.125,20]])
    assert a.nearest.tolist()==[1,2]
    assert a.idw.iloc[0]==pytest.approx(1.5)
    with pytest.raises(AssertionError):neighbors(x,x[:1])

def test_tuning_tie():
    for m in C['models']:
        df=pick([dict(scheme='spatial',outer=0,model=m,value=v,weight=w,score=1)
                 for v,w in candidates(m) for _ in range(4)])
        b=df[df.selected].iloc[0]
        assert (b.value,b.weight)==(1,'uniform')

def test_candidate_counts():
    assert {m:len(candidates(m))*45+11 for m in C['models']}=={'svm':281,'rf':191,'reg':101}

def test_every_rectangle():
    from audit import enumerate_blocks
    f,g=enumerate_blocks(data()[0])
    actual,allowed=partition('spatial')
    np.testing.assert_array_equal(f,actual)
    np.testing.assert_array_equal(g,allowed)
