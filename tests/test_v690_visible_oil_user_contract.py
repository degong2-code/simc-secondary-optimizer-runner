"""Focused first-user visible-oil contract, no Windows setup or Native.

This protects v690 against clicking the intentionally hidden oil checkbox.
Full real-browser/season/DPS evidence belongs to the existing one-shot job.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]


class FirstUserOilVisibleContractTests(unittest.TestCase):
    def test_oil_is_user_visible_select_not_hidden_checkbox(self):
        markup=(ROOT/"runner/webui/index.html").read_text("utf8")
        select=re.search(
            r'<select\s+id="oil-preparation-main"[^>]*>'
            r'([\s\S]*?)</select>',markup)
        self.assertIsNotNone(select)
        self.assertNotIn("hidden",select.group(0).split(">")[0])
        self.assertRegex(markup,
                         r'<input\s+id="optimizer-oil-enabled"[^>]*\shidden\b')

    def test_real_ui_change_is_wired_to_original_oil_logic(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
const f=setupOptimizerRequestFixture();
registerHandlers();
state.token="fixture";
let completed,rerenders=[];
const originalBusy=withBusy;
withBusy=fn=>{completed=originalBusy(fn);return completed;};
const preparation=renderOilPreparationChoices,gems=renderVerifiedGemChoices;
renderOilPreparationChoices=data=>{rerenders.push("oil");return preparation(data);};
renderVerifiedGemChoices=()=>{rerenders.push("gem");return gems();};
const requests=[];
api=async(...args)=>{requests.push(args);throw Error("UNEXPECTED_API");};
state.oilLoadouts=[{installed_manifest_sha256:f.sha,
 selected_oil_item_ids_by_hand:{main_hand:241123},verified_flask_item_id:241320}];
oilUseIntent=true;node("optimizer-oil-enabled").checked=true;
node("oil_main").checked=true;node("oil_off").checked=true;
setFields({"optimizer-oil-loadout":f.sha,"optimizer-oil-main-id":241123,
 "optimizer-oil-off-id":241124,"season-oil-main-id":241123,"season-oil-off-id":241124,
 "oil-preparation-main":241123,"oil-preparation-off":241124});
async function change(v){
 completed=null;node("oil-preparation-main").value=v;
 await emitControlEvent("oil-preparation-main","change");
 if(completed)await completed;
}
await change("off");
assert.equal(oilUseIntent,false);assert.equal(node("optimizer-oil-enabled").checked,false);
assert.equal(node("optimizer-oil-use-mode").value,"off");
assert.equal(node("oil_main").checked,false);assert.equal(node("oil_off").checked,false);
for(const id of ["optimizer-oil-loadout","optimizer-oil-main-id","optimizer-oil-off-id",
 "season-oil-main-id","season-oil-off-id","oil-preparation-off"])
 assert.equal(field(id),"");
assert.equal(field("oil-preparation-main"),"off");
assert.equal(state.seasonGearTargetIlevel,null);
assert.equal(node("optimizer-oil-toggle-status").textContent,"미사용");
assert(rerenders.includes("oil")&&rerenders.includes("gem"));
// Re-enable only by selecting a physical candidate in the verified build scope.
state.oilLoadouts=[];
state.oilCatalog={schema:"v1",status:"OIL_PREPARATION_SOURCE_IDENTIFIED",
 game_build:f.build,target_ilevel:334,
 oil_preparation_source:{status:"OIL_PREPARATION_SOURCE_IDENTIFIED",items:[
 {status:"SOURCE_IDENTIFIED_PREPARATION_ONLY",user_selectable:false,
 physical_item_id:241123,name_enUS:"Oil A"}]}};
for(const key of ["busy","running"]){
 state[key]=true;await change("241123");state[key]=false;
 assert.equal(oilUseIntent,false);
 assert.equal(field("optimizer-oil-main-id"),"");
}
await change("off");
assert.equal(oilUseIntent,false);
assert.equal(requests.length,0);
""")

    def test_first_user_driver_selects_visible_off_and_checks_mirror(self):
        script=(ROOT/"integration_probes/"
                "p1_v690_one_zip_first_user_zero_history_once.py").read_text(
                    "utf8")
        self.assertIn('Select(oil_mode).select_by_value("off")',script)
        self.assertIn('wait_idle(driver,60)',script)
        self.assertIn('visible_oil_after_attempt',script)
        self.assertIn(
            'e.web_environment_scope?.environment_ready===true',script)
        self.assertIn(
            'e.web_environment_scope?.environment_installed===true',script)
        self.assertIn('oil_mode.is_displayed() and oil_mode.is_enabled()',script)
        # JS uses an explicit line break before .checked. Whitespace is
        # not a behavioral change; inspect the exact target expression.
        self.assertRegex(
            script,
            r"document\.getElementById\('optimizer-oil-enabled'\)\s*"
            r"\.checked")
        self.assertIn('record["last_completed_stage"]="VISIBLE_OIL_OFF_APPLIED"',
                      script)
        self.assertNotIn("clickable(driver,oil)",script)


if __name__=="__main__":
    unittest.main()
