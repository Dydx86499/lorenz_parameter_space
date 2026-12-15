"""All model maps use held-out predictions. Coordinates are dimensionless."""
from design import *
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap,Normalize,TwoSlopeNorm
from matplotlib.patches import Patch,Rectangle
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator,MaxNLocator
ink,blue,red,teal,purple,light='#18344d','#2465a8','#d36336','#00866b','#5c246f','#e7ecf1'
colors=[purple,teal,blue,red]
classmap=ListedColormap(colors)
labels={'label':'数值复核','nearest':'最近点','rf':'随机森林','svm':'支持向量机','reg':'回归森林','idw':'四近邻加权'}
plt.rcParams.update({'font.family':['Noto Sans CJK JP','DejaVu Sans'],'font.size':10,'axes.titlecolor':ink,
 'axes.labelcolor':ink,'axes.edgecolor':'#8494a1','axes.grid':False,'axes.axisbelow':True,
 'legend.frameon':False,'figure.constrained_layout.use':True,'figure.constrained_layout.hspace':.06})
def output(f,name):
    f.savefig(ROOT/'figures'/(name+'.png'),dpi=260,bbox_inches='tight',pad_inches=.03)
    plt.close(f)
def legend(f,c,n):
    f.legend(handles=[Patch(color=x,label=k) for x,k in zip(c,n)],loc='outside upper center',ncol=len(n))
def image(ax,g,val,zoom=False,**kw):
    if zoom:
        extent=[8.875,11.125,92.975,107.025]
        shape=(9,281)
        i=np.rint((g.sigma-9)*4).to_numpy(int)
        j=np.rint((g.r-93)*20).to_numpy(int)
    else:
        extent=[5.875,16.125,-.025,350.025]
        shape=(41,7001)
        i=np.rint((g.sigma-6)*4).to_numpy(int)
        j=np.rint(g.r*20).to_numpy(int)
    a=np.full(shape,np.nan)
    a[i,j]=np.asarray(val)
    im=ax.imshow(a.T,origin='lower',aspect='auto',extent=extent,interpolation='nearest',**kw)
    ax.set_facecolor(purple)
    ax.set(xlabel=r'$\sigma$',ylabel='$r$')
    if zoom:
        ax.set_xticks([9,9.5,10,10.5,11])
        ax.set_yticks([93,95,97,99,101,103,105,107])
    else:ax.set_xticks([6,8,10,12,14,16])
    return im

def splitmap():
    x,y,z=data()
    tr,te=split('spatial',0)
    a=pd.DataFrame(x,columns=KEY)
    vals=np.select([tr,te],[0,1],default=2)
    f,(l,r)=plt.subplots(1,2,figsize=(8.6,4.2))
    c=[teal,blue,'#d4dbe5']
    for ax in (l,r):
        image(ax,a,vals,cmap=ListedColormap(c),vmin=-.5,vmax=2.5)
    l.set_title('第 0 折 · 全域')
    l.add_patch(Rectangle((8,65),4,70,edgecolor=ink,lw=1.35,fill=False))
    r.set(xlim=(8,12),ylim=(65,135),title='中心矩形与隔离带')
    r.set_xticks([8,9,10,11,12])
    r.add_patch(Rectangle((8.875,82.5),2.25,35,edgecolor=ink,lw=1.15,ls='--',fill=False))
    r.add_patch(Rectangle((9.375,87.5),1.25,25,edgecolor='white',lw=1.2,fill=False))
    r.scatter(10,100,marker='*',s=70,color='white')
    legend(f,c+[purple],['训练','测试','隔离','未定'])
    output(f,'split')

def classification(d,zoom):
    f,axs=plt.subplots(2,4,figsize=(9.4,5.65),sharey=True,sharex=True)
    for row,s,tag in zip(axs,SCHEMES,['随机','整块']):
        g=d[d.scheme==s]
        if zoom:g=g[g.zoom]
        for j,(ax,col) in enumerate(zip(row,['label',*NAMES])):
            image(ax,g,g[col],zoom=zoom,cmap=classmap,vmin=-1.5,vmax=2.5)
            if tag=='随机':ax.set_title(labels[col])
            ax.set_ylabel(tag+'  /  $r$' if j==0 else '')
            if tag=='随机':ax.set_xlabel('')
            if zoom:
                t=g[g.three]
                ax.scatter(t.sigma,t.r,facecolors='none',edgecolors='white',lw=.65,s=10)
                ax.tick_params(axis='x',labelsize=8)
    legend(f,colors,['未定','平衡','周期','混沌表现'])
    output(f,'window' if zoom else 'classify')

def wrong(d):
    f,axs=plt.subplots(2,3,figsize=(8.6,5.4),sharex=True,sharey=True)
    cs=[light,'#bb3a15','#1571ae','#8a5b03']
    for row,s,tag in zip(axs,SCHEMES,['随机','整块']):
        g=d[d.scheme==s]
        for j,(ax,m) in enumerate(zip(row,NAMES)):
            v=np.select([g[m]==g.label,g.label.eq(1),g[m].eq(1)],[0,1,2],default=3)
            image(ax,g,v,cmap=ListedColormap(cs),vmin=-.5,vmax=3.5)
            for k in [1,2,3]:
                h=g[v==k]
                ax.scatter(h.sigma,h.r,s=.8,color=cs[k],lw=0)
            if tag=='随机':ax.set_title(labels[m])
            ax.set_ylabel(tag+'  /  $r$' if j==0 else '')
            if tag=='随机':ax.set_xlabel('')
    legend(f,cs+[purple],['正确','漏报周期','误报周期','其他错误','未定'])
    output(f,'wrong')

def regression(d):
    f,axs=plt.subplots(2,3,figsize=(8.6,5.3),sharex=True,sharey=True)
    h,ex=plt.subplots(2,2,figsize=(8,5.1),sharex=True,sharey=True)
    for row,er,s,tag in zip(axs,ex,SCHEMES,['随机','整块']):
        g=d[d.scheme==s]
        for j,(ax,col) in enumerate(zip(row,['exponent','idw','reg'])):
            im=image(ax,g,g[col],cmap='RdBu_r',norm=TwoSlopeNorm(vmin=-1.5,vcenter=0,vmax=4))
            if tag=='随机':ax.set_title(labels.get(col,'数值测量'))
            ax.set_ylabel(tag+'  /  $r$' if j==0 else '')
            if tag=='随机':ax.set_xlabel('')
        for j,(ax,col) in enumerate(zip(er,['idw','reg'])):
            z=image(ax,g,g['error_'+col],cmap='RdBu_r',vmin=-2.5,vmax=2.5)
            if tag=='随机':ax.set_title(labels[col])
            ax.set_ylabel(tag+'  /  $r$' if j==0 else '')
            if tag=='随机':ax.set_xlabel('')
    f.colorbar(im,ax=axs.ravel().tolist(),label=r'$\lambda_{\max}$',extend='both',shrink=.85)
    h.colorbar(z,ax=ex.ravel().tolist(),label='预报减测量',extend='both',shrink=.85)
    output(f,'regression')
    output(h,'errors')

def independent():
    d=read('offgrid')
    f,axs=plt.subplots(2,4,figsize=(9.3,5.4),sharey='row',sharex='row')
    for row,s,tag in zip(axs,['global','window'],['全域','窗口']):
        g=d[d.group==s]
        for j,(ax,col) in enumerate(zip(row,['label',*NAMES])):
            v=g[col].where(g.status.eq('verified'),-1)
            ax.scatter(g.sigma,g.r,c=v,cmap=classmap,vmin=-1.5,vmax=2.5,s=5,marker='s',lw=0)
            q=g[g.label.isna()]
            ax.scatter(q.sigma,q.r,marker='x',s=30,c=purple,lw=1.6)
            if tag=='全域':ax.set_title(labels[col])
            ax.set_ylabel(tag+'  /  $r$' if j==0 else '')
            ax.set_xlabel(r'$\sigma$')
            ax.set_xticks([6,8,10,12,14,16] if tag=='全域' else [9,9.5,10,10.5,11])
            ax.tick_params(axis='x',labelsize=8)
    legend(f,colors,['未定','平衡','周期','混沌表现'])
    output(f,'new')

if __name__=='__main__':
    splitmap()
    d=read('diagnostics')
    classification(d,False)
    classification(d,True)
    wrong(d)
    regression(d)
    independent()
