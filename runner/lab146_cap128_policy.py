"""Lab146 fixed 128-call research schedule; reuse actual cubic/GP rankers.
No model prediction accepted as observation. Not production default.
"""
import lab135_method_policy as cubic
import lab136_batch_policy as gp
base=cubic.base
CAP=128
SCHEDULE=(32,16,16,16,16,16,16)
# 32 global + five 16-scout waves + final 16 confirmations.
def _regional(seen,total,lower,upper,coarse):
    points=set(seen);chosen=[];count=16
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

def plans(rows,*,method,total,lower,upper):
    base.need(method in ("cubic128","gp128"),"LAB146_METHOD")
    lower,upper=tuple(lower),tuple(upper)
    n=len(rows)
    base.need(n in (0,32,48,64,80,96,112,128),"LAB146_BOUNDARY")
    seen,ids=base._best_by_vector(rows,total,lower,upper)
    if n==128:return []
    if n==0:
        pool=set(base._global_pool(total,lower,upper,96))
        chosen=[base._apportion(total,lower,upper,(1,1,1,1))]
        pool.discard(chosen[0])
        while len(chosen)<32 and pool:
            p=max(pool,key=lambda v:(min(base._distance(v,x) for x in chosen),tuple(-x for x in v)))
            chosen.append(p);pool.remove(p)
        mode="GLOBAL_MAXIMIN_32"
    elif n==112:
        ranked=sorted(seen,key=lambda v:(-seen[v]["dps_mean"],v))
        chosen=[ranked[0],base._closest_challenger(seen,ranked[0])]
        for v in ranked:
            if v not in chosen and all(base._distance(v,x)>=max(1,total*.018) for x in chosen):
                chosen.append(v)
                if len(chosen)>=8:break
        for v in ranked:
            if len(chosen)>=16:break
            if v not in chosen:chosen.append(v)
        mode="MEASURED_CONFIRM_16"
    else:
        coarse=n==32
        regional=_regional(seen,total,lower,upper,coarse)
        base.need(len(regional)==16,"LAB146_REGIONAL_POOL")
        fn=cubic._model_batch if method=="cubic128" else gp._gp_batch
        chosen=fn(seen,regional,total,lower,upper,coarse=coarse)
        mode=method.upper()+("_COARSE" if coarse else "_FINE")
    it=320 if n==112 else 56
    count=32 if n==0 else 16
    base.need(len(chosen)==len(set(chosen))==count and all(base.legacy.eligible(v,total,lower,upper) and (v,it) not in ids for v in chosen),"LAB146_IDENTITY")
    return [{"index":n+i,"phase":"precision" if n==112 else "scout","target":base.legacy.to_target(v),"iterations":it,"decision":mode} for i,v in enumerate(chosen)]
