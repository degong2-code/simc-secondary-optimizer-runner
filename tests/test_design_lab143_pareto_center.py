import unittest
import lab143_pareto_center_policy as p
class Pareto(unittest.TestCase):
    def test_pareto_front(self):
        # B=100: top two high scores close; isolated lower score
        # must be selected before a dominated nearby measured point.
        vs=[(50,50,0,0),(49,51,0,0),(0,0,50,50),(0,0,51,49),(40,60,0,0)]
        seen={v:{"dps_mean":s,"dps_sem":0.} for v,s in zip(vs,(100,99,90,80,95))}
        a=p.pareto_centers(seen,100,3)
        self.assertEqual(a,p.pareto_centers(dict(reversed(list(seen.items()))),100,3))
        self.assertEqual(a[0],vs[0])
        self.assertIn(vs[4],a)
        self.assertIn(vs[2],a)
    def test_both_paths(self):
        for method in ("cubic24","pareto24"):
            for B,lo,hi in [(3107,(0,0,0,165),(1864,)*4),(500,(80,20,10,15),(250,)*4)]:
                rows=[];sizes=[]
                kw=dict(method=method,total=B,lower=lo,upper=hi)
                while len(rows)<64:
                    plans=p.plans(rows,**kw)
                    self.assertEqual(plans,p.plans(rows,**kw));sizes.append(len(plans))
                    for x in plans:
                        v=p.base.legacy.key(x["target"])
                        self.assertEqual(x["index"],len(rows))
                        self.assertTrue(p.base.legacy.eligible(v,B,lo,hi))
                        self.assertFalse(any((r["target"],r["iterations"])==(x["target"],x["iterations"]) for r in rows))
                        rows.append(x|{"dps_mean":180000-sum((v[i]/B-(.1,.35,.3,.25)[i])**2 for i in range(4))*40000,"dps_sem":800. if x["iterations"]==56 else 340.})
                self.assertEqual(sizes,[24,16,16,8])
                self.assertEqual(sum(r["iterations"] for r in rows),5696)
                self.assertEqual(p.plans(rows,**kw),[])
