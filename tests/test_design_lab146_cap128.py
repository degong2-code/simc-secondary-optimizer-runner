import unittest
import lab146_cap128_policy as p
class Cap128(unittest.TestCase):
    def test_schedule(self):
        for B,lo,hi in [(2000,(0,)*4,(1200,)*4),(5000,(0,)*4,(3000,)*4)]:
            for method in ("cubic128","gp128"):
                rows=[];sizes=[]
                kw=dict(method=method,total=B,lower=lo,upper=hi)
                while len(rows)<128:
                    plans=p.plans(rows,**kw)
                    sizes.append(len(plans))
                    if len(rows) in (0,32,112):
                        self.assertEqual(plans,p.plans(rows,**kw))
                    for x in plans:
                        v=p.base.legacy.key(x["target"])
                        self.assertTrue(p.base.legacy.eligible(v,B,lo,hi))
                        self.assertEqual(x["index"],len(rows))
                        self.assertFalse(any((r["target"],r["iterations"])==(x["target"],x["iterations"]) for r in rows))
                        rows.append(x|{"dps_mean":180000-sum((v[i]/B-(.1,.35,.3,.25)[i])**2 for i in range(4))*40000,"dps_sem":800. if x["iterations"]==56 else 340.})
                self.assertEqual(sizes,[32,16,16,16,16,16,16])
                self.assertEqual(sum(r["iterations"] for r in rows),11392)
                self.assertEqual(sum(r["iterations"]==320 for r in rows),16)
                self.assertEqual(p.plans(rows,**kw),[])
