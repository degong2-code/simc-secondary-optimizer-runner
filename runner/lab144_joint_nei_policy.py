"""Finite-pool greedy MC noisy expected improvement research.
Same Lab136 GP and geometry, common measured regional quota.
No posterior sample is an observed DPS or a confidence bound.
NumPy is research-only, not a proposed product dependency.
"""
import math,statistics
import numpy as np
import lab136_batch_policy as gp
previous=gp.previous
base=gp.base
_kernel=gp._kernel
_cholesky=gp._cholesky
_forward=gp._forward
_dot=gp._dot
_ranked=gp._ranked

def _pool(seen,regional,total,lower,upper,*,coarse):
    points=sorted(seen);y=[seen[p]["dps_mean"] for p in points]
    center=statistics.fmean(y)
    amplitude=max(1000.,statistics.pstdev(y))
    noise=[max(1.,seen[p]["dps_sem"])/amplitude for p in points]
    K=[[_kernel(a,b,total)+(noise[i]**2+1e-8 if i==j else 0.)
        for j,b in enumerate(points)] for i,a in enumerate(points)]
    L=_cholesky(K);z=_forward(L,[(v-center)/amplitude for v in y])
    pool=set(base._global_pool(total,lower,upper,192))|set(regional)
    fractions=(.12,.06,.03) if coarse else (.06,.03,.015,.0075)
    for a in _ranked(seen,total):
        for f in fractions:
            pool.update(p for p,_ in base._bounded_fraction_neighbors(a,max(1,round(total*f)),total,lower,upper,seen))
    pool-=set(points)
    def features(v):return _forward(L,[_kernel(v,p,total) for p in points])
    feature={v:features(v) for v in sorted(pool)}
    mean={v:center+amplitude*_dot(f,z) for v,f in feature.items()}
    peaks=[]
    for p in sorted(pool,key=lambda v:(-mean[v],v)):
        if all(base._distance(p,x)>=total*.04 for x in peaks):
            peaks.append(p)
            if len(peaks)==4:break
    for a in peaks:
        for f in fractions[-2:]:
            for v,_ in base._bounded_fraction_neighbors(a,max(1,round(total*f)),total,lower,upper,seen):
                if v not in feature:
                    feature[v]=features(v);mean[v]=center+amplitude*_dot(feature[v],z)
    pool=set(feature)
    return points,center,amplitude,noise,feature,mean,pool

def _draw(seen,targets,total,*,seed,samples):
    # Exact conditional latent Gaussian posterior on the finite union
    # (all observed baseline points + candidate coordinates).
    pts=sorted(seen);x=np.asarray(pts,float)/total
    v=np.asarray(targets,float)/total
    y=np.array([seen[p]["dps_mean"] for p in pts])
    center=float(y.mean());amp=max(1000.,float(y.std()))
    noise=np.array([max(1.,seen[p]["dps_sem"])/amp for p in pts])
    def kernel(a,b):
        return np.exp(-np.sum((a[:,None,:]-b[None,:,:])**2,axis=2)/(2*.22**2))
    K=kernel(x,x)+np.diag(noise**2+1e-8)
    L=np.linalg.cholesky(K)
    F=np.linalg.solve(L,kernel(x,v))
    mean=center+amp*(F.T@np.linalg.solve(L,(y-center)/amp))
    cov=kernel(v,v)-F.T@F
    cov=(cov+cov.T)*.5
    root=np.linalg.cholesky(cov+np.eye(len(v))*1e-8)
    rng=np.random.default_rng(seed)
    normal=rng.standard_normal((len(v),samples//2))
    normal=np.concatenate([normal,-normal],axis=1)
    return mean[:,None]+amp*(root@normal)

def _joint_select(draws,baseline_count,reserved,count):
    incumbent=draws[:baseline_count].max(axis=0)
    selected=list(reserved)
    for i in selected:incumbent=np.maximum(incumbent,draws[baseline_count+i])
    gains=[]
    available=np.ones(draws.shape[0]-baseline_count,dtype=bool)
    available[selected]=False
    for _ in range(count-len(selected)):
        score=np.maximum(draws[baseline_count:]-incumbent,0).mean(axis=1)
        score[~available]=-np.inf
        pick=int(np.argmax(score))
        base.need(np.isfinite(score[pick]),"LAB144_NEI_POOL_EXHAUSTED")
        gains.append(float(score[pick]))
        selected.append(pick);available[pick]=False
        incumbent=np.maximum(incumbent,draws[baseline_count+pick])
    return selected,gains

def _joint_batch(seen,regional,total,lower,upper,*,coarse):
    points,center,amp,noise,feature,mean,pool=_pool(seen,regional,total,lower,upper,coarse=coarse)
    # Shortlist from same GP candidate pool, using two fixed rankers.
    # Bounded dense covariance, not full-domain acquisition optimization.
    std={v:amp*math.sqrt(max(0.,1.-_dot(feature[v],feature[v]))) for v in pool}
    ranked_mean=sorted(pool,key=lambda v:(-mean[v],v))[:64]
    ranked_ucb=sorted(pool,key=lambda v:(-(mean[v]+1.5*std[v]),v))[:64]
    reserved=list(regional[:4])
    short=sorted(set(ranked_mean)|set(ranked_ucb)|set(reserved))
    base.need(len(short)>=16,"LAB144_NEI_SHORTLIST_TOO_SMALL")
    draws=_draw(seen,points+short,total,seed=1442026,samples=512)
    ids,gains=_joint_select(draws,len(points),[short.index(v) for v in reserved],16)
    return [short[i] for i in ids]

def diagnostics(rows,total,lower,upper):
    # Independent MC draws for the two 16-point policies on identical prefix.
    # Model-based utility only; no actual new outcomes.
    seen,_=base._best_by_vector(rows,total,tuple(lower),tuple(upper))
    a=[base.legacy.key(x["target"]) for x in plans(rows,method="gp24",total=total,lower=lower,upper=upper)]
    b=[base.legacy.key(x["target"]) for x in plans(rows,method="nei24",total=total,lower=lower,upper=upper)]
    pts=sorted(seen);union=sorted(set(a)|set(b))
    draws=_draw(seen,pts+union,total,seed=1442027,samples=2048)
    baseline=draws[:len(pts)].max(axis=0)
    def val(vs):
        indices=[len(pts)+union.index(v) for v in vs]
        return float(np.maximum(draws[indices].max(axis=0)-baseline,0).mean())
    return {"gp_mc_joint_utility":val(a),"nei_mc_joint_utility":val(b),
            "common_candidates":len(set(a)&set(b)),
            "samples":2048,"model_only":True}

def plans(rows,*,method,total,lower,upper,scout_iterations=56,confirmation_iterations=320):
    base.need(method in ("cubic24","gp24","nei24"),"LAB144_METHOD")
    kw=dict(total=total,lower=lower,upper=upper,scout_iterations=scout_iterations,confirmation_iterations=confirmation_iterations)
    n=len(rows)
    if method!="nei24" or n not in (24,40):
        return gp.plans(rows,method="gp24" if method=="nei24" else method,**kw)
    regional=previous.plans(rows,method="region24",**kw)
    seen,ids=base._best_by_vector(rows,total,tuple(lower),tuple(upper))
    chosen=_joint_batch(seen,[base.legacy.key(x["target"]) for x in regional],total,tuple(lower),tuple(upper),coarse=n==24)
    base.need(len(chosen)==len(set(chosen))==16 and all(base.legacy.eligible(v,total,lower,upper) and (v,scout_iterations) not in ids for v in chosen),"LAB144_WAVE_IDENTITY")
    return [{"index":n+i,"phase":"scout","target":base.legacy.to_target(v),"iterations":scout_iterations,
             "decision":"JOINT_NEI_COARSE" if n==24 else "JOINT_NEI_FINE"} for i,v in enumerate(chosen)]
