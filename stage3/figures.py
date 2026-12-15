from stage3.sweep import *
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap,TwoSlopeNorm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
ink,blue,red,teal,purple='#18344d','#2465a8','#d36336','#00866b','#321646'
colors=[purple,teal,blue,red]
cmap=ListedColormap(colors)
plt.rcParams.update({'font.family':['Noto Sans CJK JP','DejaVu Sans'],'font.size':10,'axes.titlecolor':ink,
 'axes.labelcolor':ink,'axes.edgecolor':'#8494a1','axes.grid':False,'axes.axisbelow':True,
 'legend.frameon':False,'figure.constrained_layout.use':True})
def output(f,name):
    f.savefig(ROOT/'figures'/(name+'.png'),dpi=260,bbox_inches='tight',pad_inches=.03)
    plt.close(f)

def mesh(ax,g,v,**kw):
    x,y=g.sigma.unique(),g.r.unique()
    img=ax.imshow(np.asarray(v).reshape(len(x),len(y)).T,origin='lower',aspect='auto',
        extent=[x[0]-.125,x[-1]+.125,y[0]-.025,y[-1]+.025],interpolation='nearest',**kw)
    ax.set(xlabel=r'$\sigma$',ylabel='$r$',ylim=(y[0],y[-1]))
    return img

def lines(ax):
    x=np.linspace(6,16,501)
    ax.plot(x,hopf(x),color='white',lw=2.4)
    ax.plot(x,hopf(x),color=ink,lw=1.25,ls='--')
    ax.axhline(1,color='white',lw=1.8)
    ax.axhline(1,color=ink,lw=.85)

def hopf(x):return x*(x+B+3)/(x-B-1)
def legend(f):
    f.legend(handles=[Patch(color=c,label=k) for c,k in zip(colors,['未定','平衡','周期','混沌表现'])]+[
        Line2D([],[],color=ink,label='$r=1$'),Line2D([],[],color=ink,ls='--',label='$r_H$')],loc='outside upper center',ncol=6)

def maps(m):
    f,ax=plt.subplots(figsize=(8.2,5.2))
    mesh(ax,m,m.reviewed_label.fillna(-1),cmap=cmap,vmin=-1.5,vmax=2.5)
    lines(ax)
    u=m[m.reviewed_label.isna()]
    ax.scatter(u.sigma,u.r,s=2.8,c=purple,lw=0)
    legend(f)
    output(f,'map')
    f,ax=plt.subplots(figsize=(8.2,4.65))
    im=mesh(ax,m,m.lyapunov_max,cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-1.5,vcenter=0,vmax=4))
    f.colorbar(im,ax=ax,label=r'$\lambda_{\max}$',extend='both')
    lines(ax)
    ax.scatter(u.sigma,u.r,s=3,c=purple,lw=0,label='未定')
    ax.legend(loc='upper left',facecolor='white',frameon=True)
    output(f,'exponent')
    f,(a,b)=plt.subplots(2,1,figsize=(8.4,5.2),height_ratios=[3,1.2])
    t=m[m.r.between(22,31)]
    mesh(a,t,t.reviewed_label.fillna(-1),cmap=cmap,vmin=-1.5,vmax=2.5)
    lines(a)
    a.axhline(24.4,color='white',lw=1)
    a.set(ylim=(22,31),xlabel='')
    a.text(15.1,24.52,'24.4',color='white')
    e=read('extended').query('r==24.4')
    for h,c,mk in [(.005,ink,'o'),(.0025,'#e68600','x')]:
        w=e[e.step==h]
        b.scatter(w.sigma,w.lyapunov_max,c=c,marker=mk,s=18,label=f'$h={h}$')
    b.axhline(0,color=ink,lw=.6)
    b.set(xlabel=r'$\sigma$',ylabel=r'$\lambda_{\max}$',xlim=(5.875,16.125),ylim=(-.18,1.03))
    b.legend(loc='upper right')
    f.legend(handles=[Patch(color=c,label=k) for c,k in zip(colors,['未定','平衡','周期','混沌表现'])]+[
        Line2D([],[],color=ink,ls='--',label='$r_H$')],loc='outside upper center',ncol=5)
    output(f,'onset')

def detail(m):
    f,axs=plt.subplots(1,2,figsize=(8.4,4.3))
    for ax,lim in zip(axs,[(9,11,90,111),(8,14,110,270)]):
        a,b,c,d=lim
        t=m[m.sigma.between(a,b)&m.r.between(c,d)]
        q=t.reviewed_label
        ix=np.select([q.isna(),q.eq(2),t.reviewed_lag.eq(3),t.reviewed_lag.eq(4)],[0,1,2,3],default=4)
        col=[purple,'#f3d4c4',blue,teal,'#a4aabb']
        mesh(ax,t,ix,cmap=ListedColormap(col),vmin=-.5,vmax=4.5)
        u=t[q.isna()]
        ax.scatter(u.sigma,u.r,c=purple,s=3,lw=0)
    f.legend(handles=[Patch(color=c,label=k) for c,k in zip(col,['未定','混沌表现','三峰','四峰','其余周期'])],loc='outside upper center',ncol=5)
    output(f,'windows')
    f,axs=plt.subplots(3,1,figsize=(8.3,4.7),sharex=True)
    for s,ax in zip([8,10,12],axs):
        g=m[m.sigma==s]
        for k,v in enumerate(colors):
            q=g[g.reviewed_label.fillna(-1)==k-1]
            ax.scatter(q.r,q.lyapunov_max,s=3 if k else 13,c=v,lw=0,zorder=5 if not k else 2)
        ax.set(xlim=(0,350),ylabel=r'$\lambda_{\max}$',ylim=(-1.3,3.7))
        ax.text(.02,.8,rf'$\sigma={s}$',transform=ax.transAxes)
        ax.grid(alpha=.15)
    axs[-1].set_xlabel('$r$')
    f.legend(handles=[Patch(color=c,label=k) for c,k in zip(colors,['未定','平衡','周期','混沌表现'])],loc='outside upper center',ncol=4)
    output(f,'columns')
    f,axs=plt.subplots(2,2,figsize=(8.4,4.9),sharex='col',height_ratios=[2,1])
    for i,(r,g) in enumerate(read('cuts').groupby('r')):
        a,b=axs[:,i]
        a.set(title=f'$r={r}$',yscale='log',ylabel='返回时间',xlim=(g.sigma.min(),g.sigma.max()))
        for lag,w in g.groupby('confirmed_lag'):
            a.scatter(w.sigma,w.period,s=11,label=str(int(lag)),lw=0)
        a.legend(ncol=5,fontsize=8,loc='lower center',bbox_to_anchor=(.5,1.16),columnspacing=.55,handletextpad=.15)
        for k,v in enumerate(colors):
            w=g[g.confirmed.fillna(-1)==k-1]
            b.scatter(w.sigma,w.lyapunov_max,c=v,s=9,lw=0)
        for ax in [a,b]:
            ax.grid(alpha=.18)
            for x in g.sigma[np.isclose((g.sigma*4)%1,0)]:ax.axvline(x,color=ink,ls=':',lw=.9)
        b.set(xlabel=r'$\sigma$',ylabel=r'$\lambda_{\max}$')
    output(f,'cuts')

if __name__=='__main__':
    a=read('reviewed')
    maps(a)
    detail(a)
