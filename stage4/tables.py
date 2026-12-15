"""Report inputs from pooled held-out scores. Check never writes."""
from design import ROOT,read,SCHEMES,NAMES,pd,np
import sys
schemes=dict(random='随机',spatial='整块',**{'global':'全域新点','window':'窗口新点'})
groups=dict(all='',edge='近',other='远',zoom='窗口',three='三峰')
methods=dict(nearest='最近点',rf='森林',svm='SVM',reg='回归森林')
def field(x):
    if pd.isna(x):return '—'
    return f'{x:.4f}'
def r2(x):
    if abs(x)>1000:
        a,b=f'{x:.2e}'.split('e')
        return '$'+a+r'\times10^{'+str(int(b))+'}$'
    return '$'+field(x)+'$'
def rows():
    metrics,cm,per,reg,choices,folds=[read(f) for f in ('metrics','confusion','per_class','regression','choices','folds')]
    def sel(df,s,p='all',m=None):
        a=df[(df.scheme==s)&(df.subset==p)]
        return a if m is None else a[a.model==m]
    for table,parts in [('overall',['all']),('edges',['edge','other']),('local',['zoom','three']),('newpoints',['all'])]:
        result=[]
        sl=['global','window'] if table=='newpoints' else SCHEMES
        for part in parts:
            for s in sl:
                for i,m in enumerate(NAMES):
                    a=sel(metrics,s,part,m).iloc[0]
                    result.append([schemes[s]+groups[part] if i==0 else '',methods[m],f'{a.correct}/{a.n}',
                                   f'{a.accuracy*100:.2f}',field(a.macro_f1),a.periods,a.found,a.missed,a.false_alarm])
        yield table,result
    for s in schemes:
        result=[]
        for m in NAMES:
            arr=sel(cm,s,'all',m)
            for row in arr.itertuples():
                k=row.label
                b=sel(per,s,'all',m).iloc[k]
                assert k==b.label
                result.append([methods[m] if not k else '',['平衡','周期','混沌'][k],row.equilibrium,row.periodic,
                               row.chaotic,field(b.precision),field(b.recall),field(b.f1)])
        yield 'matrix_'+s,result
    result=[]
    for p in groups:
        for s in schemes if p=='all' else SCHEMES:
            a=sel(reg,s,p)
            row=[schemes[s]+groups[p],a.n.iloc[0]]
            for m in ('idw','reg'):
                b=a[a.model==m].iloc[0]
                row.extend([field(b.mae),field(b.rmse),r2(b.r2)])
            result.append(row)
    yield 'errors_table',result
    result=[]
    for b in folds[folds.inner==-1].itertuples():
        a=choices[(choices.scheme==b.scheme)&(choices.outer==b.outer)&choices.selected]
        u=folds[(folds.scheme==b.scheme)&(folds.outer==b.outer)&(folds.inner!=-1)]
        row=[schemes[b.scheme]+str(b.outer),b.train,b.test,b.guard,f'{u.train.min()}--{u.train.max()}']
        for m in ['rf','svm','reg']:
            t=a[a.model==m].iloc[0]
            row.append(str(t.value)+('' if m=='reg' else ('平' if t.weight=='balanced' else '等')))
        result.append(row)
    yield 'fold_table',result
    result=[]
    for a in choices[choices.outer==-1].itertuples():
        result.append([methods[a.model],a.value,'无' if a.model=='reg' else ('平衡' if a.weight=='balanced' else '等权'),
                       f'{a.mean:.6f}',f'{a.std:.6f}','选中' if a.selected else ''])
    yield 'final_table',result
    result=[]
    fits=read('fits')
    for m in ['rf','svm','reg']:
        u=fits[fits.model==m]
        for i,t in enumerate([u[(u.outer>=0)&(u.scheme==s)] for s in SCHEMES]+[u[u.outer==-1]]):
            result.append([methods[m] if not i else '',['随机','整块','最终'][i],len(t),
                f'{t.train.min()}--{t.train.max()}',f'{t.fit_s.median():.2f}',f'{t.fit_s.max():.2f}',
                f'{t.post_s.median():.2f}',f'{t.peak_process_kib.max()/2**20:.2f}'])
    yield 'cost_table',result

def generate(check=False):
    for name,tab in rows():
        lines=''.join(' & '.join(map(str,row))+' \\\\\n' for row in tab)
        p=ROOT/'report'/(name+'.tex')
        if check:assert p.read_text()==lines,name
        else:p.write_text(lines)
        print(p.name,len(tab))
if __name__=='__main__':generate('--check' in sys.argv)
