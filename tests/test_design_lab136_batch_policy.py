"""Pure geometry contract; synthetic DPS only, not empirical optimizer quality."""
import unittest
import lab136_batch_policy as p
class Methods(unittest.TestCase):
    def test_typed_bounds_and_deterministic_waves(self):
        for B,lo,hi in [(3107,(0,0,0,165),(1864,)*4),
                         (500,(80,20,10,15),(250,)*4),
                         (9000,(0,400,0,200),(4500,)*4)]:
            for method in p.METHODS:
                rows=[];sizes=[]
                while len(rows)<64:
                    kw=dict(method=method,total=B,lower=lo,upper=hi)
                    plans=p.plans(rows,**kw)
                    self.assertEqual(plans,p.plans(rows,**kw))
                    sizes.append(len(plans))
                    for x in plans:
                        v=p.base.legacy.key(x["target"])
                        self.assertTrue(p.base.legacy.eligible(v,B,lo,hi))
                        self.assertEqual(x["index"],len(rows))
                        self.assertFalse(any((r["target"],r["iterations"])==(x["target"],x["iterations"]) for r in rows))
                        rows.append(x|{"dps_mean":180000-sum((v[i]/B-(.1,.35,.3,.25)[i])**2 for i in range(4))*40000,"dps_sem":800. if x["iterations"]==56 else 340.})
                self.assertEqual(sizes,[24,16,16,8])
                self.assertEqual(sum(r["iterations"] for r in rows),5696)
                scouts={tuple(r["target"].values()) for r in rows[:56]}
                self.assertTrue(all(tuple(r["target"].values()) in scouts for r in rows[56:]))
                self.assertEqual(p.plans(rows,**kw),[])
    def test_narrow_pool_does_not_invent_candidate(self):
        with self.assertRaises(ValueError):
            p.plans([],method="gp24",total=100,lower=(25,25,25,25),upper=(25,25,25,25))
    def test_convex_and_gp_math(self):
        for k in (1,2,3):
            v=p._crossover((0,150,100,250),(100,50,200,150),k)
            self.assertEqual(sum(v),500)
            self.assertTrue(p.base.legacy.eligible(v,500,(0,0,0,0),(250,)*4))
        L=p._cholesky([[4.,2.],[2.,3.]])
        self.assertAlmostEqual(L[0][0],2.)
        self.assertAlmostEqual(L[1][0],1.)
        self.assertAlmostEqual(L[1][1]**2,2.)
        self.assertAlmostEqual(p._kernel((1,2,3,4),(1,2,3,4),10),1.)
