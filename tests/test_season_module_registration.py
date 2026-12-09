"""Review-bound generation and ordinary registry publication, no Native."""
import copy
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import season_module_registration as reg
import season_module_inputs as modules
from tests import test_season_source_research as fixtures
B, BUILD = fixtures.B, fixtures.BUILD


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.ResearchTests()
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        f=self.fx
        engine=f.blob('add_option( opt_new("future.flags", a) );\nadd_option( opt_new("future_mode", b) );')
        source=f.blob("independent actor reviewed semantics")
        # More profiles than one bounded investigator request can handle.
        rows={"engine":engine,"semantics":source}
        for i in range(7):
            rows["profile"+str(i)]=f.blob("mage=x\nfuture.flags=foo,bar="+str(i%6)+"\nfuture_mode=2/3:7\n")
        f.store(B,rows)
        self.review={"schema":reg.REVIEW_SCHEMA,"definition_id":"future_v1","module_key":"future",
            "label":"Future","game_build":BUILD,"simc_revision":B,
            "adapter":"EXACT_ACTOR_ASSIGNMENTS","off_state":"OMIT_ON_PRISTINE_PROFILE",
            "static_CHMV_policy":"NO_STATIC_DELTA_SOURCE_REVIEWED","actor_scope":"INDEPENDENT_DPS_ACTOR",
            "option_keys":["future.flags","future_mode"],"registration_paths":["engine"],
            "source_evidence":[{"path":p,"blob_sha":rows[p].split()[-1]} for p in ("engine","semantics")],
            "profile_sources":[{"id":"variant"+str(i),"label":"Observed "+str(i),
                "path":"profile"+str(i),"blob_sha":rows["profile"+str(i)].split()[-1]} for i in range(7)],
            "review_notes":"Synthetic reviewed semantics for test only."}

    def test_generate_register_reuse_and_no_value_copy(self):
        get=self.fx.opener()
        doc,receipt=reg.generate(self.fx.manager,self.review,actor_keys={"mage"},opener=get)
        self.assertEqual(receipt["profile_count"],7)
        self.assertEqual(receipt["variant_count"],6)
        self.assertEqual(get.call_count,7) # six unique profiles + shared engine
        self.assertEqual(receipt["unique_blob_attempts"],7)
        self.assertEqual(doc["variants"][3]["assignments"],
                         {"future.flags":"foo,bar=3","future_mode":"2/3:7"})
        self.assertEqual(doc["variants"][0]["id"],"variant0")
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            self.assertEqual(reg.register(doc,root=root)["status"],"REGISTERED")
            self.assertEqual(reg.register(doc,root=root)["status"],"ALREADY_REGISTERED")
            cat=modules.catalog(BUILD,B,root=root)["modules"]
            self.assertEqual(len(cat),1)
            choice={"definition_id":"future_v1","definition_sha256":cat[0]["definition_sha256"],
                    "variant_id":"variant3"}
            verified=modules.verify_scope(modules.resolve_choices([choice],root=root),BUILD,B,root=root)
            self.assertEqual(modules.apply_profile("mage=x\n",verified),
                             "mage=x\nfuture.flags=foo,bar=3\nfuture_mode=2/3:7\n")
            self.assertEqual(modules.apply_profile("mage=x\n",[]),"mage=x\n")
            changed=copy.deepcopy(doc)
            changed["label"]="Changed"
            with self.assertRaisesRegex(modules.ModuleBlocked,"VERSION_CONFLICT"):
                reg.register(changed,root=root)

    def test_oversized_definition_is_not_published(self):
        doc,_=reg.generate(self.fx.manager,self.review,actor_keys={"mage"},opener=self.fx.opener())
        example=doc["variants"][0]
        doc["variants"]=[{"id":"variant"+str(i),"label":"Observed",
            "source":example["source"],"assignments":{f"new_{j}":str(i)+("x"*4090)
                                                       for j in range(16)}}
                         for i in range(20)]
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            with self.assertRaisesRegex(modules.ModuleBlocked,"DEFINITION_SIZE"):
                reg.register(doc,root=root)
            self.assertEqual(list(root.iterdir()),[])

    def test_review_drift_and_unresolved_input_are_not_admitted(self):
        get=mock.Mock(side_effect=AssertionError("unexpected fetch"))
        changed=copy.deepcopy(self.review)
        changed["source_evidence"][1]["blob_sha"]="c"*40
        with self.assertRaisesRegex(modules.ModuleBlocked,"SOURCE_CHANGED"):
            reg.generate(self.fx.manager,changed,actor_keys={"mage"},opener=get)
        changed=copy.deepcopy(self.review)
        changed["off_state"]=None
        with self.assertRaisesRegex(modules.ModuleBlocked,"REVIEW_UNSUPPORTED"):
            reg.generate(self.fx.manager,changed,actor_keys={"mage"},opener=get)
        changed=copy.deepcopy(self.review)
        changed["option_keys"]=["future.flags","unknown"]
        with self.assertRaisesRegex(modules.ModuleBlocked,"REGISTRATION_UNRESOLVED"):
            reg.generate(self.fx.manager,changed,actor_keys={"mage"},opener=self.fx.opener())
        self.assertEqual(get.call_count,0)


if __name__=="__main__":
    unittest.main()
