"""Focused data-driven module choice, import and replay tests. No Native."""
import copy
import hashlib
import json
import pathlib
import sys
import tempfile
import shutil
import subprocess
import unittest

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import season_module_inputs as modules

BUILD="12.1.7.71319"
REV="04e8e41dba7876cf9853224bf74fb7f7c60a8cab"

def fixture():
    return {"schema":modules.CHOICE_SCHEMA,"definition_id":"future_grouped_v2",
        "module_key":"future_content","label":"Future content","game_build":BUILD,
        "simc_revision":REV,"adapter":"REVIEWED_ORDERED_TOKEN_LIST",
        "off_state":"OMIT_ON_PRISTINE_PROFILE","static_CHMV_policy":"NO_STATIC_DELTA_SOURCE_REVIEWED",
        "source_evidence":[{"path":"source.cpp","blob_sha":"1"*40}],
        "choice_model":{"option_key":"future_traits","separator":"/","supersedes":[],
        "scope_label":"Target unlocks","review_evidence":{"graph_sha256":"2"*64,
        "references":["https://example.com/source"]},"groups":[
        {"id":"a","label":"Required","required":True,"choices":[
            {"label":"First","token":"11:1"},{"label":"Second","token":"22:1"}]},
        {"id":"b","label":"Optional","required":False,"choices":[{"label":"Extra","token":"33:1"}]}]}}

class ReviewedChoices(unittest.TestCase):
    def test_grouped_selection_and_exact_import(self):
        doc=fixture()
        modules._validate(doc,doc["definition_id"])
        v=modules.variant_for(doc,"pick_2_1")
        self.assertEqual(v["assignments"],{"future_traits":"22:1/33:1"})
        self.assertEqual(modules.variant_from_assignments(doc,v["assignments"]),v)
        self.assertEqual(modules.variant_for(doc,"pick_1_0")["assignments"],{"future_traits":"11:1"})
        for bad in ("pick_0_1","pick_1_2","pick_3_0","pick_01_0","pick_1","pick_1_0_0"):
            self.assertIsNone(modules.variant_for(doc,bad))
        for bad in ("33:1/22:1","22:1/22:1","11:1/22:1","22:1/44:1","33:1"):
            self.assertIsNone(modules.variant_from_assignments(doc,{"future_traits":bad}))

    def test_reference_profile_and_replay(self):
        doc=fixture()
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            path=root/(doc["definition_id"]+".json")
            raw=json.dumps(doc).encode("utf8");path.write_bytes(raw)
            ref={"definition_id":doc["definition_id"],"definition_sha256":hashlib.sha256(raw).hexdigest(),
                 "variant_id":"pick_2_1"}
            selected=modules.resolve_choices([ref],root=root)
            self.assertEqual(modules.verify_scope(selected,BUILD,REV,root=root),selected)
            self.assertEqual(modules.apply_profile("mage=x\n",selected),"mage=x\nfuture_traits=22:1/33:1\n")
            self.assertEqual(modules.apply_profile("mage=x\n",[]),"mage=x\n")
            got=modules.import_choice("mage=x\nfuture_traits=22:1/33:1\n",definition_id=ref["definition_id"],
                 definition_sha256=ref["definition_sha256"],game_build=BUILD,revision=REV,
                 actor_keys={"mage"},root=root)
            self.assertEqual(got["choice"],ref)
            bad=copy.deepcopy(selected);bad[0]["assignments"]["future_traits"]="11:1"
            with self.assertRaises(modules.ModuleBlocked):
                modules.verify_scope(bad,BUILD,REV,root=root)
            with self.assertRaises(modules.ModuleBlocked):
                modules.resolve_choices([ref,ref],root=root)
            with self.assertRaises(modules.ModuleBlocked):
                modules.apply_profile("mage=x\nfuture_traits=existing\n",selected)

    def test_model_rejects_unsafe_keys_and_ambiguous_tokens(self):
        for field,value in (("option_key","threads"),("separator","\n")):
            doc=fixture();doc["choice_model"][field]=value
            with self.assertRaises(modules.ModuleBlocked):
                modules._validate(doc,doc["definition_id"])
        for value in ("11:1","44:1/55:1","x\nthreads=4"):
            doc=fixture();doc["choice_model"]["groups"][1]["choices"][0]["token"]=value
            with self.assertRaises(modules.ModuleBlocked):
                modules._validate(doc,doc["definition_id"])

    def test_actual_ui_keeps_old_ref_until_apply_and_off(self):
        node=shutil.which("node")
        if not node:
            self.skipTest("Node required")
        root=pathlib.Path(__file__).resolve().parents[1]
        catalog=modules.catalog(BUILD,REV)
        old=next(d for d in catalog["modules"] if d["definition_id"]=="midnight_folio_71319_04e8e41")
        new=next((d for d in catalog["modules"] if d.get("choice_model") and
                  old["definition_id"] in d["choice_model"]["supersedes"]),None)
        if new is None:
            self.skipTest("source-generated definition not yet packaged")
        oldref={"definition_id":old["definition_id"],"definition_sha256":old["definition_sha256"],
                "variant_id":"mage_fire"}
        script="const catalog="+json.dumps(catalog,ensure_ascii=True)+";const oldref="+json.dumps(oldref)+";\n"+r"""
setFields({"season-game-build":catalog.game_build,revision:catalog.simc_revision,
  "season-module-intent":"[]",omnium:""});
updateBudgetPreview=()=>{};designRefreshOptimizer=()=>{};
state.lastUserBlocker=null;
seasonModuleCatalog=catalog;
const doc=catalog.modules.find(m=>m.choice_model);
const flatten=e=>[e,...e.children.flatMap(x=>x&&typeof x==="object"?flatten(x):[])];
function controls(){
  const rows=node("season-module-list").children;
  assert.equal(rows.length,1,"superseded legacy doc must not render duplicate module");
  const all=flatten(rows[0]);
  return {selects:all.filter(e=>e.tagName==="SELECT"),
    apply:all.find(e=>e.tagName==="BUTTON"&&e.textContent==="선택 적용"),
    off:all.find(e=>e.tagName==="BUTTON"&&e.textContent==="미사용")};
}
setSeasonModuleDraft([oldref]);
let c=controls();
assert.equal(c.selects.length,7);
assert.deepEqual(seasonModuleDraft(),[oldref]);
assert.equal(c.selects[0].value,"2");
assert.equal(c.selects[3].value,"4");
c.selects[0].value="0";c.selects[0].listeners.change[0]();
assert.equal(c.apply.disabled,true);
assert.deepEqual(seasonModuleDraft(),[oldref]);
c.selects[0].value="1";c.selects[5].value="1";
c.selects[0].listeners.change[0]();
assert.equal(c.apply.disabled,false);
c.apply.listeners.click[0]();
const ref=seasonModuleDraft()[0];
assert.equal(seasonModuleDraft().length,1);
assert.equal(ref.definition_id,doc.definition_id);
assert.equal(ref.variant_id,"pick_1_2_1_4_1_1_0");
assert.equal(requireSeasonModuleChoices([ref]).length,1);
assert.equal(seasonModuleVariant(doc,ref.variant_id).assignments.omnium_talents,
  "136825:1/136816:1/136817:1/136820:1/141201:1/141294:1");
c=controls();assert.equal(c.selects[5].value,"1");assert.equal(c.apply.disabled,true);
c.off.listeners.click[0]();assert.deepEqual(seasonModuleDraft(),[]);
assert.equal(controls().off.disabled,true);
setSeasonModuleDraft([ref]);
assert.equal(controls().selects[5].value,"1");
console.log("REVIEWED_MODULE_UI_APPLY_RESTORE_OFF_PASS");
"""
        result=subprocess.run([node,str(root/"tests/webui_behavior_harness.js"),str(root/"runner/webui/app.js")],
            input=script,cwd=root,text=True,capture_output=True,timeout=30,encoding="utf8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("REVIEWED_MODULE_UI_APPLY_RESTORE_OFF_PASS",result.stdout)

    def test_published_choice_model_if_present(self):
        # Run against actual registry only after source-derived publication.
        docs=modules.catalog(BUILD,REV)["modules"]
        old=next(d for d in docs if d["definition_id"]=="midnight_folio_71319_04e8e41")
        new=next((d for d in docs if d.get("choice_model") and
                  old["definition_id"] in d["choice_model"]["supersedes"]),None)
        if new is None:
            self.skipTest("reviewed source-generated definition not yet packaged")
        model=new["choice_model"]
        self.assertEqual(len(model["groups"]),7)
        self.assertEqual(sum(len(g["choices"]) for g in model["groups"]),15)
        for variant in old["variants"]:
            migrated=modules.variant_from_assignments(new,variant["assignments"])
            self.assertIsNotNone(migrated)
            self.assertEqual(migrated["assignments"],variant["assignments"])
        for value in ("pick_1_1_1_1_1_0_0","pick_2_3_1_4_3_1_1"):
            v=modules.variant_for(new,value)
            self.assertIsNotNone(v)
            self.assertEqual(modules.variant_from_assignments(new,v["assignments"]),v)
        self.assertNotEqual(old["definition_sha256"],new["definition_sha256"])


if __name__=="__main__":
    unittest.main()
