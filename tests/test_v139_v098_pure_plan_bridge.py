"""v139 -> existing v098/v091/v096 staged bridge; NO Native."""
from __future__ import annotations
import json,pathlib,sys,tempfile,unittest
from unittest import mock
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v098_target_user_scenario_bootstrap as boot

class PurePlanBridge(unittest.TestCase):
    def fixture(self,spec="balance",cl="druid",race="night_elf"):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        root=pathlib.Path(td.name)
        binary=root/"fake_simc.exe"
        binary.write_bytes(b"NOT_A_REAL_SIMC_BINARY")
        user={
          "schema":boot.SCHEMA,
          "character":{"class":cl,"spec":spec,"race":race,
                       "talents":"CAAAABBB11122"},
          "target":{"ilevel":334,"final_T":None},
          "trinkets":[
              {"slot":"trinket1","item_id":270175,"options":{}},
              {"slot":"trinket2","item_id":270173,"options":{}}],
          "special_items":[],"embellishments":[],"oil_hands":[],
          "combat":{"targets":1,"duration_seconds":300,"raid_buffs":True}}
        return root,binary,user

    def test_current_profile_item_name_resolution_preserves_exact_options(self):
        settings={k:"value" for k in ("spec","race","talents","role",
                  "fight_style","desired_targets","max_time","optimal_raid")}
        template="\n".join(k+"=old" for k in settings)+"\ntrinket2=old,id=270169\n"
        rows={"trinket2":{"item_id":270169,"ilevel":334,
                          "options":{"bonus_id":"12854/13662"}}}
        old=boot.replace_assignments(template,settings,rows)
        new=boot.replace_assignments(template,settings,rows,resolve_item_names=True)
        self.assertIn("trinket2=,id=270169,ilevel=334,source=local,bonus_id=12854/13662",new)
        self.assertEqual(new,old.replace("trinket2=selected_270169,","trinket2=,"))
        self.assertEqual(boot.cache_mod.parse_encoded(new.splitlines()[-1].split("=",1)[1])[1],
                         boot.cache_mod.parse_encoded(old.splitlines()[-1].split("=",1)[1])[1])

    def test_head_gem_rewrite_preserves_name_resolution_mode(self):
        head={"item_id":271564,"ilevel":334,"options":{"gem_id":"240967"}}
        for mode in (False,True):
            with self.subTest(resolve_name=mode):
                line=boot.item_mod.equipment_line("head",271564,334,{},resolve_name=mode)
                updated=boot.consumer.set_head_gem(line+"\n",head)
                self.assertEqual(updated,boot.item_mod.equipment_line(
                    "head",271564,334,head["options"],resolve_name=mode)+"\n")

    def test_v1105_external_pi_is_runtime_profile_not_CHMV_budget(self):
        import hashlib
        root,binary,user=self.fixture()
        off=boot.build(user,root/"off",binary,"7bc10711b5")
        user["combat"]["power_infusion"]=True
        on=boot.build(user,root/"on",binary,"7bc10711b5")
        a=(root/"off"/"profile.simc").read_text(encoding="utf8")
        b=(root/"on"/"profile.simc").read_text(encoding="utf8")
        line="external_buffs.pool=power_infusion:120:1\n"
        self.assertEqual(b.count(line),1)
        self.assertEqual(b.replace(line,""),a)
        self.assertIn("default_actions=1",b)
        self.assertEqual(off["plan"]["base_B"],on["plan"]["base_B"])
        self.assertEqual(on["native_calls"],0)
        sa=json.loads((root/"off"/"scenario.json").read_text(encoding="utf8"))
        sb=json.loads((root/"on"/"scenario.json").read_text(encoding="utf8"))
        self.assertEqual(sb["combat"]["external_buffs"],["power_infusion:120:1"])
        self.assertEqual(sa["combat"]["external_buffs"],[])
        self.assertEqual(sb["source"]["profile_sha256"],
                         hashlib.sha256(b.encode("utf8")).hexdigest())
        self.assertNotEqual(boot.scenario.normalize(sa)["scenario_digest"],
                            boot.scenario.normalize(sb)["scenario_digest"])
        # The numeric candidate generator owns injection, not a new APL.
        self.assertEqual(boot.profile_format.numeric.input_parts(a)["stable_sha256"]==
                         boot.profile_format.numeric.input_parts(b)["stable_sha256"],False)

    def test_both_specs_flow_through_v098_existing_budget_without_native(self):
        for spec,cl,race in (
             ("balance","druid","night_elf"),
             ("devastation","evoker","dracthyr")):
            with self.subTest(spec=spec):
                root,binary,user=self.fixture(spec,cl,race)
                folder=root/"pilot"
                output=boot.build(user,folder,binary,"7bc10711b5",
                                  pure_stage=True)
                self.assertEqual(output["status"],
                      "STAGED_INTERNAL_MANIFEST_NATIVE_NOT_AUTHORIZED")
                self.assertTrue(output["pure_source_independent_stage"])
                self.assertFalse(output["user_optimizer_ready"])
                self.assertEqual(output["native_calls"],0)
                self.assertEqual(output["plan"]["item_slots"],16)
                self.assertEqual(output["supported_archetypes_now"],24)
                self.assertEqual(len(output["effective_four_tier_slots"]),4)
                self.assertGreater(output["plan"]["base_B"],0)
                prof=(folder/"profile.simc").read_text(encoding="utf8")
                self.assertIn("default_actions=1",prof)
                self.assertNotIn("actions.",prof)
                self.assertIn("omnium_talents=",prof)
                manifest=json.loads((folder/"manifest.json").read_text())
                self.assertEqual(manifest["native_limit"],6)
                self.assertIs(manifest[boot.entry.STAGE_FIELD],True)
                with mock.patch.object(boot.entry.durable,"run") as native:
                    with self.assertRaisesRegex(boot.entry.EntryBlocked,
                                                "UNVERIFIED_PURE_PROFILE_NATIVE_EXECUTION_BLOCKED"):
                        boot.entry.run_manifest(folder/"manifest.json")
                    native.assert_not_called()
                self.assertTrue((folder/"fillers.json").is_file())
                # Must not silently rewrite sealed plan/output on replay.
                self.assertEqual(
                    boot.build(user,folder,binary,"7bc10711b5",
                               pure_stage=True)["plan"]["base_B"],
                    output["plan"]["base_B"])

    def test_default_product_path_is_source_independent_only_for_native_proven_two(self):
        for spec,cl,race in (
            ("balance","druid","night_elf"),
            ("devastation","evoker","dracthyr")):
            with self.subTest(spec=spec):
                root,binary,user=self.fixture(spec,cl,race)
                folder=root/"product"
                plan=boot.build(user,folder,binary,"7bc10711b5")
                self.assertEqual(plan["status"],
                                 "READY_INTERNAL_MANIFEST_ZERO_NATIVE")
                self.assertEqual(plan["plan"]["item_slots"],16)
                self.assertEqual(plan["native_calls"],0)
                manifest=json.loads((folder/"manifest.json").read_text())
                self.assertNotIn(boot.entry.STAGE_FIELD,manifest)
                profile=(folder/"profile.simc").read_text()
                self.assertIn("default_actions=1",profile)
                self.assertNotIn("actions.",profile)
                # Direct normal production entry, no v140 local witness needed:
                # verify existing v094 bridge is reached, with mocked Native.
                mocked={"status":"PASS_OFFLINE_MOCK","B":3150,
                        "official_final_T":3150,
                        "new_native_attempts_cumulative":0,
                        "verified_cache_hits_this_run":0}
                with mock.patch.object(boot.entry.durable,"run",
                        return_value=mocked) as native, mock.patch.object(
                        boot.entry,"user_facing_result",return_value={"fake":True}):
                    result=boot.entry.run_manifest(folder/"manifest.json")
                native.assert_called_once()
                self.assertEqual(result["status"],"PASS_OFFLINE_MOCK")
                self.assertNotIn("internal_pure_physical_acceptance",result)
                self.assertFalse((folder/"simc_results"/"V094_RESULT.json").exists())
        self.assertEqual(len(boot.PURE_PRODUCT_SPECS),2)

    def test_augmentation_remains_excluded_from_all_product_paths(self):
        root,binary,user=self.fixture("augmentation","evoker","dracthyr")
        with self.assertRaisesRegex(boot.UserScenarioBlocked,
                                    "REPRESENTATIVE_ARCHETYPE_NOT_READY"):
            boot.build(user,root/"aug",binary,"7bc10711b5")
        with self.assertRaisesRegex(boot.UserScenarioBlocked,
                                    "REPRESENTATIVE_ARCHETYPE_NOT_READY"):
            boot.build(user,root/"aug_stage",binary,"7bc10711b5",
                       pure_stage=True)
        self.assertFalse((root/"aug").exists())
        self.assertFalse((root/"aug_stage").exists())

    def test_pure_stage_native_executable_entry_is_rejected_before_any_simc(self):
        root,binary,user=self.fixture()
        userfile=root/"user.json"
        userfile.write_text(boot.canonical(user)+"\n",encoding="utf8")
        with mock.patch.object(boot.entry,"run_manifest") as run:
            with self.assertRaisesRegex(boot.UserScenarioBlocked,
                                        "PURE_STAGE_NATIVE_NOT_AUTHORIZED"):
                boot.run(userfile,root/"danger",binary,"7bc10711b5",
                         execute=True,pure_stage=True)
            run.assert_not_called()
        self.assertFalse((root/"danger").exists())

if __name__=="__main__":
    unittest.main()
