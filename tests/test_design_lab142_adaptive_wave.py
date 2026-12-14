import unittest
from unittest.mock import patch
import lab142_adaptive_wave_policy as p

class Adaptive(unittest.TestCase):
    def test_both_paths_and_same_work(self):
        for stable in (False,True):
            for B,lo,hi in [(3107,(0,0,0,165),(1864,)*4),(500,(80,20,10,15),(250,)*4)]:
                rows=[];sizes=[];kw=dict(method="adaptive24",total=B,lower=lo,upper=hi)
                with patch.object(p,"stability",return_value={"stable":stable}):
                    while len(rows)<64:
                        plans=p.plans(rows,**kw)
                        self.assertEqual(plans,p.plans(rows,**kw))
                        sizes.append(len(plans))
                        for x in plans:
                            v=p.base.legacy.key(x["target"])
                            self.assertEqual(x["index"],len(rows))
                            self.assertTrue(p.base.legacy.eligible(v,B,lo,hi))
                            self.assertFalse(any((r["target"],r["iterations"])==(x["target"],x["iterations"]) for r in rows))
                            rows.append(x|{"dps_mean":180000-sum((v[i]/B-(.1,.35,.3,.25)[i])**2 for i in range(4))*40000,"dps_sem":800. if x["iterations"]==56 else 340.})
                    self.assertEqual(sizes,[24,8,24,8] if stable else [24,16,16,8])
                    self.assertEqual(sum(r["iterations"] for r in rows),5696)
                    self.assertEqual(p.plans(rows,**kw),[])
                d=p.stability(rows, B,lo,hi)
                self.assertEqual(d,p.stability(rows[:24],B,lo,hi))
                self.assertTrue(0<=d["top5_jaccard"]<=1)
