"""One-shot source-only discovery and real browser geometry/selection.
No packaged definitions, review manifests, DB2 graphs or previous local cache.
No Native, no whole environment build or actual DPS result.
"""
import json, os, pathlib, shutil, socket, subprocess, sys, tempfile, time
import urllib.request
from unittest import mock
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import season_module_inputs as modules
import season_module_registration as registration
import season_source_inventory as inv
import v106_user_session_controller as sessions
import v193_simc_local_updater as updater

REV="04e8e41dba7876cf9853224bf74fb7f7c60a8cab"
BUILD="12.1.7.71319"

def need(ok,code):
    if not ok:raise RuntimeError(code)

def main():
    out=ROOT/"out"/"zero-base-modules";out.mkdir(parents=True,exist_ok=True)
    result={"status":"STARTED","native_calls":0,"game_db2_requests":0}
    with tempfile.TemporaryDirectory() as td:
        temp=pathlib.Path(td);home=temp/"home";home.mkdir()
        registry=home/"SIMC_Secondary_Optimizer_control"/"season-module-definitions"
        manager=updater.SimCManager(home/"SIMC_Secondary_Optimizer_control"/"simc-common"/"simc-managed")
        moved=[]
        server=driver=None
        calls=[]
        def official(req,timeout):
            need(req.full_url.startswith(inv.API),"UNEXPECTED_SOURCE")
            req.add_header("Authorization","Bearer "+os.environ["SOURCE_API_TOKEN"])
            calls.append(req.full_url)
            return urllib.request.urlopen(req,timeout=timeout)
        try:
            for n,path in enumerate((ROOT/"data/season_modules",ROOT/"integration_probes/season_module_reviews")):
                if path.exists():
                    target=temp/("excluded-"+str(n));shutil.move(path,target);moved.append((target,path))
            need(not modules.ROOT.exists() and not registry.exists() and
                 inv.read_cached(manager,REV,BUILD) is None,"NOT_ZERO_BASE")
            with mock.patch.object(modules,"LOCAL_ROOT",registry):
                prepared=registration.prepare_source_inputs(manager,revision=REV,game_build=BUILD,
                    supported_specs=sessions.SUPPORTED,opener=official)
                need(prepared["status"]=="OPTION_INPUT_CANDIDATES" and prepared["models"],str(prepared))
                docs=modules.catalog(BUILD,REV)["modules"]
                need(len(docs)==len(prepared["models"]) and all(d["schema"]==modules.LOCAL_SCHEMA for d in docs),
                     "OLD_RESEARCH_REUSED")
                count=len(calls)
                reused=registration.prepare_source_inputs(manager,revision=REV,game_build=BUILD,
                    supported_specs=sessions.SUPPORTED,opener=lambda *_a,**_k:need(False,"REPEAT_HTTP"))
                need(reused["reused"] and len(calls)==count,"SOURCE_NOT_REUSED")
                # Known witness checked AFTER generation; not supplied as input.
                doc=next(d for d in docs if "omnium_talents" in modules.option_keys(d))
                field=doc["input_model"]["fields"][0]
                need(doc["label"]==field["key"] and field["examples"] and field["separator"]=="/",
                     "SOURCE_ONLY_VALUE_MODEL_MISSING")
                need(all(x.isascii() for x in field["examples"]),"UNEXPECTED_TRANSLATED_SOURCE_VALUES")
                result.update(preparation=prepared,models=docs,source_api_calls=count)
                structure=field.get("structure")
                need(structure and len(structure["groups"])==7 and sum(len(g["choices"]) for g in structure["groups"])==15, "ACTUAL_STRUCTURE_MISSING")
                need(sum(g["mode"]=="OPTIONAL_SINGLE" for g in structure["groups"])==4,"ACTUAL_CHOICE_GROUPS_MISSING")
                value=field["examples"][0]
                ref={"definition_id":doc["definition_id"],"definition_sha256":doc["definition_sha256"],
                     "variant_id":"manual","manual_assignments":{field["key"]:value}}
                user=sessions.user_scenario(dict(sessions.standard_controls(("mage","frost")),
                    final_T=3400,oil_hands=[],season_modules=[ref]))
                selected=modules.verify_scope(user["season_modules"],BUILD,REV)
                need(modules.apply_profile("mage=x\n",selected)=="mage=x\n"+field["key"]+"="+value+"\n",
                     "SOURCE_ONLY_EXACT_PROFILE_INPUT")
                need(modules.apply_profile("mage=x\n",[])=="mage=x\n","SOURCE_ONLY_OFF")
            result.update(preparation=prepared,models=docs,source_api_calls=count,
                zero_base=True,old_registry_and_reviews_excluded=len(moved),cache_reuse=True,
                exact_profile_input=True,source_label_translation=False)
            with socket.socket() as sock:
                sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
            base="http://127.0.0.1:"+str(port)+"/"
            env={**os.environ,"HOME":str(home),"USERPROFILE":str(home),
                 "PYTHONIOENCODING":"utf8","PYTHONDONTWRITEBYTECODE":"1"}
            server=subprocess.Popen([sys.executable,"-u",str(ROOT/"runner/v113_local_web_api.py"),"--port",str(port)],
                cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            for _ in range(120):
                need(server.poll() is None,"SERVER_EXITED")
                try:
                    with urllib.request.urlopen(base+"api/v1/health",timeout=1):break
                except OSError:time.sleep(.1)
            else:need(False,"SERVER_NOT_READY")
            options=Options()
            for arg in ("--headless=new","--no-sandbox","--disable-dev-shm-usage","--window-size=1440,950"):
                options.add_argument(arg)
            driver=webdriver.Chrome(options=options);driver.set_script_timeout(60)
            driver.get(base)
            WebDriverWait(driver,30).until(lambda d:d.execute_script("return !!state.token && state.defaults.length===26"))
            got=driver.execute_async_script("""
                const build=arguments[0],rev=arguments[1],done=arguments[2];
                $("season-game-build").value=build;$("revision").value=rev;
                switchView("optimizer");designSetTask("enhance");
                prepareSeasonModuleModels().then(()=>done({
                  cards:document.querySelectorAll("#season-module-list .season-module-card").length,
                  applied:seasonModuleDraft(),reused:seasonAutoPreparation?.report?.reused,
                  labels:seasonModuleCatalog?.modules?.map(x=>x.label)
                })).catch(e=>done({error:String(e)}));
            """,BUILD,REV)
            need(not got.get("error") and got["cards"]>=1 and got["applied"]==[] and got["reused"],str(got))
            # Real click selection and off: no Start or SimC call.
            behavior=driver.execute_script("""
                const doc=seasonModuleCatalog.modules.find(d=>d.input_model);
                const card=[...document.querySelectorAll("#season-module-list .season-module-card")]
                  .find(x=>x.firstElementChild.textContent===doc.label);
                const input=card.querySelector("textarea"),example=[...card.querySelectorAll("select")].find(x=>x.getAttribute("aria-label")?.endsWith(" 원본 예시"));
                example.value="1";example.dispatchEvent(new Event("change"));
                const controls=[...card.querySelectorAll(".season-source-choices select")];
                const checks=[...card.querySelectorAll(".season-source-choices input[type=checkbox]")];
                if(controls.length!==4||checks.length!==3||controls.some(c=>c.disabled))throw Error("STRUCTURED_CONTROLS_MISSING");
                const before=input.value;const first=controls[0];
                const prior=first.value;const alternate=[...first.options].find(o=>o.value&&o.value!==prior).value;
                first.value=alternate;first.dispatchEvent(new Event("change"));
                const changed=input.value;
                if(changed===before||!changed.split("/").includes(alternate)||changed.split("/").length!==before.split("/").length)throw Error("GROUP_REPLACEMENT_FAILED");
                const check=checks.find(c=>!c.checked);if(check){check.checked=true;check.dispatchEvent(new Event("change"));}
                const structuredValue=input.value;
                input.value=structuredValue+"/unknown_entry";input.dispatchEvent(new Event("input"));
                if(!controls.every(c=>c.disabled)||!checks.every(c=>c.disabled))throw Error("UNKNOWN_RAW_NOT_PRESERVED");
                input.value=structuredValue;input.dispatchEvent(new Event("input"));
                if(controls.some(c=>c.disabled))throw Error("STRUCTURE_NOT_REENABLED");
                [...card.querySelectorAll("button")].find(b=>b.textContent==="입력 적용").click();
                const selected=seasonModuleDraft();
                let row=[...document.querySelectorAll("#season-module-list .season-module-card")]
                  .find(x=>x.firstElementChild.textContent===doc.label);
                [...row.querySelectorAll("button")].find(b=>b.textContent==="미사용").click();
                row=[...document.querySelectorAll("#season-module-list .season-module-card")]
                  .find(x=>x.firstElementChild.textContent===doc.label);
                const off=seasonModuleDraft().length===0&&!row.querySelector("textarea");
                row.querySelector("button").click();
                return {selected,structuredValue,choiceControls:controls.length,independentControls:checks.length,off,reenabled:!!document.querySelector("#season-module-list textarea")};
            """)
            need(behavior["selected"] and behavior["off"] and behavior["reenabled"],str(behavior))
            # Layout regression uses a generic fixture, not any prior Omnium
            # node list/labels. Test nested 7-row form that broke in V1107.
            driver.execute_script("""
                const original=seasonModuleCatalog;
                const generic={definition_id:"layout_fixture",definition_sha256:"a".repeat(64),
                  module_key:"layout_fixture",label:"선택형 입력 배치 시험",
                  choice_model:{option_key:"layout_fixture",separator:"/",supersedes:[],
                    groups:Array.from({length:7},(_,i)=>({id:"g"+i,label:"선택 "+(i+1),required:false,
                      choices:[{label:"Source option "+(i+1),token:String(i+1)}]}))}};
                seasonModuleCatalog={...original,modules:[generic]};
                renderSeasonModules();
            """)
            geometry=[]
            for width in (1440,1024,390):
                driver.set_window_size(width,1000)
                driver.execute_script("document.querySelector('.season-module-section').open=true;document.querySelector('.season-module-section').scrollIntoView({block:'center'})")
                time.sleep(.25)
                g=driver.execute_script("""
                    const card=document.querySelector("#season-module-list .season-module-card");
                    const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom};};
                    const rows=[...card.querySelectorAll(":scope > .field")].map(e=>({row:rect(e),label:rect(e.querySelector("label")),select:rect(e.querySelector("select"))}));
                    return {card:rect(card),rows,viewport:innerWidth};
                """)
                need(len(g["rows"])==7 and all(r["select"]["w"]>=110 and
                     r["select"]["right"]<=g["card"]["right"]+1 and
                     (r["label"]["right"]<=r["select"]["x"]+1 or r["label"]["bottom"]<=r["select"]["y"]+1)
                     for r in g["rows"]),"LAYOUT_OVERLAP:"+str(g))
                need(all(a["row"]["bottom"]<=b["row"]["y"]+1 for a,b in zip(g["rows"],g["rows"][1:])),
                     "ROW_OVERLAP:"+str(g))
                geometry.append({"width":width,"rows":len(g["rows"]),
                                 "minimum_select_width":min(r["select"]["w"] for r in g["rows"])})
                driver.save_screenshot(str(out/("layout-"+str(width)+".png")))
            result.update(status="PASS",browser=got,behavior=behavior,geometry=geometry)
        finally:
            if driver:driver.quit()
            if server:
                server.terminate()
                try:server.wait(timeout=5)
                except subprocess.TimeoutExpired:server.kill()
            for src,dst in reversed(moved):shutil.move(src,dst)
            (out/"receipt.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
            print("ZERO_BASE_MODULE_RECEIPT",json.dumps(result,ensure_ascii=False),flush=True)

if __name__=="__main__":main()
