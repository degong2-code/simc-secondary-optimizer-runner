"""Actual v216/v217 producer, original v230 and connected v098 branch.
Synthetic existing test fixture only; no Native or personal source files.
"""
import copy,json,pathlib,tempfile,unittest
from unittest import mock

import v098_target_user_scenario_bootstrap as bootstrap
import v216_environment_build_coordinator as owner
import v229_simc_only_source_seed as seed
import v230_simc_item_metadata as metadata
import v231_simc_tier_item_join as tier
import ssfindout_selected_item_projection as projection
import joint_static_recipe_source as recipe
from tests.test_v232_simc_only_ordinary_representative import make_fixture
from tests.test_v229_simc_only_source_seed import BUILD,OLD,REVISION
from tests.test_perf26_joint_metadata import consumer_for

class Connected(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        # Production v216 emits canonical paths; Windows TEMP can contain an
        # 8.3 alias or other noncanonical spelling. Keep the source guard strict.
        cls.root=pathlib.Path(cls.tmp.name).resolve(strict=True)/("wago_"+BUILD)
        cls.root.mkdir()
        cls.d=cls.root/"source"/"v256_full_pinned_simc"
        source=make_fixture()
        stamp=seed.inventory(source,simc_revision=REVISION,expected_build=BUILD,
            previous_game_build=OLD,expected_git_blob={k:seed.git_blob(v) for k,v in source.items()})
        source[seed.RECEIPT]=seed.canonical(stamp).encode("utf8")
        outputs={k:"source/v256_full_pinned_simc/"+k for k in source}
        def execute():
            for k,v in source.items():owner.stage_engine._atomic_write(cls.root/outputs[k],v)
        owner.stage_engine.execute_stage(root=cls.root,stage_id="fresh-v229-full-item-data-for-one-spec",
            stage_version="v229-reuse-three-download-one-v1",inputs={},outputs=outputs,execute=execute)
        t=tier.select(seed_directory=cls.d,cls="paladin",spec="retribution",set_option="season_token_test")
        rows=[{"item_id":iid,"name":f"season_{iid}","category":"plain_representative_candidate",
            "inventory_type":inv,"class_id":kind,"subclass_id":sub,"allowed_class_mask":2,
            "source_kinds":["raid_journal"],"item_set_id":0} for iid,inv,kind,sub in (
            (9020,5,4,4),(9021,6,4,4),(9022,8,4,4),(9011,9,4,4),(9024,16,4,0),
            (9012,11,4,0),(9025,11,4,0),(9010,17,2,8),(9023,2,4,0))]
        gear={"schema":owner.product_gear_db.SCHEMA,"status":"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
            "no_old_catalog_seed":True,"season_build":BUILD,"item_count":len(rows),
            "role_counts":{"plain_representative_candidate":len(rows)},"items":rows,
            "not_certified":{"tier_four_set":True,"simc_item_effects":True},"new_native_calls":0,"new_api_calls":0}
        bridge={"schema":owner.tier_simc_bridge.SCHEMA,"status":"OBSERVED_CURRENT_RAID_CORRELATED_65_PIECE_TIER_CANDIDATE",
            "game_build":BUILD,"class_count":13,"piece_count":65,"season_membership_verified":False,
            "production_profile_promoted":False,"environment_ready":False,
            "classes":{"paladin":{"tier_piece_ids":t["tier_piece_ids"],"item_set_id":t["set_id"]}}}
        gp=cls.root/"gear.json";tp=cls.root/"tier.json"
        gp.write_text(json.dumps(gear),encoding="utf8");tp.write_text(json.dumps(bridge),encoding="utf8")
        cls.gp=gp
        gd={"candidate_path":str(gp)};td={"candidate_path":str(tp)}
        ref=owner._one_spec_ordinary_simc_stage(stage_root=cls.root,build=BUILD,
            fresh_gear=gd,tier_bridge=td,seed_directory=cls.d,
            request={"class":"paladin","spec":"retribution","target_ilevel":335})
        cls.ref=ref;cls.anchor=ref["source_stage"]["receipt_sha256"]
        cls.scope={"v232_stage_receipt_sha256":cls.anchor,"game_build":BUILD,"simc_revision":REVISION}
        cls.env={"fresh_one_spec_simc_representative":ref,
                 "fresh_ordinary_gear":gd,"fresh_tier_simc_candidate_bridge":td}
        cls.ids=[9001,9002,9012,9020,999999]
        cls.expected=metadata.from_seed(directory=cls.d,item_ids=cls.ids,allow_missing=True)
        cls.before=cls.inventory()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    @classmethod
    def inventory(cls):
        return {str(p.relative_to(cls.root)):seed.digest(p.read_bytes())
                for p in cls.root.rglob("*") if p.is_file()}
    def tearDown(self):self.assertEqual(self.inventory(),self.before)
    def read(self,anchor=None,consumer=None,ids=None,**kw):
        return bootstrap._read_final_socket_metadata(directory=self.d,ids=self.ids if ids is None else ids,
            selected_enchant_consumer=consumer,preparation_item_metadata=None,
            environment_result=kw.get("env",self.env),compilation={"stage_root":str(self.root)},
            scope=kw.get("scope",self.scope),projection_anchor=anchor,build=BUILD,revision=REVISION)
    def test_connected_exact_result_and_geometry(self):
        c=consumer_for(self.d)
        with mock.patch.object(metadata,"from_seed",wraps=metadata.from_seed) as full:
            observed=self.read(self.anchor,c)
            self.assertEqual(observed,self.expected)
            self.assertEqual(full.call_count,0)
            c("head",9001,7)
            self.assertEqual(full.call_count,0)
            with self.assertRaisesRegex(metadata.ItemMetadataBlocked,"INCOMPLETE_OR_REQUEST_MISSING"):
                c("head",999999,7)
            # Changed physical scope retains original fallback lookup.
            c("head",9003,7)
            self.assertEqual(full.call_count,1)
        obs=recipe._AuthenticatedItemObservation();obs.capture(self.d,observed)
        with mock.patch.object(recipe,"_GEOMETRY_PROJECTIONS",recipe._ProjectionMemo()):
            expected=recipe.read_selected_geometry(self.root,BUILD,[9001,9012])
        with mock.patch.object(recipe,"_GEOMETRY_PROJECTIONS",recipe._ProjectionMemo()),mock.patch.object(recipe,"_selected_allocations",wraps=recipe._selected_allocations) as full:
            self.assertEqual(recipe.read_selected_geometry(self.root,BUILD,[9001,9012],_item_observation=obs),expected)
            self.assertEqual(full.call_count,0)
    def test_without_enchant_consumer_and_all_missing(self):
        self.assertEqual(self.read(self.anchor),self.expected)
        ids=[999999]
        self.assertEqual(self.read(self.anchor,ids=ids),metadata.from_seed(directory=self.d,item_ids=ids,allow_missing=True))
    def test_no_anchor_and_wrong_anchor_skip_fingerprint(self):
        with mock.patch.object(owner,"_one_spec_representative_stage_contract",side_effect=AssertionError("fingerprint should not run")):
            self.assertEqual(self.read(None),self.expected)
            self.assertEqual(self.read("0"*64),self.expected)
            self.assertEqual(self.read(self.anchor,scope={**self.scope,"v232_stage_receipt_sha256":"1"*64}),self.expected)
    def test_historical_input_mismatch_fallback(self):
        raw=self.gp.read_bytes()
        try:
            self.gp.write_bytes(raw+b"\n")
            with mock.patch.object(metadata,"from_seed",wraps=metadata.from_seed) as full:
                self.assertEqual(self.read(self.anchor),self.expected)
                self.assertEqual(full.call_count,1)
        finally:self.gp.write_bytes(raw)
    def test_bad_stage_output_has_cheap_fallback(self):
        p=pathlib.Path(self.ref["candidate_path"]);raw=p.read_bytes()
        try:
            p.write_bytes(raw+b"\n")
            with mock.patch.object(owner,"_one_spec_representative_stage_contract",side_effect=AssertionError("fingerprint should not run")):
                self.assertEqual(self.read(self.anchor),self.expected)
        finally:p.write_bytes(raw)
    def test_raw_tamper_does_not_bypass_original_failure(self):
        p=self.d/"item_data.inc";raw=p.read_bytes()
        try:
            changed=raw.replace(b"simc_item_9001",b"Simc_item_9001",1)
            self.assertNotEqual(changed,raw);p.write_bytes(changed)
            with self.assertRaisesRegex(metadata.ItemMetadataBlocked,"BYTES_NOT_IN_PINNED_SEED"):
                self.read(self.anchor)
        finally:p.write_bytes(raw)
    def test_projection_scope_guard(self):
        env={"normal_build_entry":True,"zero_history_build":{"environment_ready":True},
             "source_compilation":{"verified_environment_install":{"environment_ready":True,
             "environment_installed":True,"status":"FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY",
             "stage_output_path":"unused"}}}
        args=dict(environment_result=env,selected_static_cache_path="fixture",
            allow_existing_effect_refresh=False,_selected_cache_consumer=lambda *a:None)
        with self.assertRaisesRegex(bootstrap.UserScenarioBlocked,"B8_SELECTED_ITEM_PROJECTION_SCOPE"):
            bootstrap.preview_from_environment_build({"special_items":[{}]},"unused","unused",REVISION,
                **args,_selected_item_projection_anchor=self.anchor)
if __name__=="__main__":unittest.main()

class AuthenticatedDispatch(unittest.TestCase):
    def test_verified_doc_anchor_forwarded_only_to_independent_consumer(self):
        from tests.test_v436_selected_v096_admission import SelectedV436Receipt
        import v096_unified_product_entry as entry
        f=SelectedV436Receipt();f.setUp();self.addCleanup(f.doCleanups)
        anchor="a"*64
        doc={**f.doc,"official_J_physical_socket_source":{"v232_stage_receipt_sha256":anchor}}
        # Isolate the already-verified v212 boundary; the existing v436 suite
        # independently tests the real v212/v217 validation and seal contract.
        for callback in (None,lambda *_:None):
            with mock.patch.object(entry,"_verified_installed_fresh_v217",return_value=(doc,f.attested)),mock.patch.object(bootstrap,"preview_from_environment_build",side_effect=RuntimeError("STOP_AT_PREVIEW")) as preview:
                with self.assertRaisesRegex(RuntimeError,"STOP_AT_PREVIEW"):
                    entry._admitted_selected_fresh_source(**f.args,
                        _selected_item_observation_consumer=callback)
                self.assertEqual(preview.call_args.kwargs.get("_selected_item_projection_anchor"),
                    anchor if callback is not None else None)
