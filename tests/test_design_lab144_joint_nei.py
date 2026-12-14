import unittest
import numpy as np
import lab144_joint_nei_policy as p
class Joint(unittest.TestCase):
    def test_joint_marginal_and_redundancy(self):
        # Two identical candidates and one complementary one.
        draws=np.array([[0.,0.,0.,0.],[3.,3.,0.,0.],[3.,3.,0.,0.],[0.,0.,2.,2.]])
        ids,gains=p._joint_select(draws,1,[],2)
        self.assertEqual(ids,[0,2]);self.assertEqual(gains,[1.5,1.])
    def test_wave_contract(self):
        for method in ("gp24","nei24"):
            B,lo,hi=3107,(0,0,0,165),(1864,)*4
            rows=[];sizes=[]
            kw=dict(method=method,total=B,lower=lo,upper=hi)
            while len(rows)<64:
                plans=p.plans(rows,**kw);self.assertEqual(plans,p.plans(rows,**kw))
                sizes.append(len(plans))
                for x in plans:
                    v=p.base.legacy.key(x["target"])
                    self.assertTrue(p.base.legacy.eligible(v,B,lo,hi))
                    self.assertEqual(x["index"],len(rows))
                    self.assertFalse(any((r["target"],r["iterations"])==(x["target"],x["iterations"]) for r in rows))
                    rows.append(x|{"dps_mean":180000-sum((v[i]/B-(.1,.35,.3,.25)[i])**2 for i in range(4))*40000,"dps_sem":800. if x["iterations"]==56 else 340.})
            self.assertEqual(sizes,[24,16,16,8]);self.assertEqual(sum(r["iterations"] for r in rows),5696)
            self.assertEqual(p.plans(rows,**kw),[])
