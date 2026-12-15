from figures import *
from src.lorenz import lorenz_rhs
from scipy.integrate import solve_ivp
from src.equilibria import equilibria

def run():
    fig,(ax,bx)=plt.subplots(1,2,figsize=(8,2.5))
    t=np.arange(0.,100.001,.01)
    rows=[]
    for u,c in [([6,-12,10],blue),([6,6,18],green)]:
        paths=[]
        for change in [0.,1e-8]:
            sol=solve_ivp(lorenz_rhs,(0,100),np.array(u)+[change,0,0],args=(param(21),),method='DOP853',
                t_eval=t,rtol=1e-12,atol=1e-14,max_step=.015)
            assert sol.success
            paths.append(sol.y)
        dist=np.linalg.norm(paths[1]-paths[0],axis=0)
        np.savez_compressed(D/f"pair_{u[1]}.npz",time=t,paths=paths,distance=dist)
        rows.append(dict(x=u[0],y=u[1],z=u[2],maxdist=dist.max(),first=np.min(t[dist>=1],initial=np.inf),
                         end1=paths[0][0,-1],end2=paths[1][0,-1]))
        ax.semilogy(t,dist,color=c,label=str(tuple(u)))
    pd.DataFrame(rows).to_csv(D/'separation.csv',index=False)
    ax.legend(fontsize=8);ax.set(xlabel='时间 $t$',ylabel='两轨迹间的距离')
    for h,c in [(.005,red),(.0025,blue)]:
        d=np.load(D/f'distance_{h}.npz')['distance']
        bx.semilogy(np.arange(0,48000,15)*.05,d[:48000:15],color=c,lw=.64,label=f'$h={h}$')
    bx.set(xlabel='时间 $t$',ylabel='到最近非零平衡点的距离',ylim=(1e-12,100))
    bx.legend(fontsize=8,loc='lower left')
    save(fig,'separation')
if __name__=='__main__':run()
