"""Lab153 reuses Lab125 explicit report options, offline; no Native or environment rebuild."""
import copy, hashlib, json, pathlib, tempfile, unittest
from tests.test_v098_target_user_scenario_bootstrap import case
from tests.test_v061_scenario_contract import mage
import v061_scenario_contract as scenario
import v098_target_user_scenario_bootstrap as boot
import v106_user_session_controller as ux
import v063_numeric_injection as numeric

PAIRS=({"report_details":False,"collect_action_sequence":False},
       {"report_details":True,"collect_action_sequence":False},
       {"report_details":True,"collect_action_sequence":True})
BAD=(None,{},{"report_details":False,"collect_action_sequence":True},
     {"report_details":1,"collect_action_sequence":False},
     {"report_details":True,"collect_action_sequence":False,"extra":True})

class ReportOptions(unittest.TestCase):
    def test_contract_and_session_identity(self):
        controls=ux.standard_controls()
        old=ux.user_scenario(controls)
        self.assertNotIn("report_options",old["combat"])
        digests=set()
        with tempfile.TemporaryDirectory() as td:
            binary=pathlib.Path(td)/"dummy"
            binary.write_bytes(b"NO_NATIVE")
            keys={ux.session_key(old,binary,"7bc1071")[0]}
            for pair in PAIRS:
                user=ux.user_scenario({**controls,"report_options":pair})
                self.assertEqual(user["combat"]["report_options"],pair)
                keys.add(ux.session_key(user,binary,"7bc1071")[0])
                doc=mage();doc["combat"]["report_options"]=pair
                out=scenario.normalize(doc)
                self.assertEqual(out["scenario"]["combat"]["report_options"],pair)
                digests.add(out["scenario_digest"])
                self.assertEqual(out["budget"],scenario.normalize(mage())["budget"])
            self.assertEqual(len(keys),4)
            self.assertEqual(len(digests),3)
        for bad in BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(ux.SessionBlocked):
                    ux.user_scenario({**controls,"report_options":bad})
                doc=mage();doc["combat"]["report_options"]=bad
                with self.assertRaises(scenario.ScenarioInvalid):
                    scenario.normalize(doc)

    def test_actual_builder_preserves_replay_and_budget(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            binary=root/"dummy";binary.write_bytes(b"NO_NATIVE")
            user=case("frost")
            legacy=root/"legacy"
            old=boot.build(user,legacy,binary,"7bc1071")
            previous=(legacy/"profile.simc").read_bytes()
            previous_cfg=(legacy/"scenario.json").read_bytes()
            digests={numeric.input_parts(previous.decode(),allow_missing_json2_template=True)["stable_sha256"]}
            for i,pair in enumerate(PAIRS):
                fresh=copy.deepcopy(user)
                fresh["combat"]["report_options"]=pair
                folder=root/str(i)
                result=boot.build(fresh,folder,binary,"7bc1071")
                profile=(folder/"profile.simc").read_bytes()
                cfg=json.loads((folder/"scenario.json").read_bytes())
                self.assertEqual(cfg["combat"]["report_options"],pair)
                for k,v in pair.items():
                    self.assertEqual([l for l in profile.decode().splitlines() if l.startswith(k+"=")],
                                     [k+"="+str(int(v))])
                self.assertEqual(cfg["source"]["profile_sha256"],hashlib.sha256(profile).hexdigest())
                self.assertEqual(result["plan"]["base_B"],old["plan"]["base_B"])
                self.assertEqual(result["plan"]["final_T"],old["plan"]["final_T"])
                digests.add(numeric.input_parts(profile.decode(),allow_missing_json2_template=True)["stable_sha256"])
                boot.build(fresh,folder,binary,"7bc1071")
                self.assertEqual((folder/"profile.simc").read_bytes(),profile)
            self.assertEqual(len(digests),4)
            boot.build(user,legacy,binary,"7bc1071")
            self.assertEqual((legacy/"profile.simc").read_bytes(),previous)
            self.assertEqual((legacy/"scenario.json").read_bytes(),previous_cfg)

    def test_replace_and_duplicate_rejection(self):
        cfg={"combat":{},"source":{}}
        old="mage=example\nreport_details=1\ncollect_action_sequence=1\n"
        profile=boot.apply_runtime_report_options(old,cfg,PAIRS[0])
        self.assertEqual(profile,"mage=example\nreport_details=0\ncollect_action_sequence=0\n")
        self.assertEqual(boot.apply_runtime_report_options(profile,cfg,PAIRS[0]),profile)
        with self.assertRaises(boot.UserScenarioBlocked):
            boot.apply_runtime_report_options(old+"report_details=0\n",cfg,PAIRS[0])

    def test_explicit_group_mode_has_distinct_user_identity_and_no_budget_change(self):
        controls=ux.standard_controls()
        lean=ux.user_scenario({**controls,"report_options":PAIRS[0]})
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            binary=root/"dummy";binary.write_bytes(b"NO_NATIVE")
            identities={ux.session_key(lean,binary,"7bc1071")[0]}
            for size in (2,14,64):
                user=ux.user_scenario({**controls,"report_options":PAIRS[0],
                                       "research_profileset_group_size":size})
                identities.add(ux.session_key(user,binary,"7bc1071")[0])
                self.assertEqual(user["combat"]["research_profileset_group_size"],size)
            self.assertEqual(len(identities),4)
            grouped=copy.deepcopy(lean)
            grouped["combat"]["research_profileset_group_size"]=64
            normal=boot.build(lean,root/"ordinary",binary,"7bc1071")
            experimental=boot.build(grouped,root/"grouped",binary,"7bc1071")
            self.assertEqual(normal["plan"]["base_B"],experimental["plan"]["base_B"])
            self.assertEqual(normal["plan"]["final_T"],experimental["plan"]["final_T"])
            self.assertEqual((root/"ordinary/profile.simc").read_bytes(),
                             (root/"grouped/profile.simc").read_bytes())
            typed=json.loads((root/"grouped/scenario.json").read_bytes())
            self.assertNotIn("research_profileset_group_size",typed["combat"])
        for size in (True,1,65,None,"64"):
            with self.assertRaises(ux.SessionBlocked):
                ux.user_scenario({**controls,"report_options":PAIRS[0],
                                  "research_profileset_group_size":size})
        for pair in (None,*PAIRS[1:]):
            with self.assertRaises(ux.SessionBlocked):
                ux.user_scenario({**controls,"report_options":pair,
                                  "research_profileset_group_size":64})
