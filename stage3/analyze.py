"""Aggregate conservative labels, preserving all independent evidence."""
from stage3.sweep import *

def decide(m):
    regular=m[['label1','label2','label3']]
    m['conflict']=regular.max(axis=1).ne(regular.min(axis=1)) & regular.notna().any(axis=1)
    m['insufficient']=m.class_label.isna() | (m.verify & regular.count(axis=1).lt(2))
    m['stage1_hold']=m.sigma.eq(10)&m.previous_label.ne(m.class_label)
    m['risk']=m.sigma.eq(10)&m.r.between(*C['risk'],inclusive='left')
    m['late']=(m.extended & (m.label4.ne(m.class_label)|m.label5.ne(m.class_label))) | (m.capture_warning & m.class_label.eq(2))
    m['slow']=m.class_label.eq(1)&(m.r-m.rH).abs().lt(.1)&m.tail_coordinate_span.lt(1)
    m['assessment']=np.select([m.critical,m.conflict,m.insufficient,m.stage1_hold|m.risk,m.late,m.slow,m.verify|m.extended],
        ['critical','conflict','insufficient','stage1_hold','long_transient','slow_spiral','checked'],default='single')
    m['reviewed_label']=m.class_label.where(m.assessment.isin(['checked','single']))
    lag=m[['lag1','lag2','lag3','lag4','lag5']]
    m['lag_conflict']=lag.min(axis=1).lt(lag.max(axis=1)) & m.reviewed_label.eq(1)
    m['reviewed_lag']=m.period_peak_lag.where(m.reviewed_label.eq(1)&~m.lag_conflict)
    m['reviewed_period']=m.period.where(m.reviewed_lag.notna())
    m['below_hopf_chaos']=m.reviewed_label.eq(2)&(m.r<m.rH-1e-10)
    return m

def aggregate():
    a,b,c,t=[read(k).set_index(KEY) for k in ['initial','verification','third','selection']]
    assert a.index.is_unique and t.index.equals(a.index) and b.index.equals(a.index[t.verify])
    assert c.index.equals(b.index[b.class_label.ne(a.class_label.reindex(b.index))])
    w=read('extended')
    primary=pd.concat([a,b,c])
    m=t.join(primary[~primary.index.duplicated(keep='last')])
    m['all_runs']=1+m.verify.astype(int)+m.index.isin(c.index).astype(int)+2*m.extended.astype(int)
    m['capture_warning']=False
    for i,g in enumerate([a,b,c]+[w[w.step==h].set_index(KEY) for h in C['long_steps']],1):
        if i>3:assert g.index.equals(a.index[t.extended])
        m[f'label{i}']=g.class_label
        m[f'exponent{i}']=g.lyapunov_max
        m[f'lag{i}']=g.period_peak_lag.where(g.class_label.eq(1))
        m.loc[g.index[g.reason.eq('slow_equilibrium_capture')&g.equilibrium_distance.lt(1e-4)],'capture_warning']=True
    m=m.reset_index()
    prior=pd.read_csv(ROOT.parent/'stage1/results/reviewed.csv',float_precision='round_trip',low_memory=False)
    m=m.merge(prior[KEY+['reviewed_label']].rename(columns={'reviewed_label':'previous_label'}),on=KEY,how='left',validate='1:1')
    m=decide(m)
    m['b']=B
    overlap=m[m.sigma.eq(10)].merge(prior.add_prefix('s1_'),left_on='r',right_on='s1_r',validate='1:1')
    assert len(overlap)==7001
    for pre,left,right in [('raw','label1','s1_initial_label'),('final','reviewed_label','s1_reviewed_label')]:
        overlap[pre+'_match']=overlap[left].fillna(-1).eq(overlap[right].fillna(-1))
    overlap['raw_diff']=overlap.exponent1-overlap.s1_initial_lyapunov
    overlap['target_diff']=overlap.lyapunov_max-overlap.s1_lyapunov_max
    overlap['same_setting']=overlap.step.eq(overlap.s1_step)&overlap.transient.eq(overlap.s1_transient)&overlap.measurement.eq(overlap.s1_measurement)
    overlap['reason_for_difference']=np.select([~overlap.raw_match|overlap.raw_diff.ne(0),~overlap.final_match,~overlap.same_setting],
        ['initial_difference','stage3_'+overlap.assessment,'different_measurement'],default='same')
    save(overlap,'overlap')
    save(overlap[overlap.reason_for_difference.ne('same')],'overlap_differences')
    save(m,'reviewed')
    save(m[m.reviewed_label.isna()],'unresolved')
    print('overlap',overlap.reason_for_difference.value_counts(),overlap.raw_diff.abs().max(),overlap.target_diff.abs().max())
    print('integrations',m.all_runs.sum(),'lag conflicts',m.lag_conflict.sum(),'subcritical',m.below_hopf_chaos.sum())
    print(m.assessment.value_counts(),m.reviewed_label.value_counts(dropna=False))
    print(pd.crosstab(m[m.verify].label1.fillna(-1),m[m.verify].label2.fillna(-1)))
    print(pd.crosstab(m[m.control].label1,m[m.control].label2.fillna(-1)))
    return m

def lengths(m):
    rows=[]
    for s,g in m.groupby('sigma'):
        t=g.reviewed_label.fillna(-1)
        tail=g.loc[t.ne(1),'r'].max()
        onset=g[t.eq(2)&g.r.between(*C['onset'])]
        row=dict(sigma=s,rH=g.rH.iloc[0],first_chaos=onset.r.min(),last_chaos=g[t.eq(2)].r.max(),
            tail_start=g.loc[g.r>tail,'r'].min(),below=g.below_hopf_chaos.sum())
        for k,name in enumerate(['eq','periodic','chaotic','unresolved']):
            mask=t.eq(k if k<3 else -1)
            n=mask.sum()
            row.update({name:n,name+'_ratio':n/len(g),name+'_length':.05*(n-mask.iloc[[0,-1]].sum()/2)})
        rows.append(row)
    by=pd.DataFrame(rows)
    save(by,'by_sigma')
    total=[]
    for name in ['eq','periodic','chaotic','unresolved']:
        a=by[name+'_length']
        area=.25*(a.sum()-a.iloc[[0,-1]].sum()/2)
        n=by[name].sum()
        total.append(dict(category=name,n=n,grid_ratio=n/len(m),area=area,area_ratio=area/3500))
    save(pd.DataFrame(total),'plane')
    print(total)

def runs(m,split_lag):
    rows=[]
    for s,g in m.groupby('sigma'):
        lag=g.reviewed_lag.fillna(-1).to_numpy()
        mask=g.reviewed_label.eq(1).to_numpy()
        edges=(mask[1:]!=mask[:-1])
        if split_lag:edges |= lag[1:]!=lag[:-1]
        ends=np.r_[0,np.flatnonzero(edges)+1,len(mask)]
        for i,j in zip(ends,ends[1:]):
            if not mask[i]:continue
            mid=g.iloc[(i+j-1)//2]
            rows.append(dict(sigma=s,lo=g.r.iloc[i],hi=g.r.iloc[j-1],n=j-i,width=round((j-i-1)*.05,4),
                sample_r=mid.r,lag=mid.reviewed_lag,period=mid.reviewed_period,
                lags='|'.join(str(int(t)) if t>0 else '?' for t in np.unique(lag[i:j]))))
    return pd.DataFrame(rows)

def auxiliary(m):
    h=read('cuts').astype({'r':float}).merge(m,on=KEY,validate='1:1',suffixes=('_cut',''))
    save(h,'cut_overlap')
    u=read('spectra').astype({'r':float,'sigma':float}).merge(m,on=KEY,suffixes=('_fine',''),validate='1:1')
    save(u,'benchmark_comparison')
    f=m[m.r.isin(C['aux_r'])]
    save(f,'horizontal')
    print('cuts',len(h), 'benchmarks',len(u))

if __name__=='__main__':
    m=aggregate()
    lengths(m)
    save(runs(m,False),'periodic_runs')
    save(runs(m,True),'peak_runs')
    auxiliary(m)
