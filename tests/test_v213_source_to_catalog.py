from __future__ import annotations

import copy
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runner"))

import v196_current_season_user_catalog as v196
import v213_source_to_catalog as v213


class SourceToCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gear_source = json.loads(
            (ROOT / "data/current_season_product_gear_db.json").read_text("utf8"))
        cls.tier_source = json.loads(
            (ROOT / "data/current_season_tier_itemsets.json").read_text("utf8"))
        cls.enchant_source = json.loads(
            (ROOT / "data/current_season_simc_enchant_candidates.json").read_text("utf8"))
        cls.runtime_classification = json.loads(
            (ROOT / "data/current_season_enchant_effect_classification.json").read_text("utf8"))

    def build_inputs(self):
        candidates = []
        for row in self.enchant_source["rows"]:
            item = dict(row)
            item["simc_token"] = item.pop("token")
            item["inventory_type_options"] = [
                i for i in range(1, 31)
                if item["inventory_type_mask"] & (1 << i)]
            item["user_selectable"] = False
            candidates.append(item)

        tier_classes = {}
        for class_name, row in self.tier_source["classes"].items():
            tier_classes[class_name] = {
                "allowed_class_mask": row["allowed_class_mask"],
                "item_set_id": row["item_set_id"],
                "names": dict(row["names"]),
                "pieces": dict(row["pieces"]),
            }

        food = [{"item_id": 700000 + i, "kind": "food"} for i in range(192)]
        potion = [{"item_id": 710000 + i, "kind": "potion"} for i in range(61)]
        embellishments = [{
            "kind": "embellishment_or_darkmoon",
            "actual_item_id": "UNRESOLVED",
            "ui_selectable": False,
        } for _ in range(20)]
        temporary = [{
            "enchant_id": 720000 + i,
            "simc_token": "temporary_test_" + str(i),
            "user_selectable": False,
        } for i in range(117)]

        season = {
            "schema": "v191_unified_patch_season_expansion_data_candidates_v1",
            "status": "SOURCE_COMBINED_NOT_YET_USER_SELECTABLE",
            "source_first": True,
            "automatic_ui_promotion": False,
            "native_calls": 0,
            "network_calls_by_compiler": 0,
            "game_build": "12.1.5.70575",
            "expansion_id": 11,
            "simc_revision": "710c2408bfd3ae4df71b8cd55cdf01f63fd6c926",
            "simc_generated_sources": {
                name: {
                    "source_build": "12.1.5.70575",
                    "declared_rows": 100 if name == "permanent_enchant" else 50,
                    "sha256": "6" * 64,
                }
                for name in ("permanent_enchant", "temporary_enchant", "gem_property")
            },
            "source_artifacts": {
                "v189": {
                    "schema": "v189_pinned_simc_effect_registration_candidates_v1",
                    "simc_commit": "710c2408bfd3ae4df71b8cd55cdf01f63fd6c926",
                    "source_sha256": "a" * 64,
                },
                "v190": {
                    "schema": "v190_same_build_consumable_item_candidates_v1",
                    "game_build": "12.1.5.70575",
                    "simc_revision": "710c2408bfd3ae4df71b8cd55cdf01f63fd6c926",
                    "simc_registration_sha256": "a" * 64,
                },
            },
            "sha256_by_input": {
                "gear": "1" * 64, "tier": "2" * 64, "budget": "3" * 64,
                "v189": "4" * 64, "v190": "5" * 64,
            },
            "related_source_counts": {
                "gear_item_candidates": len(self.gear_source["items"]),
                "tier_piece_ids": 65,
                "food_raw_item_candidates": len(food),
                "potion_raw_item_candidates": len(potion),
                "food_handler_registrations": 37,
                "potion_handler_registrations": 5,
                "embellishment_darkmoon_registrations": len(embellishments),
                "temporary_enchant_entries": 117,
                "gem_property_records": 2409,
            },
            "gear": {
                "count": len(self.gear_source["items"]),
                "candidates": copy.deepcopy(self.gear_source["items"]),
            },
            "tier": {
                "class_count": 13,
                "piece_count": 65,
                "classes": tier_classes,
            },
            "consumables": {
                "food": {"candidates": food, "stage": "DB2_ID_ONLY"},
                "potion": {"candidates": potion, "stage": "DB2_ID_ONLY"},
                "flask": {"stage": "FIXED_REFERENCE"},
                "augmentation_rune": {"stage": "PENDING"},
                "weapon_oils": {"stage": "PENDING"},
                "general_gems": {"stage": "PENDING"},
                "special_diamonds": {"stage": "PENDING"},
            },
            "embellishments": {"registered_effects": embellishments},
            "enchants": {
                "current_season_midnight": {
                    "count": 38, "highest_rank_candidates": candidates,
                },
                "temporary": {
                    "source_rows": 117, "highest_rank_candidates": temporary,
                },
            },
            "gem_properties": {"source_count": 2409, "stage": "PENDING"},
        }

        by_id = {x["enchant_id"]: x for x in candidates}
        classification_rows = []
        for compact in self.runtime_classification["rows"]:
            candidate = by_id[compact["enchant_id"]]
            static_components = [
                {"item_mod": name, "category": "CHMV_SECONDARY_RATING"}
                for name in compact["static_components"]
            ]
            spells = [
                {"driver_spell_id": spell_id, "effect_role": role}
                for spell_id, role in zip(
                    compact["driver_spell_ids"], compact["spell_effect_roles"])
            ]
            classification_rows.append({
                "token": compact["token"],
                "enchant_id": compact["enchant_id"],
                "quality_rank": candidate["quality_rank"],
                "item_class": candidate["item_class"],
                "inventory_type_mask": candidate["inventory_type_mask"],
                "item_subclass_mask": candidate["item_subclass_mask"],
                "static_components": static_components,
                "spell_effects": spells,
                "unknown_components": [],
                "effect_family": compact["effect_family"],
                "effect_summary": compact["effect_summary"],
                "static_chmv_rating_present_in_dbc":
                    compact["static_chmv_rating_present"],
                "static_chmv_stats": compact["static_chmv_stats"],
                "dynamic_chmv_proc_present_in_spell_text":
                    compact["dynamic_chmv_proc_present"],
                "dynamic_chmv_proc_roles": compact["dynamic_chmv_proc_roles"],
                "simc_effect_owner": compact["simc_effect_owner"],
                "simc_effect_reimplemented": compact["simc_effect_reimplemented"],
                "simc_custom_handlers": compact["simc_custom_handlers"],
                "simc_generic_or_unregistered_spell_count":
                    compact["simc_generic_or_unregistered_spell_count"],
                "native_E_evidence": {
                    "status": compact["native_E_status"],
                    "static_E": compact["native_E"],
                },
                "selection_status": compact["selection_status"],
            })

        classification = {
            "schema": "v211_current_season_enchant_effect_classification_v1",
            "status":
                "SOURCE_CLASSIFIED_NOT_GENERAL_NATIVE_ACCEPTANCE_OR_UI_PROMOTION",
            "season_game_build": "12.1.5.70575",
            "simc_commit": "710c2408bfd3ae4df71b8cd55cdf01f63fd6c926",
            "candidate_source_schema":
                "v191_unified_patch_season_expansion_data_candidates_v1",
            "candidate_source_artifact_id": None,
            "source_files": self.runtime_classification["source_files"],
            "simc_item_enchant_pipeline":
                self.runtime_classification["simc_item_enchant_pipeline"],
            "counts": self.runtime_classification["counts"],
            "native_calls": 0,
            "network_calls_by_classifier": 0,
            "automatic_ui_promotion": False,
            "simc_effect_reimplemented": False,
            "rows": classification_rows,
        }
        return season, classification

    def compile(self, season=None, classification=None):
        if season is None or classification is None:
            season, classification = self.build_inputs()
        return v213.compile_catalog(
            season, "a" * 64, classification, "b" * 64)

    def test_actual_source_rows_join_and_v196_preserves_approval_boundary(self):
        result = self.compile()
        repeat = self.compile()
        self.assertEqual(result["manifest_sha256"], repeat["manifest_sha256"])
        self.assertTrue(v213.verify_catalog(result))
        self.assertEqual(result["status"],
                         "SOURCE_TO_CATALOG_JOINED_NOT_USER_PUBLISHED")
        self.assertEqual(result["native_calls"], 0)
        self.assertEqual(result["network_calls"], 0)
        self.assertEqual(result["catalog"]["gear"]["count"], 511)
        self.assertEqual(result["catalog"]["tier"]["class_count"], 13)
        self.assertEqual(result["catalog"]["tier"]["piece_count"], 65)
        self.assertEqual(result["catalog"]["enchants"]["count"], 38)
        self.assertEqual(result["catalog"]["enchants"]["group_counts"], {
            "boots": 3, "chest": 4, "helm": 6, "ring": 9,
            "shoulders": 6, "weapon": 10,
        })
        self.assertEqual(result["v196_enchant_source"]["source_artifact_id"], None)
        self.assertTrue(all(not x["approved"]
                            for x in result["v196_enchant_source"]["rows"]))
        self.assertTrue(all(not x["ui_selectable"]
                            for x in result["catalog"]["enchants"]["items"]))

        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / "v213_source_to_catalog.json"
            path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf8")
            ui = v196.public_options(path)
        self.assertEqual(ui["enchant_candidates"]["total"], 38)
        self.assertEqual(ui["enchant_candidates"]["source_classified_count"], 38)
        self.assertEqual(
            [x["enchant_id"] for x in ui["enchant_candidates"]["items"]
             if x["ui_selectable"]], [7967])
        self.assertEqual(ui["source_catalog"]["manifest_sha256"],
                         result["manifest_sha256"])
        self.assertEqual(ui["source_catalog"]["summary"]["gear"]["count"], 511)
        self.assertEqual(ui["native_calls_now"], 0)
        self.assertFalse(ui["optimizer_or_cache_mutated"])

    def test_v905_optional_missing_dbc_id_preserves_catalog_and_blocks_proof(self):
        # Actual v241/v217/v211/v213/v196 and v216 original proof owner;
        # synthetic same-build source documents, not a real game build.
        import v211_enchant_source_effect_classification as classifier
        import v216_environment_build_coordinator as coordinator
        import v217_stage_execution_engine as stages
        import v241_fresh_source_stage_adapter as adapter
        from tests.test_v239_v211_fresh_season_dynamic_classifier import (
            BUILD, REV, fixture_source, put_sources)
        season,_=self.build_inputs()
        fresh,generated=fixture_source()
        season.update(game_build=BUILD,simc_revision=REV,
                      source_budget_state="NEW_SEASON_J_F_EVIDENCE_PENDING")
        season["sha256_by_input"]["budget"]=None
        for key in ("flask","general_gems"):
            season["consumables"][key]["reference"]=None
        for row in season["simc_generated_sources"].values():
            row["source_build"]=BUILD
        season["source_artifacts"]["v189"]["simc_commit"]=REV
        season["source_artifacts"]["v190"].update(
            game_build=BUILD,simc_revision=REV)
        season["enchants"].update(fresh["enchants"])
        generated["spell_item_enchantment.inc"]="\n".join(
            line for line in generated["spell_item_enchantment.inc"].splitlines()
            if not line.startswith("{ 91001,"))+"\n"
        with tempfile.TemporaryDirectory() as td:
            sessions_root=pathlib.Path(td)
            root=sessions_root/"_fresh_season_sources"/("wago_"+BUILD)
            src=root/"sources";src.mkdir(parents=True)
            manifest=put_sources(src,generated)
            manifest_path=root/"manifest.json"
            manifest_path.write_text(json.dumps(manifest),encoding="utf8")
            relative="fresh_source/v191_candidate.json"
            season_path=root/relative
            def write_season():
                season_path.parent.mkdir(parents=True,exist_ok=True)
                season_path.write_text(json.dumps(season),encoding="utf8")
            first=stages.execute_stage(
                root=root,stage_id="fresh-v191",stage_version="1",
                inputs={"synthetic_fixture":True},outputs={"candidate":relative},
                execute=write_season,
                validate=lambda paths: json.loads(
                    paths["candidate"].read_text("utf8"))==season)
            kwargs=dict(stage_root=root,simc_source_dir=src,
                        simc_manifest_path=manifest_path,
                        expected_game_build=BUILD,expected_simc_revision=REV,
                        v191_path=season_path)
            result=adapter.compile_fresh_candidate(**kwargs)
            path=pathlib.Path(result["source_catalog_path"])
            raw=path.read_bytes()
            catalog=json.loads(raw)
            self.assertTrue(v213.verify_catalog(catalog))
            self.assertEqual(catalog["catalog"]["gear"]["count"],
                             season["gear"]["count"])
            self.assertEqual(catalog["catalog"]["tier"]["piece_count"],65)
            self.assertEqual(catalog["catalog"]["consumables"],
                             season["consumables"])
            rows={r["enchant_id"]:r for r in catalog["enchant_classification"]["rows"]}
            pending=rows[91001]
            self.assertEqual(pending["effect_source_status"],
                             "OPTIONAL_PERMANENT_ENCHANT_DBC_ID_PENDING")
            self.assertIsNone(pending["static_chmv_rating_present_in_dbc"])
            self.assertIsNone(pending["native_E_evidence"]["static_E"])
            self.assertEqual(rows[91002]["dynamic_chmv_proc_roles"],
                             ["TEMPORARY_HASTE_RATING_PROC"])
            ui=v196.public_options(path)
            self.assertEqual(ui["enchant_candidates"]["source_classified_count"],1)
            self.assertEqual(ui["enchant_candidates"]["pending_dbc_count"],1)
            self.assertEqual(ui["enchant_candidates"]["selectable_count"],0)
            proofs=coordinator._v217_policy_A_source_relation_receipts(
                catalog=catalog,artifact_sha256=adapter.sha(raw),
                catalog_path=path,
                stage_attestations={"stage_root":str(root),"v191_stage":first,
                    "v211_stage":result["v211_stage"],"v213_stage":result["v213_stage"]},
                public_rows=ui["enchant_candidates"]["items"])
            self.assertEqual(set(proofs[91001]),{"source_relation"})
            self.assertIn("simc_input",proofs[91002])
            self.assertEqual(adapter.compile_fresh_candidate(**kwargs)[
                "v213_stage"]["status"],"REUSED_VERIFIED")
            self.assertEqual(path.read_bytes(),raw)
            # Continue through the original v216 preflight/staging and v212
            # install/reuse with synthetic, explicitly trusted budget inputs.
            # This is not a test of game-source or Native measurement.
            from v222_season_budget_contract import (
                SCHEMA as BUDGET_SCHEMA, STATS, explicit_no_oil_component)
            preflight=coordinator.preflight_new_season_source(
                source_catalog_path=path,expected_game_build=BUILD,
                expected_simc_revision=REV,target_ilevel=334,
                policy_A_v217_stages={"stage_root":str(root),
                    "v191_stage":first,"v211_stage":result["v211_stage"],
                    "v213_stage":result["v213_stage"]})
            compilation={**result,
                "status":"FRESH_V191_V211_V213_COMPILED_UNADMITTED",
                "v191_stage":first,"simc_revision":REV,
                "stage_root":str(root),"preflight_sha256":preflight["preflight_sha256"],
                "environment_ready":False}
            staged=coordinator._stage_source_environment_only(
                compilation=compilation,preflight=preflight,target_ilevel=334)
            def component(value,kind):
                return {"rating":value,"game_build":BUILD,
                    "source_catalog_manifest_sha256":catalog["manifest_sha256"],
                    "source_sha256":kind*64,
                    "source_verification":"VALID_SAME_SEASON_SOURCE"}
            zeros=dict.fromkeys(STATS,0)
            trusted_budget={"schema":BUDGET_SCHEMA,"game_build":BUILD,
                "simc_revision":REV,"target_ilevel":334,
                "source_catalog_manifest_sha256":catalog["manifest_sha256"],
                "source_catalog_artifact_sha256":adapter.sha(raw),
                "components":{"G":component(2800,"4"),"J":component(140,"5"),
                    "F":component(170,"6"),"O":explicit_no_oil_component(
                        game_build=BUILD,source_catalog_manifest_sha256=catalog["manifest_sha256"],
                        selected_oil_item_ids_by_hand={})},
                "fixed_L":zeros,"fixed_E":zeros,
                "G_reference_excludes_selected_E":True}
            install_args=dict(compilation=compilation,staged=staged,
                target_ilevel=334,trusted_policy_A_receipts_by_id=proofs)
            # A missing mandatory budget is still not installable.
            missing={k:v for k,v in trusted_budget["components"].items() if k!="J"}
            from v212_environment_manifest import EnvironmentBlocked
            with self.assertRaisesRegex(EnvironmentBlocked,
                        "FRESH_INSTALL_OFFICIAL_GJFO_RECONCILIATION_BLOCKED"):
                coordinator._install_verified_fresh_environment_only(
                    **install_args,trusted_budget_evidence={
                        **trusted_budget,"components":missing})
            installed=coordinator._install_verified_fresh_environment_only(
                **install_args,trusted_budget_evidence=trusted_budget)
            self.assertTrue(installed["environment_ready"])
            self.assertEqual(installed["official_T"],3110)
            self.assertEqual(installed["published_verified_option_count"],0)
            self.assertEqual(coordinator._install_verified_fresh_environment_only(
                **install_args,trusted_budget_evidence=trusted_budget)[
                    "stage_status"],"REUSED_VERIFIED")
            reuse=coordinator.find_verified_installed_season_environment(
                sessions_root,334,expected_game_build=BUILD)
            self.assertIsNotNone(reuse)
            self.assertEqual(reuse["installed_manifest_sha256"],
                             installed["manifest_sha256"])
            self.assertEqual(reuse["network_calls"],0)
            # Mandatory numeric callers still require every exact requested ID.
            with self.assertRaisesRegex(classifier.SourceBlocked,"COVERAGE_MISMATCH"):
                classifier.parse_dbc_rows(generated["spell_item_enchantment.inc"],{91001})
            # An absent entire shared file is not an optional row gap.
            (src/"spell_item_enchantment.inc").unlink()
            with self.assertRaisesRegex(stages.StageExecutionBlocked,
                                       "INPUT_MISSING_OR_TOO_LARGE"):
                adapter.compile_fresh_candidate(**kwargs)

    def test_v906_v281_reuses_original_temp_source_without_optional_bundle(self):
        # Original v217 stage, v229 source receipt and v281 physical join.
        # Only the full-item parser and HTTP transport are synthetic.
        from unittest import mock
        import v216_environment_build_coordinator as coordinator
        import v217_stage_execution_engine as stages
        import v229_simc_only_source_seed as seed
        import v281_consumable_simc_relation as relation
        from tests.test_v229_simc_only_source_seed import raw_sources
        from tests.test_v281_consumable_simc_relation import (
            BUILD, CSV, TEMP, SOURCE, FLASK, Response)
        from tests.test_v239_v211_fresh_season_dynamic_classifier import REV
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            folder=root/"source"/"v229_pinned_generated"
            raw=raw_sources(build=BUILD)
            raw["temporary_enchant.inc"]=TEMP
            doc=seed.inventory(raw,simc_revision=REV,expected_build=BUILD,
                expected_git_blob={k:seed.git_blob(v) for k,v in raw.items()},
                season_event="cold_start")
            def write():
                folder.mkdir(parents=True,exist_ok=True)
                for k,v in raw.items():(folder/k).write_bytes(v)
                (folder/seed.RECEIPT).write_text(json.dumps(doc),encoding="utf8")
            outputs={k:"source/v229_pinned_generated/"+k
                for k in (*raw,seed.RECEIPT)}
            stage=stages.execute_stage(root=root,
                stage_id="fresh-v229-pinned-simc-generated",
                stage_version="source-three-small-files-no-native-v1",
                inputs={"fixture":True},outputs=outputs,execute=write)
            pinned={"source_dir":str(folder),"source_stage":stage,
                    "simc_receipt_sha256":doc["receipt_sha256"]}
            path=root/"source"/"v280.json"
            path.write_text(json.dumps(SOURCE),encoding="utf8")
            src={"candidate_path":str(path),"source_stage":{
                "status":"EXECUTED_AND_SEALED","receipt_sha256":"a"*64}}
            full={"source_dir":str(root/"full"),"source_stage":{
                "status":"EXECUTED_AND_SEALED","receipt_sha256":"c"*64}}
            hits=[]
            def transport(req,timeout):
                hits.append(req.full_url);return Response(CSV)
            args=dict(stage_root=root,build=BUILD,consumables=src,
                pinned_generated=pinned,compiler_source={},
                full_simc_item_source=full,transport=transport)
            with mock.patch.object(relation,"_full_seed_identity",return_value="f"*64), \
                 mock.patch.object(relation,"_flask_from_sealed_item_data",
                                   return_value=(FLASK,"EXACT","f"*64)):
                collect=coordinator._collect_consumable_relation_from_existing_temp_source
                first=collect(**args)
                self.assertEqual(first["status"],"SIMC_CONSUMABLE_RELATIONS_SOURCE_ONLY",first)
                self.assertEqual(first["network_calls_by_stage"],1)
                self.assertIsNone(first["F"])
                self.assertIsNone(first["O"])
                candidate=pathlib.Path(first["candidate_path"])
                original=candidate.read_bytes()
                # Optional full source appears later. Reuse exact original
                # v281 receipt rather than refetching a large Wago CSV.
                optional=root/"optional";optional.mkdir()
                (optional/"temporary_enchant.inc").write_bytes(TEMP)
                args["compiler_source"]={"source_dir":str(optional),
                    "source_stage":{"status":"EXECUTED_AND_SEALED",
                                    "receipt_sha256":"b"*64}}
                again=collect(**args)
                self.assertEqual(again["source_stage"]["status"],"REUSED_VERIFIED",again)
                self.assertEqual(again["source_stage"]["receipt_sha256"],
                                 first["source_stage"]["receipt_sha256"])
                self.assertEqual(candidate.read_bytes(),original)
                self.assertEqual(len(hits),1)
                args["compiler_source"]={}
                (folder/"temporary_enchant.inc").write_bytes(TEMP+b"\n")
                blocked=collect(**args)
                self.assertEqual(blocked["status"],"CONSUMABLE_SIMC_RELATION_SOURCE_PENDING")
                self.assertEqual(blocked["reason"],"V906_ORIGINAL_TEMP_STAGE_OUTPUT_DRIFT")
                self.assertEqual(len(hits),1)

    def test_v907_shared_numeric_dbc_survives_optional_file_failure(self):
        import v275_pinned_simc_compiler_inputs as producer
        import v296_pinned_oil_static_rating_source as numeric
        from tests.test_v275_pinned_simc_compiler_inputs import PinnedSimcInputs
        from tests.test_v239_v211_fresh_season_dynamic_classifier import BUILD,REV
        fixture=PinnedSimcInputs()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        calls=[]
        def interrupted(req,timeout):
            calls.append(req.full_url)
            if req.full_url.endswith("/spelltext_data.inc"):
                raise OSError("optional source unavailable")
            return fixture.fetch(req,timeout)
        args=dict(stage_root=fixture.root,build=BUILD,pinned_simc=fixture.pin,
                  consumables=fixture.consumables)
        partial=producer.collect(**args,transport=interrupted)
        self.assertEqual(partial["status"],producer.STATUS_PENDING)
        self.assertIsNone(partial["source_dir"])
        self.assertFalse(partial["environment_ready"])
        self.assertTrue(numeric.has_pinned_dbc(partial))
        kw=dict(stage_root=fixture.root,game_build=BUILD,simc_revision=REV,
                enchant_ids={91001},include_source_rows=True)
        first=numeric.from_v275(pinned_source=partial,**kw)
        self.assertEqual(first["exact_enchant_source_rows"][0]["id"],91001)
        self.assertIsNone(first["O"])
        self.assertFalse(first["environment_ready"])
        before=fixture.calls["raw"]
        recovered=producer.collect(**args,transport=fixture.fetch)
        self.assertEqual(recovered["status"],
                         "PINNED_V211_AND_GENERATED_SOURCES_SEALED")
        self.assertEqual(fixture.calls["raw"]-before,4)
        self.assertEqual(numeric.from_v275(pinned_source=recovered,**kw),first)
        self.assertEqual(producer.collect(**args,transport=fixture.fetch)[
            "network_calls_by_stage"],0)
        shared_path=fixture.root/producer.SHARED_OUTPUTS[producer.SHARED_DBC]
        shared_path.write_bytes(b"tampered")
        with self.assertRaisesRegex(numeric.OilSourceBlocked,"SEALED_OUTPUT_DRIFT"):
            numeric.from_v275(pinned_source=partial,**kw)

    def test_v908_optional_bundle_missing_installs_base_and_preserves_generations(self):
        import v216_environment_build_coordinator as coordinator
        import v217_stage_execution_engine as stages
        import v241_fresh_source_stage_adapter as adapter
        import v274_zero_history_source_compiler_wiring as wiring
        import v275_pinned_simc_compiler_inputs as producer
        import v229_simc_only_source_seed as seed
        from v222_season_budget_contract import (
            SCHEMA as BUDGET_SCHEMA, STATS, explicit_no_oil_component)
        from v212_environment_manifest import EnvironmentBlocked
        from tests.test_v275_pinned_simc_compiler_inputs import PinnedSimcInputs
        from tests.test_v239_v211_fresh_season_dynamic_classifier import BUILD,REV
        fixture=PinnedSimcInputs()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        sessions_root=fixture.root.parent
        root=sessions_root/"_fresh_season_sources"/("wago_"+BUILD)
        root.parent.mkdir()
        fixture.root.rename(root)
        fixture.root=root
        fixture.folder=root/"source/v229_pinned_generated"
        fixture.effect_root=root/"source/v258_same_season_consumable"
        fixture.pin["source_dir"]=str(fixture.folder)
        fixture.consumables["candidate_path"]=str(fixture.effect_root/"v190.json")
        # Seal original v229 fixture bytes with actual v217 owner.
        outputs=fixture.pin["source_stage"]["output_paths"]
        source_bytes={k:(root/v).read_bytes() for k,v in outputs.items()}
        for v in outputs.values():(root/v).unlink()
        def write_seed():
            for k,v in outputs.items():(root/v).write_bytes(source_bytes[k])
        fixture.pin["source_stage"]=stages.execute_stage(root=root,
            stage_id="fresh-v229-pinned-simc-generated",
            stage_version="source-three-small-files-no-native-v1",
            inputs={"fixture":True},outputs=outputs,execute=write_seed)
        # Existing compiler input schemas; historical gear/tier IDs here
        # are deliberately synthetic fixtures with relabeled build metadata.
        gear=copy.deepcopy(self.gear_source);gear["season_build"]=BUILD
        tier=copy.deepcopy(self.tier_source);tier["retail_build"]=BUILD
        effects=json.loads((fixture.effect_root/"v189.json").read_text("utf8"))
        effects.update(auto_promote_to_user_ui=False,candidates={
            "food":[],"potion":[],"embellishment_or_darkmoon":[]})
        (fixture.effect_root/"v189.json").write_text(json.dumps(effects),encoding="utf8")
        physical={"schema":"v190_same_build_consumable_item_candidates_v1",
            "automatic_ui_promotion":False,"source":{"wago_snapshot_build":BUILD,
            "simc_revision":REV,"simc_registration_sha256":effects["source"]["sha256"]},
            "items":[{"item_id":500001,"kind":"food"},{"item_id":500002,"kind":"potion"}]}
        (fixture.effect_root/"v190.json").write_text(json.dumps(physical),encoding="utf8")
        gear_path=root/"source/gear.json";gear_path.write_text(json.dumps(gear),encoding="utf8")
        tier_path=root/"source/tier.json";tier_path.write_text(json.dumps(tier),encoding="utf8")
        (root/"wago").mkdir();(root/"wago/receipt.json").write_text("{}")
        # Authenticate original compiler input fixtures via actual v217.
        # The recovered compiler must locate those exact SHA-bound bytes
        # without a new DB2 collection or guessed source paths.
        def seal_inputs(sid,outputs):
            saved={k:(root/v).read_bytes() for k,v in outputs.items()}
            for v in outputs.values():(root/v).unlink()
            def write():
                for k,v in outputs.items():(root/v).write_bytes(saved[k])
            return stages.execute_stage(root=root,stage_id=sid,stage_version="fixture-v1",
                inputs={"fixture":True},outputs=outputs,execute=write)
        fixture.consumables["source_stage"]=seal_inputs(
            "fresh-v189-v190-consumable-source",{
                **fixture.consumables["source_stage"]["output_paths"],
                "candidate":"source/v258_same_season_consumable/v190.json"})
        gear_stage=seal_inputs("fresh-fixture-gear",{"candidate":"source/gear.json"})
        tier_stage=seal_inputs("fresh-fixture-tier",{"candidate":"source/tier.json"})
        def missing(req,timeout):
            if req.full_url.endswith("/permanent_enchant.inc"):
                raise OSError("optional permanent source unavailable")
            return fixture.fetch(req,timeout)
        # v911: one synthetic ring has exact unscaled E=30. Keep the
        # weapon's scaled/proc row unchanged. Update the fixture Git blob
        # owner, never change bytes after the compiler seals them.
        dbc_path=producer.COMPILER_INPUTS["spell_item_enchantment.inc"]
        dbc=fixture.remote[dbc_path]
        lines=dbc.splitlines(keepends=True)
        ring=next(i for i,line in enumerate(lines) if b"{ 91001," in line)
        lines[ring]=lines[ring].replace(b", -7, 0,",b", 0, 0,",1).replace(
            b"{ 5, 0, 0 }, { 0, 0, 0 }",b"{ 5, 0, 0 }, { 30, 0, 0 }",1).replace(
            b"0.8623f",b"0.0000f",1)
        updated_dbc=b"".join(lines)
        self.assertNotEqual(updated_dbc,dbc)
        fixture.remote[dbc_path]=updated_dbc
        for entries in fixture.trees.values():
            for entry in entries:
                if entry.get("sha")==seed.git_blob(dbc):
                    entry.update(sha=seed.git_blob(updated_dbc),size=len(updated_dbc))
        collect_args=dict(stage_root=root,build=BUILD,pinned_simc=fixture.pin,
                          consumables=fixture.consumables)
        partial=producer.collect(**collect_args,transport=missing)
        self.assertEqual(partial["status"],producer.STATUS_PENDING)
        def candidate(path):
            return {"candidate_path":str(path),"source_stage":{"status":"EXECUTED_AND_SEALED"}}
        collected={"schema":"v216_fresh_source_stage_v1","expected_game_build":BUILD,
            "snapshot_receipt_path":str(root/"wago/receipt.json"),
            "fresh_ordinary_gear":candidate(gear_path),
            "fresh_compiler_tier_source":candidate(tier_path),
            "fresh_food_potion_item_sources":fixture.consumables,
            "fresh_pinned_first_party_simc_source":fixture.pin,
            "fresh_pinned_v211_source":partial,
            "simc_source_collection_context":{"requested_game_event":"season_change"}}
        plan=wiring.discover(collected)
        self.assertEqual(plan["status"],"COLLECTED_BASE_COMPILER_INPUTS_COMPLETE_OPTIONAL_PENDING")
        # Missing a mandatory generated file must still prevent compile.
        gem=fixture.folder/"gem_data.inc";gem_raw=gem.read_bytes();gem.unlink()
        self.assertIsNone(wiring.discover(collected)["inputs"])
        gem.write_bytes(gem_raw)
        result=wiring.compile_collected(collected,compiler=adapter.compile_fresh_candidate)
        self.assertTrue(coordinator._fresh_compiled_core_inputs_available(result))
        self.assertFalse(coordinator._fresh_compiled_core_inputs_available(
            {**result,"missing":result["missing"]+["GENERATED_GEM"]}))
        self.assertFalse(coordinator._fresh_compiled_core_inputs_available(
            {**result,"v213_stage":{**result["v213_stage"],"stage_id":"fresh-v213"}}))
        path=pathlib.Path(result["source_catalog_path"]);raw=path.read_bytes()
        catalog=json.loads(raw)
        self.assertEqual(catalog["optional_permanent_enchants_status"],
                         "OPTIONAL_PERMANENT_ENCHANT_SOURCE_BUNDLE_PENDING")
        self.assertIsNone(catalog["source_join_audit"]["families"]["permanent_enchant_slot"]["source_rows"])
        self.assertEqual(catalog["catalog"]["tier"]["piece_count"],65)
        # Real sealed partial v213 and exact original gear/tier bytes must
        # reach the same v098 source linker used by user Start, not only the
        # v212 installation helper. No fake catalog verifier here.
        import v098_target_user_scenario_bootstrap as bootstrap
        originals={"catalog":str(path),"gear":str(gear_path),"tier":str(tier_path)}
        linked=bootstrap._v191_raw_gear_tier_link({"gear":gear,"tier":tier},originals,REV)
        self.assertEqual(linked["source_catalog_manifest_sha256"],catalog["manifest_sha256"])
        self.assertEqual(linked["source_catalog_artifact_sha256"],coordinator.digest(raw))
        self.assertFalse(linked["native_authorized"])
        wrong_name=root/adapter.generation_paths(False)["v213"][1]
        wrong_name.write_bytes(raw)
        try:
            with self.assertRaisesRegex(bootstrap.UserScenarioBlocked,
                    "SEASON_V191_ORIGINAL_CATALOG_GENERATION_DRIFT"):
                bootstrap._v191_raw_gear_tier_link({"gear":gear,"tier":tier},
                    {**originals,"catalog":str(wrong_name)},REV)
        finally:
            wrong_name.unlink()
        gear_raw=gear_path.read_bytes()
        gear_path.write_bytes(gear_raw+b" ")
        try:
            with self.assertRaisesRegex(bootstrap.UserScenarioBlocked,
                    "SEASON_V191_GEAR_RAW_SHA_OR_BYTES_DRIFT"):
                bootstrap._v191_raw_gear_tier_link({"gear":gear,"tier":tier},originals,REV)
        finally:
            gear_path.write_bytes(gear_raw)
        self.assertEqual(v196.public_options(path)["enchant_candidates"]["selectable_count"],0)
        self.assertEqual(wiring.compile_collected(collected,compiler=adapter.compile_fresh_candidate)[
            "v213_stage"]["status"],"REUSED_VERIFIED")
        def install(compiled):
            candidate_path=pathlib.Path(compiled["source_catalog_path"])
            candidate_raw=candidate_path.read_bytes()
            cat=json.loads(candidate_raw)
            att={"stage_root":str(root),**{k:compiled[k] for k in ("v191_stage","v211_stage","v213_stage")}}
            pre=coordinator.preflight_new_season_source(
                source_catalog_path=candidate_path,expected_game_build=BUILD,
                expected_simc_revision=REV,target_ilevel=334,policy_A_v217_stages=att)
            compilation={**compiled,"preflight_sha256":pre["preflight_sha256"]}
            staged=coordinator._stage_source_environment_only(
                compilation=compilation,preflight=pre,target_ilevel=334)
            def component(value,kind):
                return {"rating":value,"game_build":BUILD,
                    "source_catalog_manifest_sha256":cat["manifest_sha256"],
                    "source_sha256":kind*64,"source_verification":"VALID_SAME_SEASON_SOURCE"}
            zeros=dict.fromkeys(STATS,0)
            budget={"schema":BUDGET_SCHEMA,"game_build":BUILD,"simc_revision":REV,
                "target_ilevel":334,"source_catalog_manifest_sha256":cat["manifest_sha256"],
                "source_catalog_artifact_sha256":adapter.sha(candidate_raw),
                "components":{"G":component(2800,"4"),"J":component(140,"5"),"F":component(170,"6"),
                    "O":explicit_no_oil_component(game_build=BUILD,
                        source_catalog_manifest_sha256=cat["manifest_sha256"],
                        selected_oil_item_ids_by_hand={})},
                "fixed_L":zeros,"fixed_E":zeros,"G_reference_excludes_selected_E":True}
            kwargs=dict(compilation=compilation,staged=staged,target_ilevel=334,
                        trusted_policy_A_receipts_by_id={})
            missing_j={k:v for k,v in budget["components"].items() if k!="J"}
            with self.assertRaisesRegex(EnvironmentBlocked,"FRESH_INSTALL_OFFICIAL_GJFO_RECONCILIATION_BLOCKED"):
                coordinator._install_verified_fresh_environment_only(
                    **kwargs,trusted_budget_evidence={**budget,"components":missing_j})
            return coordinator._install_verified_fresh_environment_only(**kwargs,trusted_budget_evidence=budget)
        installed=install(result)
        self.assertTrue(installed["environment_ready"])
        self.assertEqual(installed["official_T"],3110)
        # Optional bundle recovers; original full compiler gets its own
        # immutable paths, not a rewrite of the installed partial artifact.
        retry_args=dict(sessions_root=sessions_root,game_build=BUILD,target_ilevel=334,
                        installed_manifest_sha256=installed["manifest_sha256"])
        before=fixture.calls["raw"]
        recovered=coordinator.refresh_existing_permanent_enchant_source(
            **retry_args,transport=fixture.fetch)
        self.assertEqual(recovered["status"],"PERMANENT_ENCHANT_SOURCE_RECOVERED_POLICY_A_PENDING",recovered)
        self.assertEqual(fixture.calls["raw"]-before,4)
        self.assertFalse(recovered["budget_rebuilt"])
        self.assertEqual(recovered["native_calls"],0)
        self.assertEqual(recovered["new_options_registered"],0)
        # Physical owner intentionally absent in this original fixture.
        # Recovery cannot publish options or fetch a substitute Wago source.
        self.assertEqual(recovered["policy_A_preparation"]["status"],
                         "RECOVERED_ENCHANT_POLICY_A_PREPARATION_PENDING")
        self.assertEqual(recovered["policy_A_preparation"]["prepared_option_count"],0)
        self.assertEqual(recovered["policy_A_preparation"]["network_calls"],0)
        again=coordinator.refresh_existing_permanent_enchant_source(
            **retry_args,transport=lambda *a,**kw:self.fail("NO_REPEAT_HTTP"))
        self.assertEqual(again["network_calls"],0)
        self.assertEqual(again["source_catalog_manifest_sha256"],recovered["source_catalog_manifest_sha256"])
        full={"source_catalog_path":str(root/adapter.generation_paths(False)["v213"][1])}
        self.assertNotEqual(full["source_catalog_path"],str(path))
        self.assertEqual(path.read_bytes(),raw)
        full_cat=json.loads(pathlib.Path(full["source_catalog_path"]).read_bytes())
        self.assertNotIn("optional_permanent_enchants_status",full_cat)
        self.assertEqual(full_cat["catalog"]["enchants"]["count"],2)
        # v911: recover physical quality from the original sealed raw
        # owners. These are synthetic Wago CSVs, not a new live source.
        from tests.test_v583_permanent_enchant_physical_source import csv_bytes, Resp
        expansion=full_cat["expansion_id"]
        def save(relative,raw):
            path=root/relative;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
            return relative
        wago={
            "Item":csv_bytes(("ID","ClassID","SubclassID"),
                [{"ID":990001,"ClassID":8,"SubclassID":0}]),
            "ItemSparse":csv_bytes(("ID","ExpansionID","Display_lang"),
                [{"ID":990001,"ExpansionID":expansion,"Display_lang":"Synthetic ring enchant"}]),
            "CraftingData":csv_bytes(("ID","Type"),[{"ID":9001,"Type":3}])}
        snapshot={"source":"wago.tools/db2","build":BUILD,
                  "tables":{k:{"sha256":adapter.sha(v),"bytes":len(v)} for k,v in wago.items()}}
        seal_inputs("fresh-wago-db2",{
            **{k:save("wago/"+k+".csv",raw) for k,raw in wago.items()},
            "receipt":save("wago/receipt.json",json.dumps(snapshot).encode())})
        relation=csv_bytes(("ItemID","ItemEffectID"),[{"ItemID":990001,"ItemEffectID":100}])
        effect=csv_bytes(("ID","SpellID","TriggerType"),[{"ID":100,"SpellID":777,"TriggerType":5}])
        spell=csv_bytes(("SpellID","Effect","EffectIndex","EffectMiscValue_0","DifficultyID"),
            [{"SpellID":777,"Effect":301,"EffectIndex":0,"EffectMiscValue_0":9001,"DifficultyID":0}])
        quality=csv_bytes(("ID","Rank","SpellItemEnchantmentID","ItemID","CraftingDataID"),
            [{"ID":1,"Rank":14,"SpellItemEnchantmentID":91001,"ItemID":990001,"CraftingDataID":9001}])
        seal_inputs("fresh-ordinary-gear-source-candidates",
                    {"effect":save("source/v911_ItemXItemEffect.csv",relation)})
        item_doc={"source":physical["source"],"item_use_spell_join":{
            "schema":coordinator.item_spell_bridge.SCHEMA,"game_build":BUILD,
            "relation_sha256":adapter.sha(relation),"item_effect_sha256":adapter.sha(effect)}}
        spell_doc={**item_doc,"simc_relation_source":{
            "schema":coordinator.consumable_simc_relation.SCHEMA,"game_build":BUILD}}
        seal_inputs("fresh-consumable-item-use-spell-source",{
            "item_effect":save("source/v911_ItemEffect.csv",effect),
            "candidate":save("source/v911_item.json",json.dumps(item_doc).encode())})
        spell_path=save("source/v911_SpellEffect.csv",spell)
        seal_inputs("fresh-consumable-simc-spell-effect-source",{
            "spell_effect":spell_path,
            "candidate":save("source/v911_spell.json",json.dumps(spell_doc).encode())})
        quality_calls=[]
        def fetch_quality(req,timeout):
            self.assertIn("CraftingDataEnchantQuality",req.full_url)
            quality_calls.append(req.full_url)
            return Resp(quality)
        def no_simc_http(*a,**kw):self.fail("NO_REPEAT_SIMC_HTTP")
        # Same-size raw corruption must not create a new physical proof.
        (root/spell_path).write_bytes(spell.replace(b"777",b"778"))
        blocked=coordinator.refresh_existing_permanent_enchant_source(
            **retry_args,transport=no_simc_http,quality_transport=fetch_quality)
        self.assertEqual(blocked["policy_A_preparation"]["status"],
                         "RECOVERED_ENCHANT_POLICY_A_PREPARATION_PENDING",blocked)
        self.assertEqual(blocked["policy_A_preparation"]["reason"],
                         "V583_RECOVERED_UPSTREAM_BYTES_DRIFT",blocked)
        self.assertEqual(blocked["new_options_registered"],0)
        (root/spell_path).write_bytes(spell)
        prepared=coordinator.refresh_existing_permanent_enchant_source(
            **retry_args,transport=no_simc_http,quality_transport=fetch_quality)
        self.assertEqual(prepared["policy_A_preparation"]["status"],
                         "RECOVERED_ENCHANT_POLICY_A_REGISTERED",prepared)
        self.assertEqual(prepared["policy_A_preparation"]["prepared_option_count"],1,prepared)
        self.assertEqual(len(quality_calls),1)
        self.assertEqual(prepared["new_options_registered"],1)
        self.assertEqual(prepared["status"],"PERMANENT_ENCHANT_RECOVERED_OPTIONS_REGISTERED")
        from v212_environment_manifest import (
            read_recovered_enchant_registration,preview_installed_selected_enchant_budget,
            preview_installed_selected_enchants_budget)
        import v096_unified_product_entry as entry
        install_path=pathlib.Path(installed["stage_output_path"])
        old_install_raw=install_path.read_bytes()
        original_doc=json.loads(old_install_raw)
        attached=read_recovered_enchant_registration(root,original_doc)
        self.assertEqual([row["enchant_id"] for row in attached["rows"]],[91001])
        budget_args=dict(document=original_doc,slot="finger1",item_id=268266,
                         enchant_id=91001,installed_path=install_path)
        auto=preview_installed_selected_enchant_budget(**budget_args)
        self.assertEqual(auto["base_B"],3140)
        self.assertEqual(auto["fixed_E"]["haste_rating"],30)
        manual=preview_installed_selected_enchant_budget(**budget_args,manual_final_T=3200)
        self.assertEqual(manual["final_T"],3200)
        both=[{"slot":"finger1","item_id":268266,"enchant_id":91001},
              {"slot":"finger2","item_id":268267,"enchant_id":91001}]
        double=preview_installed_selected_enchants_budget(
            document=original_doc,selected=both,installed_path=install_path)
        self.assertEqual(double["base_B"],3170)
        self.assertEqual(double["fixed_E"]["haste_rating"],60)
        double_manual=preview_installed_selected_enchants_budget(
            document=original_doc,selected=both,installed_path=install_path,manual_final_T=3200)
        self.assertEqual(double_manual["final_T"],3200)
        self.assertEqual(double_manual["fixed_E"]["haste_rating"],60)
        # A legacy direct-document preview must not discover a sibling
        # registration by guessing paths, nor change its old failure code.
        with self.assertRaisesRegex(EnvironmentBlocked,"EXACT_INSTALLED_REGISTRATION_REQUIRED"):
            preview_installed_selected_enchant_budget(
                **{**budget_args,"installed_path":root/"legacy-fixture.json"})
        self.assertEqual(auto["selected_identity"]["recovered_enchant_registration_sha256"],
                         attached["registry_sha256"])
        profile="finger1=id=268266,ilevel=334,enchant_id=91001\nfinger2=id=268267,ilevel=334\n"
        bound=entry._signed_installed_user_E0_profile(
            doc=original_doc,selected={"identity_sha256":auto["selected_identity_sha256"],
                "slot":"finger1","item_id":268266,"enchant_id":91001},
            profile=profile,user_final_T=None,installed_path=install_path)
        self.assertEqual(bound["fixed_E"],auto["fixed_E"])
        with self.assertRaises(entry.EntryBlocked):
            entry._signed_installed_user_E0_profile(
                doc=original_doc,selected={"identity_sha256":auto["selected_identity_sha256"],
                    "slot":"finger1","item_id":268266,"enchant_id":91001},
                profile=profile.replace("enchant_id=91001","enchant_id=91002"),
                user_final_T=None,installed_path=install_path)
        self.assertEqual(install_path.read_bytes(),old_install_raw)
        self.assertFalse(prepared["budget_rebuilt"])
        repeat=coordinator.refresh_existing_permanent_enchant_source(
            **retry_args,transport=no_simc_http,quality_transport=no_simc_http)
        self.assertEqual(repeat["network_calls"],0)
        self.assertEqual(repeat["new_options_registered"],0)
        self.assertEqual(repeat["status"],"PERMANENT_ENCHANT_RECOVERED_OPTIONS_REUSED")
        self.assertEqual(repeat["policy_A_preparation"]["prepared_options_sha256"],
                         prepared["policy_A_preparation"]["prepared_options_sha256"])
        # Simulate the existing v217 interrupted-write boundary: intent
        # persisted, registry bytes present, final COMPLETE not yet written.
        sid="permanent-enchant-install-"+original_doc["manifest_sha256"]
        receipt_path=root/".stage_receipts"/(sid+".json")
        saved=stages._read_receipt(receipt_path)
        intent=stages._seal({k:v for k,v in saved.items() if k not in
            ("receipt_sha256","outputs","recovered_from_interruption","status")}|
            {"status":"RUNNING"})
        stages._atomic_write(receipt_path,(stages.canonical(intent)+"\n").encode("utf8"))
        with self.assertRaises(ValueError):read_recovered_enchant_registration(root,original_doc)
        resumed=coordinator.refresh_existing_permanent_enchant_source(
            **retry_args,transport=no_simc_http,quality_transport=no_simc_http)
        self.assertEqual(resumed["status"],"PERMANENT_ENCHANT_RECOVERED_OPTIONS_REGISTERED",resumed)
        self.assertEqual(resumed["network_calls"],0)
        self.assertEqual(read_recovered_enchant_registration(root,original_doc)["registry_sha256"],
                         attached["registry_sha256"])
        self.assertTrue(stages._read_receipt(receipt_path)["recovered_from_interruption"])
        # Exact saved install lookup continues to resolve the partial bytes
        # even after the full catalog appears.
        old=coordinator.find_verified_installed_season_environment(
            sessions_root,334,expected_game_build=BUILD,
            expected_installed_manifest_sha256=installed["manifest_sha256"],
            exact_catalog_documents=True)
        self.assertIsNotNone(old)
        self.assertEqual(old[1]["manifest_sha256"],catalog["manifest_sha256"])
        # v909: original web GET and worker/session source resolution must
        # keep using the partial generation, even after the full appears.
        import v106_user_session_controller as worker
        session=sessions_root/"0123456789abcdef0123"
        session.mkdir()
        identity={"current_season_source_catalog":
                    worker.source_catalog_identity(path,REV),
                  "fresh_v212_installed_manifest_sha256":installed["manifest_sha256"],
                  "simc_revision":REV}
        self.assertEqual(worker._installed_source_paths(identity,session),(path,None))
        # Web-specific assertions belong to the web-enabled CI. The
        # core source, installed identity and budget assertions always run.
        import importlib.util
        with self.subTest(scope="actual_web_option_catalog"):
            if any(importlib.util.find_spec(name) is None for name in ("fastapi","httpx")):
                self.skipTest("web dependencies absent; focused web CI runs HTTP assertions")
            import v113_local_web_api as web
            from fastapi.testclient import TestClient
            app=web.create_app(root=sessions_root,token="v909-offline")
            client=TestClient(app,base_url="http://127.0.0.1:8765")
            headers={"x-simc-local-token":"v909-offline","origin":"http://127.0.0.1:8765"}
            query={"game_build":BUILD,"target_ilevel":334,
                   "installed_manifest_sha256":installed["manifest_sha256"]}
            response=client.get("/api/v1/season-option-catalog",params=query,headers=headers)
            self.assertEqual(response.status_code,200,response.text)
            body=response.json()
            self.assertEqual(body.get("source_scope"),"VERIFIED_INSTALLED_V212_OPTION_CATALOG",body)
            self.assertEqual(body["source_catalog"]["manifest_sha256"],catalog["manifest_sha256"])
            self.assertEqual(body["enchant_candidates"]["selectable_count"],0)
            registered=body["verified_installed_enchant_registrations"]
            self.assertEqual([x["enchant_id"] for x in registered["items"]],[91001],registered)
            self.assertEqual(registered["items"][0]["physical_scroll_item_id"],990001)
            self.assertEqual(registered["items"][0]["verified_fixed_E"]["haste_rating"],30)
            self.assertEqual([x["enchant_id"] for x in registered["installed_E0_final_finger_candidates"]],[91001])
            # A damaged optional registration cannot disable the base catalog.
            attachment_path=root/"source"/("permanent-enchant-install-"+original_doc["manifest_sha256"]+".json")
            attachment_raw=attachment_path.read_bytes()
            attachment_path.write_bytes(attachment_raw.replace(b'"91001":990001',b'"91001":990002'))
            self.assertNotEqual(attachment_path.read_bytes(),attachment_raw)
            damaged=client.get("/api/v1/season-option-catalog",params=query,headers=headers).json()
            self.assertEqual(damaged["source_scope"],"VERIFIED_INSTALLED_V212_OPTION_CATALOG")
            self.assertEqual(damaged["verified_installed_enchant_registrations"]["items"],[])
            with self.assertRaises(ValueError):preview_installed_selected_enchant_budget(**budget_args)
            attachment_path.write_bytes(attachment_raw)
        # A corrupt unrelated full catalog cannot mask the exact valid
        # partial install. Conversely corrupt exact bytes cannot fall back.
        full_path=pathlib.Path(full["source_catalog_path"])
        full_bytes=full_path.read_bytes()
        full_path.write_bytes(b"invalid unrelated generation")
        self.assertEqual(worker._installed_source_paths(identity,session),(path,None))
        self.assertIsNotNone(coordinator.find_verified_installed_season_environment(
            sessions_root,334,expected_game_build=BUILD,
            expected_installed_manifest_sha256=installed["manifest_sha256"]))
        full_path.write_bytes(full_bytes)
        path.write_bytes(b"invalid exact generation")
        with self.assertRaises(worker.SessionBlocked):
            worker._installed_source_paths(identity,session)
        self.assertIsNone(coordinator.find_verified_installed_season_environment(
            sessions_root,334,expected_game_build=BUILD,
            expected_installed_manifest_sha256=installed["manifest_sha256"]))
        path.write_bytes(raw)
        # No fake ordinary complete catalog can have zero candidates.
        fake=copy.deepcopy(catalog);fake.pop("optional_permanent_enchants_status")
        fake["manifest_sha256"]=v213.sha(v213.canonical({
            k:v for k,v in fake.items() if k!="manifest_sha256"}).encode("utf8"))
        with self.assertRaises(v213.CatalogBlocked):v213.verify_catalog(fake)

    def test_required_effect_option_survives_installed_candidate_projection(self):
        import v167_product_season_gear_adapter as gear
        season,classification=self.build_inputs()
        row=next(x for x in season["gear"]["candidates"]
                 if x["category"]=="special_effect_gear_candidate")
        row.update(season_list_basis="SEALED_CONTEXT_FREE_EFFECT_OPTION",
                   required_options={"bonus_id":"987654"})
        result=self.compile(season,classification)
        self.assertTrue(v213.verify_catalog(result))
        public=gear.public_installed_v213_candidates(
            result,installed_manifest_sha256="c"*64)
        selected=next(x for x in public["choices"]["special_effect_gear_candidate"]
                      if x["item_id"]==row["item_id"])
        self.assertEqual(selected["required_options"],{"bonus_id":"987654"})
        self.assertEqual(public["count"],season["gear"]["count"])
        self.assertIs(public["full_season_completeness_confirmed"],False)
        del row["required_options"]
        with self.assertRaisesRegex(ValueError,"PRODUCT_REQUIRED_EFFECT_OPTION_INVALID"):
            self.compile(season,classification)

    def test_join_audit_reports_source_proof_vs_missing_item_links(self):
        result = self.compile()
        audit = result["source_join_audit"]
        self.assertEqual(audit["schema"], "v213_source_join_audit_v1")
        families = audit["families"]
        self.assertEqual(families["gear_inventory_slot"]["source_rows"], 511)
        self.assertEqual(families["gear_inventory_slot"]["pending_rows"], 0)
        self.assertEqual(families["permanent_enchant_slot"]["source_rows"], 38)
        self.assertEqual(families["permanent_enchant_slot"]["source_resolved_rows"], 28)
        self.assertEqual(families["permanent_enchant_slot"]["pending_rows"], 10)
        self.assertEqual(families["embellishment_effect_item_slot"]["pending_rows"], 20)
        self.assertEqual(families["temporary_enchant_weapon_hand"]["pending_rows"], 117)
        self.assertEqual(families["gem_property_item"]["pending_rows"], 2409)
        self.assertEqual(len(audit["unresolved_dependencies"]), 4)
        self.assertFalse(audit["user_selection_granted"])
        self.assertEqual(audit["native_calls"], 0)
        self.assertTrue(v213.verify_catalog(result))

    def test_source_key_retention_without_gem_item_id_invention(self):
        season,classification=self.build_inputs()
        season["gem_properties"]["source_records"]=[
            {"gem_property_id":8801,"enchant_id":701,
             "color_mask":2,"minimum_ilevel":0}
            for _ in range(2409)]
        season["enchants"]["temporary"]["source_records"]=[
            {"enchant_id":9000+i,"quality_rank":1,
             "effect_spell_id":20000+i,"simc_token":"oil_"+str(i)}
            for i in range(117)]
        compiled=self.compile(season,classification)
        gem=compiled["source_join_audit"]["families"]["gem_property_item"]
        temp=compiled["source_join_audit"]["families"]["temporary_enchant_weapon_hand"]
        self.assertEqual(gem["raw_key_rows_available"],2409)
        self.assertEqual(gem["distinct_source_keys"],1)
        self.assertEqual(gem["duplicate_source_key_rows"],2408)
        self.assertEqual(gem["pending_rows"],2409)
        self.assertEqual(temp["distinct_source_keys"],117)
        self.assertEqual(temp["pending_rows"],117)
        self.assertEqual(gem["item_ids_confirmed"],0)
        self.assertTrue(v213.verify_catalog(compiled))

        invalid=copy.deepcopy(season)
        invalid["gem_properties"]["source_records"].pop()
        with self.assertRaisesRegex(v213.CatalogBlocked,
                                    "JOIN_SOURCE_RECORD_COUNT_DRIFT"):
            self.compile(invalid,classification)
        invented=copy.deepcopy(season)
        invented["gem_properties"]["source_records"][0]["gem_item_id"]=123456
        with self.assertRaisesRegex(v213.CatalogBlocked,
                                    "JOIN_SOURCE_RECORD_INVALID"):
            self.compile(invented,classification)

    def test_source_key_conflict_retained_as_ambiguity(self):
        season,classification=self.build_inputs()
        a={"gem_property_id":12,"enchant_id":23,
           "color_mask":2,"minimum_ilevel":0}
        b={**a,"enchant_id":24}
        season["gem_properties"]["source_records"]=[a,b]+[
            {**a,"gem_property_id":10000+i} for i in range(2407)]
        output=self.compile(season,classification)
        family=output["source_join_audit"]["families"]["gem_property_item"]
        self.assertEqual(family["conflicting_source_key_rows"],1)
        self.assertEqual(family["status"],"SOURCE_JOIN_PENDING")
        self.assertEqual(family["pending_rows"],2409)

    def test_join_audit_detects_source_gear_unknown_without_granting_selection(self):
        season, classification = self.build_inputs()
        season["gear"]["candidates"][0]["inventory_type"] = 999
        result = self.compile(season, classification)
        audit = result["source_join_audit"]
        self.assertEqual(
            audit["families"]["gear_inventory_slot"]["pending_rows"], 1)
        self.assertIn("SOURCE_JOIN_PENDING:GEAR_INVENTORY_TYPE_UNKNOWN",
                      audit["unresolved_dependencies"])
        self.assertEqual(
            audit["families"]["gear_inventory_slot"]["unresolved_item_ids_sample"],
            [158344])
        self.assertFalse(audit["user_selection_granted"])

    def test_recomputed_digest_cannot_hide_false_join_audit_claim(self):
        result = self.compile()
        result["source_join_audit"]["families"]["gem_property_item"]["pending_rows"] = 0
        payload = {k: v for k, v in result.items() if k != "manifest_sha256"}
        result["manifest_sha256"] = v213.sha(v213.canonical(payload).encode("utf8"))
        with self.assertRaisesRegex(v213.CatalogBlocked,
                                    "V213_SOURCE_JOIN_AUDIT_DRIFT"):
            v213.verify_catalog(result)

    def test_unknown_gear_inventory_type_is_retained_as_pending(self):
        season, classification = self.build_inputs()
        season["gear"]["candidates"][0]["inventory_type"] = 999
        result = self.compile(season, classification)
        self.assertEqual(result["catalog"]["gear"]["unresolved_count"], 1)
        self.assertIn("UNKNOWN_INVENTORY_TYPE_999",
                      result["catalog"]["gear"]["slot_group_counts"])
        self.assertIn("GEAR_SLOT_UNKNOWN:158344",
                      result["catalog"]["gear"]["unresolved"])

    def test_enchant_mask_drift_blocks_exact_join(self):
        season, classification = self.build_inputs()
        season["enchants"]["current_season_midnight"]["highest_rank_candidates"][0][
            "inventory_type_options"] = []
        with self.assertRaisesRegex(v213.CatalogBlocked,
                                    "V191_ENCHANT_MASK_OPTIONS_DRIFT"):
            self.compile(season, classification)

    def test_missing_or_mismatched_classification_blocks(self):
        season, classification = self.build_inputs()
        classification["rows"][0]["token"] = "enchant_boots__wrong_source"
        with self.assertRaisesRegex(v213.CatalogBlocked,
                                    "EXACT_ENCHANT_IDENTITY_JOIN_MISSING"):
            self.compile(season, classification)

    def test_build_or_revision_mismatch_blocks(self):
        season, classification = self.build_inputs()
        classification["season_game_build"] = "12.1.5.70576"
        with self.assertRaisesRegex(v213.CatalogBlocked, "GAME_BUILD_MISMATCH"):
            self.compile(season, classification)

    def test_manifest_digest_detects_catalog_mutation_and_source_identity_change(self):
        season, classification = self.build_inputs()
        original = v213.compile_catalog(season, "a" * 64, classification, "b" * 64)
        changed_source = v213.compile_catalog(season, "c" * 64, classification, "b" * 64)
        self.assertNotEqual(original["manifest_sha256"],
                            changed_source["manifest_sha256"])
        result = original
        result["catalog_summary"]["gear"]["count"] = 0
        with self.assertRaisesRegex(v213.CatalogBlocked, "DIGEST_MISMATCH"):
            v213.verify_catalog(result)


if __name__ == "__main__":
    unittest.main()
