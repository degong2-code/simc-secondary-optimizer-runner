"""v297 parser contracts only; no new Native or hardcoded seasonal budget."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import v297_sealed_simc_oil_gear_delta as simc

OFF="0.000 Player 'source_actor' total gear stats: Str=1913 Crit=1217 Haste=820 Mastery=533 Vers=358 Wdps=0"
ON="0.000 Player 'source_actor' total gear stats: Str=1913 Crit=1233 Haste=836 Mastery=533 Vers=358 Wdps=0"

class GearStatOwner(unittest.TestCase):
    @staticmethod
    def _generated_profile(spec_key):
        import v143_specialization_contracts as contracts
        import v233_source_only_G_probe_profile as producer
        contract=contracts.CONTRACTS[spec_key]
        slots=contracts.selected_slot_inventory(contract["weapon_form"])
        selected={slot:9000+i for i,slot in enumerate(slots)}
        rebuilt={"character":{"class":contract["simc_class"],
                              "spec":contract["simc_spec"]},
                 "selected_G_slot_ids":selected,"target_ilevel":334,
                 "receipt_sha256":"a"*64,"source_tier_receipt_sha256":"b"*64,
                 "source_seed_receipt_sha256":"c"*64,
                 "simc_revision":"d"*40,"game_build":"synthetic"}
        profile,_=producer._render_verified_candidate(
            rebuilt,race=(contract["allowed_races"] or ("dwarf",))[0])
        return profile,producer.NAME,selected

    def test_actual_generated_actor_headers_all_26_dps_specs(self):
        import v143_specialization_contracts as contracts
        self.assertEqual(len(contracts.CONTRACTS),26)
        for spec_key in contracts.CONTRACTS:
            with self.subTest(spec=spec_key):
                profile,actor,_=self._generated_profile(spec_key)
                self.assertEqual(simc._actor_from_v233(profile),actor)

    def test_actor_aliases_and_exactly_one_guard(self):
        for klass in ("death_knight","demon_hunter","deathknight","demonhunter"):
            with self.subTest(klass=klass):
                self.assertEqual(simc._actor_from_v233(klass+"=source_actor"),"source_actor")
        for source in ("# no actor","deathknight=bad name",
                       "demonhunter=","deathknight=one\nrogue=two",
                       "demonhunter=one\ndemon_hunter=two",
                       "death_knight=one\ndeathknight=two",
                       "deathknight_fake=one"):
            with self.subTest(source=source):
                with self.assertRaisesRegex(simc.OilGearBlocked,
                                            "ONE_ORIGINAL_SIMC_ACTOR_REQUIRED"):
                    simc._actor_from_v233(source)

    def test_generated_dual_wield_actor_both_oils_and_cache_reuse(self):
        import tempfile
        from types import SimpleNamespace
        from unittest import mock
        for spec_key in ("deathknight/frost","demonhunter/havoc"):
            with self.subTest(spec=spec_key), tempfile.TemporaryDirectory() as td:
                root=pathlib.Path(td)
                source,actor,slots=self._generated_profile(spec_key)
                profile=root/"original.simc"
                profile.write_bytes(source.encode("utf8"))
                binary=root/"simc"
                binary.write_bytes(b"synthetic binary, never executed")
                calls=[]
                def fake_run(argv,*,cwd,stdout,stderr,check,timeout):
                    inp=pathlib.Path(argv[1]).read_text()
                    token=next(line.split("=",1)[1] for line in inp.splitlines()
                               if line.startswith("temporary_enchant="))
                    calls.append(token)
                    log=(OFF if token=="disabled" else ON).replace("source_actor",actor)
                    stdout.write((log+"\n").encode())
                    (pathlib.Path(cwd)/"native.json").write_text("{}")
                    return SimpleNamespace(returncode=0)
                args=dict(stage_root=root,source_profile_path=profile,binary=binary,
                          simc_revision="d"*40,game_build="synthetic",
                          target_ilevel=334,enchant_id=8052)
                main="main_hand:example_oil_2"
                off="main_hand:disabled/off_hand:example_oil_2"
                with mock.patch.object(simc.native_pair.subprocess,"run",side_effect=fake_run):
                    a=simc.measure(**args,oil_token=main,expected_weapon_id=slots["main_hand"])
                    b=simc.measure(**args,oil_token=off,expected_weapon_id=slots["off_hand"])
                    self.assertEqual(calls,["disabled",main,"off_hand:example_oil_2"])
                    self.assertEqual((a["new_native_calls"],b["new_native_calls"]),(2,1))
                    for got in (a,b):
                        self.assertEqual(got["status"],
                            "SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY")
                        self.assertEqual(got["static_CHMV_vector_unadmitted"],{
                            "crit_rating":16,"haste_rating":16,"mastery_rating":0,
                            "versatility_rating":0})
                    self.assertEqual(a["native_case_receipt_sha256"][0],
                                     b["native_case_receipt_sha256"][0])
                    self.assertEqual(simc.measure(**args,oil_token=off,
                        expected_weapon_id=slots["off_hand"],cache_only=True),
                        {**b,"new_native_calls":0})
                    self.assertEqual(len(calls),3)

    def test_simc_precombat_owner_exact(self):
        self.assertEqual(simc.compare(
            off=simc.parse_total_gear(OFF,"source_actor"),
            on=simc.parse_total_gear(ON,"source_actor")),
            {"crit_rating":16,"haste_rating":16,
             "mastery_rating":0,"versatility_rating":0})
    def test_buffed_json_cannot_substitute(self):
        with self.assertRaisesRegex(simc.OilGearBlocked,"EXACT_ONE"):
            simc.parse_total_gear(
                "buffed_stats: Crit=1233 Haste=837 Mastery=533 Vers=358",
                "source_actor")
    def test_changed_non_chmv_gear_blocks(self):
        with self.assertRaisesRegex(simc.OilGearBlocked,"NON_CHMV"):
            simc.compare(off=simc.parse_total_gear(OFF,"source_actor"),
                on=simc.parse_total_gear(ON.replace("Wdps=0","Wdps=1"),
                                         "source_actor"))
    def test_negative_or_fractional_delta_blocks(self):
        for val in ("Haste=819","Haste=836.5"):
            with self.subTest(val=val):
                with self.assertRaises(simc.OilGearBlocked):
                    simc.compare(
                        off=simc.parse_total_gear(OFF,"source_actor"),
                        on=simc.parse_total_gear(
                            ON.replace("Haste=836",val),"source_actor"))
    def test_absent_or_duplicate_source_blocks(self):
        for log in (OFF+"\n"+OFF,
                    "Player 'source_actor' buffed_stats: Crit=0"):
            with self.assertRaisesRegex(simc.OilGearBlocked,"EXACT_ONE"):
                simc.parse_total_gear(log,"source_actor")
    def test_no_binary_means_no_native(self):
        self.assertEqual(simc.measure(
            stage_root="/does/not/exist",source_profile_path=None,binary=None,
            simc_revision="x",game_build="",target_ilevel=0,
            oil_token="not_an_oil",enchant_id=0)["new_native_calls"],0)

    def test_original_v278_cached_cases_feed_internal_unbuffed_owner(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            profile=root/"original.simc"
            profile.write_text(
                "paladin=source_actor\nrace=dwarf\nspec=retribution\n"
                "main_hand=simc_source_9010,id=9010,ilevel=334,source=local\n")
            binary=root/"simc"
            binary.write_bytes(b"test binary placeholder, never executed")
            folders={}
            for variant,line in (("baseline",OFF),("active",ON)):
                folder=root/variant
                folder.mkdir()
                (folder/"simc.log").write_text(line+"\n")
                (folder/"receipt.json").write_text('{"synthetic":true}')
                folders[variant]=folder
            used=[]
            def cached(**kwargs):
                variant=kwargs["variant"]
                used.append(kwargs)
                return {"receipt":{"status":"NATIVE_JSON2_CAPTURED"},
                        "folder":folders[variant],
                        "new_native_calls":0,"cache_reused":True}
            with mock.patch.object(simc.native_pair,"run_case",
                                   side_effect=cached):
                got=simc.measure(
                    stage_root=root,source_profile_path=profile,
                    binary=binary,simc_revision="c"*40,
                    game_build="12.1.5.70783",target_ilevel=334,
                    oil_token="main_hand:thalassian_phoenix_oil_2",
                    enchant_id=8052)
            self.assertEqual(got["status"],
                "SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY")
            self.assertEqual(got["new_native_calls"],0)
            self.assertEqual(got["static_CHMV_vector_unadmitted"],{
                "crit_rating":16,"haste_rating":16,
                "mastery_rating":0,"versatility_rating":0})
            self.assertTrue(all("debug=1" in r["profile"] for r in used))
            self.assertTrue(all("flask=disabled" in r["profile"]
                                for r in used))
            self.assertFalse(got["weapon_and_hand_applicability_verified"])
            # The original numeric result is identical with optional level
            # provenance on; missing or differing raw observations do not
            # block the established measurement or manufacture a scope.
            import json
            self.assertNotIn("observed_player_level_scope",got)
            for folder in folders.values():
                (folder/"native.json").write_text(json.dumps({"sim":{
                    "options":{"timewalk":-1},"players":[{"level":90}]}}))
            args=dict(stage_root=root,source_profile_path=profile,binary=binary,
                simc_revision="c"*40,game_build="12.1.5.70783",target_ilevel=334,
                oil_token="main_hand:thalassian_phoenix_oil_2",enchant_id=8052,
                capture_player_level_scope=True,cache_only=True)
            with mock.patch.object(simc.native_pair,"run_case",side_effect=cached):
                scoped=simc.measure(**args)
                self.assertEqual(scoped["observed_player_level_scope"],
                    {"mode":"compiled_default","effective_player_level":90})
                self.assertEqual({k:v for k,v in scoped.items() if
                    k!="observed_player_level_scope"},got)
                (folders["active"]/"native.json").write_text(json.dumps({"sim":{
                    "options":{"timewalk":-1},"players":[{"level":79}]}}))
                self.assertEqual(simc.measure(**args),got)
    def test_selected_weapon_identity_rejects_before_any_native_and_counts_failed_delta(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            profile=root/"original.simc"
            profile.write_text("paladin=source_actor\n"
                "main_hand=weapon,id=9010,ilevel=334,source=local\n")
            binary=root/"simc"
            binary.write_bytes(b"test binary")
            args=dict(stage_root=root,source_profile_path=profile,binary=binary,
                simc_revision="c"*40,game_build="12.1.5.70783",
                target_ilevel=334,oil_token="main_hand:example_2",enchant_id=8052)
            with mock.patch.object(simc.native_pair,"run_case") as run:
                with self.assertRaisesRegex(simc.OilGearBlocked,"MASK_ID_DRIFT"):
                    simc.measure(**args,expected_weapon_id=9011)
                run.assert_not_called()
            folders={}
            for variant,line in (("baseline",OFF),("active",OFF)):
                folder=root/variant
                folder.mkdir()
                (folder/"simc.log").write_text(line+"\n")
                (folder/"receipt.json").write_text("{}")
                folders[variant]=folder
            def observed(**kwargs):
                return {"receipt":{"status":"NATIVE_JSON2_CAPTURED"},
                        "folder":folders[kwargs["variant"]],
                        "new_native_calls":1}
            with mock.patch.object(simc.native_pair,"run_case",
                                   side_effect=observed) as run:
                got=simc.measure(**args,expected_weapon_id=9010)
            self.assertEqual(run.call_count,2)
            self.assertEqual(got["new_native_calls"],2)
            self.assertEqual(got["status"],"SIMC_PRECOMBAT_GEAR_NUMERIC_PENDING")
            self.assertIn("NO_POSITIVE_STATIC_O",got["reason"])
            self.assertIsNone(got["static_CHMV_vector_unadmitted"])

    def test_offhand_native_literal_and_immutable_cache_reuse(self):
        # Exercise real v278 input hashing, immutable receipt validation,
        # cache-only behavior and v297 log parsing. Only the process itself
        # is simulated; no actual Native or player data.
        import tempfile
        from types import SimpleNamespace
        from unittest import mock
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            source=("rogue=source_actor\nspec=subtlety\n"
                    "main_hand=weapon,id=9010,ilevel=334,source=local\n"
                    "off_hand=weapon,id=9011,ilevel=334,source=local\n")
            profile=root/"original.simc"
            profile.write_bytes(source.encode("utf8"))
            binary=root/"simc"
            binary.write_bytes(b"test binary")
            revision="c"*40
            parent=simc.native_pair
            main="main_hand:example_oil_2"
            legacy="main_hand:disabled/off_hand:example_oil_2"
            corrected="off_hand:example_oil_2"
            calls=[]
            def fake_run(argv,*,cwd,stdout,stderr,check,timeout):
                inp=pathlib.Path(argv[1]).read_text()
                token=next(line.split("=",1)[1] for line in inp.splitlines()
                           if line.startswith("temporary_enchant="))
                calls.append(token)
                log=OFF if token=="disabled" else ON
                if token==legacy or token=="off_hand:warn_oil_2":
                    log+="\ninvalid temporary enchant"
                stdout.write((log+"\n").encode())
                (pathlib.Path(cwd)/"native.json").write_text("{}")
                return SimpleNamespace(returncode=0)
            args=dict(stage_root=root,source_profile_path=profile,binary=binary,
                      simc_revision=revision,game_build="12.1.5.70783",
                      target_ilevel=334,enchant_id=8052)
            options=source.rstrip()+"\n"+"".join(
                n+"=disabled\n" for n in ("flask","food","potion","augmentation"))
            with mock.patch.object(parent.subprocess,"run",side_effect=fake_run):
                # Seed exactly the old failed active receipt; its parsed
                # stats are positive, but a warning cannot certify O.
                old=parent.run_case(stage_root=root,
                    profile=options+"temporary_enchant="+legacy+"\ndebug=1\n",
                    source_identity=simc.digest(source.encode()),
                    binary=binary,binary_sha256=parent.file_sha(binary),
                    revision=revision,variant="active",timeout_seconds=180)
                prior_main=simc.measure(**args,oil_token=main,expected_weapon_id=9010)
                self.assertEqual(prior_main["new_native_calls"],2)
                originals={p:p.read_bytes() for p in (root/"source").rglob("receipt.json")}
                self.assertEqual(calls,[legacy,"disabled",main])
                with self.assertRaisesRegex(parent.NativePairBlocked,"REQUIRED_NO_EXECUTION"):
                    simc.measure(**args,oil_token=legacy,expected_weapon_id=9011,
                                 cache_only=True)
                self.assertEqual(len(calls),3)
                got=simc.measure(**args,oil_token=legacy,expected_weapon_id=9011)
                self.assertEqual(calls,[legacy,"disabled",main,corrected])
                self.assertEqual(got["new_native_calls"],1)
                self.assertEqual(got["selected_hand"],"off_hand")
                self.assertEqual(got["simc_input_token"],legacy)
                self.assertEqual(got["representative_weapon_id"],9011)
                self.assertEqual(got["static_CHMV_vector_unadmitted"],
                                 prior_main["static_CHMV_vector_unadmitted"])
                self.assertEqual(got["status"],
                    "SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY")
                self.assertEqual(got["native_case_receipt_sha256"][0],
                                 prior_main["native_case_receipt_sha256"][0])
                self.assertNotEqual(got["native_case_receipt_sha256"][1],
                                    parent.file_sha(old["folder"]/"receipt.json"))
                self.assertTrue(all(p.read_bytes()==raw for p,raw in originals.items()))
                replay=simc.measure(**args,oil_token=legacy,expected_weapon_id=9011,
                                    cache_only=True)
                self.assertEqual(replay,{**got,"new_native_calls":0})
                self.assertEqual(simc.measure(**args,oil_token=main,
                                 expected_weapon_id=9010,cache_only=True),
                                 {**prior_main,"new_native_calls":0})
                self.assertEqual(len(calls),4)
                with self.assertRaisesRegex(simc.OilGearBlocked,"MASK_ID_DRIFT"):
                    simc.measure(**args,oil_token=legacy,expected_weapon_id=9010)
                self.assertEqual(len(calls),4)
                rejected=simc.measure(**args,
                    oil_token="main_hand:disabled/off_hand:warn_oil_2",
                    expected_weapon_id=9011)
                self.assertEqual(rejected["reason"],"V297_SIMC_OIL_TOKEN_IGNORED")
                self.assertIsNone(rejected["static_CHMV_vector_unadmitted"])
                self.assertEqual(rejected["new_native_calls"],1)
                # Final selected weapon replay follows the same serializer,
                # while preserving its separate physical-profile identity.
                import v098_target_user_scenario_bootstrap as bootstrap
                req={"stage_root":root,"profile":source+"temporary_enchant="+main+"\n",
                     "game_build":args["game_build"],"hands":{"off_hand":{
                         "weapon":{"slot":"off_hand","item_id":9011,"ilevel":334,"options":{}},
                         "oil":{"physical_item_id":101,"simc_input_token":legacy}}}}
                result,count=bootstrap.resolve_selected_oil_measurements(
                    req,binary,revision,cache_only=False)
                self.assertEqual(count,2)
                self.assertEqual(calls[-2:],["disabled",corrected])
                self.assertEqual(result["off_hand"]["simc_input_token"],legacy)
                self.assertEqual(result["off_hand"]["physical_oil_item_id"],101)
                self.assertEqual(result["off_hand"]["static_CHMV_vector_unadmitted"],
                                 got["static_CHMV_vector_unadmitted"])
                self.assertEqual(bootstrap.resolve_selected_oil_measurements(
                    req,binary,revision,cache_only=True),(result,0))

    def test_v216_original_oil_mask_accepts_only_numeric_source_candidate(self):
        import v216_environment_build_coordinator as build
        vector={"crit_rating":16,"haste_rating":16,
                "mastery_rating":0,"versatility_rating":0}
        candidate={
            "physical_item_id":243734,"crafting_quality":2,
            "simc_input_token":"main_hand:thalassian_phoenix_oil_2",
            "simc_enchant_id":8052,"selected_hand":"main_hand",
            "status":"SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY",
            "rating_candidate_unadmitted":vector}
        compat={
            "schema":"v286_representative_oil_source_compatibility_v1",
            "status":"REPRESENTATIVE_OIL_MASK_MATCH_SOURCE_ONLY",
            "same_build_source_only":True,"game_build":"12.1.5.70783",
            "simc_revision":"c"*40,"environment_ready":False,
            "candidate_options":[{
                "oil_item_id":243734,"quality_rank":2,
                "simc_enchant_id":8052,"simc_token":"thalassian_phoenix_oil",
                "hand":"main_hand","matched_same_build_spell_equipped_masks":True,
                "user_selectable":False,"representative_weapon_id":9010}]}
        joined=build._zero_history_quality_weapon_candidate_join(
            numeric={"status":"PHYSICAL_ITEM_SIMC_F_O_CANDIDATES_UNADMITTED",
                     "flask":[],"oil":[candidate]},
            weapon_source=compat,game_build="12.1.5.70783",
            simc_revision="c"*40)
        self.assertEqual(joined[
            "oil_representative_weapon_matches_unadmitted"][0][
                "static_O_for_hand_unadmitted"],vector)
        self.assertFalse(joined["environment_ready"])
        self.assertFalse(joined["user_selectable"])

    def test_v760_selected_oil_scope_before_scaled_measurement(self):
        import v216_environment_build_coordinator as build
        chosen={"physical_item_id":101,"crafting_quality":2,
            "simc_input_token":"main_hand:example_oil_2",
            "simc_enchant_id":201,"selected_hand":"main_hand"}
        row={"oil_item_id":101,"quality_rank":2,"simc_token":"example_oil",
             "simc_enchant_id":201,"hand":"main_hand",
             "representative_weapon_id":301,
             "matched_same_build_spell_equipped_masks":True,
             "user_selectable":False}
        raw={"source_min_ilevel":300,"source_max_ilevel":350}
        check=build._selected_oil_measurement_scope
        self.assertIsNone(check(chosen,raw,[row],300))
        self.assertIsNone(check(chosen,raw,[row],350))
        for level in (299,351):
            self.assertEqual(check(chosen,raw,[row],level),
                             "OIL_TARGET_ILEVEL_OUTSIDE_SOURCE_RANGE")
        for rows in ([],[{**row,"hand":"off_hand"}],
                     [{**row,"quality_rank":1}],
                     [{**row,"simc_enchant_id":202}]):
            self.assertEqual(check(chosen,raw,rows,334),
                "OIL_REPRESENTATIVE_WEAPON_MASK_NOT_MATCHED_OR_PENDING")
        self.assertIsNone(check(chosen,
            {"source_min_ilevel":0,"source_max_ilevel":0},[row],334))
        with self.assertRaisesRegex(build.EnvironmentBuildBlocked,"DUPLICATE_WEAPON_MATCH"):
            check(chosen,raw,[row,row],334)

    def test_v761_final_user_weapon_scope_uses_selected_weapon_and_level(self):
        import v098_target_user_scenario_bootstrap as bootstrap
        token="main_hand:example_oil_2"
        inputs={"oil_by_hand":{"main_hand":{
            "physical_item_id":101,"simc_input_token":token}},
            "oil_weapon_scope_source_only":{"main_hand":{
                "physical_item_id":101,"simc_input_token":token,
                "masks":{"equipped_item_class":2,
                         "inventory_type_mask":1<<13,
                         "weapon_subclass_mask":(1<<7)|(1<<4)},
                "source_min_ilevel":300,"source_max_ilevel":350,
                "scaled_rating_ilevel":334}}}
        gear={"items":[{"item_id":301,"class_id":2,"subclass_id":7,
                         "inventory_type":13},
                        {"item_id":302,"class_id":2,"subclass_id":4,
                         "inventory_type":13},
                        {"item_id":303,"class_id":2,"subclass_id":10,
                         "inventory_type":13}]}
        check=bootstrap._assert_final_season_oil_weapon_scope
        def run(i,level=334,source=inputs,refresh=()):
            return check(inputs=source,rows={"main_hand":{
                "item_id":i,"ilevel":level}},gear=gear,refreshed_rows=refresh)
        run(301);run(302)
        with self.assertRaisesRegex(bootstrap.UserScenarioBlocked,
                                    "WEAPON_MASK_MISMATCH"):
            run(303)
        with self.assertRaisesRegex(bootstrap.UserScenarioBlocked,
                                    "SCALED_RATING_REMEASUREMENT"):
            run(302,340)
        with self.assertRaisesRegex(bootstrap.UserScenarioBlocked,
                                    "ILEVEL_OUTSIDE_SOURCE"):
            run(302,351)
        run(304,refresh=[{"item_id":304,"class_id":2,"subclass_id":7,
                          "inventory_type":13}])
        with self.assertRaisesRegex(bootstrap.UserScenarioBlocked,
                                    "METADATA_PENDING"):
            run(304)
        # Old sealed inputs remain usable without fabricating new evidence.
        run(303,source={"oil_by_hand":inputs["oil_by_hand"]})

    def test_engine_source_owned_selected_O_updates_shared_v222_B_T_once(self):
        # Generic source/Native owner wiring, NOT a fresh proof about a
        # particular game's oil. Original source + hand mask + same gear
        # must match before the existing budget calculator can use O.
        import v216_environment_build_coordinator as build
        import v222_season_budget_contract as budget
        game="12.9.0.99999"
        rev="d"*40
        manifest="a"*64
        vec={"crit_rating":3,"haste_rating":5,
             "mastery_rating":0,"versatility_rating":0}
        selected={"flask_item_id":101,
                  "oil_item_ids_by_hand":{"main_hand":209}}
        token="main_hand:sample_engine_oil_3"
        source={"schema":"v296_pinned_simc_raw_oil_static_rating_v1",
                "source_unbuffed":True,"game_build":game,
                "simc_revision":rev,"source_sha256":"b"*64,
                "items":[{"enchant_id":309,
                          "static_CHMV_vector":None}]}
        row={"physical_item_id":209,"selected_hand":"main_hand",
             "simc_enchant_id":309,"simc_input_token":token,
             "crafting_quality":3,
             "status":"SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY",
             "static_CHMV_vector_unadmitted":vec,
             "source_min_ilevel":10,"source_max_ilevel":0,
             "static_O_unbuffed_source_sha256":"b"*64,
             "game_build":game,"simc_revision":rev,
             "physical_item_source_candidate_sha256":"c"*64,
             "simc_native_receipt_sha256":["1"*64,"2"*64]}
        numeric={"oil":[row]}
        match={"physical_item_id":209,"hand":"main_hand",
               "status":"SAME_BUILD_REPRESENTATIVE_WEAPON_MASK_MATCH_SOURCE_ONLY",
               "static_O_for_hand_unadmitted":vec,
               "selected_representative_weapon_id_unadmitted":409}
        masks={"game_build":game,"simc_revision":rev,
               "oil_representative_weapon_matches_unadmitted":[match],
               "oil_source_stage_identities":{"OIL":{"stage_receipt_sha256":"3"*64}}}
        measurement={"status":"SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY",
                     "simc_input_token":token,"enchant_id":309,
                     "game_build":game,"simc_revision":rev,
                     "selected_hand":"main_hand",
                     "representative_weapon_id":409,"target_ilevel":334,
                     "talent_buffed_stats_not_used":True,
                     "static_CHMV_vector_unadmitted":vec}
        call=dict(preflight={"game_build":game,"simc_revision":rev,
                              "source_catalog_manifest_sha256":manifest},
                  staged={"status":"FRESH_SEASON_ENVIRONMENT_STAGED_NOT_INSTALLED"},
                  compilation={"simc_revision":rev},
                  selected=selected,original_oil=source,numeric=numeric,
                  choices=masks,
                  scaled_native_gear=[{"physical_item_id":209,
                                      "selected_hand":"main_hand",
                                      "measurement":measurement}],
                  target_ilevel=334)
        owner=build._fresh_source_owner_selected_O_component(**call)
        scoped_masks={**masks,"oil_representative_weapon_matches_unadmitted":[
            {**match,"weapon_use_masks_source_only":{
                "equipped_item_class":2,"inventory_type_mask":1<<13,
                "weapon_subclass_mask":1<<7}}]}
        scoped=build._fresh_source_owner_selected_O_component(
            **{**call,"choices":scoped_masks})
        self.assertEqual(scoped["rating"],owner["rating"])
        self.assertNotEqual(scoped["source_sha256"],owner["source_sha256"])
        self.assertEqual(owner["rating"],vec)
        self.assertTrue(owner["weapon_applicability_verified"])
        self.assertEqual(owner["selected_oil_item_ids_by_hand"],
                         selected["oil_item_ids_by_hand"])
        self.assertEqual(owner["oil_by_hand"]["main_hand"][
            "simc_input_token"],token)
        def component(amount,kind):
            return {"rating":amount,"game_build":game,
                    "source_catalog_manifest_sha256":manifest,
                    "source_sha256":"e"*64,"source_verification":kind}
        evidence={"schema":budget.SCHEMA,
                  "game_build":game,"simc_revision":rev,
                  "source_catalog_manifest_sha256":manifest,
                  "source_catalog_artifact_sha256":"f"*64,
                  "target_ilevel":334,"components":{
                    "G":component(1000,"EXACT_NATIVE"),
                    "J":component(100,"VALID_SAME_SEASON_SOURCE"),
                    "F":component(100,"EXACT_NATIVE"),
                    "O":owner},
                  "fixed_L":{x:0 for x in budget.STATS},
                  "fixed_E":{x:0 for x in budget.STATS},
                  "G_reference_excludes_selected_E":True}
        common=dict(source_catalog={"game_build":game,
                     "simc_revision":rev,"manifest_sha256":manifest},
                    source_artifact_sha256="f"*64,
                    evidence=evidence,target_ilevel=334)
        automatic=budget.preprofile_budget(**common)
        self.assertEqual((automatic["base_B"],automatic["final_T"]),
                         (1200,1208))
        manual=budget.preprofile_budget(**common,manual_final_T=1300)
        self.assertEqual((manual["base_B"],manual["final_T"]),
                         (1292,1300))
        # Same physical oil in two hands: exact source/mask result and
        # each independent observation are counted once, not twice per hand.
        off_token="main_hand:disabled/off_hand:sample_engine_oil_3"
        off_row={**row,"selected_hand":"off_hand","simc_input_token":off_token,
                 "simc_native_receipt_sha256":["1"*64,"4"*64]}
        off_match={**match,"hand":"off_hand",
                   "selected_representative_weapon_id_unadmitted":419}
        off_measurement={**measurement,"selected_hand":"off_hand",
                         "simc_input_token":off_token,"representative_weapon_id":419}
        dual=build._fresh_source_owner_selected_O_component(**{
            **call,
            "selected":{**selected,"oil_item_ids_by_hand":{"main_hand":209,"off_hand":209}},
            "numeric":{"oil":[row,off_row]},
            "choices":{**masks,"oil_representative_weapon_matches_unadmitted":[match,off_match]},
            "scaled_native_gear":[*call["scaled_native_gear"],{
                "physical_item_id":209,"selected_hand":"off_hand",
                "measurement":off_measurement}]})
        self.assertEqual(dual["rating"],{k:2*v for k,v in vec.items()})
        dual_budget=budget.preprofile_budget(**{**common,"evidence":{
            **evidence,"components":{**evidence["components"],"O":dual}}})
        self.assertEqual((dual_budget["base_B"],dual_budget["final_T"]),(1200,1216))
        # Wrong actual representative weapon or missing source must not
        # turn a source-only mask into a verified product selection.
        with self.assertRaisesRegex(build.EnvironmentBuildBlocked,
                                    "SIMC_WEAPON_PROFILE"):
            build._fresh_source_owner_selected_O_component(
                **{**call,"scaled_native_gear":[{
                    "physical_item_id":209,"selected_hand":"main_hand",
                    "measurement":{**measurement,
                                   "representative_weapon_id":410}}]})
        self.assertIsNone(build._fresh_source_owner_selected_O_component(
            **{**call,"numeric":{"oil":[]}}))

if __name__=="__main__":unittest.main()
