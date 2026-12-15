from stage3.sweep import *
from src.scan_integrator import integrate_scan as ordinary
import pytest

def test_grid():
    a=grid()
    assert a.shape==(287041,2) and not a.duplicated().any()
    assert a[a.sigma==10].r.tolist()==[i/20 for i in range(7001)]
    assert a.sigma.unique().tolist()==[6+i/4 for i in range(41)]

@pytest.mark.parametrize('s,r,label',[(10,.5,0),(10,1,None),(10,28,2),(10,100,1),(10,350,1),(16,350,2)])
def test_same(s,r,label):
    row,e=trial(s,r)
    assert row['class_label']==label
    assert e['log_stretches'][1600:].sum()/480==row['lyapunov_max']
    assert len(e['states'])==12801
    other=ordinary(LorenzParameters(float(s),float(r),B),IC,ScanSettings(**{k:I[k] for k in ScanSettings.__annotations__}))
    for k in e:np.testing.assert_array_equal(e[k],other[k])

def test_bad():
    with pytest.raises(ValueError):trial(10,28,initial=[np.nan,0,0])
    with pytest.raises(ValueError):trial(10,28,dict(step=.003))
    with pytest.raises(ValueError):trial(10,float('inf'))
