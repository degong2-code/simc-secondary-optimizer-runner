"""Lab184 research-only joint static allocation and union-of-simplexes geometry.
No item discovery/admission, no SimC execution, no production or cache writes.
All option tokens/vectors/evidence and allowed joint combinations are supplied
by the caller. Observed SimC variants are not necessarily legal game recipes.
"""
from dataclasses import dataclass
from itertools import permutations
import hashlib
import json
import math

ZERO = (0, 0, 0, 0)
SCHEMA = "lab184_joint_static_research_v1"

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def vec(v):
    require(isinstance(v, (tuple, list)) and len(v)==4
            and all(type(x) is int and x>=0 for x in v), "INVALID_CHMV_VECTOR")
    return tuple(v)

def plus(*vs):
    return tuple(sum(v[i] for v in vs) for i in range(4))

def within(v, lo, hi):
    return all(a<=x<=b for x,a,b in zip(v,lo,hi))

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()

@dataclass(frozen=True)
class Option:
    owner: str
    token: str
    rating: tuple
    evidence: str

    def __post_init__(self):
        require(all(type(x) is str and x.strip() and "\n" not in x and "\r" not in x
                    for x in (self.owner,self.token,self.evidence)), "OPTION_IDENTITY_REQUIRED")
        object.__setattr__(self,"rating",vec(self.rating))

    def key(self):
        return (self.owner,self.token,self.rating,self.evidence)

class Domain:
    """B-space, not final-T space. Bounds are existing base bounds *without*
    any obsolete selected flask floor. Caller owns G/J/F/O and disjoint L/E
    evidence; this module never infers a season or registers a token.
    allowed: explicit list of tuples of Option (one per declared owner).
    Require actual variant compatibility before supplying combinations.
    """
    def __init__(self, *, total_T, oil, flask_total, craft_totals, fixed,
                 lower, upper, allowed, scope):
        self.oil=vec(oil)
        require(type(total_T) is int and total_T>=sum(self.oil),
                "MANUAL_T_BELOW_O")
        self.total=total_T-sum(self.oil)
        self.total_T=total_T
        self.lower,self.upper=vec(lower),vec(upper)
        require(sum(self.lower)<=self.total<=sum(self.upper)
                and all(l<=u for l,u in zip(self.lower,self.upper)),
                "BASE_BOUNDS_INFEASIBLE")
        require(type(scope) is str and scope.strip(),"SOURCE_SCOPE_REQUIRED")
        require(type(flask_total) is int and flask_total>=0,"F_TOTAL_INVALID")
        require(type(craft_totals) is dict and "flask" not in craft_totals
                and all(type(k) is str and k.strip() and type(v) is int and v>=0
                        for k,v in craft_totals.items()),"CRAFT_TOTALS_INVALID")
        totals={"flask":flask_total,**craft_totals}
        require(type(fixed) is dict and all(type(k) is str and k.strip() for k in fixed)
                and not (set(fixed)&set(totals)), "FIXED_AND_CHOICE_OWNER_OVERLAP")
        fixed={k:vec(v) for k,v in fixed.items()}
        self.fixed=plus(*fixed.values())
        choices={}
        supplied=set()
        floors={}
        seen_token={}
        require(isinstance(allowed,(tuple,list)) and allowed,"NO_ALLOWED_JOINT_OPTIONS")
        for raw in allowed:
            require(isinstance(raw,(list,tuple)) and all(isinstance(x,Option) for x in raw),
                    "INVALID_JOINT_OPTION")
            opts=tuple(sorted(raw,key=Option.key))
            require(len(opts)==len(totals) and {x.owner for x in opts}==set(totals),
                    "JOINT_OWNER_MISMATCH")
            for x in opts:
                require(sum(x.rating)==totals[x.owner],"UNEQUAL_OPTION_TOTAL:"+x.owner)
                key=(x.owner,x.token)
                require(key not in seen_token or seen_token[key]==x.key(),"AMBIGUOUS_OPTION_TOKEN")
                seen_token[key]=x.key()
            key=tuple(x.key() for x in opts)
            supplied.add(key)
            physical=plus(self.fixed,*(x.rating for x in opts))
            floor=tuple(max(x,y) for x,y in zip(physical,self.lower))
            if sum(floor)>self.total or not within(floor,ZERO,self.upper):
                continue
            choices[key]=(opts,physical,floor)
            floors.setdefault(floor,[]).append(key)
        require(bool(choices),"NO_FEASIBLE_JOINT_OPTIONS_AT_B")
        # Drop dominated regions from geometry only, not from witness choices.
        all_floors=sorted(floors)
        self.regions=tuple(f for f in all_floors if not any(
            g!=f and all(a<=b for a,b in zip(g,f)) for g in all_floors))
        self.envelope=tuple(min(f[i] for f in self.regions) for i in range(4))
        self._choices=tuple(choices[k] for k in sorted(choices))
        self.identity=digest({"schema":SCHEMA,"scope":scope,"T":total_T,"O":self.oil,
            "lower":self.lower,"upper":self.upper,"totals":totals,"fixed":fixed,
            "allowed":sorted(supplied)})
        self._pools={}
        self._geometry_stats={"global_pool_builds":0,"global_pool_points":0}

    def feasible(self, target):
        return (len(target)==4 and all(type(x) is int and x>=0 for x in target)
                and sum(target)==self.total and within(target,self.lower,self.upper)
                and any(within(target,f,self.upper) for f in self.regions))

    def allocate(self, target):
        target=vec(target)
        require(self.feasible(target),"TARGET_OUTSIDE_JOINT_DOMAIN")
        # Deterministic tie-break on full owner/token/vector/evidence identity.
        # Same target with different iterations uses the same witness.
        opts,physical,_=next(c for c in self._choices if within(target,c[2],self.upper))
        residual=tuple(x-y for x,y in zip(target,physical))
        f=next(x.rating for x in opts if x.owner=="flask")
        final=plus(target,self.oil)
        # NOT a new injector. The existing oil-inclusive injection still owns
        # external offsets and uses c_final-F, not residual or craft subtraction.
        result={"schema":SCHEMA,"domain_sha256":self.identity,"base":target,
                "final":final,"flask":f,"residual":residual,
                "options":[{"owner":o.owner,"token":o.token,"rating":o.rating,
                            "evidence":o.evidence} for o in opts]}
        result["allocation_sha256"]=digest(result)
        return result

    def validate_geometry(self,total,lower,upper):
        require((total,tuple(lower),tuple(upper))==(self.total,self.lower,self.upper),
                "PLANNER_DOMAIN_MISMATCH")

    def global_pool(self, base, count):
        """Reuse existing bounded simplex generator. Filter envelope points
        *before* scoring. Add center/vertices from each actual feasible region;
        sparse unions get modest additional region samples. No all-rating grid.
        All returned points have witnesses; no silently projected Native target.
        """
        if count not in self._pools:
            pool={v for v in base._global_pool(self.total,self.envelope,self.upper,count)
                  if self.feasible(v)}
            remaining=self.total
            for floor in self.regions:
                pool.add(base._apportion(self.total,floor,self.upper,(1,1,1,1)))
                for order in permutations(range(4)):
                    v=list(floor); rest=remaining-sum(floor)
                    for i in order:
                        n=min(rest,self.upper[i]-v[i]);v[i]+=n;rest-=n
                    pool.add(tuple(v))
            # At least a modest sampling attempt for narrow regions; bounded
            # per-region work, not an exhaustive lattice or new Native budget.
            if len(pool)<count:
                per=max(8,min(512,math.ceil(count/len(self.regions))))
                for floor in self.regions:
                    pool.update(base._global_pool(self.total,floor,self.upper,per))
            require(all(self.feasible(v) for v in pool),"POOL_DOMAIN_DRIFT")
            self._pools[count]=tuple(sorted(pool))
            self._geometry_stats["global_pool_builds"]+=1
            self._geometry_stats["global_pool_points"]+=len(pool)
        return self._pools[count]

    def balanced(self,base):
        candidate=base._apportion(self.total,self.envelope,self.upper,(1,1,1,1))
        if self.feasible(candidate):
            return candidate
        return min((base._apportion(self.total,f,self.upper,(1,1,1,1))
                    for f in self.regions),key=lambda v:(base._distance(v,candidate),v))

    def neighbors(self,base,anchor,step,observed):
        require(self.feasible(anchor),"NEIGHBOR_ANCHOR_OUTSIDE_DOMAIN")
        emitted={}
        for floor in self.regions:
            if within(anchor,floor,self.upper):
                for v,n in base._bounded_fraction_neighbors(anchor,step,self.total,
                                                           floor,self.upper,observed):
                    emitted[v]=n
        return tuple(sorted(emitted.items()))

    def maximin(self,base,desired,observed):
        pool=(v for v in self.global_pool(base,min(256,max(32,desired*3))) if v not in observed)
        return max(pool,key=lambda v:(min(base._distance(v,x) for x in observed),
                                     tuple(-k for k in v)),default=None)
