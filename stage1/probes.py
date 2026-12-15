"""Independent checks of grid decisions and textbook examples."""
from scan import *
from src.equilibria import equilibria
from src.stability import hopf_threshold
RH=hopf_threshold(C['grid']['sigma'],C['b'])
CASES=C['examples']
def case(r):
    # Extra samples for drawing only. The classifier sees the standard 0.05 mesh.
    cfg=C['edge']
    settings=ScanSettings(**({k:I[k] for k in ScanSettings.__annotations__}|cfg))
    e=integrate_scan(param(r),IC,ScanSettings(**(asdict(settings)|dict(sample_interval=.01))))
    e['drawing']=e['states']
    e['states']=e['drawing'][::5]
    row=classify(param(r),e,settings,C['criteria'])
    rates=row.pop('lyapunov_blocks')
    row=dict(r=r,**asdict(settings),**row,**{f'block_{j+1}':v for j,v in enumerate(rates)})
    np.savez_compressed(D/f'example_{r}.npz',**e)
    return row

def comparison(r):
    return [trial(r,IC,o)[0] for o in ({},dict(step=.0025),I['retries'][1])]

def initial(task):
    r,name,x0=task
    row,e=trial(r,x0,C['initial_run'])
    x=e['states'][:,0]
    n=round(50/row['sample_interval'])
    switches=np.flatnonzero(x[1:]*x[:-1]<0)+1
    t=e['log_stretches'][:200].sum()/20
    if r in [21.,24.4]:
        np.savez_compressed(D/f'initial_{r}_{name}.npz',states=e['states'][:4001],log=e['log_stretches'][:2000])
    return dict(id=name,x0=x0[0],y0=x0[1],z0=x0[2],switches50=(switches<=n).sum(),
                last_switch=switches[-1]*.05 if switches.size else 0.,rate20=t,**row)

def run():
    trial(28)
    tasks=[]
    for r in sorted(C['initial_cases']+[RH]):
        cp,cm=equilibria(param(r))[1:]
        pts=[IC,[0,1,0],[-8,8,30],[8,8,25],[15,-10,35],cp+[.1,0,0],cm+[.1,0,0]]
        if r==21.:
            pts.extend([[0,y,0] for y in [.1,.2,.3,.4,.5,.6,.7,.8,.9,1.1,1.2,1.5,2,3,4,5,6,7,8,9,10]])
            pts.extend([[s,s,z] for s,z in [(6,18),(8,20),(-7,19)]])
        tasks.extend((r,i,p) for i,p in enumerate(pts))
    check=REPS
    with ProcessPoolExecutor(16,mp_context=get_context('fork')) as pool:
        for f,items,name in [(case,CASES,'examples'),(initial,tasks,'initials'),(comparison,check,'checks')]:
            rows=list(pool.map(f,items))
            if f==comparison: rows=[v for h in rows for v in h]
            pd.DataFrame(rows).to_csv(D/f'{name}.csv',index=False)
            print(name,len(rows),flush=True)
if __name__=='__main__': run()
