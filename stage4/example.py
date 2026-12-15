"""Trace one predeclared validation example through the saved models, without fitting."""
from design import *
import joblib

def trace(show=True):
    q=np.array([[10.025,100.175]])
    d=read('offgrid')
    t=d[(d.sigma==q[0,0])&(d.r==q[0,1])].iloc[0]
    if show:print(t.to_string())
    for m in ['rf','reg']:
        obj=joblib.load(M/(m+'.joblib'))
        tree=obj.estimators_[0].tree_
        a=0
        path=[]
        while tree.children_left[a]!=-1:
            k=tree.feature[a]
            left=np.float32(q[0,k])<=tree.threshold[a]
            path.append((KEY[k],'<=' if left else '>',tree.threshold[a],tree.n_node_samples[a]))
            a=(tree.children_left if left else tree.children_right)[a]
        assert a==obj.estimators_[0].apply(q)[0]
        val=tree.value[a,0]
        if m=='rf':
            assert np.allclose(val,obj.estimators_[0].predict_proba(q)[0])
            average=np.mean([tr.predict_proba(q)[0] for tr in obj.estimators_],axis=0)
            assert average.argmax()==t[m]
        else:
            average=np.mean([tr.predict(q)[0] for tr in obj.estimators_])
            assert abs(average-t[m])<1e-13
        if show:print(m,'first tree',path,'leaf',val,'size',tree.n_node_samples[a],'average',average)
        del obj
    scaler,svc=joblib.load(M/'svm.joblib')
    x=scaler.transform(q)[0]
    kernel=np.exp(-svc.gamma*((svc.support_vectors_-x)**2).sum(axis=1))
    index=np.cumsum(np.r_[0,svc.n_support_])
    votes=np.zeros(3,int)
    margins=[]
    for k,(i,j) in enumerate([(0,1),(0,2),(1,2)]):
        a,b=slice(index[i],index[i+1]),slice(index[j],index[j+1])
        gap=svc.dual_coef_[j-1,a]@kernel[a]+svc.dual_coef_[i,b]@kernel[b]+svc.intercept_[k]
        margins.append(gap)
        votes[i if gap>0 else j]+=1
    assert votes.argmax()==t.svm
    svc.decision_function_shape='ovo'
    np.testing.assert_allclose(svc.decision_function(x[None])[0],margins,atol=1e-7)
    if show:print('svm',scaler.mean_,scaler.scale_,x,svc.n_support_,svc.gamma,margins,votes)
if __name__=='__main__':trace()
