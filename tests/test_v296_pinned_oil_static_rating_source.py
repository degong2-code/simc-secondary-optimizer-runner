"""v296: stat values come from same-build unbuffed SimC DBC, not class buffs."""
import pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v296_pinned_oil_static_rating_source as oil

REV="c20e2ad52e4c33711f74272309a5748125175fe8"
BUILD="12.1.5.70783"
FIXTURE=(
  "// Spell item enchantments, wow build "+BUILD+"\n"
  '{ 8052, 0, 0, 0, 0, 0, 0, 0, 0, '
  '{ 5, 5, 0 }, { 16, 16, 0 }, { 32, 36, 0 }, '
  '{ 0, 0, 0 }, 1237006, "Thalassian Phoenix Oil" },\n'
)
def selected(ident=8052):
    return {"kind":"temporary_enchant","physical_item_id":243734,
            "selected_hand":"main_hand","simc_input_token":
                "main_hand:thalassian_phoenix_oil",
            "simc_enchant_id":ident,"crafting_quality":2,
            "source_candidate_sha256":"a"*64,
            "source_stage_receipt_sha256":"b"*64}
class SeasonOilStaticSource(unittest.TestCase):
    def test_original_simc_raw_16_16_ignores_buffed_16_17(self):
        src=oil.extract(generated_text=FIXTURE,
                        game_build=BUILD,simc_revision=REV,
                        enchant_ids={8052})
        self.assertEqual(src["items"][0]["static_CHMV_vector"],{
            "crit_rating":16,"haste_rating":16,
            "mastery_rating":0,"versatility_rating":0})
        older={**selected(),"physical_item_source_stage_sha256":"b"*64,
               "physical_item_source_candidate_sha256":"a"*64,
               "buffed_CHMV_observation_unadmitted":{
                   "crit_rating":16,"haste_rating":17,
                   "mastery_rating":0,"versatility_rating":0}}
        joined=oil.project_source_oils(source=src,worklist={"oil":[selected()]},
               native_numeric={"status":
                  "PHYSICAL_ITEM_SIMC_F_O_CANDIDATES_UNADMITTED",
                  "flask":[],"oil":[older]})
        row=joined["oil"][0]
        self.assertEqual(row["rating_candidate_unadmitted"],{
            "crit_rating":16,"haste_rating":16,
            "mastery_rating":0,"versatility_rating":0})
        self.assertEqual(row["status"],"SIMC_RAW_STATIC_NUMBER_SOURCE_ONLY")
        self.assertTrue(row["buffed_snapshot_disagrees_with_raw_source"])
        self.assertFalse(row["source_admitted"])
        self.assertFalse(row["weapon_and_hand_applicability_verified"])
        self.assertIsNone(joined["O"])

    def test_unsupported_dynamic_or_scaling_never_becomes_O(self):
        modified=FIXTURE.replace("{ 5, 5, 0 }","{ 5, 3, 0 }")
        doc=oil.extract(generated_text=modified,game_build=BUILD,
                        simc_revision=REV,enchant_ids=[8052])
        self.assertIsNone(doc["items"][0]["static_CHMV_vector"])
        self.assertEqual(doc["items"][0]["status"],oil.PENDING)
        scaled=FIXTURE.replace("{ 8052, 0, 0, 0, 0, 0, 0, 0, 0, ",
                               "{ 8052, 0, -7, 0, 80, 120, 0, 0, 0, ")
        doc=oil.extract(generated_text=scaled,game_build=BUILD,
                        simc_revision=REV,enchant_ids=[8052])
        self.assertIsNone(doc["items"][0]["static_CHMV_vector"])

    def test_oil_stat_player_overload_does_not_treat_minus_one_as_fixed(self):
        direct=FIXTURE.replace('1237006, "Thalassian','0, "Thalassian')
        def extract(text):
            return oil.extract(generated_text=text,game_build=BUILD,
                simc_revision=REV,enchant_ids={8052},oil_application=True)["items"][0]
        self.assertEqual(extract(direct)["static_CHMV_vector"],{
            "crit_rating":16,"haste_rating":16,"mastery_rating":0,
            "versatility_rating":0})
        scaled=direct.replace("{ 8052, 0, 0,","{ 8052, 0, -1,").replace(
            "{ 0, 0, 0 }, 0,","{ 0.4757, 0.4757, 0 }, 0,")
        out=extract(scaled)
        self.assertIsNone(out["static_CHMV_vector"])
        self.assertEqual(out["source_reason_codes"],
                         ["SIMC_ITEM_ENCHANT_SCALING_REQUIRED"])
        self.assertEqual(out["unresolved_simc_scaled_static_stats"][
            "crit_rating"]["simc_scaling_id"],-1)
        # A linked spell can override base points even with scaling ID=0.
        linked=extract(FIXTURE)
        self.assertIsNone(linked["static_CHMV_vector"])
        self.assertEqual(linked["unresolved_simc_scaled_static_stats"][
            "haste_rating"]["simc_enchant_spell_id"],1237006)
        zero=FIXTURE.replace("{ 16, 16, 0 }","{ 0, 0, 0 }")
        self.assertEqual(extract(zero)["source_reason_codes"],
                         ["SIMC_ITEM_ENCHANT_SCALING_REQUIRED"])

    def test_real_70783_scaled_source_stays_pending_not_12_or_16_or_17(self):
        # Simplified verbatim field-shape from 70783 generated DBC. The
        # -7 scaling ID and 0.4757 coefficients are SimC-owned operations.
        scaled=(
          "// spell item enchantments, wow build "+BUILD+"\n"
          '{ 8052, 0, -7, 0, 80, 120, 0, 0, 0, '
          '{ 5, 5, 0 }, { 12, 0, 0 }, { 32, 36, 0 }, '
          '{ 0.4757, 0.4757, 0 }, 0, "Thalassian Phoenix Oil" },\n'
        )
        doc=oil.extract(generated_text=scaled,game_build=BUILD,
                        simc_revision=REV,enchant_ids={8052})
        row=doc["items"][0]
        self.assertIsNone(row["static_CHMV_vector"])
        self.assertEqual(row["status"],oil.PENDING)
        self.assertIn("SIMC_ITEM_ENCHANT_SCALING_REQUIRED",
                      row["source_reason_codes"])
        self.assertEqual(set(row["unresolved_simc_scaled_static_stats"]),
                         {"crit_rating","haste_rating"})
        self.assertEqual(row["unresolved_simc_scaled_static_stats"][
                         "haste_rating"]["simc_coefficient"],0.4757)

    def test_scaled_simc_precombat_gear_measurement_reuses_source_without_buffed_delta(self):
        # Synthetic receipt: only the actual Native run confirms 70783 16/16.
        scaled=(
          "// spell item enchantments, wow build "+BUILD+"\n"
          '{ 8052, 0, -7, 0, 80, 120, 0, 0, 0, '
          '{ 5, 5, 0 }, { 12, 0, 0 }, { 32, 36, 0 }, '
          '{ 0.4757, 0.4757, 0 }, 0, "Thalassian Phoenix Oil" },\n'
        )
        src=oil.extract(generated_text=scaled,game_build=BUILD,
                        simc_revision=REV,enchant_ids={8052})
        self.assertIsNone(src["items"][0]["static_CHMV_vector"])
        choice=selected()
        measured={"schema":"v297_sealed_simc_oil_precombat_gear_delta_v1",
                  "status":"SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY",
                  "game_build":BUILD,"simc_revision":REV,
                  "enchant_id":8052,
                  "simc_input_token":choice["simc_input_token"],
                  "selected_hand":"main_hand",
                  "representative_weapon_id":9010,
                  "target_ilevel":334,
                  "talent_buffed_stats_not_used":True,
                  "binary_sha256":"c"*64,
                  "source_profile_sha256":"d"*64,
                  "native_case_receipt_sha256":["e"*64,"f"*64],
                  "static_CHMV_vector_unadmitted":{
                      "crit_rating":16,"haste_rating":16,
                      "mastery_rating":0,"versatility_rating":0}}
        numeric={"status":"PHYSICAL_ITEM_SIMC_F_O_CANDIDATES_UNADMITTED",
                 "flask":[],"oil":[]}
        def join(row):
            return oil.project_source_oils(
                source=src,worklist={"oil":[choice]},native_numeric=numeric,
                scaled_simc_gear_measurements=[{
                    "physical_item_id":243734,"selected_hand":"main_hand",
                    "measurement":row}])
        linked=join(measured)
        out=linked["oil"][0]
        self.assertEqual(out["status"],
                         "SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY")
        self.assertEqual(out["rating_candidate_unadmitted"],
                         measured["static_CHMV_vector_unadmitted"])
        self.assertEqual(out["simc_native_receipt_sha256"],
                         ["e"*64,"f"*64])
        self.assertFalse(out["source_admitted"])
        self.assertIsNone(linked["O"])
        with self.assertRaisesRegex(oil.OilSourceBlocked,"STAT_KIND"):
            join({**measured,"static_CHMV_vector_unadmitted":{
                "crit_rating":16,"haste_rating":16,"mastery_rating":1,
                "versatility_rating":0}})
        with self.assertRaisesRegex(oil.OilSourceBlocked,"IDENTITY_DRIFT"):
            join({**measured,"simc_revision":"a"*40})


    def test_research_player_scaled_scope_real_71423_shape(self):
        # Verbatim numeric fields from ad4ae62... generated DBC rows
        # 5199-5200; only the display labels are shortened in this fixture.
        # This is a source dependency test, not an actual Native measurement.
        revision="ad4ae62e518c48fa2f7306c58f968a4d9bbb2eec"
        build="12.1.7.71423"
        raw=(
          "// Item enchantment data, wow build "+build+"\n"
          '{ 8051, 0, -7, 0, 80, 120, 0, 0, 0, '
          '{ 5, 5, 0 }, { 12, 0, 0 }, { 32, 36, 0 }, '
          '{ 0.3865f, 0.3865f, 0.0000f }, 0, "Oil quality 1" },\n'
          '{ 8052, 0, -7, 0, 80, 120, 0, 0, 0, '
          '{ 5, 5, 0 }, { 12, 0, 0 }, { 32, 36, 0 }, '
          '{ 0.4757f, 0.4757f, 0.0000f }, 0, "Oil quality 2" },\n'
        )
        def parse(text=raw):
            return oil.extract(generated_text=text,game_build=build,
                simc_revision=revision,enchant_ids={8051,8052},
                oil_application=True,include_source_rows=True)
        def scope(source=None,level=80,ident=8052,rev=revision):
            return oil.research_player_scaled_scope(
                source=parse() if source is None else source,
                enchant_id=ident,effective_player_level=level,
                audited_revision=rev)
        base=scope()
        self.assertIsNotNone(base)
        self.assertEqual(base["effective_scaling_level"],80)
        self.assertEqual(base,scope(level=90))
        self.assertNotEqual(base,scope(level=79))
        self.assertNotEqual(base,scope(ident=8051))
        self.assertIsNone(scope(rev="a"*40))
        self.assertIsNone(scope(level=None))
        # A linked spell or mixed stat/proc record must remain on old path.
        self.assertIsNone(scope(parse(raw.replace(
            '0, "Oil quality 2"', '1237006, "Oil quality 2"'))))
        self.assertIsNone(scope(parse(raw.replace(
            "{ 5, 5, 0 }","{ 5, 3, 0 }"))))
        self.assertIsNone(scope(parse(raw.replace(
            "0, 80, 120, 0, 0, 0,",
            "0, 80, 120, 0, 1, 10,"))))
        bad=parse()
        bad["exact_enchant_source_rows"][1]["max_scaling_level"]=79
        self.assertIsNone(scope(bad))
        self.assertIsNone(scope(oil.extract(generated_text=raw,
            game_build=build,simc_revision=revision,enchant_ids={8051,8052},
            oil_application=True)))
        # Original numeric ownership is unchanged; neither 12 nor 16
        # is invented by the new dependency classifier.
        self.assertIsNone(parse()["items"][1]["static_CHMV_vector"])


    def test_measured_scope_only_verified_owner_and_same_binary_level(self):
        self._measured_scope_owner_contract("801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e")

    def test_perf56_71586_same_verified_owner_contract(self):
        self._measured_scope_owner_contract("75d9aed5cea43212684dc3a05ee7f008ae2c40b7")

    def _measured_scope_owner_contract(self, revision):
        import v212_environment_manifest as manifest
        # Different synthetic item and values: no oil-ID or rating whitelist.
        raw=FIXTURE.replace("8052","9001").replace("12.1.5.70783","12.9.0.99999").replace(
            "{ 9001, 0, 0, 0, 0, 0, 0, 0, 0,",
            "{ 9001, 0, -7, 0, 80, 120, 0, 0, 0,").replace(
            '{ 0, 0, 0 }, 1237006,','{ 0.4, 0.5, 0 }, 0,')
        build="12.9.0.99999"
        source=oil.extract(generated_text=raw,game_build=build,
            simc_revision=revision,enchant_ids={9001},oil_application=True,
            include_source_rows=True)
        vec=dict(zip(oil.STATS,(7,9,0,0)))
        row={"physical_item_id":123456,"simc_input_token":"main_hand:example_oil",
             "static_CHMV_vector":vec}
        measured={"status":"SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY",
            "game_build":build,"simc_revision":revision,"enchant_id":9001,
            "talent_buffed_stats_not_used":True,"simc_input_token":row["simc_input_token"],
            "observed_player_level_scope":{"mode":"compiled_default","effective_player_level":90},
            "binary_sha256":"a"*64,"source_profile_sha256":"b"*64,
            "native_case_receipt_sha256":["c"*64,"d"*64],
            "static_CHMV_vector_unadmitted":vec}
        proof=oil.measured_player_scaled_scope(source=source,measurement=measured,oil=row)
        self.assertIsNotNone(proof)
        component={"rating":vec,"source_verification":"VALID_SAME_SEASON_SOURCE",
            "source_sha256":"f"*64,"weapon_applicability_verified":True,
            "applied_hands":["main_hand"],"selected_oil_item_ids_by_hand":{"main_hand":123456},
            "oil_by_hand":{"main_hand":row},"reusable_static_scopes_by_hand":{"main_hand":proof}}
        meta=manifest._selected_verified_O_source(component,vec)
        self.assertEqual(meta["reusable_static_scopes_by_hand"]["main_hand"],proof)
        doc={"official_O":vec,"official_O_physical_source":meta,
             "trusted_budget_component_source_identities":{"O":{
                 "source_sha256":"f"*64,"source_verification":"VALID_SAME_SEASON_SOURCE"}}}
        self.assertTrue(manifest._installed_O_source_consistent(doc))
        def reason(profile="mage=test\nrace=human\n",binary="a"*64,rev=revision,
                   evidence=proof,actual=row):
            return oil.reusable_player_scaled_scope_reason(evidence,actual,
                profile=profile,binary_sha256=binary,game_build=build,revision=rev)
        self.assertEqual(reason(),"REUSE_VERIFIED_STATIC_SCOPE")
        self.assertEqual(reason("warrior=test\nrace=orc\nlevel=90\n"),
                         "REUSE_VERIFIED_STATIC_SCOPE")
        self.assertEqual(reason("mage=test\nlevel=79\n"),"SCOPED_EFFECTIVE_LEVEL_MISMATCH")
        self.assertEqual(reason("mage=test\ntimewalk=70\n"),"SCOPED_LEVEL_OR_DATA_OVERRIDE")
        self.assertEqual(reason(binary="e"*64),"SCOPED_BINARY_MISMATCH")
        self.assertEqual(reason(rev="f"*40),"SCOPED_SOURCE_MISSING_OR_MISMATCH")
        self.assertEqual(reason(evidence=None),"SCOPED_SOURCE_MISSING_OR_MISMATCH")
        self.assertEqual(reason(actual={**row,"static_CHMV_vector":dict(zip(oil.STATS,(8,9,0,0)))}),
                         "SCOPED_SOURCE_MISSING_OR_MISMATCH")
        wrong={**component,"reusable_static_scopes_by_hand":{"main_hand":{
            **proof,"physical_item_id":789}}}
        with self.assertRaisesRegex(manifest.EnvironmentBlocked,"REUSABLE_O_STATIC_SCOPE_DRIFT"):
            manifest._selected_verified_O_source(wrong,vec)
        legacy=manifest._selected_verified_O_source({k:v for k,v in component.items()
            if k!="reusable_static_scopes_by_hand"},vec)
        self.assertNotIn("reusable_static_scopes_by_hand",legacy)
        # Exercise the actual v098 runtime decision and v432 direct owner,
        # not a mock of the decision. No actual binary execution.
        import tempfile,hashlib,copy
        from v098_target_user_scenario_bootstrap import _reuse_installed_static_oil
        from v432_selected_4pc_budget_bridge import _verified_direct_oil_for_changed_weapon
        with tempfile.TemporaryDirectory() as td:
            binary=pathlib.Path(td)/"simc"
            binary.write_bytes(b"synthetic verified binary")
            binary_sha=hashlib.sha256(binary.read_bytes()).hexdigest()
            physical=copy.deepcopy(meta)
            physical["reusable_static_scopes_by_hand"]["main_hand"]["binary_sha256"]=binary_sha
            final={"item_id":765,"ilevel":330}
            binding={"main_hand":{"weapon_id":765,"ilevel":330,"oil":row,
                                  "requires_measurement":True}}
            def run(physical,profile):
                hands=["main_hand"]; bound=copy.deepcopy(binding)
                diagnostics=_reuse_installed_static_oil(
                    physical_o=physical,bindings=bound,measured_hands=hands,
                    profile=profile,binary=binary,game_build=build,revision=revision)
                return hands,bound,diagnostics
            hands,bound,diagnostics=run(physical,"mage=test\nrace=human\n")
            self.assertEqual(hands,[])
            self.assertEqual(diagnostics,{"main_hand":"REUSE_VERIFIED_STATIC_SCOPE"})
            self.assertEqual(_verified_direct_oil_for_changed_weapon(
                bound,"main_hand",final,{"official_O_physical_source":physical})["oil"],row)
            for old,profile in ((legacy,"mage=test\n"),(physical,"mage=test\nlevel=70\n")):
                hands,bound,diagnostics=run(old,profile)
                self.assertEqual(hands,["main_hand"])
                self.assertEqual(bound,binding)
            binary.write_bytes(b"different binary")
            hands,bound,diagnostics=run(physical,"mage=test\n")
            self.assertEqual(hands,["main_hand"])
            self.assertEqual(diagnostics,{"main_hand":"SCOPED_BINARY_MISMATCH"})
            self.assertEqual(bound,binding)

    def test_build_change_and_missing_8052_fail(self):
        with self.assertRaises(oil.OilSourceBlocked):
            oil.extract(generated_text=FIXTURE,game_build="12.2.0.71000",
                        simc_revision=REV,enchant_ids=[8052])
        with self.assertRaises(oil.OilSourceBlocked):
            oil.extract(generated_text=FIXTURE,game_build=BUILD,
                        simc_revision=REV,enchant_ids=[8053])

    def test_sealed_worklist_binding_does_not_allow_other_item(self):
        src=oil.extract(generated_text=FIXTURE,
                        game_build=BUILD,simc_revision=REV,
                        enchant_ids={8052})
        wrong=selected()
        wrong["simc_enchant_id"]=8051
        with self.assertRaises(oil.OilSourceBlocked):
            oil.project_source_oils(source=src,
                worklist={"oil":[wrong]},
                native_numeric={"status":
                  "PHYSICAL_ITEM_SIMC_F_O_CANDIDATES_UNADMITTED",
                  "flask":[],"oil":[]})

    def test_dependency_comparison_is_revision_independent_but_never_admits(self):
        from unittest import mock
        revision="5f689a44c26a55470987f4213b6bee4031f9baac"
        paths=oil.PLAYER_SCALING_DEPENDENCY_BLOBS
        metadata={p:{"path":p,"sha":v,"size":100} for p,v in paths.items()}
        compare=lambda m:oil.classify_player_scaling_dependency_blobs(
            revision=revision,metadata=m)
        equal=compare(metadata)
        self.assertEqual(equal["status"],"DEPENDENCY_FILES_IDENTICAL_CANDIDATE_ONLY")
        self.assertFalse(equal["runtime_reuse_authorized"])
        self.assertNotIn(revision,oil.AUDITED_PLAYER_SCALING_REVISIONS)
        self.assertEqual(equal["target_revision"],revision)
        self.assertEqual(equal["manifest_sha256"],oil.sha(oil.canonical({
            k:v for k,v in equal.items() if k!="manifest_sha256"}).encode("utf8")))
        code="engine/item/enchants.cpp"
        data="engine/dbc/generated/sc_scale_data.inc"
        for p,status in ((code,"DEPENDENCY_CODE_CHANGED"),(data,"DEPENDENCY_DATA_CHANGED")):
            drift={**metadata,p:{**metadata[p],"sha":"a"*40}}
            result=compare(drift)
            self.assertEqual(result["status"],status)
            self.assertFalse(result["runtime_reuse_authorized"])
        for invalid in ({k:v for k,v in metadata.items() if k!=code},
                        {**metadata,code:{**metadata[code],"path":data}},
                        {**metadata,code:{**metadata[code],"sha":"bad"}},
                        {**metadata,"extra":{"path":"extra"}}):
            self.assertEqual(compare(invalid)["status"],"DEPENDENCY_EVIDENCE_INCOMPLETE")
        cache={}
        with mock.patch.object(oil.pinned,"pinned_git_blobs",return_value=metadata) as lookup:
            got=oil.inspect_player_scaling_dependencies(revision=revision,tree_cache=cache)
            self.assertEqual(got["candidate"],equal)
            self.assertEqual(got["network_calls"],0)
            self.assertEqual(lookup.call_args.kwargs["paths"],{p:p for p in paths})
            self.assertIs(lookup.call_args.kwargs["tree_cache"],cache)
        with mock.patch.object(oil.pinned,"pinned_git_blobs",side_effect=ValueError("unavailable")):
            got=oil.inspect_player_scaling_dependencies(revision=revision)
            self.assertEqual(got["candidate"]["status"],"DEPENDENCY_EVIDENCE_INCOMPLETE")
            self.assertFalse(got["candidate"]["runtime_reuse_authorized"])

if __name__=="__main__":unittest.main()
