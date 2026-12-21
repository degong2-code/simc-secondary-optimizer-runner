"""v579: execute real UI oil-default-to-exact-v212 binder on one verified
physical O>0 installed receipt. Offline, no Native, no network, synthetic
browser DOM/calls; original UI code rather than a rewritten algorithm.
v578 retains separate real same-build SimC positive-O evidence.
"""
from __future__ import annotations
import pathlib
import shutil
import subprocess
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]

class DefaultOilInstalledShaUI(unittest.TestCase):
    def test_one_user_default_on_binds_verified_positive_oil_fj_sha_once(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
const BUILD=f.build,OLD="a".repeat(64),OIL="b".repeat(64);
const event=[],urls=[],notices=[],selected=[];
const gear=sha=>({status:"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
 source_scope:"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",season_build:BUILD,
 installed_manifest_sha256:sha,weapon_forms:{"paladin/retribution":"two_hand"},
 choices:{special_effect_gear_candidate:[]}});
state.seasonGear=gear(OLD);state.seasonGearTargetIlevel=334;
state.oilLoadouts=[];state.oilCatalog=null;
oilUseIntent=true;
const row={installed_manifest_sha256:OIL,selected_oil_item_ids_by_hand:{main_hand:243734},
 verified_flask_item_id:241324,verified_variant_count:1,
 ordinary_four_gem_profile:true,display_name:"주무기 기름 #243734"};
const catalog={schema:"v113_verified_installed_oil_loadouts_v1",
 status:"VERIFIED_INSTALLED_OIL_LOADOUTS",game_build:BUILD,target_ilevel:334,items:[row]};
setFields({spec:"paladin/retribution","season-game-build":BUILD,ilevel:"334",
 "season-target-socket-count":"4","season-selected-flask-id":"241324",
 final_T:"3500",trinket1:"270175",trinket2:"270173"});
node("manual-t-mode").checked=true;
renderInstalledFlaskChoices=data=>{event.push("flasks");assert.strictEqual(data,catalog);};
api=async url=>{
 urls.push(url);
 if(url.startsWith("/api/v1/verified-oil-loadouts?")){
  event.push("catalog-get");return catalog;
 }
 if(url.startsWith("/api/v1/season-gear?")){
  event.push("exact-v212-gear-get");
  assert(url.endsWith("&installed_manifest_sha256="+OIL));
  assert(event.includes("flasks"),"Flask catalog must be rendered first");
  return gear(OIL);
 }
 throw Error("UNEXPECTED_HTTP_OR_NATIVE:"+url);
};
installSeasonGearHints=g=>{selected.push(g.installed_manifest_sha256);
 state.seasonGear=g;state.seasonGearTargetIlevel=null;};
setTrinketSelection=(id,v)=>node(id).value=v;
fillGearRows=()=>{};specialAllowedSlots=()=>[];renderSeasonOptionCatalog=()=>{};
restoreInstalledSeasonOptionCatalog=async obj=>{
 event.push("options-read");assert.equal(obj.installed_manifest_sha256,OIL);
};
updateBudgetPreview=()=>{};setNotice=s=>notices.push(s);
oilCompatibility=()=>{};refreshDefaultConsumableSummaries=()=>{};
const gearGets=()=>urls.filter(x=>x.startsWith("/api/v1/season-gear?")).length;
await refreshInstalledOilLoadouts();
assert.deepStrictEqual(selected,[OIL]);
assert.equal(state.seasonGear.installed_manifest_sha256,OIL);
assert.equal(state.seasonGearTargetIlevel,334);
assert.equal(field("optimizer-oil-loadout"),OIL);
assert.equal(field("optimizer-oil-main-id"),"243734");
assert.equal(node("oil_main").checked,true);
assert.equal(node("oil_off").checked,false);
assert.equal(field("final_T"),"3500");
assert.equal(node("manual-t-mode").checked,true);
assert.deepStrictEqual([field("trinket1"),field("trinket2")],["270175","270173"]);
assert(selectedFullVerifiedOil());
assert.equal(gearGets(),1);
await refreshInstalledOilLoadouts();
assert.equal(gearGets(),1,"ALREADY_BOUND_NO_SECOND_GEAR_GET");
// Ambiguous F/J must invalidate old O=0 readiness without guessing.
state.seasonGear.installed_manifest_sha256=OLD;
state.seasonGearTargetIlevel=334;
node("oil_main").checked=false;node("oil_off").checked=false;
setFields({"optimizer-oil-main-id":"","optimizer-oil-off-id":""});
row.verified_variant_count=2;
await refreshInstalledOilLoadouts();
assert.equal(gearGets(),1);
assert.equal(state.seasonGearTargetIlevel,null);
assert(notices.at(-1).includes("둘 이상"));
row.verified_variants=[
 {installed_manifest_sha256:OLD,verified_flask_item_id:241325,
  ordinary_four_gem_profile:true,reference_G_track:"general"},
 {installed_manifest_sha256:OIL,verified_flask_item_id:241324,
  ordinary_four_gem_profile:true,reference_G_track:"general"}];
row.installed_manifest_sha256=OLD;
await refreshInstalledOilLoadouts();
node("season-verified-flask").value="241324";
await chooseInstalledFlask();
assert.equal(state.seasonGear.installed_manifest_sha256,OIL);
assert.equal(field("optimizer-oil-loadout"),OLD);
assert.equal(gearGets(),2);
row.verified_variants[0].verified_flask_item_id=241324;
state.seasonGear.installed_manifest_sha256="c".repeat(64);
state.seasonGearTargetIlevel=334;
node("oil_main").checked=false;node("optimizer-oil-main-id").value="";
await refreshInstalledOilLoadouts();
assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(gearGets(),2);
""")

    def test_no_new_collection_or_unverified_default_approval(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
setupGearRowsFixture();
const defaults=[
 {class:"hunter",spec:"survival",race:"human",trinket_ids:[270175,270173],ilevel:334,targets:1,duration_seconds:300,raid_buffs:true},
 {class:"warrior",spec:"fury",race:"human",trinket_ids:[270175,270173],ilevel:334,targets:1,duration_seconds:300,raid_buffs:true},
 {class:"warrior",spec:"arms",race:"human",trinket_ids:[270175,270173],ilevel:334,targets:1,duration_seconds:300,raid_buffs:true}
];
const base={...state.seasonGear,reference_G_track:"general",weapon_forms:{"hunter/survival":"two_hand","warrior/fury":"dual_two_hand","warrior/arms":"two_hand"},
 choices:{trinket:[{item_id:270175,name:"A"},{item_id:270173,name:"B"}]}};
const options={...state.options,food:["source_default","verified_food"],potion:["source_default","verified_potion"],
 augmentation:["source_default"],diamond_id:[0],omnium_talents:["source_default"]};
const sha="c".repeat(64);
const row={installed_manifest_sha256:sha,selected_oil_item_ids_by_hand:{main_hand:243734},
 verified_flask_item_id:241324,verified_variant_count:1,ordinary_four_gem_profile:true,
 display_name:"Verified oil"};
const verified={schema:"v113_verified_installed_oil_loadouts_v1",status:"VERIFIED_INSTALLED_OIL_LOADOUTS",
 game_build:f.build,target_ilevel:334,items:[row],verified_base_flask_installs:[]};
let reply=verified,reads=[],lastBusy;
const calls=[];
const originalBusy=withBusy;
withBusy=fn=>{lastBusy=originalBusy(fn);return lastBusy;};
// The generated rows already exist. Keep startup and character selection
// real, substitute only separate credential/connection/history renderers.
gearInputs=()=>{};
initializeSearchChoices=()=>{};
refreshSourceCredentialStatus=async()=>{};
refreshSavedSimcConnection=async()=>null;
refreshSimcUpdater=async()=>{};
loadRecentSessions=async()=>{};
refreshOfficialGameTerms=async()=>{};
refreshOfficialEquipmentIcons=async()=>{};
renderSeasonOptionCatalog=()=>{};
beginPolling=()=>{};
state.oilCatalog=null;
node("spec").value="";
api=async(path,opt)=>{
 calls.push([path,opt?.method||"GET"]);
 if(path==="/api/v1/bootstrap")return {session_token:"fixture"};
 if(path==="/api/v1/defaults")return {archetypes:defaults};
 if(path==="/api/v1/options")return options;
 if(path==="/api/v1/season-gear")return base;
 if(path==="/api/v1/season-option-catalog")return {};
 if(path.startsWith("/api/v1/verified-oil-loadouts?")){
  reads.push([field("spec"),field("ilevel")]);return reply;
 }
 if(path==="/api/v1/season-gear?game_build="+f.build+"&target_ilevel=334&installed_manifest_sha256="+sha)
  return {...base,installed_manifest_sha256:sha};
 if(path==="/api/v1/season-option-catalog?game_build="+f.build+"&target_ilevel=334&installed_manifest_sha256="+sha)
  return {schema:"v196_current_season_ui_catalog_v1",status:"SOURCE_COMBINED_WITH_CLEAR_APPROVAL_BOUNDARY",
    source_scope:"VERIFIED_INSTALLED_V212_OPTION_CATALOG",installed_manifest_sha256:sha,season_build:f.build};
 throw Error("UNEXPECTED_API "+path);
};
await initialize();
// This fixture does not supply a full SimC revision or CPU capacity.
node("execution-parallel-workers").value="1";
assert.deepEqual(reads,[["hunter/survival","334"]]);
assert.equal(state.seasonGear.installed_manifest_sha256,sha);
assert.equal(state.seasonGearTargetIlevel,334);
assert.equal(node("oil_main").checked,true);
assert.equal(field("optimizer-oil-main-id"),"243734");
assert.equal(node("oil_off").checked,false);
assert.equal(calls.filter(([p])=>p.startsWith("/api/v1/season-gear?")).length,1);
await refreshInstalledOilLoadouts();
assert.equal(calls.filter(([p])=>p.startsWith("/api/v1/season-gear?")).length,1);
// Spec changes re-filter the same scoped response; changing weapon form
// does not require a second local scan of every sealed receipt.
node("class-choice").value="warrior";
await emitControlEvent("class-choice","change");await lastBusy;
assert.equal(reads.length,2);
assert.equal(node("oil_main").checked,false);assert.equal(node("oil_off").checked,false);
assert.equal(selectedFullVerifiedOil(),null);
assert.equal(optimizerNeedsSeasonPreparation(),true);
node("spec").value="warrior/arms";
await emitControlEvent("spec","change");await lastBusy;
assert.equal(reads.length,2);
assert.equal(selectedFullVerifiedOil().installed_manifest_sha256,sha);
// A deliberate refresh still reads new on-disk state. A subsequent
// character change must use the refreshed absence, not the old option.
reply={...verified,items:[]};
await refreshInstalledOilLoadouts();
assert.equal(reads.length,3);
node("class-choice").value="hunter";
await emitControlEvent("class-choice","change");await lastBusy;
assert.equal(reads.length,3);
assert.equal(selectedFullVerifiedOil(),null);
// A ready base catalogue is not final run authority. Missing oil must
// block the actual request rather than forcing a needless base rebuild.
assert.equal(optimizerNeedsSeasonPreparation(),false);
assert.equal(field("optimizer-oil-main-id"),"");
for(const id of ["food","potion","augmentation","omnium"])node(id).value="source_default";
node("diamond").value="0";
setTrinketSelection("trinket1","270175");
setTrinketSelection("trinket2","270173");
assert.throws(buildRequest,/무기 기름 사용이 선택되어 있지만/);
assert(calls.every(([,method])=>method==="GET"));
assert.equal(calls.filter(([p])=>p.startsWith("/api/v1/season-gear?")).length,1);
""")

if __name__=="__main__":
    unittest.main()
