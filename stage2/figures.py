"""Only stored measurements and out-of-fold predictions enter these plots."""
from design import *
from matplotlib import pyplot as plt
from matplotlib.patches import Patch
from matplotlib.colors import ListedColormap
from matplotlib.ticker import MultipleLocator
teal,blue,red,gray,gold,navy='#007762','#12649a','#c74e29','#617283','#db970f','#19364d'
colors=[teal,blue,red]
plt.rcParams.update({'font.family':['Noto Sans CJK JP','DejaVu Sans'],'axes.spines.top':False,
 'axes.spines.right':False,'axes.labelcolor':navy,'axes.titlecolor':navy,
 'axes.edgecolor':'#96a5b1','xtick.color':navy,'ytick.color':navy,'axes.grid':True,
 'grid.alpha':.18,'font.size':10,'axes.titlesize':11,'legend.frameon':False,
 'axes.axisbelow':True,'figure.constrained_layout.use':True})
def write(fig,name):
    fig.savefig(ROOT/'figures'/(name+'.png'),dpi=240,bbox_inches='tight',pad_inches=.04)
    plt.close(fig)

def strips(ax,rows,lo,hi):
    for i,(name,g,key) in enumerate(rows):
        for k,c in enumerate(colors):
            x=g.loc[g[key]==k,'r']
            ax.scatter(x,np.full(len(x),i),marker='|',s=140,c=c,lw=1)
    ax.set(xlim=(lo,hi),ylim=(len(rows)-.43,-.57),yticks=range(len(rows)),yticklabels=[x[0] for x in rows])
    ax.grid(False)

def legend(fig,eq=False):
    cs=list(zip(colors,['平衡','周期','混沌表现']))
    fig.legend(handles=[Patch(color=c,label=n) for c,n in (cs if eq else cs[1:])],loc='outside upper center',ncol=3)

def window(o):
    a=o[o.r.between(98,102)]
    p=a[a.scheme==MAIN]
    lo,hi=p[p.window].r.agg(['min','max'])
    fig,(ax,bx,cx)=plt.subplots(3,1,figsize=(8.5,5.25),height_ratios=[.68,2.2,2.4],sharex=True)
    b=read('membership').query("scheme==@MAIN and fold==0 and 98<=r<=102")
    for role,c,lab in zip(['train','test','buffer'],[teal,'#dce4ec',gold],['训练','留出','隔离']):
        x=b.loc[b.role==role,'r']
        ax.scatter(x,np.zeros(len(x)),s=180,marker='|',color=c)
    for x,t in [(98.45,'训练'),(100,'第 0 折测试段'),(101.55,'训练')]:
        ax.text(x,0,t,ha='center',va='center',fontsize=9,color='white' if t=='训练' else navy)
    ax.set(yticks=[0],yticklabels=['宽 2 · 第 0 折'],ylim=(-.3,.3))
    ax.grid(False)
    strips(bx,[('积分结果',p,'label'),('随机 · 森林',a[a.scheme=='random'],'rf'),
               ('宽 1 · 森林',a[a.scheme=='block1'],'rf'),('宽 2 · 森林',p,'rf'),
               ('宽 2 · 支持向量机',p,'svm'),('宽 5 · 森林',a[a.scheme=='block5'],'rf')],98,102)
    for label,col,c in [('数值积分','exponent',navy),('森林回归','reg',red),('线性插值','linear',blue)]:
        cx.scatter(p.r,p[col],c=c,label=label,s=4,alpha=.9,lw=0)
    for axis in (bx,cx):
        for x in [lo,hi]:axis.axvline(x,color=gray,lw=.85,ls='--')
    cx.axvspan(99,101,color=gray,alpha=.10)
    cx.set(xlabel='参数 $r$',ylabel=r'宽 2  ·  $\lambda_{\max}$',ylim=(-.12,2.08))
    cx.legend(ncol=3,loc='upper center',markerscale=3,fontsize=9)
    legend(fig)
    write(fig,'window')

def groups():
    a=read('membership')
    fig,(ax,bx)=plt.subplots(2,1,figsize=(8.4,3.3),height_ratios=[2,1])
    for k in range(5):
        for j in range(45,56):
            l,h=2*j-1,2*j+1
            ax.barh(k,2,left=l,height=.57,color='#dee9ea' if j%5!=k else blue)
            if j%5==k:
                for x in [l-.1,h]:ax.barh(k,.1,left=x,height=.57,color=gold)
    ax.set(xlim=(90,110),yticks=range(5),yticklabels=[f'第 {k} 折' for k in range(5)],ylim=(4.5,-.5),xticks=np.arange(90,111,2))
    fig.legend(handles=[Patch(color=c,label=t) for t,c in [('可训练','#dee9ea'),('测试段',blue),('隔离带',gold)]],loc='outside upper center',ncol=3)
    b=a.query("scheme==@MAIN and fold==0 and 98.5<=r<=101.5")
    for role,c in [('train',teal),('buffer',gold),('test',blue)]:
        x=b[b.role==role].r
        bx.scatter(x,np.zeros(len(x)),marker='|',s=155,c='#dee9ea' if c==teal else c)
    for x in [98.9,99,101,101.1]:
        bx.axvline(x,color=gray,ls=':',lw=.8)
        bx.text(x+(-.03 if x in [98.9,101] else .03),.15,f'{x:g}',ha='right' if x in [98.9,101] else 'left',fontsize=9)
    bx.set(xlim=(98.5,101.5),ylim=(-.14,.33),yticks=[0],yticklabels=['第 0 折放大'],xlabel='参数 $r$')
    write(fig,'groups')

def bands(o):
    fig,axs=plt.subplots(3,1,figsize=(8.5,4.8))
    for ax,(lo,hi) in zip(axs,[(0,350),(145,167),(210,215)]):
        p=o[(o.scheme==MAIN)&o.r.between(lo,hi)]
        strips(ax,[('积分结果',p,'label'),('最近点',p,'nearest'),('森林',p,'rf'),('支持向量机',p,'svm')],lo,hi)
    axs[-1].set_xlabel('参数 $r$')
    legend(fig,True)
    write(fig,'bands')

def errors(o):
    fig,axs=plt.subplots(2,1,figsize=(8.45,4.2),sharex=True)
    for ax,s in zip(axs,['random',MAIN]):
        g=o[o.scheme==s]
        for m,c,t in [('exponent',navy,'数值积分'),('reg',red,'森林回归'),('linear',blue,'线性插值')]:
            ax.scatter(g.r,g[m],color=c,s=2.7,lw=0,label=t,alpha=.87)
        ax.set(ylabel=r'$\lambda_{\max}$',xlim=(0,350),title='随机抽点' if s=='random' else '整段留出，宽 2')
    axs[0].legend(markerscale=3,ncol=3,fontsize=9,loc='lower right')
    axs[1].set_xlabel('参数 $r$')
    write(fig,'regression')

def detail(o):
    fig,(ax,bx)=plt.subplots(2,1,figsize=(8.5,3.5),height_ratios=[1,2],sharex=True)
    d=o[o.window]
    p=d[d.scheme=='block1']
    ax.scatter(p.r,p.reviewed_lag,s=5,lw=0,color=navy)
    ax.set(ylabel='周期峰数',yscale='log',yticks=[3,6,12,24,48],yticklabels=[3,6,12,24,48],ylim=(2.3,60))
    strips(bx,[('积分结果',p,'label'),('随机 · 森林',d[d.scheme=='random'],'rf'),('宽 1 · 最近点',p,'nearest'),
        ('宽 1 · 森林',p,'rf'),('宽 1 · 支持向量机',p,'svm'),('宽 2 · 三种方法',d[d.scheme==MAIN],'rf'),
        ('宽 5 · 三种方法',d[d.scheme=='block5'],'rf')],99.515,100.805)
    bx.set_xlabel('参数 $r$')
    legend(fig)
    write(fig,'misses')

def fresh():
    a=read('fresh').query("scheme=='local'")
    g=a[a.status=='verified']
    fig,(ax,bx)=plt.subplots(2,1,figsize=(8.35,3.4),sharex=True)
    for i,(m,name) in enumerate(zip(['label',*CLASSIFIERS],['数值复核','最近点','随机森林','支持向量机'])):
        ax.scatter(g.r,np.full(len(g),i),s=16,c=[colors[int(k)] for k in g[m]],lw=0)
    ax.set(yticks=range(4),yticklabels=['数值复核','最近点','随机森林','支持向量机'],ylim=(3.5,-.5))
    for m,c,t,mark in [('exponent',navy,'数值复核','o'),('reg',red,'森林回归','+'),('linear',blue,'线性插值','x')]:
        bx.scatter(g.r,g[m],s=14,marker=mark,c=c,label=t,lw=.8)
    for aa in [ax,bx]:aa.axvline(a.loc[a.status!='verified','r'].item(),c=gray,ls='--',lw=.8)
    bx.set(xlim=(98,102),xlabel='参数 $r$',ylabel=r'$\lambda_{\max}$',ylim=(-.15,2.2))
    bx.legend(ncol=3,loc='upper center',fontsize=9)
    legend(fig)
    write(fig,'fresh')

if __name__=='__main__':
    o=read('diagnostics')
    groups()
    window(o)
    detail(o)
    bands(o)
    errors(o)
    fresh()
