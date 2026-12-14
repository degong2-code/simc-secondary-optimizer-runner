import unittest
import lab135_method_policy as old
import lab149_continuation_policy as p
class Continuation(unittest.TestCase):
    def test_extension(self):
        for B,lo,hi in [(2000,(0,)*4,(1200,)*4),(5000,(0,)*4,(3000,)*4),(3107,(0,0,0,165),(1864,)*4)]:
            rows=[];sizes=[]
            def add(plans):
                for x in plans:
                    v=p.base.legacy.key(x["target"])
                    self.assertEqual(x["index"],len(rows))
                    self.assertTrue(p.base.legacy.eligible(v,B,lo,hi))
                    self.assertFalse(any((r["target"],r["iterations"])==(x["target"],x["iterations"]) for r in rows))
                    rows.append(x|{"dps_mean":180000-sum((v[i]/B-(.1,.35,.3,.25)[i])**2 for i in range(4))*40000,"dps_sem":800. if x["iterations"]==56 else 340.})
            while len(rows)<64:add(old.plans(rows,method="cubic24",total=B,lower=lo,upper=hi))
            prefix=[dict(r) for r in rows]
            while len(rows)<128:
                plans=p.plans(rows,total=B,lower=lo,upper=hi)
                self.assertEqual(plans,p.plans(rows,total=B,lower=lo,upper=hi))
                sizes.append(len(plans));add(plans)
            self.assertEqual(rows[:64],prefix)
            self.assertEqual(sizes,[16,16,24,8])
            self.assertEqual(sum(r["iterations"] for r in rows),11392)
            self.assertEqual(sum(r["iterations"]==320 for r in rows),16)
            self.assertEqual(p.plans(rows,total=B,lower=lo,upper=hi),[])
