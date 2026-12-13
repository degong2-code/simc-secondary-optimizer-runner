"""Pure research grouping regressions: no HTTP or SimC."""
import pathlib, sys, unittest
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/p) for p in ("runner","integration_probes")]
import addon_b_candidate_research as a

def trait(entry,tree,*,hero=0,node=None,kind=0):
    return dict(entry=entry,tree=tree,node=node or entry,max_rank=1,type=kind,hero=hero,spec={63},grant=set())

class CandidateResearch(unittest.TestCase):
    def setUp(self):
        self.idx={1:trait(1,1),2:trait(2,1),3:trait(3,2,kind=2),
                  4:trait(4,2,node=3,kind=2),5:trait(5,3,hero=39,kind=2),
                  6:trait(6,3,hero=39,node=5,kind=2),7:trait(7,4,hero=39,kind=3),
                  8:trait(8,3,hero=41),9:trait(9,4,hero=41,node=7,kind=3)}
        def b(count,*ids):return dict(count=count,talent_pairs=[[e,1] for e in sorted(ids)])
        self.builds=[b(8,1,3,5,7),b(5,2,3,5,7),b(4,1,3,6,7),b(3,1,4,5,7),b(1,1,4,8,9)]
    def test_groups_and_exact_proposals(self):
        r=a.analyze(self.builds,self.idx,max_candidates=2)
        self.assertEqual([g["observations"] for g in r["groups"]["joint"]],[13,4,3,1])
        self.assertEqual([g["observations"] for g in r["groups"]["spec"]],[17,4])
        self.assertEqual([c["row"] for c in r["joint_frequency_proposal"]["candidates"]],[1,3])
        self.assertEqual([c["row"] for c in r["distinct_specialization_proposal"]["candidates"]],[1,4])
        self.assertEqual(r["distinct_specialization_proposal"]["distinct_spec_group_observations"],21)
        self.assertEqual(r["distinct_specialization_proposal"]["exact_full_observations"],11)
        self.assertEqual(r["hero_alternatives"][0]["row"],5)
        self.assertFalse(r["final_selection_performed"])
    def test_order_stable_hold_and_conversion_binding(self):
        sid=a.sig_sha(a.signature(self.builds[2]["talent_pairs"]))
        one=a.sig_sha(a.signature(self.builds[0]["talent_pairs"]))
        opts=dict(held={sid:"EXPLICIT_EVIDENCE_HOLD"},converted={one:{"talents":"ABC"}},max_candidates=2)
        r=a.analyze(self.builds,self.idx,**opts)
        s=a.analyze(self.builds[::-1],self.idx,**opts)
        self.assertEqual(r["held_observations"],4)
        for k in ("joint_frequency_proposal","distinct_specialization_proposal"):
            self.assertEqual([c["id"] for c in r[k]["candidates"]],[c["id"] for c in s[k]["candidates"]])
            self.assertEqual(r[k]["conversion_reuse"],1)
        self.assertEqual(len(r["full_rows"]),5)
        self.assertEqual(sum(g["observations"] for g in r["groups"]["joint"]),21)
        self.assertNotIn(sid,[c["id"] for c in r["joint_frequency_proposal"]["candidates"]])
    def test_no_synthetic_or_duplicate_build(self):
        with self.assertRaisesRegex(ValueError,"CANONICAL_DUPLICATE_BUILD"):
            a.analyze(self.builds+[self.builds[0]],self.idx)
        r=a.analyze(self.builds[:1],self.idx)
        self.assertEqual(len(r["joint_frequency_proposal"]["candidates"]),1)
        self.assertEqual(len(r["distinct_specialization_proposal"]["candidates"]),1)
if __name__=="__main__": unittest.main()
