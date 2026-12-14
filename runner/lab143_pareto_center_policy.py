"""SOP-inspired Pareto center selection only; retain Lab135 cubic,
measured regional quota, candidate acquisition and fixed wave sizes.
Not a full reproduction of SOP (no tabu tenure or adaptive radius).
"""
import math
import lab135_method_policy as previous
base=previous.base
model=previous.model

def pareto_centers(seen,total,limit=6):
    points=sorted(seen)
    score={v:seen[v]["dps_mean"]-.5*seen[v]["dps_sem"] for v in points}
    density={v:min((base._distance(v,w) for w in points if w!=v),default=total) for v in points}
    remaining=set(points);chosen=[]
    while remaining and len(chosen)<limit:
        # Both objectives maximized: measured score, nearest-other distance.
        front=[v for v in remaining if not any(
            score[w]>=score[v] and density[w]>=density[v] and
            (score[w]>score[v] or density[w]>density[v]) for w in remaining)]
        base.need(bool(front),"LAB143_EMPTY_PARETO_FRONT")
        for v in sorted(front,key=lambda v:(-score[v],-density[v],v)):
            if all(base._distance(v,w)>=max(1,total*.04) for w in chosen):
                chosen.append(v)
                if len(chosen)==limit:break
        remaining.difference_update(front)
    return chosen

def _model_batch(seen,regional,total,lower,upper,*,coarse):
    # Fixed quota: 4 measured regional points, 8 model-ranked diverse
    # points, 4 uncertainty/diversity points. Geometry and model predictions
    # never enter the observation list. No additional Native or fit per pick.
    fitted=previous._fit(seen,total);points=set(seen)
    pool=set(base._global_pool(total,lower,upper,256))
    pool.update(regional)
    anchors=pareto_centers(seen,total)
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

def plans(rows,*,method,total,lower,upper,scout_iterations=56,confirmation_iterations=320):
    base.need(method in ("cubic24","pareto24"),"LAB143_METHOD")
    kw=dict(total=total,lower=lower,upper=upper,scout_iterations=scout_iterations,confirmation_iterations=confirmation_iterations)
    n=len(rows)
    if method=="cubic24" or n not in (24,40):
        return previous.plans(rows,method="cubic24",**kw)
    regional=previous.plans(rows,method="region24",**kw)
    seen,ids=base._best_by_vector(rows,total,tuple(lower),tuple(upper))
    chosen=_model_batch(seen,[base.legacy.key(x["target"]) for x in regional],total,tuple(lower),tuple(upper),coarse=n==24)
    base.need(len(chosen)==len(set(chosen))==16 and all(base.legacy.eligible(v,total,lower,upper) and (v,scout_iterations) not in ids for v in chosen),"LAB143_WAVE_IDENTITY")
    return [{"index":n+i,"phase":"scout","target":base.legacy.to_target(v),"iterations":scout_iterations,
             "decision":"PARETO_CENTER_COARSE" if n==24 else "PARETO_CENTER_FINE"} for i,v in enumerate(chosen)]
