"""Data-only module input, scope, producer and identity tests. No Native."""
import copy
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "runner"))
import season_module_inputs as modules
import v106_user_session_controller as sessions
import v098_target_user_scenario_bootstrap as boot
import v139_pure_target_profile_composer as pure

BUILD = "12.1.7.71319"
REV = "04e8e41dba7876cf9853224bf74fb7f7c60a8cab"


class ModuleInputs(unittest.TestCase):
    def actual(self):
        catalog = modules.catalog(BUILD, REV)
        doc = next(d for d in catalog["modules"] if d["module_key"] == "midnight_omnium_folio")
        choice = {"definition_id": doc["definition_id"],
                  "definition_sha256": doc["definition_sha256"], "variant_id": "rogue_subtlety"}
        return doc, choice

    def test_actual_source_variants_import_exact_not_unobserved(self):
        doc, choice = self.actual()
        self.assertEqual(len(doc["variants"]), 5)
        for variant in doc["variants"]:
            line = "omnium_talents=" + variant["assignments"]["omnium_talents"]
            got = modules.import_choice("rogue=actor\n"+line+"\nhead=id=123\ngear_haste_rating=5",
                definition_id=choice["definition_id"], definition_sha256=choice["definition_sha256"],
                game_build=BUILD, revision=REV, actor_keys={"rogue"})
            self.assertEqual(got["choice"]["variant_id"], variant["id"])
        args = {"definition_id":choice["definition_id"], "definition_sha256":choice["definition_sha256"],
                "game_build":BUILD, "revision":REV, "actor_keys":{"rogue","mage"}}
        self.assertIsNone(modules.import_choice("omnium_talents=1:1", **args)["choice"])
        for text in ("rogue=x\nmage=y\nomnium_talents=1:1",
                     "omnium_talents=1:1\nomnium_talents+=2:1",
                     "omnium_talents=1:1\nomnium_talents=2:1"):
            with self.assertRaises(modules.ModuleBlocked):
                modules.import_choice(text, **args)

    def test_actual_composer_and_numeric_identity_off_on(self):
        _, choice = self.actual()
        season = copy.deepcopy(pure.catalog())
        # Model the fresh source composer: no legacy content default.
        season["default_consumables"]["omnium_talents"] = None
        char = {"class":"rogue","spec":"subtlety","race":"dwarf","talents":"CAAAABBB11122"}
        trinkets = [{"slot":"trinket1","item_id":270175,"options":{}},
                    {"slot":"trinket2","item_id":270173,"options":{}}]
        profile, _, _, _ = pure.compose(char, trinkets, season=season)
        off = boot.profile_format.finalize(profile, legacy=False)
        verified = modules.verify_scope(modules.resolve_choices([choice]), BUILD, REV)
        on = modules.apply_profile(off, verified)
        line = "omnium_talents=136822:1/136816:1/136817:1/136818:1/141201:1\n"
        self.assertEqual(on, off+line)
        self.assertEqual(modules.apply_profile(off, []), off)
        self.assertEqual([x for x in off.splitlines() if x.startswith("gear_")],
                         [x for x in on.splitlines() if x.startswith("gear_")])
        self.assertNotEqual(boot.profile_format.numeric.input_parts(off)["stable_sha256"],
                            boot.profile_format.numeric.input_parts(on)["stable_sha256"])
        with self.assertRaises(modules.ModuleBlocked):
            modules.apply_profile(on, verified)

    def test_canonical_user_off_and_sealed_choice_scope(self):
        _, choice = self.actual()
        controls = sessions.standard_controls(("rogue","subtlety"))
        off = sessions.user_scenario(controls)
        self.assertEqual(off, sessions.user_scenario(dict(controls,season_modules=[])))
        on = sessions.user_scenario(dict(controls,season_modules=[choice]))
        self.assertEqual({k:v for k,v in on.items() if k!="season_modules"},off)
        verified = modules.verify_scope(on["season_modules"], BUILD, REV)
        self.assertEqual(verified, on["season_modules"])
        self.assertNotEqual(sessions.canonical(off),sessions.canonical(on))
        for build, rev in (("12.1.7.71320",REV),(BUILD,"a"*40)):
            with self.assertRaises(modules.ModuleBlocked):
                modules.verify_scope(verified,build,rev)
        tampered=copy.deepcopy(verified)
        tampered[0]["assignments"]["omnium_talents"]="1:1"
        with self.assertRaises(modules.ModuleBlocked):
            modules.verify_scope(tampered,BUILD,REV)
        with self.assertRaises(sessions.SessionBlocked):
            sessions.user_scenario(dict(controls,season_modules=[{**choice,"assignments":{"threads":"2"}}]))
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            binary=root/"simc.exe";binary.write_bytes(b"NOT_SIMC")
            with self.assertRaisesRegex(sessions.SessionBlocked,"SEASON_MODULE_REQUIRES_EXACT_INSTALLED_PROFILE"):
                sessions.session_key(on,binary,REV)
            with self.assertRaisesRegex(boot.UserScenarioBlocked,"SEASON_MODULE_REQUIRES_EXACT_INSTALLED_PROFILE"):
                boot.build(on,root/"legacy",binary,REV)

    def test_future_multifield_shape_data_only_and_protected_core(self):
        doc, _ = self.actual()
        definition_id = "new_structure_v1"
        doc={k:copy.deepcopy(v) for k,v in doc.items() if k!="definition_sha256"}
        doc.update(definition_id=definition_id,module_key="future_content",label="New")
        doc["variants"]= [{"id":"observed","label":"Observed",
            "assignments":{"future.flags":"one,two=3","future_state":"2/9:7"},
            "source":doc["source_evidence"][0]}]
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            path=root/(definition_id+".json")
            def save():
                raw=json.dumps(doc).encode("utf8");path.write_bytes(raw)
                return {"definition_id":definition_id,"definition_sha256":hashlib.sha256(raw).hexdigest(),
                        "variant_id":"observed"}
            choice=save()
            verified=modules.verify_scope(modules.resolve_choices([choice],root=root),BUILD,REV,root=root)
            self.assertEqual(modules.apply_profile("mage=x\n",verified),
                             "mage=x\nfuture.flags=one,two=3\nfuture_state=2/9:7\n")
            with self.assertRaises(modules.ModuleBlocked):
                modules.apply_profile("mage=x\nfuture.flags=core\n",verified)
            with self.assertRaises(modules.ModuleBlocked):
                modules.resolve_choices([choice,choice],root=root)
            doc["variants"][0]["assignments"]["threads"]="99"
            bad=save()
            with self.assertRaises(modules.ModuleBlocked):
                modules.resolve_choices([bad],root=root)
            with self.assertRaises(modules.ModuleBlocked):
                modules.resolve_choices([choice],root=root)


if __name__ == "__main__":
    unittest.main()
