from stage3.sweep import *
import sys
def table(name,rows):
    out=''.join(' & '.join(map(str,row))+r' \\'+'\n' for row in rows)
    p=ROOT/'report'/(name+'.tex')
    if '--check' in sys.argv:assert out==p.read_text()
    else:p.write_text(out)
    print(name,len(out.splitlines()))

a=read('by_sigma')
for i,g in enumerate([a.iloc[:21],a.iloc[21:]]):
    table(f'counts{i}',([f'{r.sigma:.2f}']+[getattr(r,k) for k in ['eq','periodic','chaotic','unresolved']]+
        [f'{100*getattr(r,k+"_ratio"):.2f}' for k in ['eq','periodic','chaotic','unresolved']] for r in g.itertuples()))
    table(f'lengths{i}',([f'{r.sigma:.2f}']+[f'{getattr(r,k+"_length"):.3f}' for k in ['eq','periodic','chaotic','unresolved']]+
        [f'{r.tail_start:.2f}' if np.isfinite(r.tail_start) else '---'] for r in g.itertuples()))
u=read('benchmark_comparison')
table('qr',([r.sigma,r.r]+[f'{v:.5f}' for v in [r.l1,r.l2,r.l3,r.l1+r.l2+r.l3,r.lyapunov_max_fine,r.lyapunov_max]] for r in u.itertuples()))
g=read('peak_runs')
for k in [3,4]:
    t=g[g.lag==k].sort_values(['sigma','n','lo'],ascending=[True,False,True]).drop_duplicates('sigma')
    t=t[t.sigma.isin([6,8,9.5,9.75,10,10.25,10.5,12,13,14,16])]
    table(f'lag{k}',([r.sigma,f'{r.lo:.2f}',f'{r.hi:.2f}',r.n,f'{r.width:.2f}',f'{r.sample_r:.2f}',f'{r.period:.5f}'] for r in t.itertuples()))
