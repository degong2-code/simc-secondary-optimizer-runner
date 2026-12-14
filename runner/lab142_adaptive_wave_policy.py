"""Lab142 research: change only wave allocation after a common 24 scouts.
Stability heuristic, not a confidence interval or stop criterion.
"""
import math,random,statistics
import lab135_method_policy as previous
base=previous.base
model=previous.model

def stability(rows,total,lower,upper):
    base.need(len(rows)>=24,"LAB142_NEEDS_PREFIX24")
    rng=random.Random(1422026);points=[]
    residual=total-sum(lower)
    for _ in range(32768):
        x=[rng.expovariate(1) for _ in range(4)]
        v=tuple(l+residual*y/sum(x) for l,y in zip(lower,x))
        if all(y<=u for y,u in zip(v,upper)):points.append(v)
        if len(points)==1024:break
    if len(points)<1024:
        return {"stable":False,"reason":"REFERENCE_TOO_NARROW"}
    p24,_=base._best_by_vector(rows[:24],total,tuple(lower),tuple(upper))
    p16,_=base._best_by_vector(rows[:16],total,tuple(lower),tuple(upper))
    f24=previous._fit(p24,total);f16=previous._fit(p16,total)
    p=[model._predict(f24,v,total) for v in points]
    q=[model._predict(f16,v,total) for v in points]
    k=len(points)//20
    x=set(sorted(range(len(p)),key=lambda i:(-p[i],i))[:k])
    y=set(sorted(range(len(q)),key=lambda i:(-q[i],i))[:k])
    overlap=len(x&y)/len(x|y)
    sem=statistics.median(r["dps_sem"] for r in rows[:24])
    drift=math.sqrt(statistics.fmean((p[i]-q[i])**2 for i in sorted(x|y)))/max(1.,sem)
    return {"stable":overlap>=.8 and drift<=.5,"top5_jaccard":overlap,
            "top_union_rms_over_sem":drift,"reference_count":len(points),
            "overlap_threshold":.8,"drift_threshold":.5}

def _regional(seen,total,lower,upper,count,coarse):
    points=set(seen);chosen=[]
    fractions=(.12,.06) if coarse else (.03,.015)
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
            local.update(p for p,_ in base._bounded_fraction_neighbors(v,max(1,round(total*f)),total,lower,upper,points))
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
        p=base._unobserved_global_maximin(total,lower,upper,32,points|set(chosen))
        if p is None:break
        chosen.append(p)
    return chosen

def _model_batch(seen,regional,total,lower,upper,*,coarse,count):
    # Fixed quota: 4 measured regional points, 8 model-ranked diverse
    # points, 4 uncertainty/diversity points. Geometry and model predictions
    # never enter the observation list. No additional Native or fit per pick.
    fitted=previous._fit(seen,total);points=set(seen)
    pool=set(base._global_pool(total,lower,upper,256))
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
            pool.update(p for p,_ in base._bounded_fraction_neighbors(v,max(1,round(total*f)),total,lower,upper,points))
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
            pool.update(p for p,_ in base._bounded_fraction_neighbors(v,max(1,round(total*f)),total,lower,upper,points))
    pool-=points
    scale=max(1.,max(r["dps_mean"] for r in seen.values()))
    ceiling=scale*1.02
    predictions={v:min(ceiling,model._predict(fitted,v,total))/scale for v in pool}
    novelty={v:min(base._distance(v,x) for x in points)/total for v in pool}
    chosen=list(regional[:count//4])
    available=pool-set(chosen)
    for i in range(3*count//4):
        def utility(v):
            distance=min((base._distance(v,x)/total for x in chosen),default=1.)
            return (predictions[v]+(.025 if i<count//2 else .12)*min(.25,novelty[v])
                    -.007*math.exp(-distance/.022),tuple(-x for x in v))
        base.need(bool(available),"LAB135_MODEL_POOL_EXHAUSTED")
        pick=max(available,key=utility);chosen.append(pick);available.remove(pick)
    return chosen

def plans(rows,*,method,total,lower,upper,scout_iterations=56,confirmation_iterations=320):
    kw=dict(total=total,lower=lower,upper=upper,scout_iterations=scout_iterations,confirmation_iterations=confirmation_iterations)
    base.need(method in ("cubic24","adaptive24"),"LAB142_METHOD")
    n=len(rows)
    if method=="cubic24" or n in (0,56,64):
        return previous.plans(rows,method="cubic24",**kw)
    diag=stability(rows,total,lower,upper)
    if not diag["stable"]:
        return previous.plans(rows,method="cubic24",**kw)
    base.need(n in (24,32),"LAB142_WAVE_BOUNDARY")
    lower,upper=tuple(lower),tuple(upper)
    seen,ids=base._best_by_vector(rows,total,lower,upper)
    count=8 if n==24 else 24
    regional=_regional(seen,total,lower,upper,count,n==24)
    chosen=_model_batch(seen,regional,total,lower,upper,coarse=n==24,count=count)
    base.need(len(chosen)==len(set(chosen))==count and all(base.legacy.eligible(v,total,lower,upper) and (v,scout_iterations) not in ids for v in chosen),"LAB142_WAVE_IDENTITY")
    return [{"index":n+i,"phase":"scout","target":base.legacy.to_target(v),"iterations":scout_iterations,
             "decision":"ADAPTIVE_COARSE_8" if n==24 else "ADAPTIVE_FINE_24"} for i,v in enumerate(chosen)]
