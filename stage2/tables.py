"""Typeset the score tables from saved measurements, without running estimators."""
from design import *
import sys
names=dict(random='随机',block1='宽 1',block2='宽 2',block5='宽 5',regular='全域新点',local='局部新点',
           rf='森林',svm='支持向量机',nearest='最近点',linear='插值',reg='森林回归')
def table(name,rows):
    file=ROOT/'report'/(name+'.tex')
    body=''.join(' & '.join(map(str,x))+r' \\'+'\n' for x in rows)
    if '--check' in sys.argv:assert file.read_text()==body
    else:file.write_text(body)
    print(name,len(rows))
def percent(x):return f'{100*x:.2f}'
def score(x):return f'{x:.4f}'
def main():
    b=read('metrics').set_index(['scheme','subset','model'])
    reg=read('regression').set_index(['scheme','subset','model'])
    rows=[]
    outer=read('fold_sizes').query('inner==-1')
    tune=read('tuning')
    for j in range(K):
        line=outer.query("scheme==@MAIN and outer==@j").iloc[0]
        best=tune.query("scheme==@MAIN and outer==@j and chosen")
        rows.append([j,line.train,line.buffer,line.test,*[f"{best[best.model==m].value.iloc[0]:g}" for m in ['rf','svm','reg']],
                     percent(b.loc[(MAIN,f'fold{j}','rf')].accuracy)])
    table('folds',rows)
    for key,schemes in [('scores',SCHEMES),('independent',['regular','local'])]:
        rows=[]
        for s in schemes:
            for m in CLASSIFIERS:
                t=b.loc[s,'all',m]
                rows.append([names[s],names[m],f'{int(t.correct)}/{int(t.n)}',percent(t.accuracy),score(t.macro_f1),
                             int(t.periods),int(t.found),int(t.missed),int(t.false_alarm)])
        table(key,rows)
    rows=[]
    for g,title in [('base','基础网格')]+[(f'r{l}_{h}',f'$[{l},{h}]$') for l,h,_ in C['grid']['ranges'][1:]]:
        t=b.loc[MAIN,g,'rf']
        rows.append([title,int(t.n),int(t.macro_classes),*[percent(b.loc[MAIN,g,m].accuracy) for m in CLASSIFIERS],
                     f'{int(t.found)}/{int(t.periods)}' if t.periods else '---',int(t.false_alarm)])
    table('regions',rows)
    rows=[]
    for s in SCHEMES+['regular','local']:
        rows.append([names[s],*[score(reg.loc[s,'all',m][k]) for m in ['linear','reg'] for k in ['mae','rmse','r2']]])
    table('regress',rows)
    rows=[]
    for g in ['base','r13_15','r20_25','r98_102','r145_167','r210_215']:
        title='$['+g[1:].replace('_',',')+']$' if g!='base' else '基础网格'
        rows.append([title,*[score(reg.loc[MAIN,g,m][k]) for m in ['linear','reg'] for k in ['mae','rmse','r2']]])
    table('localreg',rows)
    rows=[]
    for t in read('per_class').query("scheme==@MAIN and subset=='all'").itertuples():
        rows.append([names[t.model],['平衡','周期','混沌表现'][t.label],t.support,t.predicted,t.tp,
                     percent(t.precision),percent(t.recall),score(t.f1)])
    table('classes',rows)
    rows=[]
    v=read('window_peaks').query("scheme=='block1'")
    for lag,g in v.groupby('lag'):
        t=g.iloc[0]
        rows.append([lag,f'{t.lo:.3f} 至 {t.hi:.3f}',t.n,*[g[g.model==m].missed.item() for m in CLASSIFIERS]])
    table('peaks',rows)
    rows=[]
    for g in ['random','block1','block2','block5']:
        for m in CLASSIFIERS:
            q=b.loc[g,'r98_102',m]
            w=b.loc[g,'window',m]
            rows.append([names[g],names[m],int(w.found),int(q.found-w.found),int(q.missed),int(q.false_alarm),percent(q.accuracy)])
    table('narrow',rows)
    rows=[]
    for t in read('confusion').query("scheme==@MAIN and model=='rf' and subset=='all'").itertuples():
        rows.append([['平衡','周期','混沌表现'][t.label],t.equilibrium,t.periodic,t.chaotic,t.equilibrium+t.periodic+t.chaotic])
    table('matrix',rows)
if __name__=='__main__':main()
