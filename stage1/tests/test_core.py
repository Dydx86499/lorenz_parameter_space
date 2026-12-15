from scan import *
import pytest

def test_union():
    g=grid()
    assert len(g)==17041 and list(g)==sorted(g)
    assert [sum(s[0]==str(i) for s in g.values()) for i in range(6)]==[7001,360,900,3920,3960,900]
    assert g[100]=='0+3' and g[350]=='0'

@pytest.mark.parametrize('r,label',[(.5,0),(1,None),(28,2),(100,1),(350,1)])
def test_pilot(r,label):
    row,e=trial(r)
    assert row['class_label']==label
    assert len(e['states'])==12801 and len(e['log_stretches'])==6400
    assert np.mean([row[f'block_{i}'] for i in range(1,5)])==pytest.approx(row['lyapunov_max'])
    assert e['log_stretches'][1600:].sum()/480==pytest.approx(row['lyapunov_max'])
    if label==1:
        assert row['period_peak_lag']==(2 if r==350 else 3)
        assert np.any(abs(e['peaks'][:,0]/.05-np.rint(e['peaks'][:,0]/.05))>.1)
    print(r,label,row['lyapunov_max'])

def test_bad_inputs():
    with pytest.raises(ValueError):trial(28,[np.inf,0,0])
    with pytest.raises(ValueError):trial(np.nan)
    with pytest.raises(ValueError):trial(28,override={'step':.003})
