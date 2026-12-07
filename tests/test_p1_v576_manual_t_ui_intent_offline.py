"""v576: exact user manual-final-T intent must not silently become auto T.

Execute the production UI helpers with a bounded minimal DOM. This is
client-side request validation; verified installed season, L/E/J/F/O accounting
and user feasibility remain server-owned by v222/v098. Native/HTTP zero.
"""
from __future__ import annotations
import pathlib,unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]

class ManualFinalTUIOffline(unittest.TestCase):
    def test_actual_manual_mode_and_request_builder(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self,r"""
const f=setupOptimizerRequestFixture();
state.allowedRacesBySpec[f.spec]=["orc"];
setFields({"class-choice":"hunter",race:"orc"});
node("raid_buffs").checked=true;
const input=node("final_T");
node("optimizer-form").reportValidity=()=>input.checkValidity();
input.checkValidity=()=>!input.required||(/^[0-9]+$/.test(input.value)&&
  Number(input.value)>=1&&Number(input.value)<=100000);
input.reportValidity=()=>input.checkValidity();
node("manual-t-mode").checked=true;
updateManualTMode();
assert.equal(input.required,true);
assert.equal(input.disabled,false);
assert.equal(node("manual-t-field").hidden,false);
assert.throws(()=>buildRequest(),/수동 최종 T를 입력해야 합니다/);
for(const bad of ["0","100001","-1","1.5","garbage"]){
  input.value=bad;
  assert.throws(()=>buildRequest(),/수동 최종 T는 1~100000/);
  assert.throws(()=>manualFinalTOrNull(),/수동 최종 T는 1~100000/);
}
input.value="3414";
const manual=buildRequest();
assert.equal(manualFinalTOrNull(),3414);
assert.equal(manual.controls.final_T,3414);
assert.equal(manual.controls.ilevel,334);
assert.deepEqual(manual.controls.trinket_ids,[270175,270173]);
assert.equal(manual.installed_season_game_build,f.build);
assert.equal(manual.installed_manifest_sha256,f.sha);
assert.equal(manual.current_season_product,true);
assert.deepEqual(manual.controls.oil_hands,[]);
node("manual-t-mode").checked=false;
updateManualTMode();
assert.equal(input.required,false);
assert.equal(input.disabled,true);
// Approved dormant draft: never transmitted in automatic mode.
assert.equal(input.value,"3414");
assert.equal(manualFinalTOrNull(),null);
assert.equal(buildRequest().controls.final_T,null);
assert.equal(manualFinalTOrNull(),null);
assert.equal(buildRequest().controls.final_T,null);
node("manual-t-mode").checked=true;updateManualTMode();
assert.equal(buildRequest().controls.final_T,3414);
""")

    def test_source_html_explicit_manual_validation(self):
        html=(ROOT/"runner/webui/index.html").read_text("utf8")
        self.assertIn('id="manual-t-mode" type="checkbox"',html)
        self.assertIn('id="final_T" type="number" min="1" max="100000"',html)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();state.token="fixture";
let prepares=0,posts=[],confirms=0;
prepareSeasonBeforeOptimizerStart=async()=>{prepares++;return false;};
api=async(path,opt)=>{posts.push([path,opt]);return {session_id:"a".repeat(20)};};
window.confirm=()=>{confirms++;return true;};pollOnce=async()=>{};
const input=node("final_T");
input.checkValidity=()=>/^[1-9][0-9]*$/.test(input.value)&&Number(input.value)<=100000;
node("manual-t-mode").checked=true;await emitControlEvent("manual-t-mode","change");
assert.equal(input.required,true);assert.equal(input.disabled,false);
for(const value of ["","0","100001","1.5"]){
 input.value=value;await emitControlEvent("start-btn","click");
 assert.equal(prepares,0);assert.equal(posts.length,0);assert.equal(confirms,0);
}
input.value="3414";await emitControlEvent("start-btn","click");
assert.equal(prepares,1);assert.equal(confirms,1);assert.equal(posts[0][1].payload.controls.final_T,3414);
node("manual-t-mode").checked=false;await emitControlEvent("manual-t-mode","change");
assert.equal(input.required,false);assert.equal(input.disabled,true);assert.equal(input.value,"3414");
await emitControlEvent("start-btn","click");
assert.equal(posts[1][1].payload.controls.final_T,null);
""")

if __name__=="__main__":unittest.main()
