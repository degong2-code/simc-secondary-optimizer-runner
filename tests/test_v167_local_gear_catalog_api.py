"""v170: user gets only seasonal effect choices; ordinary gear remains internal."""
import pathlib,sys,unittest
from unittest import mock
from fastapi.testclient import TestClient
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v113_local_web_api as api
import v167_product_season_gear_adapter as gear
from tests.test_v167_product_season_gear_adapter import source

class SeasonGearUserScope(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(api.create_app(token="season-gear-offline"),
                 base_url="http://127.0.0.1:8765")
        self.headers={"x-simc-local-token":"season-gear-offline"}

    def test_session_input_keys_remain_identical(self):
        self.assertNotIn("season_gear",api.sessions.standard_controls())
        self.assertEqual(api.sessions.user_scenario(api.sessions.standard_controls())
                        ["schema"],api.bootstrap.SCHEMA)

    def test_catalog_options_need_local_token_and_no_ordinary_choices(self):
        self.assertEqual(self.client.get("/api/v1/season-gear").status_code,403)
        with mock.patch.object(api.season_gear,"read",
                               return_value=gear.from_v166(source())):
            r=self.client.get("/api/v1/season-gear",headers=self.headers)
            self.assertEqual(r.status_code,200)
            d=r.json()
            self.assertEqual(d["count"],5)
            self.assertFalse(d["manual_exact_id_allowed"])
            self.assertEqual(d["manual_exact_id_exception"],
                             "CRAFTED_EQUIPMENT_VARIANTS_ONLY")
            self.assertFalse(d["ordinary_equipment_user_selectable"])
            self.assertEqual(set(d["choices"]),{
                "trinket","special_effect_gear_candidate","selectable_stat_craft"})
            self.assertEqual(d["native_calls_now"],0)

    def test_ordinary_candidate_and_physical_routes_are_private_internal_only(self):
        for suffix in ("representative/paladin/retribution",
                       "physical-preview/paladin/retribution"):
            with self.subTest(route=suffix):
                r=self.client.get("/api/v1/season-gear/"+suffix,
                                  headers=self.headers)
                self.assertEqual(r.status_code,404)

    def test_missing_catalog_blocks_new_ui_selection_not_legacy_replay(self):
        with mock.patch.object(api.season_gear,"read",
                               side_effect=gear.GearBlocked("MISSING")):
            r=self.client.get("/api/v1/season-gear",headers=self.headers)
            self.assertEqual(r.status_code,200)
            d=r.json()
            self.assertEqual(d["status"],"SEASON_GEAR_CATALOG_UNAVAILABLE")
            self.assertFalse(d["manual_exact_id_allowed"])
            self.assertEqual(d["manual_exact_id_exception"],
                             "CRAFTED_EQUIPMENT_VARIANTS_ONLY")

    def test_inclusive_511_catalog_has_all_63_season_mplus_trinkets(self):
        r=self.client.get("/api/v1/season-gear",headers=self.headers)
        self.assertEqual(r.status_code,200,r.text)
        d=r.json()
        self.assertEqual(d["count"],511)
        self.assertEqual(len(d["choices"]["trinket"]),63)
        self.assertEqual(len(d["choices"]["special_effect_gear_candidate"]),14)
        self.assertEqual(len(d["choices"]["selectable_stat_craft"]),106)
        self.assertEqual(sum(map(len,d["choices"].values())),183)
        self.assertTrue({250215,273796,273649} <= {
            x["item_id"] for x in d["choices"]["trinket"]})
        self.assertFalse(d["manual_exact_id_allowed"])
        self.assertEqual(d["native_calls_now"],0)

    def test_browser_selects_only_season_effects_and_crafted_manual_exception(self):
        html=self.client.get("/").text
        js=self.client.get("/assets/app.js").text
        self.assertIn('id="season-gear-note"',html)
        self.assertIn('<select id="trinket1" required>',html)
        self.assertIn('<select id="trinket2" required>',html)
        self.assertNotIn('<input id="trinket1"',html)
        self.assertNotIn("innerHTML",js)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture(),g=setupGearRowsFixture();
const gear={...state.seasonGear,selected_slot_inventory:{two_hand:{neck:[2]}},
 choices:{trinket:[{item_id:270175,name:"A"},{item_id:270173,name:"B"}],
 special_effect_gear_candidate:[{item_id:100,name:"Special",inventory_type:2}],
 selectable_stat_craft:[{item_id:201,name:"Craft A",class_id:4,subclass_id:3,slot_hint:"head"},
 {item_id:202,name:"Craft B",class_id:4,subclass_id:3,slot_hint:"head"}],
 plain_representative_candidate:[{item_id:999,name:"Ordinary"}]}};
gear.embellishments={arcanoweave_lining:{slots:["head"],name:"Lining"}};
// Synthetic same-build cap observation; not a real season receipt.
gear.season_crafting_default={game_build:gear.season_build,
 crafted_default_status:"MATCHED_MYTH_CURRENCY_CRAFTING_RANGE",crafted_default_ilevel:331};
refreshOfficialEquipmentIcons=async()=>{};
installSeasonGearHints(gear);
state.seasonGearTargetIlevel=334;
for(const [id,expected] of [["trinket1",270175],["trinket2",270173]]){
 assert.deepEqual(Array.from(node(id).options,o=>o.value),["","270175","270173"]);
 setTrinketSelection(id,expected);
}
const row=g.rows("special-rows")[0],special=g.fieldOf(row,"item_id");
assert.equal(special.tagName,"SELECT");
assert.deepEqual(Array.from(special.options,o=>o.value),["","100"]);
for(const name of ["slot","bonus_id","redirected_base_stats"])
 assert.equal(g.fieldOf(row,name).parentNode.hidden,true);
const craft=g.rows("crafted-rows")[0],exact=g.fieldOf(craft,"item_id");
// This legacy scenario explicitly requests fixed crafting stats and no Cubic64.
jointCraftMode(craft,false,{seed:false});setJointFlaskMode(false);
assert.equal(exact.tagName,"INPUT");assert.equal(exact.type,"number");
g.assign(row,{item_id:"100"});
g.assign(craft,{item_id:"202",slot:"head",embellishment:"arcanoweave_lining",stat_a:"crit",stat_b:"haste"});
let request=buildRequest();
assert.deepEqual(request.controls.trinket_ids,[270175,270173]);
assert.equal(request.controls.special_items[0].item_id,100);
assert.equal(request.controls.embellishments[0].item_id,202);
assert.equal(request.controls.embellishments[0].ilevel,331);
g.fieldOf(craft,"ilevel").value="329";
assert.equal(buildRequest().controls.embellishments[0].ilevel,329);
g.fieldOf(craft,"ilevel").value="";
assert.equal(Object.hasOwn(request.controls,"season_gear"),false);
exact.value="999";assert.throws(buildRequest,/다른 장비로 대체하지 않습니다/);exact.value="202";
special.value="999";assert.throws(buildRequest,{localInputCode:"USER_SPECIAL_SOURCE_INVALID"});special.value="100";
setTrinketSelection("trinket1",999,true);
assert.equal(node("trinket1").value,"999");
assert.equal(node("trinket1").selectedOptions[0].dataset.historic,"true");
assert.throws(buildRequest,/장신구 2개/);
installSeasonGearHints(null,{preserveSelection:true});
assert.equal(node("trinket1").value,"999");
assert.equal(state.seasonGear,null);
assert.throws(buildRequest,/장신구 2개/);
""")

    def test_compatible_update_route_preserves_saved_observation_not_attestation(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            root=pathlib.Path(temp)
            app=api.create_app(root=root/"runs",update_root=root/"managed",
                               token="season-gear-offline",update_platform="win32")
            client=TestClient(app,base_url="http://127.0.0.1:8765")
            route="/api/v1/simc-updates/check-compatible"
            report={"retail_compatibility":{"status":"SOURCE_BUILD_MATCHED_BINARY_UNVERIFIED",
                                          "kr_game_build":"12.1.5.70961"}}
            with mock.patch.object(app.state.simc_updates,"check_for_retail_compatibility",
                                   return_value=report) as check, \
                 mock.patch.object(api.simc_connection.LocalSimCConnectionPrefs,"status",
                                   return_value={"saved":{"observed_game_build":"12.1.5.70575"}}):
                self.assertEqual(client.post(route,json={}).status_code,403)
                check.assert_not_called()
                response=client.post(route,json={},headers=self.headers)
                self.assertEqual(response.status_code,200,response.text)
                check.assert_called_once_with()
                observed=response.json()["retail_compatibility"]
                self.assertEqual(observed["saved_simc_observed_build"],"12.1.5.70575")
                self.assertFalse(observed["saved_simc_observation_fresh"])
                self.assertFalse(observed["saved_simc_matches_kr_build"])
                self.assertEqual(observed["status"],"SOURCE_BUILD_MATCHED_BINARY_UNVERIFIED")

if __name__=="__main__":
    unittest.main()
