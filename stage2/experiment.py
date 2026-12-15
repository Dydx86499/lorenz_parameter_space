"""Nested cross-validation on a single column. New point labels are not read."""
from concurrent.futures import ProcessPoolExecutor,as_completed
from multiprocessing import get_context
import joblib
from sklearn.metrics import mean_absolute_error, f1_score
from design import *

def roles(r,y):
    sizes=[]
    outer=[]
    for s in SCHEMES:
        f=assignment(r,y,s)
        for k in range(K):
            tr,_,te=split(r,f,s,k)
            role=np.select([tr,te],['train','test'],default='buffer')
            a=pd.DataFrame(dict(scheme=s,fold=k,r=r,role=role))
            for j in [-1]+[x for x in range(K) if x!=k]:
                t,v,q=split(r,f,s,k,j)
                assert np.all(tr==t) if j==-1 else np.all(~(t|v)|tr)
                gap=np.min(abs(ticks(r[q])-ticks(r[t][nearest(r[t],r[q])])))
                if s!='random':assert gap>ticks(C['buffer'])
                sizes.append(dict(scheme=s,outer=k,inner=j,train=t.sum(),valid=v.sum(),
                                  test=q.sum(),buffer=(~tr&~te).sum(),inner_buffer=(tr&~t&~v).sum(),
                                  min_test_train_gap=gap/UNIT))
                if j!=-1:
                    a[f'inner{j}']=np.select([t,v,tr],['train','valid','inner_buffer'],default=role)
                else:a[f'inner{k}']='skipped'
            outer.append(a)
    save(pd.concat(outer,ignore_index=True),'membership')
    save(pd.DataFrame(sizes),'fold_sizes')

def choose(s,k,m,r,y,z):
    f=assignment(r,y,s)
    target=z if m=='reg' else y
    options=C['svm_scales' if m=='svm' else 'rf_leaves']
    rows=[]
    means=[]
    for value in options:
        block=[]
        for j in range(K):
            if j==k:continue
            train,valid,_=split(r,f,s,k,j)
            model=estimator(m,value).fit(r[train,None],target[train])
            pred=model.predict(r[valid,None])
            score=(mean_absolute_error(target[valid],pred) if m=='reg' else
                   f1_score(target[valid],pred,average='macro',labels=[0,1,2],zero_division=0))
            block.append(dict(scheme=s,outer=k,model=m,value=value,inner=j,train=int(train.sum()),
                              valid=int(valid.sum()),score=float(score)))
        avg=float(np.mean([q['score'] for q in block]))
        rows.extend(dict(**q,mean=avg) for q in block)
        means.append(avg)
    best=options[np.argmin(means) if m=='reg' else np.argmax(means)]
    for q in rows:q['chosen']=q['value']==best
    return best,rows

def trainjob(job):
    s,k,m,sig=job
    r,y,z=data()
    f=assignment(r,y,s)
    train,_,test=split(r,f,s,k)
    def fit():
        value,rows=choose(s,k,m,r,y,z)
        target=z if m=='reg' else y
        model=estimator(m,value).fit(r[train,None],target[train])
        assert model.n_features_in_==1
        ans=dict(value=value,rows=rows)
        if k==-1:
            joblib.dump(model,M/(m+'.joblib'),compress=3)
        else:
            ans.update(r=r[test].tolist(),pred=model.predict(r[test,None]).tolist())
        return ans
    ans=fit() if k==-1 else cached(f'{s}-{k}-{m}',sig,fit)
    if k!=-1:assert ans['r']==r[test].tolist()
    return ans

def run():
    r,y,z=data()
    a=source()
    save(a,'selection')
    sig=key(__file__)
    print('hash',C['source_sha256'],'workers',C['workers'],'signature',sig)
    print(a.assessment.value_counts(),np.bincount(y))
    roles(r,y)
    frames={}
    for s in SCHEMES:
        f=assignment(r,y,s)
        for k in range(K):
            t,_,q=split(r,f,s,k)
            p=baseline(r[t],y[t],z[t],r[q])
            frames[s,k]=p.assign(scheme=s,fold=k,label=y[q],exponent=z[q])
    scores=[]
    with ProcessPoolExecutor(C['workers'],mp_context=get_context('fork')) as pool:
        jobs={pool.submit(trainjob,(s,k,m,sig)):(s,k,m) for m in TASKS for s,k in frames}
        for n,future in enumerate(as_completed(jobs),1):
            s,k,m=jobs[future]
            ans=future.result()
            frames[s,k][m]=ans['pred']
            scores.extend(ans['rows'])
            print(n,s,k,m,ans['value'])
        out=pd.concat(frames.values()).sort_values(['scheme','r'])
        assert len(out)==4*len(r) and not out.duplicated(['scheme','r']).any()
        assert out.notna().all().all()
        save(out[['scheme','fold','r','label','exponent','closest_r','nearest','rf','svm','linear','reg']],'oof')
        save(pd.DataFrame(scores).sort_values(['scheme','outer','model','value','inner']),'tuning')
        print('outer completed, fitting final models')
        final=list(pool.map(trainjob,[(MAIN,-1,m,sig) for m in TASKS]))
    save(pd.DataFrame([row for ans in final for row in ans['rows']]),'final_selection')
    params=dict(zip(TASKS,[ans['value'] for ans in final]))
    (M/'parameters.json').write_text(json.dumps(params,indent=2)+'\n')
    np.savez_compressed(M/'baselines.npz',r=r,label=y,exponent=z)
    print('final',params,'fits',len(scores)+len(jobs)+sum(len(d['rows'])+1 for d in final))

if __name__=='__main__':run()
