from scan import *
from src.equilibria import equilibria

def search():
    rows=[]
    for x in range(0,21,2):
        for y in range(-20,21,4):
            for z in (10,20,30,40):
                row,e=trial(21,[x,y,z],dict(step=.0025,transient=20.,measurement=40.))
                xx=e['states'][:1001,0]
                n=np.sum(xx[1:]*xx[:-1]<0)
                rows.append(dict(x=x,y=y,z=z,n=n,rate20=e['log_stretches'][:200].sum()/20,**row))
    d=pd.DataFrame(rows)
    d.to_csv(D/'search21.csv',index=False)
    print(d.nlargest(12,'n'),flush=True)
    ans=[]
    cfg=C['search21']
    candidates=d[(d.n>=cfg['min_switch'])&(d.rate20>cfg['min_rate'])]
    selected=candidates.sort_values('n',ascending=False).iloc[:cfg['take'],:3].values.tolist()
    for j,(x,y,z) in enumerate(selected+cfg['controls']):
        for step in [.0025,.00125]:
            row,e=trial(21,[x,y,z],dict(step=step,transient=160.,measurement=480.))
            xx=e['states'][:1001,0]
            if j<3 or j>=len(selected):
                np.savez_compressed(D/f'control_{j}_{step}.npz',states=e['states'])
            ans.append(dict(id=j,x=x,y=y,z=z,n=np.sum(xx[1:]*xx[:-1]<0),rate20=e['log_stretches'][:200].sum()/20,**row))
    pd.DataFrame(ans).to_csv(D/'verify21.csv',index=False)

def long(task):
    r,h=task
    row,e=trial(r,IC,dict(step=h,**{k:C['long'][k] for k in ('transient','measurement')}))
    dist=np.linalg.norm(e['states'][:,None]-equilibria(param(r))[None,1:],axis=-1).min(axis=1)
    if r==C['risk'][0]:np.savez_compressed(D/f'distance_{h}.npz',distance=dist)
    outside=np.flatnonzero(dist>1e-4)
    row['last_outside']=outside[-1]*.05
    row['min_distance']=np.min(dist)
    row['rate_end']=e['log_stretches'][-10000:].sum()/1000
    return row

def run():
    trial(28.)
    pts=[(r/100,h) for r in range(C['long']['ticks100'][0],C['long']['ticks100'][1]+1) for h in C['long']['steps']]
    with ProcessPoolExecutor(18,mp_context=get_context('fork')) as pool:
        f=pool.submit(search)
        vals=[]
        for i in range(0,len(pts),72):
            chunk=list(pool.map(long,pts[i:i+72]))
            vals.extend(chunk)
            pd.DataFrame(chunk).to_csv(f'cache/long{i}.csv',index=False)
            print('long',len(vals),flush=True)
        pd.DataFrame(vals).to_csv(D/'long.csv',index=False)
        f.result()
if __name__=='__main__':run()
