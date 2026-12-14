"""Research only: heteroskedastic GP-UCB batch and constrained evolutionary batch.
Reuse Lab135's measured initial/confirmation waves and Lab131 execution.
No prediction is an actual DPS observation; no formal model confidence claim.
"""
import math, statistics
import lab135_method_policy as previous
base=previous.base
METHODS=("cubic24","gp24","evolution24")
SCHEMA="lab136_gp_evolution_batch_research_v1"

def _kernel(a,b,total):
    # Fixed length scale in normalized four-rating simplex.
    return math.exp(-sum(((x-y)/total)**2 for x,y in zip(a,b))/(2*.22**2))

def _cholesky(a):
    n=len(a);L=[[0.]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            v=a[i][j]-sum(L[i][k]*L[j][k] for k in range(j))
            if i==j:
                base.need(v>0 and math.isfinite(v),"LAB136_GP_NOT_POSITIVE_DEFINITE")
                L[i][j]=math.sqrt(v)
            else:L[i][j]=v/L[j][j]
    return L

def _forward(L,b):
    out=[]
    for i,x in enumerate(b):
        out.append((x-sum(L[i][j]*v for j,v in enumerate(out)))/L[i][i])
    return out

def _dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def _ranked(seen,total,limit=8):
    ranked=sorted(seen,key=lambda v:(-(seen[v]["dps_mean"]-.5*seen[v]["dps_sem"]),v))
    chosen=[]
    for v in ranked:
        if all(base._distance(v,p)>=max(1,total*.035) for p in chosen):
            chosen.append(v)
            if len(chosen)==limit:break
    return chosen

def _gp_batch(seen,regional,total,lower,upper,*,coarse):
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
    # Condition variance on prospective noisy observations; leave mean fixed
    # at its current posterior (Kriging-believer mean fantasy). No pretend DPS.
    variance={v:max(0.,1.-_dot(f,f)) for v,f in feature.items()}
    pending={v:[] for v in pool}
    fantasy_noise=max(1e-6,statistics.median(noise)**2)
    available=set(pool);chosen=[]
    scale=max(1.,max(y));ceiling=scale*1.02
    def append(p):
        base.need(p in available,"LAB136_GP_DUPLICATE")
        denom=math.sqrt(max(1e-12,variance[p]+fantasy_noise))
        available.remove(p);chosen.append(p)
        for v in available:
            covariance=_kernel(v,p,total)-_dot(feature[v],feature[p])-_dot(pending[v],pending[p])
            component=covariance/denom
            pending[v].append(component)
            variance[v]=max(0.,variance[v]-component**2)
    for p in regional[:4]:append(p)
    for i in range(12):
        beta=.5 if i<8 else 1.5
        def utility(v):
            distance=min(base._distance(v,p)/total for p in chosen)
            return (min(ceiling,mean[v])/scale+beta*amplitude*math.sqrt(variance[v])/scale
                    -.005*math.exp(-distance/.022),tuple(-k for k in v))
        base.need(bool(available),"LAB136_GP_POOL_EXHAUSTED")
        append(max(available,key=utility))
    return chosen

def _crossover(a,b,numerator):
    # Exact convex combination and deterministic largest remainder rounding.
    q=[numerator*x+(4-numerator)*y for x,y in zip(a,b)]
    v=[x//4 for x in q];left=sum(a)-sum(v)
    for i in sorted(range(4),key=lambda i:(-(q[i]%4),i))[:left]:v[i]+=1
    return tuple(v)

def _evolution_batch(seen,regional,total,lower,upper,*,coarse):
    # Select elite measured parents, crossover and bounded pair mutations.
    # Parent-derived score is only a proposal heuristic, not offspring DPS.
    elite=_ranked(seen,total,8)
    scores={v:seen[v]["dps_mean"]-.5*seen[v]["dps_sem"] for v in elite}
    pool={}
    def offer(v,score):
        if v not in seen and base.legacy.eligible(v,total,lower,upper):
            pool[v]=max(pool.get(v,-math.inf),score)
    fractions=(.12,.06,.03) if coarse else (.06,.03,.015,.0075)
    for i,a in enumerate(elite):
        for b in elite[i+1:]:
            for k in (1,2,3):
                v=_crossover(a,b,k)
                score=(k*scores[a]+(4-k)*scores[b])/4
                offer(v,score)
                for f in fractions[-2:]:
                    for p,_ in base._bounded_fraction_neighbors(v,max(1,round(total*f)),total,lower,upper,seen):offer(p,score)
        for f in fractions:
            for p,_ in base._bounded_fraction_neighbors(a,max(1,round(total*f)),total,lower,upper,seen):offer(p,scores[a])
    for v in regional:
        offer(v,min(scores.values()))
    # Reserve some novel alternatives rather than collapse to a single elite.
    chosen=list(regional[:4]);available=set(pool)-set(chosen)
    scale=max(1.,max(scores.values()))
    novelty={v:min(base._distance(v,p) for p in seen)/total for v in available}
    for i in range(12):
        if not available:
            p=base._unobserved_global_maximin(total,lower,upper,32,set(seen)|set(chosen))
            base.need(p is not None,"LAB136_EVOLUTION_POOL_EXHAUSTED");chosen.append(p);continue
        def utility(v):
            distance=min(base._distance(v,p)/total for p in chosen)
            return (pool[v]/scale+(.025 if i<8 else .12)*min(.25,novelty[v])
                    -.007*math.exp(-distance/.022),tuple(-k for k in v))
        p=max(available,key=utility);chosen.append(p);available.remove(p)
    return chosen

def plans(rows,*,method,total,lower,upper,scout_iterations=56,confirmation_iterations=320):
    base.need(method in METHODS,"LAB136_METHOD")
    kw=dict(total=total,lower=lower,upper=upper,scout_iterations=scout_iterations,confirmation_iterations=confirmation_iterations)
    if method=="cubic24":return previous.plans(rows,method=method,**kw)
    regional=previous.plans(rows,method="region24",**kw)
    n=len(rows)
    if n not in (24,40):return regional
    seen,ids=base._best_by_vector(rows,total,tuple(lower),tuple(upper))
    points=[base.legacy.key(r["target"]) for r in regional]
    fn=_gp_batch if method=="gp24" else _evolution_batch
    selected=fn(seen,points,total,tuple(lower),tuple(upper),coarse=n==24)
    base.need(len(selected)==len(set(selected))==16 and all(base.legacy.eligible(v,total,lower,upper)
              and (v,scout_iterations) not in ids for v in selected),"LAB136_BATCH_IDENTITY")
    return [{"index":n+i,"phase":"scout","target":base.legacy.to_target(v),
             "iterations":scout_iterations,"decision":method.upper()+("_COARSE" if n==24 else "_FINE")} for i,v in enumerate(selected)]
