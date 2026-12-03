"""P3 v666: user screenshot follow-up (no Native or season-source collection)."""
from __future__ import annotations
import pathlib, shutil, subprocess, unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]


class UserFeedbackV666(unittest.TestCase):
    def test_optimizer_readiness_real_js_no_speculative_oil_and_button_reasons(self):
        """Full production JS; existing verified oil result is a service fixture."""
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const fixture=setupOptimizerRequestFixture();
state.token="local";
state.verifiedInstalledBuildFromThisPage=fixture.build;
state.busy=false;state.session="";
node("season-build-remedy").hidden=true;
node("season-build-running").hidden=true;
node("filled-result").hidden=true;
// Same as the original test: exercise button admission, not the separately
// tested exact oil loadout matcher. No status refresh may start Native/API.
let oilOk=false;
selectedFullVerifiedOil=()=>oilOk;
api=async()=>{throw Error("STATUS_NOT_ALLOWED_TO_START_NATIVE");};
oilUseIntent=true;
function refresh(){buttonState();}
refresh();
assert.equal(node("start-btn").disabled,true);
assert(node("optimizer-submit-note").textContent.includes("무기 기름"));
oilUseIntent=false;refresh();
assert.equal(node("start-btn").disabled,false);
assert.equal(node("optimizer-submit-note").textContent,"계산 준비 완료");
node("trinket2").value="";refresh();
assert.equal(node("start-btn").disabled,true);
assert(node("optimizer-submit-note").textContent.includes("장신구 2개"));
node("trinket2").value="270173";oilUseIntent=true;oilOk=true;refresh();
assert.equal(node("start-btn").disabled,false);
node("ilevel").value="335";refresh();
assert.equal(node("start-btn").disabled,false,
 "season preparation must remain an actionable button before gear selection");
assert(node("optimizer-submit-note").textContent.includes("시즌 환경"));
state.busy=true;refresh();
assert.equal(node("start-btn").disabled,true,
 "busy must disable even in season-preparation mode");
state.busy=false;node("ilevel").value="";refresh();
assert.equal(node("start-btn").disabled,true);
assert(node("optimizer-submit-note").textContent.includes("아이템레벨"));
""")

    def test_b8_specific_missing_evidence_error_and_no_oil_conflation(self):
        api=(ROOT/"runner/v113_local_web_api.py").read_text("utf8")
        ui=(ROOT/"runner/webui/app.js").read_text("utf8")
        for code in ("WEB_SELECTED_B8_EXACT_STATIC_VARIANTS_PENDING",
                     "WEB_SELECTED_B8_PROFILE_SOURCE_PENDING"):
            self.assertIn(code,api)
            self.assertIn(code,ui)
        self.assertIn('observed=="B8_SELECTED_PROFILE_STATIC_VARIANTS_PENDING_NO_NATIVE"',api)
        self.assertIn('observed=="V216_TO_V098_SOURCE_PROFILE_PENDING"',api)
        self.assertIn("if(!oilUseIntent){",ui)
        self.assertIn('$("oil_main").checked=false;$("oil_off").checked=false;',ui)
        self.assertIn('state.seasonGearTargetIlevel=null;',ui)

    def test_partial_special_gear_list_not_a_full_season_or_a_display_limit(self):
        html=(ROOT/"runner/webui/index.html").read_text("utf8")
        self.assertIn('id="equipment-special-status"',html)
        self.assertIn('id="optimizer-submit-note" role="status" aria-live="polite"',html)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
setupGearRowsFixture();
const gear={...state.seasonGear,full_season_completeness_confirmed:false,
 selected_slot_inventory:{two_hand:{neck:[2]}},choices:{
 trinket:[{item_id:270175,name:"A"},{item_id:270173,name:"B"}],
 special_effect_gear_candidate:Array.from({length:19},(_,i)=>({
 item_id:1000+i,name:"Candidate "+i,inventory_type:2,compatible_dps_specs:[f.spec]}))}};
refreshOfficialEquipmentIcons=async()=>{};
installSeasonGearHints(gear);
const status=()=>node("equipment-special-status").textContent;
assert.match(status(),/현재 전문화 후보 19종.*시즌 전체 목록 완성 확인 전/);
const renderedIds=()=>Array.from(node("equipment-special-grid").children)
 .flatMap(x=>x.className==="equipment-group-first"?Array.from(x.children):[x])
 .filter(x=>x.dataset.itemId).map(x=>Number(x.dataset.itemId)).sort((a,b)=>a-b);
assert.deepEqual(renderedIds(),Array.from({length:19},(_,i)=>1000+i));
assert.match(node("season-gear-note").textContent,/19종.*시즌 전체 목록의 완전성은 아직 확인되지 않았습니다/);
node("equipment-special-search").value="1001";drawInlineEquipment();
assert.match(status(),/19종 중 검색 결과 1종/);
assert.deepEqual(renderedIds(),[1001]);
gear.full_season_completeness_confirmed=true;drawInlineEquipment();
assert.match(status(),/시즌 목록 확인됨/);
installSeasonGearHints(null);assert.match(status(),/후보 검증·설치 필요/);
""")

if __name__=="__main__":unittest.main()
