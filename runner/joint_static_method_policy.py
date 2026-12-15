"""Lab135 fixed-wave research proposals on existing bounded v290 geometry.
No prediction replaces a measured DPS, no new Native executor, cap64 only.
"""
import v290_multiscale_adaptive_policy as base
import v312_model_guided_multiregion_policy as model
import math, statistics

METHODS=('global56','region24','cubic24')

SCHEMA="lab135_method_screen_research_v1"
def plans(rows,*,method,total,lower,upper,scout_iterations=56,confirmation_iterations=320,domain=None):
    lower,upper=tuple(lower),tuple(upper)
    seen,ids=base._best_by_vector(rows,total,lower,upper)
    if domain is not None:
        domain.validate_geometry(total,lower,upper)
        base.need(all(domain.feasible(v) for v in seen),"LAB184_OBSERVATION_OUTSIDE_DOMAIN")
    n=len(rows)
    base.need(method in METHODS,"LAB135_METHOD")
    base.need(n in ((0,56,64) if method=="global56" else (0,24,40,56,64)),"LAB135_EXACT_WAVE_BOUNDARY")
    if n==64:return []
    points=set(seen)
    chosen=[]
    mode=""
    if n==0:
        pool=set(_pool(domain,total,lower,upper,96))
        p=domain.balanced(base) if domain is not None else base._apportion(total,lower,upper,(1,1,1,1))
        chosen.append(p);pool.discard(p)
        while len(chosen)<(56 if method=="global56" else 24) and pool:
            p=max(pool,key=lambda v:(min(base._distance(v,x) for x in chosen),tuple(-x for x in v)))
            chosen.append(p);pool.remove(p)
        mode="GLOBAL_MAXIMIN_"+str(len(chosen))
    elif n in (24,40):
        count=16
        fractions=(.12,.06) if n==24 else (.03,.015)
        ranked=sorted(seen,key=lambda v:(-(seen[v]["dps_mean"]-.5*seen[v]["dps_sem"]),v))
        anchors=[]
        for v in ranked:
            if all(base._distance(v,x)>=max(1,total*.055) for x in anchors):
                anchors.append(v)
                if len(anchors)==4:break
        pools=[]
        for v in anchors:
            local=set()
            for f in fractions:
                local.update(p for p,_ in _neighbors(domain,v,max(1,round(total*f)),total,lower,upper,points))
            pools.append(local)
        while len(chosen)<count:
            advanced=False
            for pool in pools:
                available=pool-points-set(chosen)
                if not available:continue
                p=max(available,key=lambda v:(min(base._distance(v,x) for x in points|set(chosen)),tuple(-x for x in v)))
                chosen.append(p);advanced=True
                if len(chosen)==count:break
            if not advanced:break
        # Exhausted local geometry: use existing global maximin, not fake data.
        while len(chosen)<count:
            p=(domain.maximin(base,32,points|set(chosen)) if domain is not None else
               base._unobserved_global_maximin(total,lower,upper,32,points|set(chosen)))
            if p is None:break
            chosen.append(p)
        mode="MEASURED_REGIONAL_16" if n==24 else "MEASURED_FINE_16"
        if method=="cubic24":
            chosen=_model_batch(seen,chosen,total,lower,upper,coarse=n==24,domain=domain)
            mode="CUBIC_DIVERSE_REGIONAL_16" if n==24 else "CUBIC_DIVERSE_FINE_16"
    else:
        # Retain observed leader and optimistic challenger, then diverse
        # measured peaks and highest remaining observed candidates.
        ranked=sorted(seen,key=lambda v:(-seen[v]["dps_mean"],v))
        if ranked:chosen.append(ranked[0])
        if len(ranked)>1:chosen.append(base._closest_challenger(seen,ranked[0]))
        for v in ranked:
            if v not in chosen and all(base._distance(v,x)>=max(1,total*.018) for x in chosen):
                chosen.append(v)
                if len(chosen)>=4:break
        for v in ranked:
            if len(chosen)>=8:break
            if v not in chosen:chosen.append(v)
        mode="MEASURED_CONFIRM_8"
    count=({0:56,56:8} if method=="global56" else {0:24,24:16,40:16,56:8})[n]
    base.need(len(chosen)==count and len(set(chosen))==count,"LAB135_WAVE_POOL_TOO_SMALL_USE_ORDINARY_POLICY")
    if domain is not None:
        base.need(all(domain.feasible(v) for v in chosen),"LAB184_PROPOSAL_OUTSIDE_DOMAIN")
    it=confirmation_iterations if n==56 else scout_iterations
    base.need(all(base.legacy.eligible(v,total,lower,upper) and (v,it) not in ids for v in chosen),"LAB135_WAVE_IDENTITY")
    return [{"index":n+i,"phase":"precision" if n==56 else "scout","target":base.legacy.to_target(v),"iterations":it,"decision":mode} for i,v in enumerate(chosen)]

def _pool(domain,total,lower,upper,count):
    return (base._global_pool(total,lower,upper,count) if domain is None
            else domain.global_pool(base,count))

def _neighbors(domain,v,step,total,lower,upper,points):
    return (base._bounded_fraction_neighbors(v,step,total,lower,upper,points)
            if domain is None else domain.neighbors(base,v,step,points))

def _fit(seen,total):
    # Same features, ridge and weighting as historical v312, without its
    # 64-observation minimum. Small source-bound proposal ranker only.
    records=[(v,row["dps_mean"],row["dps_sem"]) for v,row in sorted(seen.items())]
    center=statistics.fmean(r[1] for r in records)
    size=len(model.EXPONENTS)
    matrix=[[0.0]*size for _ in range(size)]
    right=[0.0]*size
    for v,dps,sem in records:
        f=model._feat(v,total)
        weight=min(5.,max(.2,(650./max(300.,sem))**2))
        residual=(dps-center)/model.MODEL_SCALE
        for i,fi in enumerate(f):
            wf=weight*fi;right[i]+=wf*residual
            for j in range(i+1):matrix[i][j]+=wf*f[j]
    for i,ex in enumerate(model.EXPONENTS):
        matrix[i][i]+={0:1e-8,1:1e-4,2:5e-4,3:1e-3}[sum(ex)]
        for j in range(i):matrix[j][i]=matrix[i][j]
    coef=model._solve(matrix,right)
    base.need(all(math.isfinite(x) for x in coef),"LAB135_MODEL_NONFINITE")
    return center,coef

def _model_batch(seen,regional,total,lower,upper,*,coarse,domain=None):
    # Fixed quota: 4 measured regional points, 8 model-ranked diverse
    # points, 4 uncertainty/diversity points. Geometry and model predictions
    # never enter the observation list. No additional Native or fit per pick.
    fitted=_fit(seen,total);points=set(seen)
    pool=set(_pool(domain,total,lower,upper,256))
    pool.update(regional)
    ranked=sorted(seen,key=lambda v:(-(seen[v]["dps_mean"]-.5*seen[v]["dps_sem"]),v))
    anchors=[]
    for v in ranked:
        if all(base._distance(v,x)>=max(1,total*.04) for x in anchors):
            anchors.append(v)
            if len(anchors)>=6:break
    fractions=(.12,.06,.03) if coarse else (.06,.03,.015,.0075)
    for v in anchors:
        for f in fractions:
            pool.update(p for p,_ in _neighbors(domain,v,max(1,round(total*f)),total,lower,upper,points))
    pool-=points
    # Refine near predicted peaks too; retain measured regional alternatives.
    predicted=sorted(pool,key=lambda v:(-model._predict(fitted,v,total),v))
    peaks=[]
    for v in predicted:
        if all(base._distance(v,x)>=total*.04 for x in peaks):
            peaks.append(v)
            if len(peaks)==4:break
    for v in peaks:
        for f in fractions[-2:]:
            pool.update(p for p,_ in _neighbors(domain,v,max(1,round(total*f)),total,lower,upper,points))
    pool-=points
    scale=max(1.,max(r["dps_mean"] for r in seen.values()))
    ceiling=scale*1.02
    predictions={v:min(ceiling,model._predict(fitted,v,total))/scale for v in pool}
    novelty={v:min(base._distance(v,x) for x in points)/total for v in pool}
    chosen=list(regional[:4])
    available=pool-set(chosen)
    for i in range(12):
        def utility(v):
            distance=min((base._distance(v,x)/total for x in chosen),default=1.)
            return (predictions[v]+(.025 if i<8 else .12)*min(.25,novelty[v])
                    -.007*math.exp(-distance/.022),tuple(-x for x in v))
        base.need(bool(available),"LAB135_MODEL_POOL_EXHAUSTED")
        pick=max(available,key=utility);chosen.append(pick);available.remove(pick)
    return chosen
