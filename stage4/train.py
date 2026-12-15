"""Nested 5x4 validation, then five-fold selection with the complete main sample."""
from design import *
import resource, joblib, sklearn, psutil, threading
from collections import defaultdict
from concurrent.futures import wait,FIRST_COMPLETED

CACHE=ROOT/'cache'/'official'
def signature():
    return hashlib.sha256(str([C['source_sha256'],sklearn.__version__,np.__version__,pd.__version__,
        *[digest(ROOT/f) for f in ['design.py','train.py','settings.yaml','../prompt.md']]]).encode()).hexdigest()

def taskkey(task):return '_'.join(map(str,task))
def label(x):return hashlib.sha256(x.tobytes()).hexdigest()
def job(task):
    s,k,j,m,v,w=task
    train,query=split(s,k,j)
    x,y,z=data()
    name=taskkey(task)
    p=CACHE/(name+'.json')
    path=CACHE/(name+'.npy') if k!=-1 else M/(m+'.joblib')
    sig=hashlib.sha256((SIG+name+label(x[query])+label(x[train])).encode()).hexdigest()
    if p.is_file() and p.with_suffix('.sha256').exists() and digest(p)==p.with_suffix('.sha256').read_text():
        row=json.loads(p.read_text())
        if row['signature']==sig and (j>=0 or (path.exists() and digest(path)==row['output'])):
            return row,True
    t=time.monotonic()
    target=z if m=='reg' else y
    obj=fit(m,v,w,x[train],target[train])
    t1=time.monotonic()
    assert obj.n_features_in_==2
    row=dict(scheme=s,outer=k,inner=j,model=m,value=v,weight=w,train=int(train.sum()),valid=int(query.sum()),
             signature=sig,fit_s=t1-t,pid=os.getpid(),cache_mb=C['cache_mb'] if m=='svm' else 0)
    if m=='svm':
        assert obj[-1].fit_status_==0
        row.update(support=int(obj[-1].n_support_.sum()),iterations=int(obj[-1].n_iter_.sum()),
                   mean_sigma=obj[0].mean_[0],mean_r=obj[0].mean_[1],std_sigma=obj[0].scale_[0],std_r=obj[0].scale_[1])
    if k>=0 or j>=0:
        pred=obj.predict(x[query])
        assert len(pred)==query.sum() and np.isfinite(pred).all()
        if j>=0:row['score']=float(score(m,target[query],pred))
        else:np.save(path,pred)
    else:joblib.dump(obj,path,compress=2)
    if j<0:row['output']=digest(path)
    row.update(post_s=time.monotonic()-t1,peak_process_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(row,allow_nan=False))
    tmp.replace(p)
    p.with_suffix('.sha256').write_text(digest(p))
    return row,False

def pick(rows):
    g=pd.DataFrame(rows).groupby(['scheme','outer','model','value','weight']).score.agg(['mean','std','size']).reset_index()
    assert (g['size']==np.where(g.outer<0,5,4)).all()
    g['cost']=np.where(g.model=='reg',g['mean'],-g['mean'])
    g['selected']=False
    g.loc[g.sort_values(['cost','weight','value'],ascending=[True,False,True]).index[0],'selected']=True
    return g.drop(columns='cost')

def phase(pool,setups):
    futures={}
    groups=defaultdict(list)
    choices=[]
    results=[]
    from collections import deque
    pending=deque()
    def submit(task):
        if task[2]==-1: pending.appendleft(task)
        else:pending.append(task)
    # Begin with large folds, run identical candidate lists for each split.
    for m in C['models']:
        for s,k in setups:
            for j in range(K):
                if k==j:continue
                for v,w in candidates(m):submit((s,k,j,m,v,w))
    while futures or pending:
        while pending and len(futures)<pool._max_workers:
            task=pending.popleft()
            futures[pool.submit(job,task)]=task
        done,_=wait(futures,return_when=FIRST_COMPLETED)
        for f in done:
            task=futures.pop(f)
            s,k,j,m,v,w=task
            row,cached=f.result()
            print(len(results)+1,taskkey(task),'cached' if cached else 'fit',round(row['fit_s'],2),
                  round(row['post_s'],2),round(time.monotonic()-START,1),flush=True)
            results.append(row)
            if j>=0:
                bucket=groups[s,k,m]
                bucket.append(row)
                if len(bucket)==len(candidates(m))*(5 if k<0 else 4):
                    df=pick(sorted(bucket,key=lambda r:r['inner']))
                    choices.append(df)
                    best=df[df.selected].iloc[0]
                    submit((s,k,-1,m,int(best.value),best.weight))
    rows=pd.DataFrame(results).sort_values(['scheme','outer','model','inner','weight','value'])
    return rows,pd.concat(choices).sort_values(['scheme','outer','model','value','weight'])

def monitor(stop):
    me=psutil.Process()
    with (ROOT/'logs/memory.csv').open('w') as f:
        print('seconds children rss_sum_gib system_available_gib',file=f)
        while not stop.is_set():
            children=me.children()
            rss=me.memory_info().rss
            for p in children:
                try:rss+=p.memory_info().rss
                except psutil.NoSuchProcess:pass
            print(round(time.monotonic()-START,2),len(children),round(rss/2**30,3),round(psutil.virtual_memory().available/2**30,3),file=f,flush=True)
            stop.wait(3)

def run():
    global SIG,START
    CACHE.mkdir(exist_ok=True)
    START=time.monotonic()
    SIG=signature()
    x,y,z=data()
    for s in SCHEMES:partition(s)
    print('workers',C['workers'],'cache MiB',C['cache_mb'],'input',digest(P),'signature',SIG,'n',len(x))
    stop=threading.Event()
    available=psutil.virtual_memory().available/2**30
    workers=min(C['workers'],int((available-44)//(C['cache_mb']/1024+1.5)))
    if workers<1:raise MemoryError('insufficient available memory')
    print('effective workers',workers,'available GiB',available)
    with ProcessPoolExecutor(workers,mp_context=get_context('fork')) as pool:
        # Spawn children before starting the memory sampler.
        pool.submit(os.getpid).result()
        watcher=threading.Thread(target=monitor,args=(stop,),daemon=True)
        watcher.start()
        a,b=phase(pool,[(s,k) for s in SCHEMES for k in range(5)])
        assert len(a)==510
        save(a,'outer_fits')
        save(b,'outer_choices')
        from baselines import combine
        combine(a)
        print('Outer predictions complete. Five-fold selection on full data.',flush=True)
        c,d=phase(pool,[('spatial',-1)])
        assert len(c)==63
        stop.set()
        watcher.join()
    total=pd.concat([a,c],ignore_index=True)
    best=pd.concat([b,d],ignore_index=True)
    save(total,'fits')
    save(total[total.inner>=0],'tuning')
    save(best,'choices')
    params={r.model:[r.value,r.weight] for r in d[d.selected].itertuples()}
    (M/'parameters.json').write_text(json.dumps(params,indent=2))
    np.savez_compressed(M/'reference.npz',x=x,y=y,z=z)
    print('count',total.model.value_counts(),params,'elapsed',time.monotonic()-START)
if __name__=='__main__':run()
