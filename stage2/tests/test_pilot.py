from design import *
from fresh import trial
import pytest

def test_input():
    r,y,z=data()
    assert len(r)==16944 and np.bincount(y).tolist()==[1517,8088,7339]
    assert np.isfinite(z).all() and not np.any((r>=23.79)&(r<24.06))
    assert len(locations())==780

def test_edges():
    r=np.array([98.899,98.9,99,100,100.999,101,101.1,101.101])
    f=assignment(r,None,MAIN)
    assert f.tolist()==[4,4,0,0,0,1,1,1]
    assert allowed(r,f,0,MAIN).tolist()==[True]+[False]*6+[True]

def test_baseline():
    u=baseline(np.array([1.,1.002,3.]),np.array([0,1,2]),np.array([1.,2.,3.]),np.array([0,1.001,1.0019,4]))
    assert u.nearest.tolist()==[0,0,1,2]
    np.testing.assert_allclose(u.linear,[1,1.5,1.95,3])

@pytest.mark.parametrize('kind',TASKS)
def test_feature(kind):
    r,y,z=data()
    a=estimator(kind,1 if kind!='svm' else .1).fit(r[::100,None],(z if kind=='reg' else y)[::100])
    assert a.n_features_in_==1 and np.isfinite(a.predict(r[1::100,None])).all()

@pytest.mark.parametrize('r,label',[(.5,0),(28,2),(100,1)])
def test_integrate(r,label):
    for h in C['steps']:
        row=trial(r,h)
        assert row['class_label']==label
        assert row['lyapunov_max']==pytest.approx(np.mean([row['block_'+str(i)] for i in range(1,5)]))
