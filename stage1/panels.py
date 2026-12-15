from figures import *
from review import read

def maps():
    fig,axes=plt.subplots(1,3,figsize=(8.2,2.75))
    for ax,r in zip(axes,[28,100,166]):
        p=np.load(D/f'example_{r}.npz')['peaks']
        p=p[p[:,0]>=400]
        ax.scatter(p[:-1,3],p[1:,3],s=3 if r==28 else 14,c=np.where(p[:-1,1]>0,red,blue),lw=0)
        ax.set(xlabel='$z_n$',ylabel='$z_{n+1}$',title=f'$r={r}$')
    save(fig,'maps')

def periods():
    a=read('reviewed')
    fig,axs=plt.subplots(2,2,figsize=(8,3.6),sharex='col')
    for (ax,bx),(lo,hi) in zip(axs.T,[(99.5,100.82),(146.75,148.6)]):
        g=a[a.r.between(lo,hi)]
        ax.scatter(g.r,g.reviewed_lag,s=9,lw=0,c=blue)
        bx.scatter(g.r,g.reviewed_period,s=9,lw=0,c=green)
        for p in (ax,bx):
            p.scatter(g.loc[g.reviewed_label.isna(),'r'],np.zeros(g.reviewed_label.isna().sum()),marker='x',s=18,c=gold,lw=1)
            p.ticklabel_format(axis='x',useOffset=False)
        ax.set(ylabel='峰数 $m$',xlim=(lo,hi))
        bx.set(ylabel='周期 $P$',xlabel='参数 $r$')
    save(fig,'periods')

def controls():
    fig,axs=plt.subplots(3,2,figsize=(8,4.6),sharex=True,sharey=True)
    g=read('verify21').query('step==0.0025').set_index('id')
    for ax,j in zip(axs.flat,[0,40,1,41,2,42]):
        u=np.load(D/f'control_{j}_0.0025.npz')['states'][:2401]
        x,y,z=g.loc[j,['x','y','z']]
        ax.plot(np.arange(len(u))*.05,u[:,1],color=blue if j<3 else green,lw=.66)
        ax.set(ylabel='$y(t)$',title=f'({x:g}, {y:g}, {z:g})',xlim=(0,120))
    for ax in axs[-1]:ax.set_xlabel('时间 $t$')
    save(fig,'six')
if __name__=='__main__':
    maps()
    periods()
    controls()
