"""Lab128 research-only policy parity: deterministic synthetic observations.
No Native execution, no product journal writes, no claim of DPS quality.
Original exact pre-refactor policy loaded from pinned Git parent.
"""
import copy, json, pathlib, random, subprocess, types, unittest
import v290_multiscale_adaptive_policy as policy

ROOT=pathlib.Path(__file__).resolve().parents[1]
BASE="c7e823d7d9cfa8e3552f434a2966bccabe2053d0"
raw=subprocess.check_output(["git","show",BASE+":runner/v290_multiscale_adaptive_policy.py"],cwd=ROOT)
old=types.ModuleType("lab128_original_v290")
exec(compile(raw,"original_v290.py","exec"),old.__dict__)

def cfg(B=3108,lower=(0,0,0,0),upper=None,cap=64,scout=56):
    return dict(total=B,lower=lower,upper=upper or (B,)*4,
                max_native_calls=cap,scout_iterations=scout,confirmation_iterations=320,max_iterations=320)
def result(action,k,mode):
    # Fictional outcomes ONLY in this test oracle; never passed by the prefix planner.
    v=list(action["target"].values())
    if mode==0:dps=100000+k*1000;sem=700
    elif mode==1:dps=200000-k*1100;sem=120
    elif mode==2:dps=100000+sum((i+1)*x for i,x in enumerate(v));sem=3000
    else:
        rng=random.Random(2407+k);dps=rng.uniform(70000,180000);sem=rng.uniform(100,9000)
    return {"target":dict(action["target"]),"iterations":action["iterations"],
            "dps_mean":dps,"dps_sem":sem}
def next_(mod,obs,cfg,used=None):
    return mod.next_plan(obs,native_calls_used=len(obs) if used is None else used,**cfg)
def prefix(obs,cfg,group=64,used=None,left=64,pending=False):
    return policy.independent_global_prefix(obs,**cfg,
        native_calls_used=len(obs) if used is None else used,max_group=group,
        invocation_calls_remaining=left,pending_exists=pending)
def history(c,n,mode=0):
    obs=[]
    for i in range(n):
        a=next_(old,obs,c)["next_request"]
        if a is None:break
        obs.append(result(a,i,mode))
    return obs

class IndependentPrefix(unittest.TestCase):
    def check_prefix(self,obs,c,group=64,used=None,left=64,pending=False):
        saved=copy.deepcopy(obs)
        p=prefix(obs,c,group,used,left,pending)
        self.assertEqual(obs,saved)
        self.assertEqual(p["observations_created"],0)
        self.assertIs(p["native_execution_authorized"],False)
        self.assertEqual(p["native_calls_reserved_if_executed"],len(p["actions"]))
        self.assertLessEqual(len(p["actions"]),min(group,left,c["max_native_calls"]-(len(obs) if used is None else used)))
        for mode in range(4):
            rows=copy.deepcopy(obs); attempts=len(obs) if used is None else used
            for plan in p["actions"]:
                expected=next_(old,rows,c,attempts)
                self.assertEqual(next_(policy,rows,c,attempts),expected)
                self.assertEqual(plan["decision"],expected["decision"])
                self.assertEqual(plan["next_request"],expected["next_request"])
                self.assertEqual(plan["index"],len(rows))
                self.assertEqual(plan["native_calls_used_before"],attempts)
                self.assertEqual(plan["next_request"]["phase"],"scout")
                rows.append(result(plan["next_request"],len(rows),mode))
                attempts+=1
            # Also compare the first post-prefix choice, including precision.
            self.assertEqual(next_(policy,rows,c,attempts),next_(old,rows,c,attempts))
        return p

    def test_initial_exact_14_and_group_sizes(self):
        c=cfg()
        full=self.check_prefix([],c)
        self.assertEqual(len(full["actions"]),14)
        self.assertEqual(full["stop_reason"],"POSSIBLE_PRECISION_DECISION")
        for group in (1,2,4,8,14,32,64):
            with self.subTest(group=group):
                p=self.check_prefix([],c,group)
                self.assertEqual(p["actions"],full["actions"][:group])

    def test_fixed_bounds_and_total_matrix(self):
        cases=[
            ("default_half_cap",cfg(3139,(0,0,0,165),(1569,1569,1569,1569))),
            ("fixed_L_E_F",cfg(3107,(200,65,350,165),(1553,1553,1553,1553))),
            ("one_locked_axis",cfg(3108,(700,0,0,165),(700,1554,1554,1554))),
            ("manual_small_T",cfg(500,(10,20,30,100),(250,250,250,250))),
            ("manual_large_T",cfg(9000,(200,0,50,165),(4500,4500,4500,4500))),
            ("two_free_points",cfg(3108,(775,775,776,780),(777,777,778,782))),
            ("exact_single",cfg(3108,(736,736,736,900),(736,736,736,900))),
        ]
        report={}
        for name,c in cases:
            with self.subTest(name=name):
                p=self.check_prefix([],c)
                report[name]={"count":len(p["actions"]),"stop":p["stop_reason"]}
        self.assertEqual(report["exact_single"],{"count":1,"stop":"GLOBAL_POOL_EXHAUSTED"})
        self.assertLess(report["two_free_points"]["count"],14)
        print("LAB128_BOUNDS_MATRIX",json.dumps(report,sort_keys=True),flush=True)

    def test_resumed_checkpoints_and_precision(self):
        c=cfg()
        report={}
        for n in (0,1,2,4,8,12,13,14,15,16,17,23,24,32,48,63,64):
            with self.subTest(n=n):
                obs=history(c,n)
                p=self.check_prefix(obs,c)
                report[n]={"count":len(p["actions"]),"stop":p["stop_reason"]}
        self.assertEqual(report[13]["count"],1)
        self.assertEqual(report[14],{"count":0,"stop":"POSSIBLE_PRECISION_DECISION"})
        self.assertEqual(report[15]["count"],0)
        self.assertEqual(report[64],{"count":0,"stop":"TOTAL_BUDGET"})
        print("LAB128_RESUME_MATRIX",json.dumps(report,sort_keys=True),flush=True)

    def test_budgets_and_attempts(self):
        report={}
        for cap in (1,2,4,8,10,12,16,24,32,64,128,256):
            with self.subTest(cap=cap):
                p=self.check_prefix([],cfg(cap=cap))
                report[cap]={"count":len(p["actions"]),"stop":p["stop_reason"]}
        for left in (0,1,2,4,8):
            self.assertEqual(len(self.check_prefix([],cfg(),left=left)["actions"]),left)
        self.assertEqual(len(self.check_prefix([],cfg(),used=62)["actions"]),2)
        self.assertEqual(prefix([],cfg(),pending=True)["stop_reason"],"PENDING_REQUIRES_ORIGINAL_RECOVERY")
        print("LAB128_BUDGET_MATRIX",json.dumps(report,sort_keys=True),flush=True)

    def test_invalid_contract(self):
        c=cfg();obs=history(c,1)
        for invalid in (0,65,True,1.5):
            with self.assertRaises(policy.PolicyBlocked):prefix(obs,c,group=invalid)
        with self.assertRaises(policy.PolicyBlocked):prefix(obs,c,left=-1)
        with self.assertRaises(policy.PolicyBlocked):prefix(obs,c,pending=1)
        with self.assertRaises(policy.PolicyBlocked):prefix(obs+obs,c)
        bad=copy.deepcopy(obs);bad[0]["dps_sem"]=float("nan")
        with self.assertRaises(policy.PolicyBlocked):prefix(bad,c)

    def test_full_sequential_policy_unchanged(self):
        for c in (cfg(),cfg(cap=12),cfg(3108,(500,0,100,165),(1554,)*4),cfg(cap=128)):
            for mode in (0,2,3):
                obs=[]
                for k in range(c["max_native_calls"]+1):
                    expected=next_(old,obs,c)
                    self.assertEqual(next_(policy,obs,c),expected)
                    action=expected["next_request"]
                    if action is None:break
                    obs.append(result(action,k,mode))
