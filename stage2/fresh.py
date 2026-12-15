"""Independent verification, never imported by model fitting."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from design import *
from src.scan_integrator import integrate_scan, ScanSettings
from src.dynamics_classifier import classify
from src.lorenz import LorenzParameters
from src.stability import hopf_threshold

def trial(r,h,extended=False):
    p=LorenzParameters(C['grid']['sigma'],r,C['b'])
    cfg=C['extended'] if extended else dict(step=h,transient=C['transient'],measurement=C['measurement'])
    s=ScanSettings(**cfg,sample_interval=C['grid']['sample_interval'],
                   renormalization_interval=C['grid']['renormalization_interval'])
    evidence=integrate_scan(p,C['initial_state'],s)
    d=classify(p,evidence,s,C['criteria'])
    blocks=d.pop('lyapunov_blocks')
    return dict(r=r,**vars(s),**d,**{f'block_{i+1}':x for i,x in enumerate(blocks)})

def check(pair):
    g,r=pair
    return [dict(group=g,**trial(r,h)) for h in C['steps']]

def run():
    points=locations()
    trial(28.,C['steps'][0])
    sig=key(__file__,*sorted((ROOT.parent/'src').glob('*.py')))
    rows=[]
    with ProcessPoolExecutor(C['workers'],mp_context=get_context('fork')) as pool:
        for i in range(0,len(points),96):
            part=points[i:i+96]
            block=cached('fresh'+str(i),sig,lambda:[row for pair in pool.map(check,part) for row in pair])
            assert [(x['group'],x['r'],x['step']) for x in block]==[(g,r,h) for g,r in part for h in C['steps']]
            rows.extend(block)
            print('integrations',len(rows))
    a=pd.DataFrame(rows)
    save(a,'fresh_integrations')
    rh=hopf_threshold(10,C['b'])
    suspect=a.loc[(a.r<rh)&a.class_label.eq(2),'r'].unique()
    long=[trial(r,C['extended']['step'],True) for r in suspect]
    save(pd.DataFrame(long,columns=[c for c in a if c!='group']),'fresh_long')
    print('separate long checks',suspect)
if __name__=='__main__':run()
