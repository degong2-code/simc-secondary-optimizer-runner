"""Offline Lab184 tests. Archived Native data used only as option evidence
and historical feasibility/replay, NEVER as new scores for changed allocations.
Synthetic scores are explicitly synthetic and only exercise planner wiring.
"""
import argparse
import hashlib
import itertools
import json
import pathlib
import random
import time
import unittest
from lab184_joint_static_domain import Domain,Option,ZERO,plus
import lab135_method_policy as planner
import v290_multiscale_adaptive_policy as base

KEYS=("crit_rating","haste_rating","mastery_rating","versatility_rating")
def vector(d):
    return tuple(int(d.get(k,0)) for k in KEYS)

def opt(owner,token,v):
    return Option(owner,token,v,"synthetic")
def domain(T,choices,*,F=0,craft=None,oil=ZERO,fixed=None,lower=ZERO,upper=None):
    return Domain(total_T=T,oil=oil,flask_total=F,craft_totals=craft or {},
                  fixed=fixed or {},lower=lower,upper=upper or (T,)*4,
                  allowed=choices,scope="synthetic test")

class Checks(unittest.TestCase):
    def test_union_hole(self):
        d=domain(6,[(opt("flask","c",(4,0,0,0)),),
                    (opt("flask","h",(0,4,0,0)),)],F=4)
        self.assertEqual(d.envelope,ZERO)
        self.assertFalse(d.feasible((3,3,0,0)))
        self.assertTrue(d.feasible((4,2,0,0)))
        with self.assertRaisesRegex(ValueError,"OUTSIDE_JOINT"):
            d.allocate((3,3,0,0))

    def test_joint_not_greedy(self):
        c=opt("flask","c",(2,0,0,0));h=opt("flask","h",(0,2,0,0))
        w=opt("waist","c",(2,0,0,0))
        d=domain(4,[(c,w),(h,w)],F=2,craft={"waist":2})
        self.assertEqual(d.allocate((2,2,0,0))["flask"],(0,2,0,0))
        self.assertFalse(domain(4,[(c,w)],F=2,craft={"waist":2}).feasible((2,2,0,0)))

    def test_owner_total_and_token_conflict(self):
        f=opt("flask","c",(2,0,0,0))
        w=opt("waist","c",(2,0,0,0))
        with self.assertRaisesRegex(ValueError,"OWNER_OVERLAP"):
            domain(10,[(f,w)],F=2,craft={"waist":2},fixed={"waist":(2,0,0,0)})
        with self.assertRaisesRegex(ValueError,"UNEQUAL_OPTION_TOTAL"):
            domain(10,[(f,w)],F=3,craft={"waist":2})
        with self.assertRaisesRegex(ValueError,"AMBIGUOUS_OPTION_TOKEN"):
            domain(10,[(f,),(opt("flask","c",(0,2,0,0)),)],F=2)

    def test_oil_and_manual_budget(self):
        f=opt("flask","disabled",ZERO)
        w=opt("waist","pair",(1,2,0,0))
        kw=dict(craft={"waist":3},oil=(1,1,0,0),fixed={"L":(0,0,1,0),"E":(0,0,0,1)})
        d=domain(9,[(f,w)],**kw)
        a=d.allocate((1,3,1,2))
        self.assertEqual(a["final"],(2,4,1,2))
        self.assertEqual(sum(a["final"]),9)
        self.assertEqual(a["residual"],(0,1,0,1))
        with self.assertRaisesRegex(ValueError,"NO_FEASIBLE"):
            domain(6,[(f,w)],**kw)
        with self.assertRaisesRegex(ValueError,"MANUAL_T_BELOW_O"):
            domain(1,[(f,w)],**kw)

    def test_identity_and_ties(self):
        a=opt("flask","a",(2,0,0,0));b=opt("flask","b",(0,2,0,0))
        d=domain(6,[(a,),(b,)],F=2)
        e=domain(6,[(b,),(a,),(b,)],F=2)
        self.assertEqual(d.identity,e.identity)
        self.assertEqual(d.allocate((3,3,0,0)),e.allocate((3,3,0,0)))
        self.assertNotEqual(d.identity,domain(6,[(a,)],F=2).identity)
        self.assertNotEqual(d.allocate((3,3,0,0))["allocation_sha256"],
                            d.allocate((4,2,0,0))["allocation_sha256"])

    def test_dominance_and_caps(self):
        a=opt("flask","a",(2,0,0,0));b=opt("flask","b",(0,2,0,0))
        d=domain(8,[(a,),(b,)],F=2,lower=(2,0,0,0),upper=(5,5,5,5))
        self.assertEqual(d.regions,((2,0,0,0),))
        self.assertEqual(len(d._choices),2)
        self.assertFalse(d.feasible((6,2,0,0)))

    def test_exact_oracle(self):
        rng=random.Random(184)
        count=0
        for _ in range(35):
            T=rng.randint(4,11)
            f=[opt("flask",str(i),tuple(2 if j==i else 0 for j in range(4))) for i in range(4)]
            w=[opt("waist",str(i),tuple(1 if j in p else 0 for j in range(4)))
               for i,p in enumerate(itertools.combinations(range(4),2))]
            pairs=rng.sample(list(itertools.product(f,w)),rng.randint(1,24))
            fixed=(0,0,0,1)
            lower=(rng.randrange(3),0,0,0);upper=(T,T,T,T)
            targets=[(a,b,c,T-a-b-c) for a in range(T+1)
                     for b in range(T-a+1) for c in range(T-a-b+1)]
            def oracle(v):
                return all(x>=y for x,y in zip(v,lower)) and any(
                    all(x>=p+q+r for x,p,q,r in zip(v,fixed,a.rating,b.rating))
                    for a,b in pairs)
            if not any(map(oracle,targets)):
                with self.assertRaisesRegex(ValueError,"NO_FEASIBLE"):
                    domain(T,pairs,F=2,craft={"waist":2},fixed={"L":fixed},lower=lower,upper=upper)
                continue
            d=domain(T,pairs,F=2,craft={"waist":2},fixed={"L":fixed},lower=lower,upper=upper)
            for v in targets:
                self.assertEqual(d.feasible(v),oracle(v));count+=1
                if oracle(v):
                    self.assertTrue(all(x>=0 for x in d.allocate(v)["residual"]))
        print("ORACLE_TARGETS",count,flush=True)

    def test_small_domain_stop(self):
        d=domain(4,[(opt("flask","one",(4,0,0,0)),)],F=4)
        with self.assertRaisesRegex(ValueError,"POOL_TOO_SMALL"):
            planner.plans([],method="cubic24",total=4,lower=ZERO,upper=(4,)*4,domain=d)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def archive_fixture(lab,prior):
    # Extracted Actions artifacts; pins checked independently before use.
    receipt=lab/"receipt.json"
    if sha(receipt)!="a063bd01893b6554f82bf5aa0461bf1c01f546615281ac31ded5ea02c28a6337":
        raise ValueError("LAB182_RECEIPT_SHA")
    doc=json.loads(receipt.read_bytes())
    rows=doc["waves"][0]["rows"]
    options={};allowed=[]
    for row in rows:
        slot=row["slot"];raw=lab/"serial"/("case_%03d.json"%slot)
        assert sha(raw)==row["raw_sha256"]
        actor=json.loads(raw.read_bytes())["sim"]["players"][0]
        assert actor["flask"]==row["flask_observed"]
        combo=[]
        entries=[("flask",actor["flask"],vector(row["declared_F"]))]
        for owner in ("waist","wrists"):
            g=actor["gear"][owner]
            assert g==row[owner+"_observed"]
            entries.append((owner,g["encoded_item"],vector(g)))
        for owner,token,v in entries:
            key=(owner,token)
            if key not in options:
                options[key]=Option(owner,token,v,"Lab182 raw "+row["raw_sha256"])
            assert options[key].rating==v
            combo.append(options[key])
        allowed.append(tuple(combo))
    old=prior/"receipt.json"
    assert sha(old)=="cb1405bc931271e80f7d0cc7ef3d0129dbbfedb69f199e4650f8cd72daa8a3a6"
    olddoc=json.loads(old.read_bytes())
    hist=olddoc["arms"]["cubic24"]["rows"]
    assert len(hist)==64
    for row in hist:
        assert sha(prior/row["raw_path"].replace("\\","/"))==row["native_sha256"]
    # Historical scope explicitly omitted L/E; old bound is just F(V165).
    assert olddoc["bounds"]["lower"]==[0,0,0,165]
    T=olddoc["bounds"]["B"];upper=tuple(olddoc["bounds"]["upper"])
    def make(combos):
        return Domain(total_T=T,oil=ZERO,flask_total=165,craft_totals={"waist":150,"wrists":114},
                      fixed={},lower=ZERO,upper=upper,allowed=combos,
                      scope="Lab182 observed input variants only; recipe legality unproven")
    modes={"fixed_both":make(allowed[:1]),"auto_flask":make(allowed[:2]),
           "auto_waist":make([allowed[0],allowed[2]]),"auto_both":make(allowed)}
    counts={k:sum(d.feasible(vector(r["target"])) for r in hist) for k,d in modes.items()}
    assert counts==dict.fromkeys(modes,55),counts
    # Verify legacy no-domain planner still reproduces all historical proposals.
    for n in (0,24,40,56):
        got=planner.plans(hist[:n],method="cubic24",total=T,lower=(0,0,0,165),upper=upper)
        want=hist[n:n+len(got)]
        assert all((p["target"],p["iterations"],p["decision"])==(r["target"],r["iterations"],r["decision"])
                   for p,r in zip(got,want)), "LEGACY_HISTORICAL_REPLAY"
    return modes["auto_both"],counts

def synthetic_waves(d):
    rows=[];counts=[];allocations=[];begin=time.perf_counter()
    for _ in range(4):
        wave=planner.plans(rows,method="cubic24",total=d.total,lower=d.lower,upper=d.upper,domain=d)
        counts.append(len(wave))
        for p in wave:
            v=vector(p["target"])
            assert d.feasible(v)
            a=d.allocate(v)
            assert a==d.allocate(v)
            assert sum(a["final"])==d.total_T
            allocations.append(a)
            # Explicit invented smooth score, not a Native surrogate or quality claim.
            score=100000-sum((x-d.total/4)**2 for x in v)/50
            rows.append(dict(p,dps_mean=score,dps_sem=100))
    assert counts==[24,16,16,8]
    assert len({vector(r["target"]) for r in rows[:56]})==56
    assert sum(r["iterations"] for r in rows)==5696
    assert all(a["allocation_sha256"]==d.allocate(vector(r["target"]))["allocation_sha256"]
               for a,r in zip(allocations,rows))
    assert all(vector(r["target"]) in {vector(x["target"]) for x in rows[:56]} for r in rows[56:])
    return {"waves":counts,"requested_if_native":5696,"invalid_proposals":0,
            "seconds":time.perf_counter()-begin,"geometry":d._geometry_stats}

def main():
    p=argparse.ArgumentParser()
    for name in ("lab","prior","out"):
        p.add_argument("--"+name,type=pathlib.Path,required=True)
    args=p.parse_args()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Checks)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful(): raise SystemExit(1)
    d,counts=archive_fixture(args.lab,args.prior)
    actual=synthetic_waves(d)
    f=[opt("flask",str(i),tuple(165 if j==i else 0 for j in range(4))) for i in range(4)]
    def pairs(owner,n):
        return [opt(owner,str(p),tuple(n if j in p else 0 for j in range(4)))
                for p in itertools.combinations(range(4),2)]
    stress=domain(3107,list(itertools.product(f,pairs("waist",75),pairs("wrists",57))),
                  F=165,craft={"waist":150,"wrists":114},upper=(1864,)*4)
    simulated=synthetic_waves(stress)
    report={"status":"PASS_OFFLINE_ONLY","unit_tests":result.testsRun,
            "archived_candidate_feasibility":counts,"historical_raw_hashes":64,
            "legacy_proposal_replay":64,"observed_variant_combinations":4,
            "observed_variant_domain_regions":len(d.regions),
            "observed_variant_geometry_synthetic_scores":actual,
            "hypothetical_144_combo_regions":len(stress.regions),
            "hypothetical_geometry_synthetic_scores":simulated,
            "new_native":0,"product_change":False,"recipe_legality_proven":False}
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/"receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report),flush=True)

if __name__=="__main__":
    main()
