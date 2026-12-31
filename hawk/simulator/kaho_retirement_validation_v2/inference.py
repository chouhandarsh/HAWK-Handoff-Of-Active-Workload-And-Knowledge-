"""Paired inference. Arrays are one row per independent mission, ever."""
import numpy as np
import pandas as pd
from scipy.stats import beta, binomtest
from functools import lru_cache

@lru_cache(10000)
def lower(x,n,a=.05):
    return float(beta.ppf(a,x,n-x+1)) if x else 0.

def exact(x,n):
    return (lower(x,n,.025),1-lower(n-x,n,.025))

def holm(p):
    p=np.asarray(p)
    idx=p.argsort()
    values=np.empty_like(p,dtype=float)
    values[idx]=np.minimum(1,np.maximum.accumulate(p[idx]*np.arange(len(p),0,-1)))
    return values

@lru_cache(12)
def draws(n,seed):
    # The same indices resample matched arms and metrics.
    dtype=np.int16 if n<32767 else np.int32
    return np.random.default_rng(seed).integers(n,size=(10000,n),dtype=dtype)

def boot(values,seed):
    values=np.asarray(values,dtype=float)
    n=len(values)
    if n<2: return np.nan,np.nan
    if values.min()==values.max(): return values[0],values[0]
    idx=draws(n,seed)
    means=np.empty(len(idx))
    for i in range(0,len(idx),1000): means[i:i+1000]=values[idx[i:i+1000]].mean(axis=1)
    return tuple(np.quantile(means,[.025,.975]))

def describe(frame,keys,metrics,binaries,seed,intervals=None):
    out=[]
    for key,g in frame.groupby(keys,sort=False,dropna=False):
        row=dict(zip(keys,key if isinstance(key,tuple) else (key,)))
        assert g.seed.is_unique
        row['n']=len(g)
        for m in metrics:
            arr=g[m].dropna().to_numpy(float)
            if not len(arr): continue
            row[m+'_n']=len(arr)
            row[m]=np.mean(arr)
            row[m+'_median']=np.median(arr)
            row[m+'_sd']=np.std(arr,ddof=1) if len(arr)>1 else np.nan
            if m in binaries:
                x=int(arr.sum())
                lo,hi=exact(x,len(arr))
                row[m+'_successes']=x
                row[m+'_lcb']=lower(x,len(arr))
            elif intervals is None or m in intervals:
                lo,hi=boot(arr,seed)
            else: continue
            row[m+'_lo']=lo; row[m+'_hi']=hi
        out.append(row)
    return pd.DataFrame(out)

@lru_cache(2048)
def sign(w,l):
    return binomtest(w,w+l).pvalue if w+l else 1.

def contrast(left,right,metrics,binaries,seed,labels):
    assert left.seed.is_unique and right.seed.is_unique and set(left.seed)==set(right.seed)
    a=left.set_index('seed').sort_index()
    b=right.set_index('seed').sort_index()
    out=[]
    for m in metrics:
        valid=a[m].notna() & b[m].notna()
        n=int(valid.sum())
        if not n:
            out.append(dict(**labels,metric=m,n=0))
            continue
        scale=100 if m in binaries else 1
        x=a.loc[valid,m].to_numpy(float)*scale
        y=b.loc[valid,m].to_numpy(float)*scale
        d=x-y
        lo,hi=boot(d,seed)
        w=int((d>1e-9).sum()); l=int((d< -1e-9).sum())
        out.append(dict(**labels,metric=m,n=n,mean_left=x.mean(),mean_right=y.mean(),difference=d.mean(),
            median=np.median(d),sd=np.std(d,ddof=1) if n>1 else np.nan,ci_low=lo,ci_high=hi,
            units='pp' if m in binaries or m.endswith('_pct') else 'native',positive=w,negative=l,ties=n-w-l,
            test='exact McNemar' if m in binaries else 'paired sign',p=sign(w,l)))
    return out
