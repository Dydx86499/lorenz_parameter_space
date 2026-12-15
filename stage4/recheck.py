"""Rebuild the main blocked outer fold geometrically. Refit after predictions have been frozen."""
from design import *
from audit import enumerate_blocks
from sklearn.svm import SVC
from sklearn.utils.class_weight import compute_sample_weight
from sklearn.preprocessing import StandardScaler

def one(m):
    x,y,z=data()
    f,allowed=enumerate_blocks(x)
    a=read('outer_choices')
    b=a[(a.scheme=='spatial')&(a.outer==0)&a.selected&(a.model==m)].iloc[0]
    u=allowed[0]
    xx=x[u]
    target=z[u] if m=='reg' else y[u]
    q=x[f==0]
    held=read('oof').query("scheme=='spatial' and fold==0")
    np.testing.assert_array_equal(q,held[KEY].values)
    w=compute_sample_weight('balanced',target) if b.weight=='balanced' else None
    if m=='svm':
        scale=StandardScaler().fit(xx)
        obj=SVC(kernel='rbf',gamma=b.value,C=10,cache_size=C['cache_mb'],random_state=20261213)
        obj.fit(scale.transform(xx),target,sample_weight=w)
        pred=obj.predict(scale.transform(q))
    else:
        cls=RandomForestRegressor if m=='reg' else RandomForestClassifier
        obj=cls(n_estimators=160,min_samples_leaf=int(b.value),random_state=20261213,n_jobs=1)
        obj.fit(xx,target,sample_weight=w)
        pred=obj.predict(q)
    err=abs(pred-held[m].to_numpy())
    print(m,len(q),err.max(),flush=True)
    np.testing.assert_allclose(pred,held[m].values,rtol=0,atol=1e-12)
    return dict(model=m,value=b.value,weight=b.weight,n_fit=u.sum(),n_query=len(q),max_difference=err.max())

if __name__=='__main__':
    data()
    with ProcessPoolExecutor(3,mp_context=get_context('fork')) as pool:
        save(pd.DataFrame(pool.map(one,['rf','svm','reg'])),'recheck')
