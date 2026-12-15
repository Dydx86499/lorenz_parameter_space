"""Section returns near the saddle, and the scaled large-r limit."""
from scan import *
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from src.lorenz import lorenz_rhs

def shoot(r,delta,level,store=False):
    lp,lm=(-11+np.array([1,-1])*np.sqrt(81+40*r))/2
    def cross(t,u,p): return u[2]-level
    cross.direction=-1
    cross.terminal=True
    sol=solve_ivp(lorenz_rhs,(0,10),delta*np.array([1,1+lp/10,0]),args=(param(r),),
                  method='DOP853',rtol=2e-12,atol=1e-14,events=cross,max_step=.01)
    assert sol.status==1
    x,y,z=sol.y[:,-1]
    if store: np.savez(D/f'shoot_{r}.npz',t=sol.t,u=sol.y)
    return (y-(1+lm/10)*x)*10/(lp-lm)

def scaled(s,u,e):
    x,y,z=u
    return [y-10*e*x,-x*z-e*y,x*y-C['b']*e*(z+10)]

def invariants(u):
    x,y,z=u
    return np.array([x*x/2-z,y*y+z*z])

def run():
    rows=[]
    for d in C['shoot']['deltas']:
        for h in C['shoot']['levels']:
            lo,hi=C['shoot']['bracket'] if h>=.5 else (root-1e-6,root+1e-6)
            root=brentq(shoot,lo,hi,args=(d,h),xtol=1e-12)
            rows.append(dict(delta=d,z=h,root=root,lo=lo,hi=hi,left=shoot(lo,d,h),
                             right=shoot(hi,d,h)))
    for r in (13.926,13.927,root): shoot(r,1e-6,.1 if r==root else .5,True)
    pd.DataFrame(rows).to_csv(D/'shoot.csv',index=False)
    rows=[]
    s=np.linspace(0,50,5001)
    paths={'s':s}
    for r in [np.inf,*C['scaled']['finite']]:
        sol=solve_ivp(scaled,(0,50),C['scaled']['initial'],args=(1/np.sqrt(r),),method='DOP853',
                      t_eval=s,rtol=1e-12,atol=1e-14)
        assert sol.success
        paths[str(r)]=sol.y
        inv=invariants(sol.y)
        change=np.abs(inv-inv[:,0:1])
        diff=np.linalg.norm(sol.y-paths['inf'],axis=0)
        rows.append(dict(r=r,error10=max(diff[:1001]),error50=max(diff),
                         drift1=max(change[0,:1001]),drift2=max(change[1,:1001]),
                         drift1_50=max(change[0]),drift2_50=max(change[1])))
    pd.DataFrame(rows).to_csv(D/'large_r.csv',index=False)
    np.savez_compressed(D/'large_r.npz',**paths)
if __name__=='__main__': run()
