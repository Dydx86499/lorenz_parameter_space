"""Single-column figures from the four archived experiments. No simulation or fitting."""
import numpy as np,pandas as pd,matplotlib as mpl
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch,Rectangle
from matplotlib.ticker import MaxNLocator
from pathlib import Path
mpl.rcParams.update({'font.family':['Noto Sans CJK JP','DejaVu Sans'],'font.size':7.6,'axes.labelpad':2,
 'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.55,'xtick.major.size':2.4,'ytick.major.size':2.4,
 'xtick.major.pad':2,'ytick.major.pad':2,'axes.titlesize':7.8,'axes.titlepad':3,'axes.edgecolor':'#738290',
 'figure.constrained_layout.use':True,'figure.constrained_layout.h_pad':.025,'figure.constrained_layout.w_pad':.022,
 'axes.axisbelow':True,'legend.frameon':False,'legend.fontsize':7.2,'legend.columnspacing':.9,'legend.handletextpad':.4,
 'lines.linewidth':.85,'mathtext.fontset':'stix','axes.grid':True,'grid.color':'#d6dce2','grid.linewidth':.38})
B='#165d98'; R='#c34c24'; G='#00715c'; K='#202f3c'; U='#9691a4'; peach='#f6d5bd'
def save(f,k):
    f.savefig('figures/'+k+'.png',dpi=420,bbox_inches='tight',pad_inches=.025)
    plt.close(f)
def load(k,name,**args):return pd.read_csv(f'../stage{k}/results/{name}.csv',low_memory=False,**args)
def ar(n):return np.load('../stage1/results/'+n+'.npz')
def legend(f,names,c):
    f.legend(handles=[Patch(color=t,label=l) for t,l in zip(c,names)],loc='outside upper center',ncol=len(c),handlelength=.9,borderaxespad=.2)
f,ax=plt.subplots(1,2,figsize=(3.15,1.52))
for a,r,c,n in zip(ax,[28,100],[R,B],[4400,260]):
    x,y,z=ar(f'example_{r}')['drawing'][-n:].T
    a.plot(x,z,c=c,lw=.42 if r==28 else .86)
    a.set(title=f'$r={r}$',xlabel='$x$',ylabel='$z$')
save(f,'paths')
f,ax=plt.subplots(2,1,figsize=(3.15,2.25),sharex=True)
for a,r,c in zip(ax,[28,100],[R,B]):
    p=ar(f'example_{r}')['peaks'][-21:,3]
    a.plot(np.arange(1,22),p,'.-',color=c,ms=3.1)
    a.set(title=f'$r={r}$',ylabel='$z_n$',xticks=[1,5,9,13,17,21],xlim=(.5,21.5))
ax[1].set_xlabel('峰序号 $n$')
save(f,'peaks')
a=load(1,'reviewed')
q=ar('maxima')
assert np.allclose(q['r'],a.r)
z=q['peaks'][:,3]; off=q['offset']
def scan(lo,hi,name,h):
    f,(u,v)=plt.subplots(2,1,figsize=(3.15,h),height_ratios=[1.5,1],sharex=True)
    p=a[a.r.between(lo,hi)]
    for i,c in enumerate([G,B,R,U]):
        x=p[p.reviewed_label.fillna(3)==i]
        v.scatter(x.r,x.lyapunov_max,c=c,s=1.1 if i!=3 else 3,lw=0)
        if not len(x):continue
        if i==0:u.plot(x.r,(x.r-1).clip(lower=0),color=c)
        else:
            ys=[z[off[j]:off[j+1]][-70:] for j in x.index]
            u.scatter(np.repeat(x.r.values,list(map(len,ys))),np.concatenate(ys),s=.1 if i==2 else .65,c=c,lw=0,alpha=.52 if i==2 else .96)
    u.set(ylabel='峰高或平衡值 $z$',xlim=(lo,hi))
    v.set(xlabel='$r$',ylabel=r'$\lambda_{\max}$')
    legend(f,['平衡','周期','混沌','未定'] if lo==0 else ['周期','混沌','未定'],[G,B,R,U] if lo==0 else [B,R,U])
    save(f,name)
scan(0,350,'full',2.5)
scan(98,102,'narrow',2.35)
f,(u,v)=plt.subplots(2,1,figsize=(3.15,2.35))
for j,c in [(0,R),(40,B)]:
    x=ar(f'control_{j}_0.0025')['states'][:,0]
    u.plot(np.arange(len(x))*.05,x,c=c,lw=.6,label='(6, −12, 10)' if j==0 else '(6, 6, 18)')
u.set(xlim=(0,130),ylabel='$x(t)$',title='$r=21$')
u.legend(ncol=2,loc='upper right',bbox_to_anchor=(1.05,1.05),fontsize=6)
u.set_ylim(-21,31)
for h,c in [(.005,B),(.0025,R)]:
    d=ar(f'distance_{h}')['distance']
    v.semilogy(np.arange(len(d))*.05,d.clip(min=1e-12),c=c,lw=.55,label=f'$h={h}$')
v.set(xlim=(0,2400),ylim=(1e-12,1e3),ylabel='最近平衡点距离',xlabel='时间 $t$',yticks=[1e-12,1e-8,1e-4,1],title='$r=23.79$')
v.legend(loc='lower left',fontsize=6.7)
save(f,'transient')
f,axs=plt.subplots(3,1,figsize=(3.15,2.95),sharex=True)
for a1,r,c in zip(axs,[166,166.3,212],[B,R,R]):
    p=ar(f'example_{r}')['peaks']
    z1=p[p[:,0]>=400][:80,3]
    a1.plot(np.arange(1,81),z1,'.-',c=c,ms=2,lw=.48)
    a1.set(title=f'$r={r}$',ylabel='$z_n$',xlim=(0,81))
axs[-1].set_xlabel('峰序号 $n$')
save(f,'rhythm')
plane=load(3,'reviewed',usecols=['sigma','r','reviewed_label','reviewed_lag','lyapunov_max'])
def grid(ax,g,values,xx=(6,16),yy=(0,350),cs=(G,B,R,U)):
    s,h=xx;l,r=yy
    z=np.full((round((r-l)*20)+1,round(4*(h-s))+1),len(cs)-1)
    z[np.rint((g.r-l)*20).astype(int),np.rint(4*(g.sigma-s)).astype(int)]=values
    ax.grid(False)
    ax.imshow(z,origin='lower',extent=(s-.125,h+.125,l-.025,r+.025),aspect='auto',cmap=ListedColormap(cs),vmin=0,vmax=len(cs)-1,interpolation='nearest')
    ax.set(xlabel=r'$\sigma$',ylabel='$r$')
    if s==6:ax.set_xticks([6,8,10,12,14,16])
f,(u,v)=plt.subplots(2,1,figsize=(3.15,3.65),height_ratios=[1.75,1])
grid(u,plane,plane.reviewed_label.fillna(3))
u.add_patch(Rectangle((9,93),2,14,fc='none',ec=K,lw=.85))
u.set_xlabel('')
t=np.linspace(6,16,250)
hh=t*(t+8/3+3)/(t-8/3-1)
u.plot(t,hh,'-',c=K,lw=.65)
g=plane[plane.r.between(22,31)]
grid(v,g,g.reviewed_label.fillna(3),yy=(22,31))
v.plot(t,hh,'-',c=K,lw=1.05)
v.text(6.9,28.7,'$r_H$',color=K)
legend(f,['平衡','周期','混沌','未定'],[G,B,R,U])
save(f,'plane')
f,(u,v)=plt.subplots(2,1,figsize=(3.15,2.78))
g=plane[plane.sigma.between(9,11)&plane.r.between(93,107)]
grid(u,g,np.select([g.reviewed_lag==3,g.reviewed_label==1,g.reviewed_label==2],[0,1,2],default=3),xx=(9,11),yy=(93,107),cs=[B,'#79bcce','#f8e4d5',U])
u.set(yticks=[93,96,100,104,107],xticks=[9,9.5,10,10.5,11])
u.axhline(100,c=K,ls='--',lw=.65)
legend(f,['三峰','其他周期','混沌','未定'],[B,'#79bcce','#f8e4d5',U])
cut=load(3,'cuts').query('r==100')
v.scatter(cut.sigma,cut.confirmed_lag,color=B,s=5,lw=0)
v.set(xlim=(9.94,10.039),ylim=(0,26),yticks=[3,6,12,24],ylabel='周期峰数',xlabel=r'$\sigma$  ($r=100$)')
v.ticklabel_format(useOffset=False)
save(f,'band')
d=load(2,'oof')
f,axs=plt.subplots(2,1,figsize=(3.15,2.6),sharex=True)
for ax,s,t in zip(axs,['random','block2'],['随机抽点','整段留出']):
    g=d[(d.scheme==s)&d.r.between(98,102)]
    if s=='block2':ax.axvspan(98.9,101.1,color='#e6eaef')
    ax.scatter(g.r,g.exponent,c=B,s=1,lw=0,label='积分')
    ax.scatter(g.r,g.reg,c=R,s=.55,lw=0,label='森林')
    ax.set(xlim=(98,102),ylim=(-.16,2.2),title=t,ylabel=r'$\lambda_{\max}$')
axs[0].legend(loc='lower center',ncol=2,markerscale=4,bbox_to_anchor=(.5,.12))
axs[-1].set_xlabel('$r$')
save(f,'regression')
d=load(4,'window')
f,axs=plt.subplots(1,3,figsize=(3.15,1.98),sharey=True)
for ax,s,k,t in zip(axs,['random','random','spatial'],['label','rf','rf'],['数值积分','随机抽点','整块留出']):
    g=d[d.scheme==s]
    grid(ax,g,np.where(g[k]==1,0,1),xx=(9,11),yy=(93,107),cs=[B,peach,U])
    ax.set(xticks=[9,10,11],yticks=[93,96,100,104,107],title=t)
    if ax!=axs[0]:ax.set_ylabel('')
legend(f,['周期','混沌','未定'],[B,peach,U])
save(f,'hidden')
f,ax=plt.subplots(figsize=(3.15,1.96))
p=plane[(plane.sigma.between(8,12))&plane.r.between(65,135)]
i=np.floor((p.sigma-10+.625)/1.25)
j=np.floor((p.r-100+12.5)/25)
hold=(i+2*j)%5==0
buf=np.zeros(len(p),bool)
for a2 in range(-3,6):
 for b in range(-4,11):
    if (a2+2*b)%5==0:buf|=(abs(p.sigma-10-1.25*a2)<=1.125)&(abs(p.r-100-25*b)<=17.5)
grid(ax,p,np.select([p.reviewed_label.isna(),hold,buf],[3,0,1],default=2),xx=(8,12),yy=(65,135),cs=[B,'#cad0d5','#b1dace',U])
ax.add_patch(Rectangle((8.875,82.5),2.25,35,lw=.78,ls='--',ec=K,fc='none'))
ax.scatter(10,100,c='white',marker='*',s=30)
ax.set(xticks=[8,9,10,11,12],yticks=[70,82.5,100,117.5,130],yticklabels=['70','82.5','100','117.5','130'])
legend(f,['测试','隔离','训练','未定'],[B,'#cad0d5','#b1dace',U])
save(f,'split')
