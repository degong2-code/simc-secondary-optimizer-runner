"""Pure transport and diagnostic checks, no network or CLI."""
import pathlib,sys,unittest,tempfile
sys.path[:0]=[str(pathlib.Path(__file__).resolve().parents[1]/p) for p in ("runner","integration_probes")]
import addon_b_talent_conversion_once as a
def trait(entry,tree,*,hero=0,node=None,kind=0,rank=1,grant=False):
    return dict(entry=entry,tree=tree,node=node or entry,max_rank=rank,type=kind,hero=hero,
                spec={63},grant={63} if grant else set())
class Conversion(unittest.TestCase):
    def setUp(self):
        self.idx={1:trait(1,1),2:trait(2,2,kind=2),3:trait(3,3,hero=39),
                  4:trait(4,4,hero=39,kind=3),5:trait(5,3,hero=39,grant=True),
                  6:trait(6,3,hero=41,grant=True),7:trait(7,2,node=2,kind=2),
                  8:trait(8,2,node=8,kind=1),9:trait(9,2,node=8,kind=1,rank=2)}
        self.pairs=[[1,1],[2,1],[3,1],[4,1],[5,1],[8,1],[9,2]]
        self.p=a.project(self.pairs,self.idx)
    def test_exact_projection(self):
        self.assertEqual(self.p["options"],{"class_talents":"1:1","spec_talents":"2:1/8:1/9:2","hero_talents":"3:1"})
        self.assertEqual(self.p["inactive_granted"],{6})
        self.assertIn("class_talents=1:1",a.profile(self.p,"ABC"))
        self.assertNotIn("class_talents",a.profile(self.p,"ABC",regenerate=False))
        self.assertIn("save_profiles=1",a.profile(self.p))
    def test_reject_conflict_and_wrong_hero(self):
        for extra in ([[7,1]],[[6,1]],[[1,1]],[[7,2]]):
            with self.assertRaises(ValueError): a.project(self.pairs+extra,self.idx)
    def test_manual_replay_trace(self):
        common="\n".join(f"adding x (node={i} entry={i} rank=1/1)" for i in (1,2,3))
        common+="\nactivating sub tree Sunfury (id=39)\ngranted free hero x (node=5 entry=5)\ngranted free hero x (node=6 entry=6)\n"
        manual=common.replace("(id=39)","(39)")+"adding spec tier (node=8 entry=8 rank=1/1)\nadding spec tier (node=8 entry=9 rank=2/2)"
        replay=common+"adding selection x (node=4 entry=4 rank=1/1)\nadding spec tier (node=8 entry=8 rank=0/1)"
        self.assertEqual(a.observed_trace(manual,self.idx,self.p,replay=False)["effective_pairs"],
                         a.observed_trace(replay,self.idx,self.p,replay=True,regenerated=True)["effective_pairs"])
        with self.assertRaisesRegex(ValueError,"TRACE_TIERED_REGENERATION_REQUIRED"):
            a.observed_trace(replay,self.idx,self.p,replay=True)
        with self.assertRaisesRegex(ValueError,"TRACE_TIERED_REGENERATION_REQUIRED"):
            a.observed_trace(replay.replace("rank=0/1","rank=2/1"),self.idx,self.p,replay=True,regenerated=True)
        with self.assertRaisesRegex(ValueError,"REGENERATION_OVERRIDE_NOT_IDEMPOTENT"):
            a.observed_trace(replay+"\nOverwriting talent x",self.idx,self.p,replay=True,regenerated=True)
        with self.assertRaisesRegex(ValueError,"TRACE_HERO_MISMATCH"):
            a.observed_trace(replay.replace("id=39","id=41"),self.idx,self.p,replay=True,regenerated=True)
        with self.assertRaisesRegex(ValueError,"TRACE_EFFECTIVE_DIFF"):
            a.observed_trace(replay.replace("adding selection x (node=4 entry=4 rank=1/1)",""),self.idx,self.p,replay=True,regenerated=True)
    def test_saved_profile_decoding_actual_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp)
            (d/"input.simc").write_text(a.profile(self.p),encoding="utf-8")
            (d/"generated.simc").write_text("talents=ABC\n",encoding="utf-8-sig")
            common="\n".join(f"adding x (node={i} entry={i} rank=1/1)" for i in (1,2,3))
            common+="\nactivating sub tree Sunfury (39)\ngranted free hero x (node=5 entry=5)\ngranted free hero x (node=6 entry=6)\n"
            common+="adding spec tier (node=8 entry=8 rank=1/1)\nadding spec tier (node=8 entry=9 rank=2/2)"
            (d/"stdout.log").write_text(common,encoding="utf-8")
            (d/"stderr.log").write_bytes(b"")
            self.assertEqual(a.read_init(d,self.p,self.idx)[0],"ABC")
if __name__=="__main__": unittest.main()
