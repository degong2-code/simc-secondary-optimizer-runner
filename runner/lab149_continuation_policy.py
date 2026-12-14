"""Research-only continuation from an authenticated cubic24 64-call prefix.
Same measured observations, never replayed as new Native. No product cap mutation.
"""
import lab142_adaptive_wave_policy as sized
base=sized.base
BOUNDARIES={64:16,80:16,96:24,120:8}
def plans(rows,*,total,lower,upper):
    lower,upper=tuple(lower),tuple(upper)
    n=len(rows)
    base.need(n in (*BOUNDARIES,128),"LAB149_BOUNDARY")
    seen,ids=base._best_by_vector(rows,total,lower,upper)
    base.need([r["index"] for r in rows]==list(range(n)),"LAB149_CHRONOLOGY")
    base.need(sum(r["iterations"]==320 for r in rows[:64])==8
              and all(r["iterations"]==56 for r in rows[:56])
              and all(r["iterations"]==320 for r in rows[56:64]),"LAB149_PREFIX")
    if n==128:return []
    count=BOUNDARIES[n]
    if n==120:
        # Preserve previous precision, choose only still unconfirmed vectors.
        pending={v:r for v,r in seen.items() if (v,320) not in ids}
        ranked=sorted(pending,key=lambda v:(-pending[v]["dps_mean"],v))
        base.need(len(ranked)>=8,"LAB149_PRECISION_POOL")
        chosen=[ranked[0],base._closest_challenger(pending,ranked[0])]
        for v in ranked:
            if v not in chosen and all(base._distance(v,x)>=max(1,total*.018) for x in chosen):
                chosen.append(v)
                if len(chosen)>=4:break
        for v in ranked:
            if len(chosen)>=8:break
            if v not in chosen:chosen.append(v)
        it=320;mode="EXTENSION_CONFIRM_8"
    else:
        # All prior actual observations retained, best precision per vector.
        # Coarse escape once, then fine twice; same existing quota ratio.
        coarse=n==64
        regional=sized._regional(seen,total,lower,upper,count,coarse)
        base.need(len(regional)==count,"LAB149_REGIONAL_POOL")
        chosen=sized._model_batch(seen,regional,total,lower,upper,coarse=coarse,count=count)
        it=56;mode="EXTENSION_COARSE" if coarse else "EXTENSION_FINE"
    base.need(len(chosen)==len(set(chosen))==count and all(
        base.legacy.eligible(v,total,lower,upper) and (v,it) not in ids
        and (it==320 or v not in seen) for v in chosen),"LAB149_IDENTITY")
    return [{"index":n+i,"phase":"precision" if it==320 else "scout",
             "target":base.legacy.to_target(v),"iterations":it,"decision":mode} for i,v in enumerate(chosen)]
