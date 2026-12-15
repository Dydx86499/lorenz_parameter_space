"""Regular rechecks for the period examples quoted in the report (§8.1)."""
from review import *
# Each list runs from low to high peak count, except the high-r panel.
PERIOD_CASES=[[100,99.75,99.6,99.535,99.525],[150,148,147,146.84],
              [215.30,215.40,215.50,216,219,229.45]]

def run():
    a=read('reviewed')
    v=read('reviews')
    rs=sum(PERIOD_CASES,[])
    todo=sorted(set(rs)-set(v[v.source=='regular'].r))
    if not todo:
        print("All report points already have regular rechecks")
        return
    trial(28)
    with ProcessPoolExecutor(8,mp_context=get_context('fork')) as pool:
        rows=list(pool.map(task,[(r,I['retries'][0]) for r in todo]))
    spots=pd.DataFrame(rows)
    spots.to_csv(D/'report_checks.csv',index=False)
    print(spots[['r','class_label','period_peak_lag','period','lyapunov_max']])
    x=pd.concat([v[v.source=='regular'],spots]).set_index('r').loc[rs]
    y=a.set_index('r').loc[rs]
    print('relative period difference',(x.period/y.period-1).abs().max())
    assert x.class_label.eq(y.reviewed_label).all() and x.period_peak_lag.eq(y.reviewed_lag).all()
    if not spots.empty:
        v=pd.concat([v,spots.assign(source='regular')],ignore_index=True)
        updated=decisions(a,v)
        pd.testing.assert_series_equal(updated.reviewed_label,a.reviewed_label)
        a['review_count']=a.attempt+a.r.map(v.r.value_counts())-1
        a.loc[a.r.isin(todo),'representative']=True
        v.sort_values(['r','source']).to_csv(D/'reviews.csv',index=False)
        v[v.source=='regular'].dropna(axis=1,how='all').to_csv(D/'regular.csv',index=False)
        a.to_csv(D/'reviewed.csv',index=False)
        a[a.reviewed_label.isna()].to_csv(D/'unresolved.csv',index=False)
    print(v.source.value_counts(),a.review_count.sum(),(a.review_count>0).sum())
if __name__=='__main__':run()
