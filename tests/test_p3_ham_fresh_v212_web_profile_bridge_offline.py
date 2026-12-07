"""P3-HAM: fresh v212-installed source reaches web user planning without Native."""
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import v113_local_web_api as web


class VerifiedFreshWebProfileBridge(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)/"runs"
        self.root.mkdir()
        self.jobs=web.LocalJobs(self.root)
        self.build="12.1.5.70783"
        self.digest="a"*64
        self.catalog_digest="b"*64
        fresh=self.root/"_fresh_season_sources"/("wago_"+self.build)/"fresh_source"
        fresh.mkdir(parents=True)
        self.catalog=fresh/"v213_candidate_catalog.json"
        self.catalog.write_text(json.dumps(
            {"game_build":self.build,"manifest_sha256":self.catalog_digest}))
        raw_digest=hashlib.sha256(self.catalog.read_bytes()).hexdigest()
        self.installed=fresh/("v212_installed_"+self.digest[:20]+".json")
        self.installed_doc={
            "manifest_sha256":self.digest,"game_build":self.build,
            "target_ilevel":334,
            "source_catalog_artifact_sha256":raw_digest,
            "source_catalog_manifest_sha256":self.catalog_digest}
        self.installed.write_text(json.dumps(self.installed_doc))
        self.original={
            "normal_build_entry":True,
            "zero_history_build":{"environment_ready":True},
            "source_compilation":{
                "status":"FRESH_V191_V211_V213_COMPILED_UNADMITTED",
                "source_catalog_path":str(self.catalog),
                "stage_root":str(fresh.parent),
                "simc_revision":"abcdef0",
                "v191_original_gear_tier_source_paths":{},
                "v098_source_only_profile_inputs_unadmitted":{},
                "physical_gem_layout_unadmitted":{},
                "physical_gem_J_arithmetic_unadmitted":{},
                "selected_v221_gem_item_relation_unadmitted":{},
                "preflight_sha256":self.catalog_digest,
                "verified_environment_install":{
                    "stage_output_path":str(self.installed),
                    "manifest_sha256":self.digest,
                    "official_T":3107,"environment_ready":True}},
            "fresh_one_spec_simc_representative":{"candidate_path":"probe"}}

    def verified_install(self, **updates):
        # Synthetic response from the original v216 verified-reuse owner,
        # not a claim these test-only v212 bytes have been authenticated.
        return {"status":"VERIFIED_INSTALLED_SAME_SEASON_SOURCE_REUSED",
                "installed_manifest_sha256":self.digest,
                "installed_source_game_build":self.build,
                "target_ilevel":334,"environment_ready":True,
                "environment_installed":True,
                "selected_oil_item_ids_by_hand":{},**updates}

    def remember(self):
        with (
            mock.patch.object(web.environment_manifest,
                              "verify_fresh_installed_environment"),
            mock.patch.object(
                web.environment_build,
                "find_verified_installed_season_environment",
                return_value={"installed_manifest_sha256":self.digest})
        ):
            return self.jobs.remember_verified_fresh_environment(self.original)

    def test_legacy_common_source_metadata_extension_preserves_sealed_install(self):
        # Genuine v212/v217 installation with synthetic component evidence.
        # Keep this integration in the existing web-dependency test suite.
        from runner import v213_source_to_catalog as source_bridge
        from runner import v212_environment_manifest as p
        from runner import v216_environment_build_coordinator as environment_build
        from runner import v222_season_budget_contract as gjfo
        from tests.test_v240_v211_v213_fresh_catalog_handoff import SameFreshCatalogChain
        root=self.root/"legacy_common"
        root.mkdir()
        # The shared fixture normally loads its source data in setUpClass.
        # Calling a helper directly does not run unittest class fixtures.
        SameFreshCatalogChain.setUpClass()
        try:
            season,classification=SameFreshCatalogChain().inputs(root)
        finally:
            try:
                SameFreshCatalogChain.tearDownClass()
            finally:
                SameFreshCatalogChain.doClassCleanups()
        catalog=source_bridge.compile_catalog(season,"a"*64,classification,"b"*64)
        artifact_sha=p.sha(p.canonical(catalog).encode("utf8"))
        stage_root=root/"_fresh_season_sources"/("wago_"+catalog["game_build"])
        source_path=stage_root/"fresh_source/v213_candidate_catalog.json"
        source_path.parent.mkdir(parents=True)
        source_path.write_bytes(p.canonical(catalog).encode("utf8"))
        preflight={
            "schema":"v216_new_season_source_preflight_v1",
            "status":"FRESH_SOURCE_CANDIDATES_VALID_GJFO_PENDING_NOT_INSTALLED",
            "game_build":catalog["game_build"],"simc_revision":catalog["simc_revision"],
            "source_artifact_sha256":artifact_sha,
            "source_catalog_manifest_sha256":catalog["manifest_sha256"],
            "environment_ready":False,"approved_new_choices":0,
            "G":None,"J":None,"F":None,"O":None,"B":None,"T":None,
            "requires":["G/J/F/O_VERIFIED_SOURCE_RECEIPTS"]}
        preflight["preflight_sha256"]=p.sha(p.canonical(preflight).encode("utf8"))
        compilation={
            "status":"FRESH_V191_V211_V213_COMPILED_UNADMITTED",
            "simc_revision":catalog["simc_revision"],
            "preflight_sha256":preflight["preflight_sha256"],
            "environment_ready":False,"stage_root":str(stage_root),
            "source_catalog_path":str(source_path),
            **{key:{"status":"REUSED_VERIFIED","receipt_sha256":str(i)*64}
               for i,key in enumerate(("v191_stage","v211_stage","v213_stage"),1)}}
        staged=environment_build._stage_source_environment_only(
            compilation=compilation,preflight=preflight,target_ilevel=334)
        def component(value,kind):
            return {"rating":value,"game_build":catalog["game_build"],
                    "source_catalog_manifest_sha256":catalog["manifest_sha256"],
                    "source_sha256":kind*64,"source_verification":"VALID_SAME_SEASON_SOURCE"}
        zeros={stat:0 for stat in gjfo.STATS}
        trusted_budget={"schema":gjfo.SCHEMA,"game_build":catalog["game_build"],
            "simc_revision":catalog["simc_revision"],
            "source_catalog_manifest_sha256":catalog["manifest_sha256"],
            "source_catalog_artifact_sha256":artifact_sha,"target_ilevel":334,
            "components":{"G":component(2800,"4"),"J":component(140,"5"),
                          "F":component(170,"6"),"O":gjfo.explicit_no_oil_component(
                game_build=catalog["game_build"],source_catalog_manifest_sha256=catalog["manifest_sha256"],
                selected_oil_item_ids_by_hand={})},
            "fixed_L":zeros,"fixed_E":zeros,"G_reference_excludes_selected_E":True}
        first=environment_build._install_verified_fresh_environment_only(
            compilation=compilation,staged=staged,trusted_budget_evidence=trusted_budget,
            target_ilevel=334,trusted_policy_A_receipts_by_id={})
        self.assertTrue(first["environment_ready"])
        # Legacy installed-profile compatibility: actual v212 install,
        # v217 original snapshot and optional metadata extension. Source
        # locator content is synthetic here; its physical file seals
        # are independently checked by v216 before selected preparation.
        job=web.LocalJobs(root)
        original_runtime={"normal_build_entry":True,
            "zero_history_build":{"environment_ready":True},
            "source_compilation":{**compilation,
                "verified_environment_install":first}}
        job._verified_fresh_profile_result=original_runtime
        old=job.persist_verified_fresh_profile()
        self.assertEqual(old["status"],"EXECUTED_AND_SEALED")
        key=first["manifest_sha256"]
        docs=source_path.parent
        legacy=docs/("v113_profile_"+key[:20]+".json")
        old_bytes=legacy.read_bytes()
        reference={"owner":{"component":{"game_build":catalog["game_build"]},
                     "source_catalog_artifact_sha256":artifact_sha},
                   "revision":catalog["simc_revision"],"catalog_path":str(source_path)}
        request={"class":"mage","spec":"frost","target_ilevel":334}
        self.assertIsNone(web._verified_common_preparation_sources(root,reference,request))
        context={"schema":"v216_common_preparation_source_references_v1",
                 "game_build":catalog["game_build"],"simc_revision":catalog["simc_revision"],
                 "catalog_artifact_sha256":artifact_sha,"sources":{"fixture":True}}
        job._verified_fresh_profile_result={**original_runtime,
                                           "common_preparation_sources":context}
        upgraded=job.persist_verified_fresh_profile()
        self.assertEqual(upgraded["status"],"REUSED_VERIFIED")
        self.assertTrue(upgraded["common_preparation_metadata_extension_saved"])
        self.assertEqual(legacy.read_bytes(),old_bytes)
        extension=docs/("v113_common_sources_"+key[:20]+".json")
        extension_bytes=extension.read_bytes()
        self.assertEqual(web._verified_common_preparation_sources(root,reference,request),context)
        # The legacy profile omits its level; authenticate its ORIGINAL
        # install for common source locators, independent of the new level
        # and weapon track. No G component or runtime approval is returned.
        source_only={**reference,"owner":None,"source_anchor":{
            "game_build":catalog["game_build"],"source_catalog_artifact_sha256":artifact_sha}}
        for changed in ({**request,"target_ilevel":335},
                        {**request,"class":"warrior","spec":"fury","target_ilevel":333}):
            for locator in (reference,source_only):
                self.assertEqual(web._verified_common_preparation_sources(root,locator,changed),context)
        self.assertNotIn("G",context)
        self.assertNotIn("environment_ready",context)
        self.assertIsNone(web._verified_common_preparation_sources(root,{**reference,"revision":"wrong"},request))
        extension.write_bytes(extension_bytes+b" ")
        self.assertIsNone(web._verified_common_preparation_sources(root,reference,request))
        self.assertEqual(legacy.read_bytes(),old_bytes)
        self.assertIsNotNone(environment_build.find_verified_installed_season_environment(
            root,334,expected_game_build=catalog["game_build"]))
        extension.write_bytes(extension_bytes)

    def test_only_original_verified_v212_receipt_is_accepted(self):
        self.assertEqual(self.remember(),self.digest)
        result=self.jobs._verified_fresh_profile_result
        self.assertEqual(result["source_compilation"][
            "verified_environment_install"]["manifest_sha256"],self.digest)
        self.assertTrue(result["normal_build_entry"])
        self.assertEqual(result["verified_target_ilevel"],334)
        with (
            mock.patch.object(web.environment_manifest,
                              "verify_fresh_installed_environment"),
            mock.patch.object(
                web.environment_build,
                "find_verified_installed_season_environment",
                return_value={"installed_manifest_sha256":"e"*64})
        ):
            with self.assertRaises(web.environment_manifest.EnvironmentBlocked):
                self.jobs.remember_verified_fresh_environment(self.original)

    def test_fresh_plan_uses_verified_profile_owner_not_legacy_v216(self):
        self.remember()
        source=self.jobs._verified_fresh_profile_result
        binfile=self.root/"simc.exe"
        binfile.write_bytes(b"fake executable never executed")
        controls=web.sessions.standard_controls()
        # This sealed v212 fixture has explicit O=0; a hand-only positive
        # request must not be silently assigned this no-oil environment.
        controls["oil_hands"]=[]
        params=web.UserRequest(controls=controls,binary=str(binfile),
                               revision="abcdef0",current_season_product=True,
                               installed_season_game_build=self.build)
        folder=self.root/("a"*20)
        folder.mkdir()
        user_result={"plan":{"class":"paladin","spec":"retribution",
                             "base_B":3107,"fixed_O":{},
                             "final_T":3107,"native_limit":6}}
        with (
            mock.patch.object(self.jobs,"load_fresh_profile_for_user",
                              return_value=source) as exact_install,
            mock.patch.object(web.sessions,"store_session",return_value=folder)
                as store,
            mock.patch.object(web.profile_stage,"build_or_reuse",
                              return_value=(user_result,{})) as stage,
            mock.patch.object(self.jobs,"_fresh_environment_summary",
                              return_value={"status":"READY"}) as summary
        ):
            response=self.jobs.plan(params)
        self.assertEqual(response["status"],"READY_ZERO_NATIVE")
        self.assertEqual(response["native_calls"],0)
        # New-season v212 proof does not certify all 26 DPS with the
        # unrelated historical v176 physical-Native receipt.
        self.assertFalse(response["plan"]["v176_26_of_26_base_physical_native"])
        exact_install.assert_called_once_with(
            334,self.build,selected_oil_hands=[],
            selected_oil_item_ids_by_hand=None)
        self.assertEqual(store.call_args.kwargs[
            "fresh_installed_manifest_sha256"],self.digest)
        self.assertEqual(store.call_args.kwargs[
            "source_catalog_path"],self.catalog)
        self.assertIs(stage.call_args.kwargs[
            "verified_fresh_environment_result"],source)
        summary.assert_called_once()
        self.assertEqual(response["environment_manifest"]["status"],"READY")

    def test_missing_fury_track_reports_actionable_budget_source_not_generic(self):
        # Reproduce a real user case: a general v212 install exists,
        # but the selected Fury dual-2H G track has not been installed.
        # Do not create a session, call SimC, or silently borrow G.
        variants=(
            (("warrior","fury"),None,
             "WEB_FRESH_FURY_DISTINCT_G_AUTO_BUDGET_SOURCE_REQUIRED"),
            (("mage","frost"),None,
             "WEB_SELECTED_INSTALLED_SEASON_BUILD_NOT_FOUND"),
            (("warrior","fury"),3500,
             "WEB_SELECTED_INSTALLED_SEASON_BUILD_NOT_FOUND"),
        )
        binary=self.root/"not-executed-simc.exe"
        binary.write_bytes(b"NOT_EXECUTED")
        with (mock.patch.object(self.jobs,"load_fresh_profile_for_user",
                                return_value=None) as installed,
              mock.patch.object(web.sessions,"store_session") as store,
              mock.patch.object(web.subprocess,"Popen") as native):
            for pair,manual_T,expected in variants:
                with self.subTest(spec=pair,manual_T=manual_T):
                    controls=web.sessions.standard_controls(pair)
                    controls["oil_hands"]=[]
                    controls["final_T"]=manual_T
                    request=web.UserRequest(
                        controls=controls,binary=str(binary),
                        revision="abcdef0",current_season_product=True,
                        installed_season_game_build=self.build)
                    with self.assertRaises(web.HTTPException) as rejected:
                        self.jobs.plan(request)
                    self.assertEqual(rejected.exception.status_code,422)
                    self.assertEqual(rejected.exception.detail["code"],expected)
            self.assertEqual(installed.call_count,len(variants))
            store.assert_not_called()
            native.assert_not_called()

    def test_fury_fresh_auto_G_stops_before_session_manual_T_can_proceed(self):
        # The installed Ret normal G cannot become Fury's dual-2H budget.
        self.remember()
        source=self.jobs._verified_fresh_profile_result
        binary=self.root/"simc-fury.exe"
        binary.write_bytes(b"FAKE_BINARY_NO_NATIVE")
        controls=web.sessions.standard_controls(("warrior","fury"))
        controls["oil_hands"]=[]
        automatic=web.UserRequest(controls=controls,binary=str(binary),
            revision="abcdef0",current_season_product=True,
            installed_season_game_build=self.build)
        with (mock.patch.object(self.jobs,"load_fresh_profile_for_user",
                                return_value=source),
              mock.patch.object(web.sessions,"store_session") as store,
              mock.patch.object(web.profile_stage,"build_or_reuse") as stage):
            from fastapi import HTTPException
            with self.assertRaises(HTTPException) as rejected:
                self.jobs.plan(automatic)
            self.assertEqual(rejected.exception.status_code,422)
            self.assertEqual(rejected.exception.detail["code"],
                "WEB_FRESH_FURY_DISTINCT_G_AUTO_BUDGET_SOURCE_REQUIRED")
            store.assert_not_called()
            stage.assert_not_called()
        manual={**controls,"final_T":3400}
        chosen=web.UserRequest(controls=manual,binary=str(binary),
            revision="abcdef0",current_season_product=True,
            installed_season_game_build=self.build)
        folder=self.root/("b"*20)
        folder.mkdir()
        result={"plan":{"class":"warrior","spec":"fury",
                        "base_B":3400,"fixed_O":{},"final_T":3400,
                        "native_limit":6}}
        with (mock.patch.object(self.jobs,"load_fresh_profile_for_user",
                                return_value=source),
              mock.patch.object(web.sessions,"store_session",
                                return_value=folder) as store,
              mock.patch.object(web.profile_stage,"build_or_reuse",
                                return_value=(result,{})) as stage,
              mock.patch.object(self.jobs,"_fresh_environment_summary",
                                return_value={"status":"READY"})):
            planned=self.jobs.plan(chosen)
        self.assertEqual(planned["plan"]["base_B"],3400)
        self.assertEqual(planned["plan"]["final_T"],3400)
        self.assertEqual(planned["native_calls"],0)
        store.assert_called_once()
        stage.assert_called_once()

    def test_fury_scoped_installed_G_reaches_existing_user_stage_no_native(self):
        # v212's exact Fury tag is produced by the original v216/v277 owner;
        # this mocked web boundary checks only routing, not its Native proof.
        self.remember()
        scoped={**self.installed_doc,
                "official_G_reference_track":"fury_dual_2h",
                "official_G_profile_receipt_sha256":"e"*64}
        self.installed.write_text(json.dumps(scoped))
        binfile=self.root/"scoped_simc.exe"
        binfile.write_bytes(b"NOT_EXECUTED")
        controls=web.sessions.standard_controls(("warrior","fury"))
        controls["oil_hands"]=[]
        request=web.UserRequest(
            controls=controls,binary=str(binfile),revision="abcdef0",
            current_season_product=True,
            installed_season_game_build=self.build)
        source=self.jobs._verified_fresh_profile_result
        folder=self.root/("c"*20);folder.mkdir()
        result={"plan":{"class":"warrior","spec":"fury",
                        "base_B":3350,"fixed_O":{},"final_T":3350,
                        "native_limit":6}}
        with (mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment"),
              mock.patch.object(self.jobs,"load_fresh_profile_for_user",
                                return_value=source) as load,
              mock.patch.object(web.sessions,"store_session",
                                return_value=folder) as store,
              mock.patch.object(web.profile_stage,"build_or_reuse",
                                return_value=(result,{})) as stage,
              mock.patch.object(self.jobs,"_fresh_environment_summary",
                                return_value={"status":"READY"})):
            planned=self.jobs.plan(request)
        self.assertEqual(planned["plan"]["final_T"],3350)
        self.assertEqual(planned["native_calls"],0)
        self.assertFalse(planned["plan"]["v176_26_of_26_base_physical_native"])
        self.assertEqual(load.call_args.kwargs[
            "required_reference_G_track"],"fury_dual_2h")
        store.assert_called_once()
        stage.assert_called_once()

    def test_user_pinned_installed_build_reaches_sealed_v212_profile(self):
        """Positive selection: same exact build to short/long-run core.

        The original v212 owner and session SHA are reused; no SimC starts.
        """
        self.remember()
        source=self.jobs._verified_fresh_profile_result
        binary=self.root/"pinned-simc.exe"
        binary.write_bytes(b"no-native")
        controls=web.sessions.standard_controls()
        controls["oil_hands"]=[]
        params=web.UserRequest(
            controls=controls,binary=str(binary),revision="abcdef0",
            current_season_product=True,
            installed_season_game_build=self.build)
        folder=self.root/("a"*20)
        folder.mkdir()
        plan={"plan":{"class":"paladin","spec":"retribution",
                      "base_B":3107,"fixed_O":{},"final_T":3107,
                      "native_limit":6}}
        with (mock.patch.object(self.jobs,"load_fresh_profile_for_user",
                                return_value=source) as restore,
              mock.patch.object(web.retail_build_source,"discover",
                                side_effect=AssertionError("NO_LIVE_BUILD_GUESS")),
              mock.patch.object(web.sessions,"store_session",
                                return_value=folder) as seal,
              mock.patch.object(web.profile_stage,"build_or_reuse",
                                return_value=(plan,{})),
              mock.patch.object(self.jobs,"_fresh_environment_summary",
                                return_value={"status":"READY"})):
            response=self.jobs.plan(params)
        self.assertEqual(response["status"],"READY_ZERO_NATIVE")
        self.assertEqual(response["native_calls"],0)
        restore.assert_called_once_with(
            334,self.build,selected_oil_hands=[],
            selected_oil_item_ids_by_hand=None)
        self.assertEqual(seal.call_args.kwargs[
            "fresh_installed_manifest_sha256"],self.digest)

    def test_manual_final_t_changes_real_v106_session_cache_identity(self):
        """User-facing target must never reuse a different-T DPS session."""
        fake=self.root/"simc.bin"
        fake.write_bytes(b"native-not-executed")
        variants=[]
        for chosen in (None,3107,3500,3501):
            controls=web.sessions.standard_controls()
            controls["final_T"]=chosen
            user=web.sessions.user_scenario(controls)
            self.assertEqual(user["target"]["final_T"],chosen)
            with (
                mock.patch.object(web.sessions,"source_catalog_identity",
                    return_value={"source_catalog_sha256":"c"*64}),
                mock.patch.object(web.sessions.profile_stage,
                    "session_identity",
                    return_value={"identity_sha256":"e"*64})
            ):
                key,identity=web.sessions.session_key(
                    user,fake,"abcdef0",current_season_product=True,
                    source_catalog_path=self.catalog,
                    fresh_installed_manifest_sha256=self.digest)
            self.assertEqual(identity[
                "fresh_v212_installed_manifest_sha256"],self.digest)
            self.assertEqual(identity["user"]["target"]["final_T"],chosen)
            variants.append(key)
        self.assertEqual(len(set(variants)),len(variants))

    def test_v479_basic_four_gems_no_oil_manual_T_source_to_result_contract(self):
        """One P1-A default flow, with synthetic DPS isolated from Native proof.

        Reuse the verified-v212 source-owner fixture. Exercise actual web
        planning with the same exact source SHA, four-gem/no-oil selection,
        authoritative manual T, and existing 95%-only result adapter.
        The staged profile and DPS observations here are synthetic, so this
        must not be counted as a newly observed Native or full USER-E2E.
        """
        import v293_local_longrun_session as longrun

        self.remember()
        source=self.jobs._verified_fresh_profile_result
        source["source_compilation"]["physical_gem_layout_unadmitted"]={
            "schema":"v271_user_socket_gem_layout_stage_v1",
            "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
            "special_gem_id":None,"socket_total":4,
            "ordinary_gem_ids":[101,102,103,104]}
        binary=self.root/"simc-v479.bin"
        binary.write_bytes(b"offline fixture never executed")
        controls=web.sessions.standard_controls()
        controls["oil_hands"]=[]
        controls["final_T"]=3500
        user=web.sessions.user_scenario(controls)
        self.assertEqual(user["target"],{"ilevel":334,"final_T":3500})
        self.assertEqual(len(user["trinkets"]),2)
        self.assertEqual(user["oil_hands"],[])
        request=web.UserRequest(
            controls=controls,binary=str(binary),revision="abcdef0",
            current_season_product=True,
            installed_season_game_build=self.build,
            installed_manifest_sha256=self.digest,
            user_socket_total=4,user_special_gem_id=None)
        folder=self.root/("c"*20)
        folder.mkdir()
        staged={"plan":{"class":user["character"]["class"],
                        "spec":user["character"]["spec"],
                        "base_B":3500,"final_T":3500,
                        "fixed_O":{},"native_limit":6}}
        with (mock.patch.object(self.jobs,"load_fresh_profile_for_user",
                                return_value=source) as exact_source,
              mock.patch.object(web.sessions,"store_session",
                                return_value=folder) as seal,
              mock.patch.object(web.profile_stage,"build_or_reuse",
                                return_value=(staged,{"native_calls":0})) as profile,
              mock.patch.object(self.jobs,"_fresh_environment_summary",
                                return_value={"status":"READY"}) as environment,
              mock.patch.object(web.subprocess,"Popen",
                                side_effect=AssertionError("NO_DPS_NATIVE"))):
            prepared=self.jobs.plan(request)
        exact_source.assert_called_once_with(
            334,self.build,selected_oil_hands=[],
            selected_oil_item_ids_by_hand=None,
            required_gem_layout={"socket_total":4,"special_gem_id":None},
            expected_installed_manifest_sha256=self.digest)
        seal.assert_called_once()
        self.assertEqual(seal.call_args.kwargs[
            "fresh_installed_manifest_sha256"],self.digest)
        self.assertEqual(seal.call_args.args[0]["target"]["final_T"],3500)
        self.assertEqual(profile.call_args.kwargs[
            "verified_fresh_environment_result"],source)
        environment.assert_called_once()
        self.assertEqual(prepared["status"],"READY_ZERO_NATIVE")
        self.assertEqual(prepared["native_calls"],0)
        self.assertEqual(prepared["plan"]["final_T"],3500)
        self.assertEqual(prepared["plan"]["base_B"],3500)
        self.assertEqual(prepared["plan"]["fixed_O"],{})

        # Use the actual v293->v113 UI result adapter with synthetic values;
        # no claim that these numbers were obtained from a SimC run.
        stats={"crit_rating":875,"haste_rating":1050,
               "mastery_rating":875,"versatility_rating":700}
        observed={"confidence_for_display":0.95,
                  "no_global_optimum_proof":True,
                  "summary":{"final_T":3500,"underlying_B":3500,
                             "fixed_O":{},"observed_best_T":stats,
                             "observed_best_dps":10000.0,
                             "observed_best_sem":100.0,
                             "observed_unique_targets":1,
                             "material_alternatives":[]},
                  "confirmed_selected_pair_95":None}
        display=longrun.user_result(observed)
        self.assertEqual(display["final_T"],prepared["plan"]["final_T"])
        self.assertEqual(display["base_B"],prepared["plan"]["base_B"])
        self.assertEqual(display["fixed_O"],prepared["plan"]["fixed_O"])
        self.assertEqual(sum(display["observed_first_choice"][
            "absolute_rating_T"].values()),3500)
        self.assertEqual(display["confidence_level"],0.95)
        self.assertFalse(display["global_optimum_proven"])
        self.assertFalse(display["confirmation_pair_direction_supported_at_95"])

    def test_exact_oil_id_uses_verified_installed_variant_not_hand_guess(self):
        """Exact oil IDs require the matching signed v212 variant, not O=0."""
        self.remember()
        with mock.patch.object(
            web.environment_manifest,"verify_fresh_installed_environment"
        ):
            self.jobs.persist_verified_fresh_profile()
        selected={"main_hand":245678}
        # An old O=0 install and one selected-O install coexist. The direct
        # per-receipt path must never take a first-match shortcut.
        digest="c"*64
        docs=self.installed.parent
        chosen=docs/("v212_installed_"+digest[:20]+".json")
        chosen.write_text(json.dumps({
            "manifest_sha256":digest,"game_build":self.build,
            "target_ilevel":334,
            "official_O_physical_source":{
                "selected_oil_item_ids_by_hand":selected}}))
        (docs/("v113_profile_"+digest[:20]+".json")).write_text(
            json.dumps({"environment_result":{}}))
        verified=self.verified_install(
            installed_manifest_sha256=digest,selected_oil_item_ids_by_hand=selected)
        with (
            mock.patch.object(
                web.environment_manifest,"verify_fresh_installed_environment"),
            mock.patch.object(
                web.environment_build,
                "find_verified_installed_season_environment",
                return_value=verified) as lookup,
            mock.patch.object(
                self.jobs,"restore_verified_fresh_profile",
                return_value={"verified_target_ilevel":334}) as restore
        ):
            result=self.jobs.load_fresh_profile_for_user(
                334,self.build,selected_oil_hands=["main_hand"],
                selected_oil_item_ids_by_hand=selected)
        self.assertEqual(result["verified_target_ilevel"],334)
        lookup.assert_called_once_with(
            self.jobs.root,334,expected_game_build=self.build,
            selected_oil_item_ids_by_hand=selected,
            expected_installed_manifest_sha256=digest)
        restore.assert_called_once_with(
            target_ilevel=334,game_build=self.build,
            selected_oil_item_ids_by_hand=selected,
            expected_installed_manifest_sha256=digest,
            required_gem_layout=None,_verified_install=verified,
            _candidate_snapshot=(
                (docs/("v113_profile_"+digest[:20]+".json")).read_bytes(),
                {"environment_result":{}}))
        self.assertIs(restore.call_args.kwargs["_verified_install"],verified)

    def test_exact_oil_selection_requires_same_hands_and_real_install(self):
        """No O=0 substitution or legacy fallback for a named positive oil."""
        fake=self.root/"simc.exe"
        fake.write_bytes(b"never executed")
        controls=web.sessions.standard_controls()
        controls["oil_hands"]=["main_hand"]
        form=web.UserRequest(
            controls=controls,binary=str(fake),revision="abcdef0",
            current_season_product=True,
            selected_oil_item_ids_by_hand={"off_hand":245678})
        with self.assertRaises(web.HTTPException) as error:
            self.jobs.plan(form)
        self.assertEqual(error.exception.status_code,422)
        self.assertEqual(error.exception.detail["code"],
                         "WEB_FRESH_EXACT_OIL_HAND_ID_SELECTION_INVALID")
        form=form.model_copy(update={
            "selected_oil_item_ids_by_hand":{"main_hand":245678}})
        with self.assertRaises(web.HTTPException) as error:
            self.jobs.plan(form)
        self.assertEqual(error.exception.detail["code"],
                         "WEB_FRESH_SELECTED_OIL_ITEM_IDS_NOT_INSTALLED")
        longrun=web.LongRunStartRequest(
            controls=controls,binary=str(fake),revision="abcdef0",
            selected_oil_item_ids_by_hand={"main_hand":245678})
        self.assertEqual(longrun.selected_oil_item_ids_by_hand,
                         {"main_hand":245678})

    def test_saved_session_restores_exact_oil_ids_using_existing_sealed_proof(self):
        """Read-only form restore cannot invent a different physical oil."""
        folder=self.root/("e"*20)
        generated=folder/"generated"
        generated.mkdir(parents=True)
        controls=web.sessions.standard_controls()
        controls["oil_hands"]=["main_hand"]
        user=web.sessions.user_scenario(controls)
        (folder/"user.json").write_text(json.dumps(user))
        identity={"schema":web.sessions.SCHEMA,"user":user,
                  "simc_revision":"abcdef0",
                  "fresh_v212_installed_manifest_sha256":self.digest}
        (folder/"V106_SESSION_IDENTITY.json").write_text(json.dumps(identity))
        manifest={"native_revision":"abcdef0",
                  "native_binary":"fake-simc-not-executed",
                  "static_cache_json":None}
        (generated/"manifest.json").write_text(json.dumps(manifest))
        selected={"main_hand":245678}
        summary={"fresh_v212_installed_manifest_sha256":self.digest,
                 "game_build":self.build}
        with (
            mock.patch.object(self.jobs,"_read_environment_summary",
                              return_value=summary) as read,
            mock.patch.object(self.jobs,"_verify_environment_dependencies",
                              return_value=selected) as checked
        ):
            result=self.jobs.inputs(folder)
        self.assertEqual(result["verified_oil_item_ids_by_hand"],selected)
        self.assertEqual(result["installed_season_game_build"],self.build)
        self.assertFalse(result["native_called"])
        read.assert_called_once_with(folder)
        checked.assert_called_once_with(summary,folder)
        identity.pop("fresh_v212_installed_manifest_sha256")
        (folder/"V106_SESSION_IDENTITY.json").write_text(json.dumps(identity))
        with mock.patch.object(
            self.jobs,"_verify_environment_dependencies",
            side_effect=AssertionError("OLD_SESSION_SHOULD_NOT_VERIFY_FRESH")
        ):
            old=self.jobs.inputs(folder)
        self.assertEqual(old["verified_oil_item_ids_by_hand"],{})
        self.assertIsNone(old["installed_season_game_build"])
        self.assertFalse(old["native_called"])

    def test_start_resume_uses_original_v217_installed_manifest_sha(self):
        folder=self.root/("f"*20)
        folder.mkdir()
        (folder/"V106_SESSION_IDENTITY.json").write_text(json.dumps(
            {"fresh_v212_installed_manifest_sha256":self.digest}))
        summary={"fresh_v212_installed_manifest_sha256":self.digest,
                 "target_ilevel":334,"game_build":self.build}
        with mock.patch.object(web.environment_manifest,
                               "verify_fresh_installed_environment"), \
             mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value={"installed_manifest_sha256":self.digest}):
            self.jobs._verify_environment_dependencies(summary,folder)
        (folder/"V106_SESSION_IDENTITY.json").write_text(json.dumps(
            {"fresh_v212_installed_manifest_sha256":"f"*64}))
        with mock.patch.object(web.environment_manifest,
                               "verify_fresh_installed_environment"), \
             mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value={"installed_manifest_sha256":self.digest}):
            with self.assertRaises(web.environment_manifest.EnvironmentBlocked):
                self.jobs._verify_environment_dependencies(summary,folder)


    def test_fresh_restart_enforces_source_G_track_before_worker(self):
        # A saved plan may be resumed after the original in-memory Build
        # is gone. The same sealed v212 SHA cannot fund a different spec G.
        folder=self.root/("f"*20)
        folder.mkdir()
        identity=folder/"V106_SESSION_IDENTITY.json"
        summary={"fresh_v212_installed_manifest_sha256":self.digest,
                 "target_ilevel":334,"game_build":self.build}
        cases=(
            (("warrior","fury"),None,"general",False),
            (("warrior","fury"),None,"fury_dual_2h",True),
            (("warrior","fury"),3500,"general",True),
            (("mage","frost"),None,"fury_dual_2h",False),
            (("mage","frost"),None,"general",True),
        )
        with (mock.patch.object(web.environment_manifest,
                                "verify_fresh_installed_environment"),
              mock.patch.object(
                  web.environment_build,
                  "find_verified_installed_season_environment",
                  return_value={"installed_manifest_sha256":self.digest}),
              mock.patch.object(web.subprocess,"Popen") as native):
            for pair,manual_T,track,accepted in cases:
                with self.subTest(spec=pair,manual_T=manual_T,track=track):
                    controls=web.sessions.standard_controls(pair)
                    controls["final_T"]=manual_T
                    user=web.sessions.user_scenario(controls)
                    identity.write_text(json.dumps({
                        "user":user,
                        "fresh_v212_installed_manifest_sha256":self.digest}))
                    installed={**self.installed_doc}
                    if track=="fury_dual_2h":
                        installed["official_G_reference_track"]=track
                    self.installed.write_text(json.dumps(installed))
                    if accepted:
                        self.assertEqual(
                            self.jobs._verify_environment_dependencies(
                                summary,folder),{})
                    else:
                        with self.assertRaisesRegex(
                            web.environment_manifest.EnvironmentBlocked,
                            "WEB_FRESH_SESSION_G_REFERENCE_TRACK_MISMATCH"):
                            self.jobs._verify_environment_dependencies(
                                summary,folder)
                    native.assert_not_called()

    def test_v217_source_snapshot_recovers_fresh_new_session_after_restart(self):
        with (
            mock.patch.object(web.environment_manifest,
                              "verify_fresh_installed_environment"),
            mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value=self.verified_install())
        ):
            self.jobs.remember_verified_fresh_environment(self.original)
            receipt=self.jobs.persist_verified_fresh_profile()
            self.assertEqual(receipt["status"],"EXECUTED_AND_SEALED")
            self.assertEqual(receipt["new_native_calls"],0)
            again=self.jobs.persist_verified_fresh_profile()
            self.assertEqual(again["status"],"REUSED_VERIFIED")
            restarted=web.LocalJobs(self.root)
            self.assertIsNone(restarted._verified_fresh_profile_result)
            recovered=restarted.restore_verified_fresh_profile(
                target_ilevel=334,game_build=self.build)
            self.assertEqual(recovered["verified_target_ilevel"],334)
            self.assertEqual(recovered["source_compilation"][
                "verified_environment_install"]["manifest_sha256"],self.digest)
            self.assertEqual(restarted._current_fresh_game_build,self.build)
            # A second application process needs neither source collection
            # nor fresh G/F Native to serve new user planning.
            user_result={"plan":{"class":"paladin","spec":"retribution",
                                 "base_B":3107,"fixed_O":{},
                                 "final_T":3107,"native_limit":6}}
            fake=self.root/"simc.bin"
            fake.write_bytes(b"offline fixture never executed")
            folder=self.root/("c"*20)
            folder.mkdir()
            controls=web.sessions.standard_controls()
            controls["oil_hands"]=[]
            form=web.UserRequest(controls=controls,
                binary=str(fake),revision="abcdef0",
                current_season_product=True,
                installed_season_game_build=self.build)
            with (
                mock.patch.object(web.sessions,"store_session",
                                  return_value=folder) as store,
                mock.patch.object(web.profile_stage,"build_or_reuse",
                    return_value=(user_result,{})) as stage,
                mock.patch.object(restarted,"_fresh_environment_summary",
                                  return_value={"status":"READY"})
            ):
                response=restarted.plan(form)
            self.assertEqual(response["status"],"READY_ZERO_NATIVE")
            self.assertEqual(response["native_calls"],0)
            self.assertEqual(store.call_args.kwargs[
                "fresh_installed_manifest_sha256"],self.digest)
            self.assertEqual(stage.call_args.kwargs[
                "verified_fresh_environment_result"][
                    "verified_target_ilevel"],334)

    def test_restarted_snapshot_tampering_blocks_and_does_not_rebuild(self):
        with (
            mock.patch.object(web.environment_manifest,
                              "verify_fresh_installed_environment"),
            mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value={"installed_manifest_sha256":self.digest})
        ):
            self.jobs.remember_verified_fresh_environment(self.original)
            self.jobs.persist_verified_fresh_profile()
            root,_,relative=self.jobs._verified_profile_stage(
                self.installed_doc)
            target=root/relative
            raw=json.loads(target.read_text(encoding="utf8"))
            raw["environment_result"]["verified_target_ilevel"]=335
            target.write_bytes((web.stage_engine.canonical(raw)+"\n").encode("utf8"))
            restarted=web.LocalJobs(self.root)
            with self.assertRaises(web.stage_engine.StageExecutionBlocked):
                restarted.restore_verified_fresh_profile(
                    target_ilevel=334,game_build=self.build)

    def test_verified_prior_environment_without_snapshot_stays_no_native(self):
        with (
            mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value={"installed_manifest_sha256":self.digest,
                              "installed_source_game_build":self.build,
                              "selected_oil_item_ids_by_hand":{},
                              "target_ilevel":334,"environment_ready":True,
                              "environment_installed":True,
                              "G":2850,"J":92,"F":165,"B":3107,"T":3107}),
            mock.patch.object(web.environment_build,"build_environment") as build,
            mock.patch.object(web.environment_manifest,
                              "verify_fresh_installed_environment")
        ):
            result=self.jobs.build_season_environment(
                game_build=self.build,target_ilevel=334)
            self.assertTrue(result["environment_ready"])
            self.assertFalse(result["verified_v113_profile_source_restored"])
            self.assertIsNone(self.jobs._verified_fresh_profile_result)
            build.assert_not_called()
            self.assertIsNone(self.jobs.load_fresh_profile_for_user(
                334,explicit_build=self.build))
            # An older environment without a v113 profile snapshot retains
            # its previous source-backed browser path (no new Native).


    def test_v487_auto_core_recovers_real_v113_snapshot_without_worker(self):
        """Verify actual v113 seal/restore after the original Build resumes.

        The only mocked producer is the expensive original v216 Build and
        its authenticated v212 verifier. The v113 snapshot is written via
        real v217 stage execution and verified after process restart.
        This is offline source-bound replay, NOT fresh v216/Native E2E.
        """
        original={**self.original,"status":"VERIFIED_BASE_REBUILT",
                  "environment_ready":True,"environment_installed":True,
                  "installed_manifest_sha256":self.digest,"native_calls":0}
        original["source_compilation"]={
            **original["source_compilation"],
            "physical_gem_layout_unadmitted":{
                "schema":"v271_user_socket_gem_layout_stage_v1",
                "status":"PHYSICAL_GEMS_STAGED_SOURCE_AND_SOCKET_PROOFS_PENDING",
                "special_gem_id":None,"socket_total":4,
                "ordinary_gem_ids":[101,102,103,104]}}
        budget=self.verified_install(G=2850,J=92,F=165,B=3107,T=3107)
        binary=self.root/"offline-simc.exe"
        binary.write_bytes(b"fixture-not-executed")
        snapshot=self.installed.parent/("v113_profile_"+self.digest[:20]+".json")
        self.assertFalse(snapshot.exists())
        with (mock.patch.object(web.environment_manifest,
                  "verify_fresh_installed_environment"),
              mock.patch.object(web.environment_build,
                  "find_verified_installed_season_environment",
                  return_value=budget),
              mock.patch.object(web.environment_build,
                  "build_environment",return_value=original) as build,
              mock.patch.object(self.jobs.source_credential_store,
                  "load",return_value=None),
              mock.patch.object(self.jobs,
                  "_with_verified_ko_localization",
                  side_effect=lambda build,level,result,**kwargs:result),
              mock.patch.object(web.subprocess,"Popen",
                  side_effect=AssertionError("NO_NATIVE_WORKER"))):
            recovered=self.jobs.build_season_environment(
                game_build=self.build,target_ilevel=334,
                auto_initial_core_build=True,
                auto_initial_core_simc_binary=str(binary))
            self.assertTrue(recovered["environment_ready"])
            self.assertEqual(build.call_count,1)
            self.assertTrue(snapshot.is_file())
            stage_receipt=self.installed.parent.parent/".stage_receipts"/(
                "fresh-v113-profile-"+self.digest[:20]+".json")
            self.assertTrue(stage_receipt.is_file())
            self.assertEqual(self.jobs._verified_fresh_profile_result[
                "verified_target_ilevel"],334)
            self.assertEqual(self.jobs._verified_fresh_profile_result[
                "source_compilation"]["verified_environment_install"][
                    "manifest_sha256"],self.digest)
            restarted=web.LocalJobs(self.root)
            again=restarted.restore_verified_fresh_profile(
                target_ilevel=334,game_build=self.build,
                selected_oil_item_ids_by_hand={},
                required_gem_layout={
                    "special_gem_id":None,"socket_total":4},
                expected_installed_manifest_sha256=self.digest)
            self.assertIsNotNone(again)
            self.assertEqual(again["verified_target_ilevel"],334)
            self.assertEqual(again["source_compilation"][
                "verified_environment_install"]["manifest_sha256"],
                self.digest)
            # Exact cached base install plus now-sealed profile: no v216,
            # no need for the previously supplied binary to still exist.
            binary.unlink()
            with mock.patch.object(restarted,
                "_with_verified_ko_localization",
                side_effect=lambda build,level,result,**kwargs:result):
                cached=restarted.build_season_environment(
                    game_build=self.build,target_ilevel=334,
                    auto_initial_core_build=True,
                    auto_initial_core_simc_binary=str(binary))
            self.assertTrue(cached["verified_v113_profile_source_restored"])
            self.assertTrue(cached["web_environment_scope"][
                "auto_initial_core_native_skipped_existing_ready"])
            build.assert_called_once()

    def test_v413_fresh_flask_variant_beyond_64_reuses_saved_profile(self):
        root=self.installed.parent
        self.installed_doc["official_F_physical_source"]={
            "physical_item_id":9001}
        self.installed.write_text(json.dumps(self.installed_doc),encoding="utf8")
        (root/("v113_profile_"+self.digest[:20]+".json")).write_text(
            json.dumps({"environment_result":self.original}),encoding="utf8")
        for i in range(65):
            digest=f"{i+1:020x}"+"b"*44
            old={**self.installed_doc,"manifest_sha256":digest,
                 "official_F_physical_source":{"physical_item_id":1}}
            (root/("v212_installed_"+digest[:20]+".json")).write_text(
                json.dumps(old),encoding="utf8")
        with mock.patch.object(web.environment_manifest,
                 "verify_fresh_installed_environment"), \
             mock.patch.object(web.environment_build,
                 "find_verified_installed_season_environment",
                 return_value={"installed_manifest_sha256":self.digest}), \
             mock.patch.object(self.jobs,"restore_verified_fresh_profile",
                 return_value={"verified_target_ilevel":334}) as restored:
            value=self.jobs.load_fresh_profile_for_user(
                334,explicit_build=self.build,selected_flask_item_id=9001)
        self.assertEqual(value["verified_target_ilevel"],334)
        self.assertEqual(restored.call_count,1)
        self.assertEqual(restored.call_args.kwargs[
            "expected_installed_manifest_sha256"],self.digest)

    def test_fresh_resume_uses_exact_install_sha_even_with_other_same_oil(self):
        session=self.root/("d"*20)
        session.mkdir()
        (session/"V106_SESSION_IDENTITY.json").write_text(json.dumps({
            "fresh_v212_installed_manifest_sha256":self.digest}),encoding="utf8")
        summary={"game_build":self.build,"target_ilevel":334,
                 "fresh_v212_installed_manifest_sha256":self.digest}
        with mock.patch.object(web.environment_manifest,
                "verify_fresh_installed_environment"), \
             mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value={"installed_manifest_sha256":self.digest}) as find:
            selected=self.jobs._verify_environment_dependencies(summary,session)
        self.assertEqual(selected,{})
        self.assertEqual(find.call_args.kwargs[
            "expected_installed_manifest_sha256"],self.digest)
        self.assertEqual(find.call_args.kwargs[
            "selected_oil_item_ids_by_hand"],{})

    def test_fresh_special_L_uses_selected_catalog_and_keeps_v212_environment(self):
        self.remember()
        verified=self.jobs._verified_fresh_profile_result
        controls=web.sessions.standard_controls()
        controls["special_items"]=[{
            "slot":"back","item_id":159288,"options":{}}]
        params=web.UserRequest(
            controls=controls,binary=str(self.root/"unused-simc"),
            revision="abcdef0",current_season_product=True,
            installed_season_game_build=self.build)
        folder=self.root/("d"*20)
        folder.mkdir()
        ready={"schema":"v113_web_fresh_v212_installed_session_v1",
               "fresh_v212_installed_manifest_sha256":self.digest}
        receipt={"path":"start-receipts/v208-selected.json",
                 "receipt_sha256":"c"*64}
        with mock.patch.object(self.jobs,"load_fresh_profile_for_user",
                return_value=verified) as select, \
             mock.patch.object(self.jobs,"default_static_cache",
                return_value=None), \
             mock.patch.object(web.exact_L,"hydrate",return_value={
                "static_cache_path":str(self.root/"static-L.json"),
                "start_receipt":{},"native_new_calls":0,
                "cache_reused":1}) as hydrate, \
             mock.patch.object(self.jobs,"plan",return_value={
                "session_id":folder.name,
                "environment_manifest":ready}) as plan, \
             mock.patch.object(self.jobs,"folder",return_value=folder), \
             mock.patch.object(web.exact_L,"write_start_receipt",
                return_value=receipt), \
             mock.patch.object(self.jobs,"_record_v208_receipt"), \
             mock.patch.object(self.jobs,"_seal_environment_manifest",
                side_effect=AssertionError("PACKAGED_SEASON_MUST_NOT_RUN")):
            prepared=self.jobs.prepare_with_internal_special_L(params)
        self.assertEqual(prepared[2],ready)
        self.assertEqual(prepared[3],receipt)
        self.assertEqual(hydrate.call_args.kwargs[
            "source_catalog_path"],self.catalog)
        self.assertEqual(hydrate.call_args.kwargs["existing"],None)
        self.assertEqual(plan.call_count,1)
        self.assertEqual(select.call_args.args[:2],(334,self.build))

    def test_missing_pinned_v212_installed_source_blocks_before_special_L_native(self):
        controls=web.sessions.standard_controls()
        controls["special_items"]=[{
            "slot":"back","item_id":159288,"options":{}}]
        params=web.UserRequest(
            controls=controls,binary=str(self.root/"unused-simc"),
            revision="abcdef0",current_season_product=True,
            installed_season_game_build=self.build)
        with mock.patch.object(self.jobs,"load_fresh_profile_for_user",
                return_value=None), \
             mock.patch.object(self.jobs,"default_static_cache",
                return_value=None), \
             mock.patch.object(web.exact_L,"hydrate",
                side_effect=AssertionError("NO_UNVERIFIED_SPECIAL_L_NATIVE")) as native:
            with self.assertRaises(web.HTTPException) as raised:
                self.jobs.prepare_with_internal_special_L(params)
        self.assertEqual(raised.exception.status_code,422)
        self.assertEqual(raised.exception.detail["code"],
                         "WEB_SELECTED_INSTALLED_SEASON_BUILD_NOT_FOUND")
        native.assert_not_called()

    def test_existing_fresh_snapshot_cannot_fall_back_to_wrong_target(self):
        with (
            mock.patch.object(web.environment_manifest,
                              "verify_fresh_installed_environment"),
            mock.patch.object(web.environment_build,
                "find_verified_installed_season_environment",
                return_value={"installed_manifest_sha256":self.digest})
        ):
            self.jobs.remember_verified_fresh_environment(self.original)
            self.jobs.persist_verified_fresh_profile()
        restarted=web.LocalJobs(self.root)
        with mock.patch.object(web.environment_build,
            "find_verified_installed_season_environment",return_value=None):
            with self.assertRaisesRegex(
                    web.environment_manifest.EnvironmentBlocked,
                    "WEB_FRESH_TARGET_BUILD_NOT_INSTALLED_RUN_SEASON_BUILD"):
                restarted.load_fresh_profile_for_user(
                    335,explicit_build=self.build)



class FreshOptionalConsumableForwarding(unittest.TestCase):
    def _user(self, **chosen):
        controls=web.sessions.standard_controls()
        controls["consumable_choices"].update(chosen)
        return web.sessions.user_scenario(controls)

    def test_default_uses_disabled_and_selected_simc_tokens_survive(self):
        serialize=web.profile_stage._verified_fresh_season_consumables
        self.assertEqual(serialize(self._user()),{
            "food":"disabled","potion":"disabled","augmentation":"disabled"})
        chosen=self._user(food="royal_roast",
                          potion="potion_of_recklessness_2",
                          augmentation="void_touched")
        # v108 source-spelling alone is NOT a current-season admission.
        # Keep this generic serializer proof conditional on a mocked
        # future source-owner allowlist; do not publish those item choices.
        allowed={name:["source_default",chosen["consumable_choices"][name]]
                 for name in ("food","potion","augmentation")}
        with mock.patch.object(web.profile_stage,
                "current_season_approved_optional_choices",
                return_value=allowed):
            self.assertEqual(serialize(chosen),{
                "food":"royal_roast",
                "potion":"potion_of_recklessness_2",
                "augmentation":"void_touched"})

    def test_unadmitted_option_never_silently_changes_profile(self):
        serialize=web.profile_stage._verified_fresh_season_consumables
        with self.assertRaisesRegex(web.bootstrap.UserScenarioBlocked,
                                    "FRESH_SEASON_FLASK_DIAMOND_OR_MODULE_NOT_ADMITTED"):
            serialize(self._user(omnium_talents="row4_crit"))
        with self.assertRaisesRegex(web.bootstrap.UserScenarioBlocked,
                                    "FRESH_SEASON_OPTIONAL_CONSUMABLE_NOT_INSTALLED"):
            serialize(self._user(food="unverified_food_item"))

    def test_stage_passes_exact_user_choices_to_existing_v098_builder(self):
        user=self._user(food="royal_roast",augmentation="void_touched")
        with tempfile.TemporaryDirectory() as scratch:
            folder=pathlib.Path(scratch)/("e"*20)
            folder.mkdir()
            (folder/"V106_SESSION_IDENTITY.json").write_text(json.dumps(
                {"profile_stage":{"identity_sha256":"c"*64}}))
            # This test models a future installed season option authority.
            # The production path now reads it through the same v212 owner.
            installed_file=folder/"mock-installed-source.json"
            installed_file.write_text(json.dumps({
                "installed_optional_consumables":{
                    "schema":"mocked-source-for-adapter-test"}}))
            recorded={}
            def source_plan(*args,**kwargs):
                recorded.update(kwargs)
                generated=pathlib.Path(args[1])
                return {"schema":web.bootstrap.SCHEMA,
                        "generated_manifest":str(generated/"manifest.json"),
                        "plan":{"class":"paladin","spec":"retribution"}}
            def stage(*,execute,**kwargs):
                result=execute()
                return {"result":result,"status":"EXECUTED_AND_SEALED",
                        "executed":True,"reused":False,"recovered":False,
                        "input_fingerprint":"a"*64,"receipt_sha256":"b"*64,
                        "output_count":5,"output_bytes":0,"receipt_writes":2}
            with (
                mock.patch.object(web.profile_stage.bootstrap,
                                  "run_from_verified_environment_build",
                                  side_effect=source_plan) as builder,
                mock.patch.object(web.profile_stage.engine,
                                  "execute_stage",side_effect=stage),
                # This is a synthetic executable source-owner approval,
                # not a v212-installed real item or new Native evidence.
                mock.patch.object(web.profile_stage,
                    "current_season_approved_optional_choices",
                    return_value={
                        "food":["source_default","royal_roast"],
                        "potion":["source_default"],
                        "augmentation":["source_default","void_touched"]}),
                mock.patch.object(web.profile_stage.installed_manifest,
                    "verify_fresh_installed_environment",
                    return_value=True)
            ):
                data,receipt=web.profile_stage.build_or_reuse(
                    user=user,session_folder=folder,binary=folder/"simc",
                    revision="abcdeff",static_cache=None,
                    current_season_product=True,
                    verified_fresh_environment_result={
                        "normal_build_entry":True,
                        "source_compilation":{
                            "verified_environment_install":{
                                "stage_output_path":str(installed_file)}}})
            self.assertEqual(builder.call_count,1)
            self.assertEqual(recorded["season_controls"],{
                "food":"royal_roast","potion":"disabled",
                "augmentation":"void_touched"})
            self.assertFalse(recorded["execute"])
            self.assertEqual(receipt["native_calls"],0)




class SeasonNoOilBrowserDefaults(unittest.TestCase):
    def test_zero_o_baseline_does_not_auto_select_legacy_main_hand(self):
        from fastapi.testclient import TestClient
        with tempfile.TemporaryDirectory() as scratch:
            app=web.create_app(root=pathlib.Path(scratch),
                               token="web-default-oil-test-token")
            with TestClient(app,base_url="http://127.0.0.1:8765") as client:
                response=client.get("/api/v1/defaults",headers={
                    "x-simc-local-token":"web-default-oil-test-token",
                    "origin":"http://127.0.0.1:8765"})
                self.assertEqual(response.status_code,200)
                archetypes=response.json()["archetypes"]
                self.assertEqual(len(archetypes),26)
                self.assertTrue(all(row["oil_hands"]==[] for row in archetypes))


class NativeCaseArchiveLayout(unittest.TestCase):
    def test_original_v291_nested_case_directory_is_preserved_in_zip(self):
        from integration_probes import p3_haj_real_local_web_native_e2e as real_web
        import v293_local_longrun_session as longrun
        import zipfile

        with tempfile.TemporaryDirectory() as scratch:
            root=pathlib.Path(scratch)/"sessions"
            root.mkdir()
            session="a"*20
            (root/session).mkdir()
            stage=root/session/"longrun_12"
            output=stage/"simc_results"
            output.mkdir(parents=True)
            for name in ("V291_SESSION.json","V291_JOURNAL.jsonl",
                         "V291_RESULT.json","V291_PROGRESS.json"):
                (output/name).write_text("{}")
            for index in (1,2):
                directory=output/"cases"/("case_%05d"%index)/"native"
                directory.mkdir(parents=True)
                for name in ("input.simc","result.json","native_receipt.json"):
                    (directory/name).write_text("witness")
            destination=pathlib.Path(scratch)/"archive.zip"
            with (
                mock.patch.object(longrun,"config",
                                  return_value={"native_budget":12}),
                mock.patch.object(longrun,"stage_path",return_value=stage)
            ):
                receipt=real_web.save_cases(root,session,destination)
            self.assertEqual(receipt["native_case_files"],6)
            with zipfile.ZipFile(destination) as z:
                names=set(z.namelist())
                self.assertIn("cases/case_00001/native/result.json",names)
                self.assertIn("cases/case_00002/native/native_receipt.json",names)
                self.assertEqual(len(names),10)


if __name__=="__main__":
    unittest.main()
