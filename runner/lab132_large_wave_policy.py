"""Lab132 fixed-wave research proposals on existing bounded v290 geometry.
No prediction replaces a measured DPS, no new Native executor, cap64 only.
"""
import v290_multiscale_adaptive_policy as base

SCHEMA="lab132_large_wave_32_16_8_8_research_v1"
def plans(rows,*,total,lower,upper,scout_iterations=56,confirmation_iterations=320):
    lower,upper=tuple(lower),tuple(upper)
    seen,ids=base._best_by_vector(rows,total,lower,upper)
    n=len(rows)
    base.need(n in (0,32,48,56,64),"LAB132_EXACT_WAVE_BOUNDARY")
    if n==64:return []
    points=set(seen)
    chosen=[]
    mode=""
    if n==0:
        pool=set(base._global_pool(total,lower,upper,96))
        p=base._apportion(total,lower,upper,(1,1,1,1))
        chosen.append(p);pool.discard(p)
        while len(chosen)<32 and pool:
            p=max(pool,key=lambda v:(min(base._distance(v,x) for x in chosen),tuple(-x for x in v)))
            chosen.append(p);pool.remove(p)
        mode="GLOBAL_MAXIMIN_32"
    elif n in (32,48):
        count=16 if n==32 else 8
        fractions=(.12,.06) if n==32 else (.03,.015)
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
        mode="MEASURED_REGIONAL_16" if n==32 else "MEASURED_FINE_8"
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
    count={0:32,32:16,48:8,56:8}[n]
    base.need(len(chosen)==count and len(set(chosen))==count,"LAB132_WAVE_POOL_TOO_SMALL_USE_ORDINARY_POLICY")
    it=confirmation_iterations if n==56 else scout_iterations
    base.need(all(base.legacy.eligible(v,total,lower,upper) and (v,it) not in ids for v in chosen),"LAB132_WAVE_IDENTITY")
    return [{"index":n+i,"phase":"precision" if n==56 else "scout","target":base.legacy.to_target(v),"iterations":it,"decision":mode} for i,v in enumerate(chosen)]
