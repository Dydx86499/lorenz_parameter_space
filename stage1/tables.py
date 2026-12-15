"""Fill report tables from full precision CSV files, and verify on demand."""
from report_cases import PERIOD_CASES
from review import read
from pathlib import Path
import sys

def fmt(x):
    return f'${x:.6f}$'

def sci(x):
    v,n=f'{x:.2e}'.split('e')
    return '$'+v+r'\times 10^{'+str(int(n))+'}$'

def write(name,rows):
    file=Path('report')/(name+'.tex')
    content=''.join(' & '.join(map(str,row))+r' \\'+'\n' for row in rows)
    if '--check' in sys.argv:
        assert file.read_text()==content,name
    else:file.write_text(content)
    print(name,len(rows))

def main():
    a=read('reviewed')
    b=read('runs')
    rows=[]
    for attr,title in [('initial_label','单次初算'),('class_label','含未定重算'),('reviewed_label','最终复核')]:
        n=a[attr].fillna(-1).value_counts()
        rows.append([title,*[n[k] for k in (0,1,2,-1)],n.sum()])
    write('counts',rows)
    q=read('spectra')
    write('base',[[f'{r:g}',int(t),*map(fmt,[x,y,z,total]),sci(err)] for r,t,x,y,z,total,err in
        q[q['mode']=='base'].iloc[:,1:8].values])
    rows=[]
    for r,s in read('short').groupby('r'):
        rows.append([f'{r:g}',*map(sci,s.max_error),*map(fmt,s.lyapunov_max)])
    write('accuracy',rows)
    x=a.set_index('r')
    for j,rs in enumerate(PERIOD_CASES):
        rows=[]
        for r in rs:
            g=b[(b.lo<=r)&(b.hi>=r)].iloc[0]
            span=f'{g.lo:.3f} 至 {g.hi:.3f}' if g.n>1 else f'{g.lo:.3f}'
            rows.append([span,int(g.n),int(g.lag),f'{r:g}',f'{x.at[r,"reviewed_period"]:.6f}'])
        write('period'+str(j),rows)
    rows=[]
    for r in read('sensitivity166').itertuples():
        rows.append([f'{r.step:g}',*[f'{x:.4f}' for x in [r.lyapunov_max,r.block_1,r.block_2,r.block_3,r.block_4]]])
    write('steps',rows)
    rows=[]
    for i,g in read('verify21').groupby('id'):
        if i not in (0,1,2,40,41,42):continue
        p,q=g.iloc[0],g.iloc[1]
        rows.append([f'$({p.x:g},{p.y:g},{p.z:g})$',f'{p.n}/{q.n}',f'${p.rate20:.3f}/{q.rate20:.3f}$',
                     f'{p.transient_duration:.2f}/{q.transient_duration:.2f}',f'$C_{p.attractor[1]}/C_{q.attractor[1]}$'])
    write('starts',rows)
    rows=[]
    for p in read('rhythm').itertuples():
        rows.append([f'{p.r:g}',p.n,f'{p.near*100:.2f}',f'{p.far*100:.2f}',p.longest,p.runs8,f'{p.mean_dt2:.5f}',sci(p.cv_dt2)])
    write('beat',rows)
if __name__=='__main__':main()
