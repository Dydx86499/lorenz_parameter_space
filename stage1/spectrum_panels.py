from figures import *

if __name__=='__main__':
    fig,axes=plt.subplots(4,3,figsize=(10,8),sharex=True)
    for j,r in enumerate((.5,28,350)):
        d=np.load(D/f'qr_{r}.npz')
        t=d['t'][99:]
        f=d['rates'][99:]
        for i in range(3):
            ax=axes[i,j]
            ax.plot(t,f[:,i],color=[blue,green,red][i])
            ax.ticklabel_format(style='plain',useOffset=False)
            if j==0:ax.set_ylim(f[-1,i]-.01,f[-1,i]+.01)
            ax.set_ylabel(f'$\\lambda_{i+1}$')
            if i==0:ax.set_title(f'$r={r}$')
        ax=axes[3,j]
        ax.semilogy(t,np.maximum(abs(f.sum(axis=1)+41/3),1e-16),color=gold)
        ax.set(xlabel='累计时间 $T$',ylabel='指数和绝对误差')
    save(fig,'full_spectrum')
