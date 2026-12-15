"""Allocation-free RK4 stages in strict binary64. Same arithmetic as src.scan_integrator."""
import numpy as np
from numba import njit
from src.scan_integrator import _hermite_peak

@njit(inline='always')
def rhs(q,s,r,b):
    x,y,z,u,v,w=q
    return s*(y-x),x*(r-z)-y,x*y-b*z,-s*u+s*v,(r-z)*u-v-x*w,y*u+x*v-b*w

@njit(inline='always')
def add(q,k,h):
    return (q[0]+h*k[0],q[1]+h*k[1],q[2]+h*k[2],
            q[3]+h*k[3],q[4]+h*k[4],q[5]+h*k[5])

@njit(inline='always')
def update(q,a,b,c,d,h):
    return q+(h/6)*(a+2*b+2*c+d)

@njit
def compute(initial,s,r,b,h,n,ss,ns):
    out=np.empty((n//ss+1,3))
    logs=np.empty(n//ns)
    peaks=[]
    out[0]=initial
    t=1/np.sqrt(3.)
    q=(initial[0],initial[1],initial[2],t,t,t)
    for j in range(1,n+1):
        k=rhs(q,s,r,b)
        l=rhs(add(q,k,h/2),s,r,b)
        m=rhs(add(q,l,h/2),s,r,b)
        p=rhs(add(q,m,h),s,r,b)
        # Explicit tuple preserves the association of all six sums.
        v=(
            update(q[0],k[0],l[0],m[0],p[0],h),
            update(q[1],k[1],l[1],m[1],p[1],h),
            update(q[2],k[2],l[2],m[2],p[2],h),
            update(q[3],k[3],l[3],m[3],p[3],h),
            update(q[4],k[4],l[4],m[4],p[4],h),
            update(q[5],k[5],l[5],m[5],p[5],h),
        )
        if k[2]>0 and v[0]*v[1]-b*v[2]<=0:
            f,a=_hermite_peak(np.array(q[:3]),np.array(v[:3]),np.array(k[:3]),np.array(rhs(v,s,r,b)[:3]),h)
            peaks.append(((j-1+f)*h,a[0],a[1],a[2]))
        q=v
        if j%ss==0:
            out[j//ss,0],out[j//ss,1],out[j//ss,2]=v[:3]
        if j%ns==0:
            norm=np.sqrt(v[3]*v[3]+v[4]*v[4]+v[5]*v[5])
            if not np.isfinite(norm) or norm<=np.finfo(np.float64).tiny:
                raise ValueError('invalid tangent')
            logs[j//ns-1]=np.log(norm)
            q=(v[0],v[1],v[2],v[3]/norm,v[4]/norm,v[5]/norm)
    return out,logs,peaks

def integrate_scan(p,x0,c):
    a=np.array(x0,dtype=float)
    if a.shape!=(3,) or not np.isfinite(a).all(): raise ValueError('initial state')
    states,logs,peaks=compute(a,float(p.sigma),float(p.r),p.b,c.step,
        round((c.transient+c.measurement)/c.step),round(c.sample_interval/c.step),
        round(c.renormalization_interval/c.step))
    if not np.isfinite(states).all():raise ValueError('trajectory')
    return dict(states=states,log_stretches=logs,peaks=np.array(peaks).reshape(-1,4))
