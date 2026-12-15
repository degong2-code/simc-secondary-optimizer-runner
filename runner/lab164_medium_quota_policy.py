"""Lab164 research only: medium 2/10/4, fine and confirmation unchanged.
No foreign observations, altered cap, or production planner change.
"""
import math
import lab135_method_policy as previous
from lab142_adaptive_wave_policy import _regional
base=previous.base
model=previous.model
_fit=previous._fit

def _medium_batch(seen,regional,total,lower,upper):
    coarse=True
    # Medium-only trial quota: 2 measured regional points, 10 model-ranked diverse
    # points, 4 novelty-weighted points. Geometry and model predictions
    # never enter the observation list. No additional Native or fit per pick.
    fitted=_fit(seen,total);points=set(seen)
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
    chosen=list(regional[:2])
    available=pool-set(chosen)
    for i in range(14):
        def utility(v):
            distance=min((base._distance(v,x)/total for x in chosen),default=1.)
            return (predictions[v]+(.025 if i<10 else .12)*min(.25,novelty[v])
                    -.007*math.exp(-distance/.022),tuple(-x for x in v))
        base.need(bool(available),"LAB135_MODEL_POOL_EXHAUSTED")
        pick=max(available,key=utility);chosen.append(pick);available.remove(pick)
    return chosen


def plans(rows,*,total,lower,upper,scout_iterations=56,confirmation_iterations=320):
    kw=dict(total=total,lower=lower,upper=upper,scout_iterations=scout_iterations,
            confirmation_iterations=confirmation_iterations)
    if len(rows)!=24:
        return previous.plans(rows,method="cubic24",**kw)
    lower,upper=tuple(lower),tuple(upper)
    seen,ids=base._best_by_vector(rows,total,lower,upper)
    regional=_regional(seen,total,lower,upper,16,True)
    chosen=_medium_batch(seen,regional,total,lower,upper)
    base.need(len(chosen)==len(set(chosen))==16 and
              all(base.legacy.eligible(v,total,lower,upper) and (v,scout_iterations) not in ids
                  for v in chosen),"LAB164_MEDIUM_WAVE_IDENTITY")
    return [{"index":24+i,"phase":"scout","target":base.legacy.to_target(v),
             "iterations":scout_iterations,"decision":"CUBIC_MEDIUM_2_10_4"}
            for i,v in enumerate(chosen)]
