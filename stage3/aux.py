"""Independent DOP853 + QR, seven starts, two resolution cuts."""
from stage3.sweep import *
from fractions import Fraction
from src.lyapunov import calculate_spectrum, LyapunovSettings
from src.equilibria import equilibria
from src.lorenz import lorenz_rhs
from scipy.integrate import solve_ivp

def reference(pair):
    s,r=pair
    p=LorenzParameters(s,r,B)
    result=calculate_spectrum(p,IC,LyapunovSettings(**C['spectrum']),(250.,))
    qr=result.ordered_spectrum
    np.savez_compressed(D/f'qr_{s}_{r}.npz',t=result.time,log=result.log_stretches,rates=qr)
    a,b,c=qr[-1]
    row,e=trial(s,r,C['benchmark'])
    ref=solve_ivp(lorenz_rhs,(0,.5),IC,args=(p,),method='DOP853',rtol=1e-12,atol=1e-14,
                  t_eval=np.arange(11)*.05,max_step=.1)
    assert ref.success
    coarse,base=trial(s,r)
    def err(seq):
        return np.linalg.norm(seq-ref.y.T,axis=1).max()/np.linalg.norm(ref.y.T,axis=1).max()
    return dict(**row,**C['spectrum'],l1=a,l2=b,l3=c,l1_250=qr[len(qr)//2-1,0],
                divergence=-(s+1+B),sum_error=abs(a+b+c+s+1+B),
                coarse_max=coarse['lyapunov_max'],error_initial=err(base['states'][:11]),
                error_fine=err(e['states'][:101:10]))

def other(item):
    s,r,i,x0=item
    row,_=trial(s,r,C['other'],x0)
    return dict(id=i,x0=x0[0],y0=x0[1],z0=x0[2],**row)

def starts():
    for s in C['aux_sigmas']:
        b=Fraction(8,3)
        H=s*(s+b+3)/(s-b-1)
        for r in sorted(set(C['aux_r']+[float(H+Fraction(str(d))) for d in C['aux_offsets']])):
            cp,cm=equilibria(LorenzParameters(s,r,B))[1:]
            for i,x in enumerate([IC,[0,1,0],[-8,8,30],[8,8,25],[15,-10,35],cp+[.1,0,0],cm+[.1,0,0]]):
                yield s,r,i,x

def cut(job):
    s,r,h=job
    return trial(s,r,C['verification']|dict(step=h))[0]

def run():
    trial(10.,28.)
    with ProcessPoolExecutor(24,mp_context=get_context('fork')) as pool:
        fs=[pool.submit(reference,(s,r)) for s in C['validation_sigmas'] for r in C['validation_r']]
        a=pd.DataFrame(pool.map(other,list(starts())))
        save(a,'initial_states')
        b=a.assign(cat=a.class_label.fillna(-1).astype(int))
        out=pd.crosstab([b.sigma,b.r],b.cat).reindex(columns=[0,1,2,-1],fill_value=0)
        out.columns=['eq','periodic','chaotic','unresolved']
        out['mixed']=(out.iloc[:,:3]>0).sum(axis=1)>1
        save(out.reset_index(),'initial_summary')
        print('starts',len(a),len(out),out.mixed.sum())
        jobs=[(s,r,h) for r,*bounds in C['fine_cuts'] for s in axis(bounds) for h in C['cut_steps']]
        u=pd.DataFrame(pool.map(cut,jobs))
        save(u,'cut_runs')
        g,f=[u[u.step==h].reset_index(drop=True) for h in C['cut_steps']]
        assert g[KEY].equals(f[KEY])
        ok=g.class_label.eq(f.class_label)
        f['confirmed']=f.class_label.where(ok)
        f['confirmed_lag']=f.period_peak_lag.where(ok & f.class_label.eq(1) & f.period_peak_lag.eq(g.period_peak_lag))
        f['coarse_period']=g.period
        f['delta_period']=(g.period-f.period).abs().where(f.confirmed_lag.notna())
        save(f,'cuts')
        print(pd.crosstab(f.r,f.confirmed.fillna(-1)))
        q=pd.DataFrame([t.result() for t in fs])
        save(q,'spectra')
        print(q[['sigma','r','l1','l2','l3','sum_error','error_initial','error_fine']].to_string(index=False))
if __name__=='__main__':run()
