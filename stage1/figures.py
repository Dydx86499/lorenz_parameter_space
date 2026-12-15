"""Make report figures, case atlas and derived measurements from saved runs."""
from scan import *
from probes import CASES
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from src.stability import equilibrium_eigenvalues
F=Path('figures')
F.mkdir(exist_ok=True)
blue,red,green,gold='#155888','#bf4527','#007969','#b87b00'
plt.rcParams.update({'font.family':['Noto Sans CJK JP','DejaVu Sans'],'axes.spines.top':False,
 'axes.spines.right':False,'axes.labelcolor':'#152c42','axes.titlecolor':'#152c42',
 'axes.edgecolor':'#96a5b1','xtick.color':'#354960','ytick.color':'#354960',
 'axes.grid':True,'grid.alpha':.19,'font.size':10,'axes.titlesize':11,'legend.frameon':False,
 'lines.linewidth':1.15,'axes.axisbelow':True,'figure.constrained_layout.use':True})
def save(fig,name):
    fig.savefig(F/(name+'.png'),dpi=210,bbox_inches='tight',pad_inches=.04)
    plt.close(fig)

def scans():
    a=pd.read_csv(D/'reviewed.csv',dtype={'grid_ids':str})
    p=np.load(D/'maxima.npz')
    z,o=p['peaks'][:,3],p['offset']
    assert np.allclose(p['r'],a.r)
    for lo,hi,name in [(0,350,'all'),(0,30,'small'),(13,15,'saddle'),(20,25,'onset'),(98,102,'window'),(145,167,'doubling'),(200,350,'large'),(210,215,'noise'),(99.50,99.65,'fine'),(146.7,148.6,'fine2'),(214.35,219,'fine3')]:
        fig,(ax,bx,cx)=plt.subplots(3,1,figsize=(8,4.35),sharex=True,height_ratios=[1.65,1,.52])
        sub=a[a.r.between(lo,hi)]
        for category,color,label in [(0,green,'平衡点'),(1,blue,'周期'),(2,red,'混沌表现'),(-1,gold,'未定')]:
            g=sub[sub.reviewed_label.fillna(-1)==category]
            if not len(g):continue
            cx.scatter(g.r,np.full(len(g),category),s=9,c=color,lw=0,marker='s')
            if category==0:
                ax.scatter(g.r,(g.r-1).clip(lower=0),s=9,c=color)
            else:
                xs=[];ys=[]
                for i,r in g.r.items():
                    v=z[o[i]:o[i+1]][-160:]
                    xs.extend([r]*len(v));ys.extend(v)
                ax.scatter(xs,ys,color=color,s=1 if category==1 else .22,alpha=.75,lw=0)
            bx.scatter(g.r,g.lyapunov_max,s=20 if category==-1 else 5,c=color,label=label,lw=0,zorder=6 if category==-1 else 4)
        if lo<=25:
            rr=np.linspace(max(lo,1),min(hi,30),200)
            ax.plot(rr,rr-1,'--',c='#263446',lw=.9,label='非零平衡支')
            ax.legend(loc='upper left',fontsize=8)
        ax.set(ylabel='峰高或平衡值  $z$',xlim=(lo,hi))
        bx.axhline(0,color='#66798b',lw=.65)
        cx.set(xlabel='参数  $r$',yticks=[-1,0,1,2],yticklabels=['?','0','1','2'],ylim=(-.55-1,2.6),ylabel='类别')
        cx.tick_params(axis='y',labelsize=7)
        bx.set(ylabel=r'$\lambda_{\max}$')
        fig.legend(*bx.get_legend_handles_labels(),loc='outside upper center',ncol=4,markerscale=2)
        save(fig,name)

def examples():
    with PdfPages(D/'atlas.pdf') as pages:
        for r in CASES:
            a=np.load(D/f'example_{r}.npz')
            p=a['peaks'];p=p[p[:,0]>=400]
            u=a['drawing']
            t=np.arange(len(u))*.01
            duration=30 if r<=22 else 20 if r<50 else 12 if r<200 else 6
            start=0 if r<=22 else 400
            k=(t>=start)&(t<=start+duration)
            q=(t>=start)&(t<=start+max(60,duration))
            fig=plt.figure(figsize=(8.27,10.6))
            g=fig.add_gridspec(5,2,height_ratios=[1,1,1,2.6,2])
            fig.suptitle(f'洛伦兹系统    /    $r={r}$      $\\sigma=10$      $b=8/3$      初值 $(1,1,1)$',fontsize=15)
            for i,color in enumerate([blue,green,red]):
                ax=fig.add_subplot(g[i,:])
                ax.plot(t[k],u[k,i],c=color,lw=.85)
                ax.set(ylabel='xyz'[i]+'(t)',xlim=(start,start+duration))
                if i==2:ax.set_xlabel('$t$')
            ax=fig.add_subplot(g[3,0])
            ax.plot(u[q,0],u[q,2],c=blue,lw=.57)
            ax.set(xlabel='x',ylabel='z',title='相图投影')
            ax=fig.add_subplot(g[3,1],projection='3d')
            ax.plot(*u[q].T,color=blue,lw=.47)
            ax.set(xlabel='x',ylabel='y',zlabel='z',title='空间轨迹')
            ax=fig.add_subplot(g[4,0])
            if r<=22:
                ax.text(.5,.5,'后期趋向平衡，无持续振荡',ha='center',transform=ax.transAxes)
            elif len(p)>2 and np.ptp(p[:,3])>1e-4:
                ax.scatter(p[:-1,3],p[1:,3],s=5,c=green)
                ax.set(xlabel='$z_n$',ylabel='$z_{n+1}$')
            elif len(p)>2:
                ax.scatter([p[:,3].mean()],[p[:,3].mean()],s=20,c=green)
                ax.text(.5,.1,f'峰高约 {p[:,3].mean():.5f}',ha='center',transform=ax.transAxes)
            else:ax.text(.5,.5,'后期没有足够的峰',ha='center',transform=ax.transAxes)
            ax.set(xlabel='$z_n$',ylabel='$z_{n+1}$',title='相邻峰高')
            ax=fig.add_subplot(g[4,1])
            l=a['log_stretches'][4000:];tt=np.arange(1,len(l)+1)*.1
            ax.plot(tt[99:],(l.cumsum()/tt)[99:],c=red)
            ax.set(title='最大指数的累计估计',xlabel='舍去 400 后的累计时间',ylabel=r'$\lambda_{\max}$')
            pages.savefig(fig,dpi=160)
            plt.close(fig)

def spectra():
    fig,axes=plt.subplots(1,3,figsize=(8,2.25))
    for ax,r,j in zip(axes,(0.5,28,350),(0,0,0)):
        q=np.load(D/f'qr_{r}.npz')
        t=q['t'][100:];v=q['rates'][100:,j]
        ax.plot(t,v,color=blue)
        ax.ticklabel_format(useOffset=False)
        ax.set(xlabel='$T$',title=f'$r={r}$')
        if r==.5: ax.set_ylim(-.48,-.47)
        if r==28: ax.axhline(.9,color=red,ls='--')
        if r==350: ax.axhline(0,color=red,ls='--')
    axes[0].set_ylabel(r'$\lambda_1(T)$')
    save(fig,'qr')
    fig,axs=plt.subplots(1,3,figsize=(8,2.55))
    for ax,r in zip(axs,(.5,28,350)):
        u=np.load(D/f'example_{r}.npz')['drawing']
        u=u[:1600] if r==.5 else u[40000:49000] if r==28 else u[40000:40200]
        ax.plot(u[:,0],u[:,2],c=blue,lw=.54 if r==28 else 1.25)
        ax.set(title=f'$r={r}$',xlabel='x',ylabel='z')
    save(fig,'three')

def dynamics():
    fig,axs=plt.subplots(2,2,figsize=(8,4))
    for r,ax in zip([166,166.3,212,350],axs.flat):
        p=np.load(D/f'example_{r}.npz')['peaks']
        z=p[p[:,0]>=400][:100,3]
        ax.plot(np.arange(1,101),z,'o-',color=blue,ms=2,lw=.7)
        ax.set(title=f'$r={r}$',xlabel='峰的序号',ylabel='峰高')
        if r==350:ax.set_ylim(427,432)
    save(fig,'trains')
    rows=[]
    for r in [28,166,166.3,212,350]:
        p=np.load(D/f'example_{r}.npz')['peaks']
        p=p[p[:,0]>=400]
        z=p[:,3];dt=p[2:,0]-p[:-2,0]
        d=np.linalg.norm(p[4:,1:]-p[:-4,1:],axis=1)/np.linalg.norm(np.ptp(p[:,1:],axis=0))
        cfg=C['rhythm']
        run=np.diff(np.flatnonzero(np.r_[True,d>=cfg['near'],True]))-1
        rows.append(dict(r=r,n=len(z),mean_dt2=dt.mean(),cv_dt2=dt.std()/dt.mean(),
                  near=np.mean(d<cfg['near']),far=np.mean(d>cfg['far']),longest=run.max(),runs8=sum(run>=cfg['run']),
                  sd_odd=z[::2].std(),sd_even=z[1::2].std()))
    pd.DataFrame(rows).to_csv(D/'rhythm.csv',index=False)
    fig,(ax,bx)=plt.subplots(1,2,figsize=(8,2.5))
    u=np.load(D/'large_r.npz')
    for name,c in [('350',red),('1000000.0',gold),('100000000.0',green),('inf',blue)]:
        lab={'350':'350','1000000.0':'$10^6$','100000000.0':'$10^8$','inf':'极限'}[name]
        ax.plot(u['s'][:1200],u[name][0,:1200],label=lab,color=c)
        bx.plot(u[name][0],u[name][1],color=c,lw=.85)
    ax.set(xlabel='快时间 $s$',ylabel='$X$');ax.legend(ncol=2,fontsize=8)
    bx.set(xlabel='$X$',ylabel='$Y$')
    save(fig,'limit')

def local():
    fig,(ax,bx)=plt.subplots(1,2,figsize=(8,2.45))
    for r,c in [(13.926,green),(13.927,red)]:
        u=np.load(D/f'shoot_{r}.npz')['u']
        ax.plot(u[0],u[2],color=c)
        bx.plot(u[0],u[2],color=c,label=str(r))
    for a in (ax,bx):a.set(xlabel='$x$',ylabel='$z$')
    bx.set(xlim=(-.14,.15),ylim=(0,3))
    bx.legend()
    save(fig,'shoot')
    fig,axs=plt.subplots(2,1,figsize=(8,3.1),sharex=True)
    for ax,x,j in zip(axs,[[6,-12,10],[6,6,18]],[0,40]):
        e=np.load(D/f'control_{j}_0.0025.npz')
        ax.plot(np.arange(2401)*.05,e['states'][:2401,1],color=blue,lw=.68)
        ax.set(ylabel='y',title=f'初值 {tuple(x)}',xlim=(0,120))
    axs[-1].set_xlabel('$t$')
    save(fig,'transient')
    fig,axs=plt.subplots(1,2,figsize=(8,2.4))
    for i,ax in zip([0,3],axs):
        u=np.load(D/f'initial_24.4_{i}.npz')['states']
        ax.plot(u[:,0],u[:,2],c=blue,lw=.45)
        ax.set(xlabel='x',ylabel='z',title=['初值 (1, 1, 1)','初值 (8, 8, 25)'][int(i==3)])
    save(fig,'coexist')

if __name__=='__main__':
    scans()
    spectra()
    dynamics()
    local()
    examples()
