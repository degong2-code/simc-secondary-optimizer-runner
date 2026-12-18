"""v535: one verified user ring-enchant UI bridge, no Native or network.

Checks fail-closed browser contract. General season candidates stay blocked.
"""
from __future__ import annotations
import pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v531_current_season_positive_E_bridge as exact
import v529_current_season_eagle_E0_bridge as e0

class ExactEnchantUiScope(unittest.TestCase):
    def test_source_native_proof_stays_exact(self):
        self.assertEqual(e0.CHOICE,{"finger1":7967})
        self.assertEqual(set(exact.ENCHANTS),{7965,8025})
        self.assertEqual(exact.check_choice({"finger1":8025})[1]["haste_rating"],30)
        self.assertEqual(exact.check_choice({"finger1":7965})[1]["mastery_rating"],26)
        for bad in ({"finger2":8025},{"finger1":7964},
                    {"finger1":8025,"finger2":7965}):
            with self.assertRaises(exact.PositiveEnchantBlocked):
                exact.check_choice(bad)

    def test_backend_publishes_separate_exact_only_not_catalog_approval(self):
        api=(ROOT/"runner/v113_local_web_api.py").read_text("utf8")
        self.assertIn('"verified_exact_user_enchant_runtime":exact_runtime',api)
        self.assertIn('"general_selectable":False',api)
        self.assertIn('exact_positive_enchant.project(',api)
        self.assertIn('exact_positive_enchant.source(',api)
        self.assertIn('exact_e0_enchant.source(',api)
        self.assertIn('"installed_manifest_sha256":',api)
        self.assertIn('"runtime_selectable":False',api)
        self.assertIn('"new_approval_granted":False',api)

    def test_browser_rejects_other_class_race_items_or_unsupported_id(self):
        """Execute actual catalog projection, scope controls and new-plan input guard."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const build="12.1.5.70961",sha="a".repeat(64);
const scope={class:"hunter",spec:"survival",race:"human",finger1_item_id:268266,
 trinket_ids:[270175,270173]};
const data={schema:"v196_current_season_ui_catalog_v1",
 status:"FRESH_SEASON_CANDIDATES_UNAPPROVED_NOT_ENVIRONMENT_READY",
 source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",
 season_build:build,installed_manifest_sha256:sha,
 enchant_candidates:{items:[],selectable_count:0},
 verified_exact_user_enchant_runtime:{status:"EXACT_V528_V530_V532_V533_USER_ONLY",
 general_selectable:false,installed_manifest_sha256:sha,game_build:build,target_ilevel:334,
 scope,items:[7965,7967,8025].map(enchant_id=>({enchant_id,name:"test",
 status:"EXACT_RUNTIME_NATIVE_WITNESSED"}))}};
state.defaults=[{class:"hunter",spec:"survival"},{class:"mage",spec:"fire"}];
state.seasonGear={status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
 source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
 season_build:build,installed_manifest_sha256:sha};
state.seasonGearTargetIlevel=334;
state.options={current_season_product_choices:{food:["source_default"],potion:["source_default"],
 augmentation:["source_default"],diamond_id:[0],omnium_talents:["source_default"]}};
for(const [id,value] of Object.entries({spec:"hunter/survival",race:"human",ilevel:"334",
 trinket1:"270175",trinket2:"270173",food:"source_default",potion:"source_default",
 augmentation:"source_default",diamond:"0",omnium:"source_default",
 "max-single-stat-percent":"60",targets:"1",duration:"300",
 "season-target-socket-count":"4","season-game-build":build,
 binary:"C:/local/simc.exe",revision:"abcdef0",
 // Explicit legacy mode: this scope fixture has a short revision, and
 // tests enchant admission independently of the new startup defaults.
 "execution-report-mode":"legacy","execution-profileset-size":"0",
 "execution-search-method":"legacy","execution-parallel-workers":"1"}))node(id).value=value;
oilUseIntent=false;
runeCompatibility=()=>{};
syncInstalledOptionalConsumables=()=>{};
seasonChoice=()=>true;
refreshCombinedEmbellishmentStatus=()=>null;
let extra=[];
selectedGear=(node,group)=>group==="special_items"?extra:[];
renderSeasonOptionCatalog(data);
const ring=node("season_enchant_finger1");
assert.equal(ring.options.map(o=>o.value).join("|"),"|7965|7967|8025");
assert.equal(ring.disabled,false);
assert.equal(node("season_enchant_finger2").disabled,true);
ring.value="8025";
assert.equal(buildRequest().controls.enchant_choices.finger1,8025);
for(const [key,bad] of [["race","orc"],["spec","mage/fire"],["ilevel","330"],
 ["trinket1","270174"],["talents","not-default"],["optimizer-oil-main-id","123"]]){
 const before=node(key).value;node(key).value=bad;
 refreshExactEnchantAvailability();
 assert.equal(exactUserEnchantInputsMatch(),false);
 assert.throws(()=>buildRequest(),/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
 node(key).value=before;refreshExactEnchantAvailability();
}
node("oil_main").checked=true;refreshExactEnchantAvailability();
assert.throws(()=>buildRequest(),/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
node("oil_main").checked=false;
extra=[{item_id:123}];refreshExactEnchantAvailability();
assert.throws(()=>buildRequest(),/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
extra=[];refreshExactEnchantAvailability();
ring.value="99999";
assert.throws(()=>buildRequest(),/UNVERIFIED_ENCHANT_SELECTION_BLOCKED/);
ring.value="";
renderSeasonOptionCatalog({...data,verified_exact_user_enchant_runtime:{
 ...data.verified_exact_user_enchant_runtime,general_selectable:true}});
assert.equal(state.exactUserEnchantIds.size,0);
assert.equal(ring.disabled,true);
""")

if __name__=="__main__":unittest.main()
