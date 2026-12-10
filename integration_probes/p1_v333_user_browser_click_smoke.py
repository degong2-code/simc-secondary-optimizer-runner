#!/usr/bin/env python3
"""P1: real Chrome click smoke, localhost-only, no SimC binary or Native."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

ROOT=pathlib.Path(__file__).resolve().parents[1]
URL="http://127.0.0.1:8765/"

def need(ok,code):
    if not ok: raise RuntimeError("V333_"+code)

def select_label(driver,field,query,expected):
    wait=WebDriverWait(driver,12)
    search=wait.until(lambda d:d.find_element(By.ID,"choice-"+field))
    need(search.is_displayed(),"SEARCH_NOT_VISIBLE")
    search.click()
    search.send_keys(Keys.CONTROL,"a")
    search.send_keys(query)
    options=wait.until(lambda d:d.find_elements(By.CSS_SELECTOR,
        "#choice-"+field+"-results button.choice-result"))
    matching=[x for x in options if expected in x.text]
    need(matching,"MISSING_SEARCH_RESULT_"+field)
    matching[0].click()

def main():
    report={"schema":"v333_user_browser_smoke_v1","status":"NOT_STARTED",
            "new_native_calls":0,"new_session_calls":0}
    out=ROOT/"out";out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v333-web-") as home:
        env=dict(os.environ,HOME=home,USERPROFILE=home)
        server=subprocess.Popen([sys.executable,"-u",
            str(ROOT/"runner/v113_local_web_api.py"),"--port","8765"],
            cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        driver=None
        try:
            for _ in range(100):
                need(server.poll() is None,"SERVER_EXITED")
                try:
                    with urlopen(URL+"api/v1/health",timeout=1) as r:
                        if r.status==200:break
                except OSError:time.sleep(.1)
            else:need(False,"SERVER_NOT_READY")
            options=Options()
            for arg in ("--headless=new","--no-sandbox","--disable-dev-shm-usage",
                        "--window-size=1440,950"):
                options.add_argument(arg)
            driver=webdriver.Chrome(options=options)
            driver.get(URL)
            wait=WebDriverWait(driver,25)
            wait.until(lambda d:d.find_element(By.ID,"class-choice").is_enabled())
            need(len(driver.find_elements(By.CSS_SELECTOR,
                "#class-choice option"))==13,"CLASS_COUNT")
            select_label(driver,"class-choice","드루이드","드루이드")
            select_label(driver,"spec","조화","조화")
            need(driver.find_element(By.ID,"spec").get_attribute("value")==
                 "druid/balance","SPEC_VALUE")
            need(driver.find_element(By.ID,"race").get_attribute("value")==
                 "나이트 엘프","DRUID_RACE")
            select_label(driver,"class-choice","기원사","기원사")
            need(driver.find_element(By.ID,"spec").get_attribute("value")==
                 "evoker/devastation","EVOKER_SPEC")
            need(driver.find_element(By.ID,"race").get_attribute("value")==
                 "드랙티르","EVOKER_RACE")
            roster=[o.get_attribute("value") for o in
                driver.find_elements(By.CSS_SELECTOR,"#race-list option")]
            need(roster==["드랙티르"],"EVOKER_ROSTER")
            # v336: actual browser fetches the immutable 64/64 official
            # Blizzard source by exact installed game build, with no Native.
            verified=driver.execute_async_script("""
                const done=arguments[0];
                refreshOfficialGameTerms('12.1.5.70783').then(()=>
                    done({status:document.getElementById('season-terms-status').textContent,
                          spec:document.getElementById('spec').value,
                          race:document.getElementById('race').value}))
                .catch(e=>done({error:String(e)}));
            """)
            need(not verified.get("error") and
                 "공식 한국어 게임 용어 확인 64종" in verified["status"],
                 "V336_VERIFIED_KO_TERMS_NOT_APPLIED")
            need(verified["spec"]=="evoker/devastation" and
                 verified["race"]=="드랙티르",
                 "V336_SOURCE_CHANGED_SIMC_CHARACTER_SELECTION")
            select_label(driver,"class-choice","악마사냥꾼","악마사냥꾼")
            select_label(driver,"spec","포식","포식")
            need(driver.find_element(By.ID,"spec").get_attribute("value")==
                 "demonhunter/devourer","V336_DEVOURER_OFFICIAL_NAME_ID_DRIFT")
            select_label(driver,"class-choice","기원사","기원사")
            need(len(driver.find_elements(By.CSS_SELECTOR,
                 "#trinket1 option"))==64,"TRINKETS_63")
            select_label(driver,"trinket1","메레크타","메레크타의 송곳니")
            need(driver.find_element(By.ID,"trinket1").get_attribute("value")==
                 "158367","OFFICIAL_ID")
            need(not driver.find_element(By.ID,"binary").get_attribute("value"),
                 "UNEXPECTED_SIMC_CONFIG")
            driver.find_element(By.ID,"start-btn").click()
            wait.until(lambda d:"연결 설정을 먼저 완료" in
                       d.find_element(By.ID,"notice").text)
            need(driver.find_element(By.ID,"simc-technical-panel").
                 get_attribute("open") is not None,"SIMC_SETUP_NOT_SHOWN")
            # The ID is inside a deliberately hidden developer-only node;
            # Selenium .text omits hidden text even when no job was started.
            need(driver.find_element(By.ID,"session-id").
                 get_property("textContent").strip()=="없음",
                 "UNEXPECTED_JOB")
            api_traffic=driver.execute_script(
                "return performance.getEntriesByType('resource').filter("+
                "e=>e.name.includes('/longrun/start')).length")
            need(api_traffic==0,"UNEXPECTED_NATIVE_START_REQUEST")
            # Browser runtime regression: a previous V291_RESULT.json remains
            # ready while the same sealed session is being resumed. Do not
            # show the old "final" DPS as the active worker's new result.
            # Synthetic display state only: no API start, session or Native.
            active_view=driver.execute_script("""
                const filled=document.getElementById('filled-result');
                filled.hidden=false;
                renderProgress({enabled:true,active:true,result_ready:true,
                  progress:{status:'RUNNING',planned_jobs:64,
                    completed_jobs:16,progress_percent:25,
                    worker:{status:'RUNNING'}}});
                return {filled_hidden:filled.hidden,
                  empty_visible:!document.getElementById('empty-result').hidden,
                  running:document.getElementById('run-label').textContent,
                  progress:document.getElementById('progress-label').textContent};
            """)
            need(active_view["filled_hidden"] and active_view["empty_visible"]
                 and active_view["running"]=="진행 중"
                 and "평가 16회" in active_view["progress"],
                 "ACTIVE_RESUME_STALE_RESULT_VISIBLE")
            # Simulated restart: V293 saved RUNNING, but the OS worker is
            # inactive. The prior sealed session must not appear simply idle.
            orphan_view=driver.execute_script("""
                renderProgress({enabled:true,active:false,result_ready:true,
                  progress:{status:'RUNNING',planned_jobs:64,
                    completed_jobs:16,progress_percent:25,
                    worker:{status:'RUNNING'}}});
                return {label:document.getElementById('run-label').textContent,
                  stage:document.getElementById('stage-text').textContent,
                  can_resume:!document.getElementById('resume-btn').disabled};
            """)
            need("실행 중단" in orphan_view["label"] and
                 "재개 가능" in orphan_view["label"] and
                 "저장된 세션을 재개할 수 있습니다" in orphan_view["stage"],
                 "INACTIVE_STALE_WORKER_MISLABELLED_IDLE")
            report.update(status="PASS",classes=13,supported_dps=26,
                          active_resume_stale_result_hidden=True,
                          inactive_stale_worker_resumable_label=True,
                          verified_official_game_terms=64,
                          verified_source_build="12.1.5.70783",
                          displayed_official_trinkets=63,selected_item_id=158367,
                          known_evoker_races=roster)
        finally:
            if driver is not None:
                try:driver.save_screenshot(str(out/"v333_user_browser.png"))
                except Exception:pass
                driver.quit()
            server.terminate()
            try:server.wait(timeout=5)
            except subprocess.TimeoutExpired:server.kill()
            (out/"v333_user_browser_receipt.json").write_text(
                json.dumps(report,ensure_ascii=False,indent=2)+"\n",
                encoding="utf8")
            print("V333_BROWSER "+json.dumps(report,ensure_ascii=False),flush=True)

def export_only():
    """Focused real Chrome download on existing loopback server; fake saved observations, not DPS."""
    import hashlib
    import threading
    import zipfile
    from unittest import mock
    import uvicorn
    from fastapi.testclient import TestClient
    import v113_local_web_api as web
    import v106_user_session_controller as sessions
    lr=web.longrun_sessions
    digest=lambda b:hashlib.sha256(b).hexdigest()
    out=ROOT/"out";out.mkdir(exist_ok=True)
    report={"schema":"v333_best_export_browser_v1","status":"NOT_STARTED",
            "synthetic_observations":True,"new_native_calls":0}
    driver=None;server=None;thread=None
    try:
        with tempfile.TemporaryDirectory(prefix="v333-export-") as tmp:
            root=pathlib.Path(tmp);download=root/"downloads";download.mkdir()
            binary=root/"fake_simc.exe";binary.write_bytes(b"FAKE_SIMC_BINARY_ZERO_NATIVE")
            token="offline-only-token"
            app=web.create_app(root=root/"runs",token=token,update_root=root/"updates",
                               batch_root=root/"batch",simc_root=root)
            client=TestClient(app,base_url=URL.rstrip("/"))
            headers={"x-simc-local-token":token,"origin":URL.rstrip("/")}
            with mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE")):
                plan=client.post("/api/v1/sessions/plan",headers=headers,json={
                    "controls":sessions.standard_controls(),"binary":str(binary),
                    "revision":"7bc1071","static_cache":None})
            need(plan.status_code==200,"EXPORT_PLAN_"+str(plan.status_code))
            sid=plan.json()["session_id"];folder=root/"runs"/sid
            lr.config_path(folder).write_text(json.dumps({"schema":lr.SCHEMA,
                "native_budget":64,"manifest_sha256":lr.source_identity(folder)}),encoding="utf8")
            output=lr.stage_path(folder,64)/"simc_results"
            identity=json.loads((folder/"V106_SESSION_IDENTITY.json").read_text("utf8"))
            user=identity["user"];ratings=dict(zip(lr.durable.scenario.STATS,(769,933,1141,317)))
            rows=[]
            # Same leader as original export test, three additional actual
            # stored fixture rows, two close to each other with mixed verdicts.
            points=[(56,190000,ratings,287.14),(320,185303.2,ratings,287.14),
                (56,185200,dict(zip(ratings,(1125,577,1141,317))),287.14),
                (56,184500,dict(zip(ratings,(1124,578,1141,317))),100),
                (56,185100,dict(zip(ratings,(769,1290,784,317))),287.14)]
            for i,(n,dps,point,sem) in enumerate(points):
                case=lr.durable.case_folder(output,i);case.mkdir(parents=True)
                raw=("talents="+user["character"]["talents"]+"\niterations="+str(n)+"\n").encode()
                native=json.dumps({"synthetic_test":True,"iterations":n}).encode()
                key=str(i+1)*64
                row={"index":i,"iterations":n,"phase":"scout" if i==0 else "precision",
                     "final_T":point,"case_key":key,"input_sha256":digest(raw),
                     "native_sha256":digest(native),"dps_mean":dps,"dps_sem":sem,"samples":n}
                receipt={"status":"PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT",
                    "target":point,"case_key":key,"iterations":n,"input_sha256":digest(raw),
                    "native_json_sha256":digest(native),"dps_mean":dps,"dps_sem":sem,
                    "dps_samples":n,"simc_binary_sha256":identity["simc_binary_sha256"],
                    "native_revision":"7bc1071"}
                (case/"input.simc").write_bytes(raw);(case/"result.json").write_bytes(native)
                (case/"native_receipt.json").write_text(json.dumps(receipt),encoding="utf8")
                rows.append(row)
            (output/"V291_JOURNAL.jsonl").write_text(
                "".join(json.dumps(r)+"\n" for r in rows),encoding="utf8")
            # Build the real summary from synthetic fixture observations.
            import v094_durable_inclusive_adaptive_runner as bounded
            summary=bounded._candidate_summary([
                dict(v092_base_target=r["final_T"],target=r["final_T"],
                     iterations=r["iterations"],case_key=r["case_key"],
                     dps_mean=r["dps_mean"],dps_sem=r["dps_sem"]) for r in rows],
                3160,dict.fromkeys(ratings,0))
            need(len(summary["material_alternatives"])==3,"FIXTURE_ALT_COUNT")
            # Paused history: do not falsely claim a full 64-case run.
            status="PAUSED_INVOCATION_NATIVE_BUDGET"
            (output/"V291_RESULT.json").write_text(json.dumps({"status":status,
                "completed_cases":len(rows),"native_attempts_cumulative":len(rows),
                "verified_cache_cases_this_invocation":0,"confidence_for_display":0.95,
                "no_global_optimum_proof":True,"summary":summary}),encoding="utf8")
            (output/"V291_PROGRESS.json").write_text(json.dumps({"status":status,
                "completed_cases":len(rows),"native_attempts_cumulative":len(rows)}),encoding="utf8")
            lr.state(folder,status,native_calls=len(rows))
            # Isolate backend readiness/context from the actual browser path.
            prefix="/api/v1/sessions/"+sid+"/longrun/"
            with mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE")):
                for route in ("status","result","result-context"):
                    response=client.get(prefix+route,headers=headers)
                    report["preflight_"+route]={"http":response.status_code}
                    need(response.status_code==200,"EXPORT_PREFLIGHT_"+route+":"+response.text[:400])
                    doc=response.json()
                    if route=="status":
                        need(doc["result_ready"] and not doc["active"],"EXPORT_FIXTURE_NOT_READY")
                    if route=="result":
                        saved_payload=doc
                        need(doc["user_result"]["material_threshold_B_fraction"]==.1,
                             "ALT_THRESHOLD_METADATA")
                    if route=="result-context":
                        need(doc["candidate"]["case_key"]==rows[1]["case_key"],"EXPORT_CONTEXT_WRONG_CASE")
            before={str(p.relative_to(folder)):digest(p.read_bytes()) for p in folder.rglob("*") if p.is_file()}
            server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=8765,log_level="error"))
            thread=threading.Thread(target=server.run,daemon=True);thread.start()
            for _ in range(100):
                if server.started:break
                time.sleep(.05)
            need(server.started,"EXPORT_SERVER_NOT_READY")
            options=Options()
            for arg in ("--headless=new","--no-sandbox","--disable-dev-shm-usage","--window-size=1440,1000"):
                options.add_argument(arg)
            options.add_experimental_option("prefs",{"download.default_directory":str(download),
                "download.prompt_for_download":False,"download.directory_upgrade":True})
            options.set_capability("goog:loggingPrefs",{"browser":"ALL","performance":"ALL"})
            driver=webdriver.Chrome(options=options)
            driver.execute_cdp_cmd("Browser.setDownloadBehavior",{"behavior":"allow","downloadPath":str(download)})
            # Worker launch would fail the test, rather than silently start Native.
            with mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE")):
                driver.get(URL);wait=WebDriverWait(driver,25)
                # defaults are populated mid-initialize, before fillDefault and
                # the final view switch. Wait for actual startup completion.
                wait.until(lambda d:d.execute_script("return state.token==='offline-only-token' && state.defaults.length>0 && state.pollTimer!==null && currentView==='optimizer' && !state.busy"))
                report["browser_stage"]="STARTUP_READY"
                driver.find_element(By.CSS_SELECTOR,"[data-view='history']").click()
                selector="[data-record-id='"+sid+"'] .history-open-action"
                wait.until(lambda d: any(e.is_displayed() and e.is_enabled() for e in d.find_elements(By.CSS_SELECTOR,selector)))
                driver.find_element(By.CSS_SELECTOR,selector).click()
                report["browser_stage"]="HISTORY_CLICKED"
                wait.until(lambda d:d.execute_script("return currentView==='results' && state.viewedSession===arguments[0] && !$('filled-result').hidden",sid))
                report["browser_stage"]="RESULT_RENDERED"
                # Actual rendered DOM and real button clicks, no mock API.
                row_selector="#alternative-comparison-table .comparison-row:not(.comparison-header)"
                shown=lambda:driver.find_elements(By.CSS_SELECTOR,row_selector)
                need(len(shown())==3,"GROUPED_ROW_COUNT")
                toggle=driver.find_element(By.ID,"alternative-view-toggle")
                need(toggle.is_displayed() and "전체 3개" in toggle.text,"GROUPED_TOGGLE")
                need("유사 분포 1개" in shown()[1].text,"GROUPED_MEMBER_COUNT")
                # CSS smooth scroll may still be in flight when WebDriver's
                # implicit scroll/click occurs. Center and verify actual hit
                # target first; keep genuine browser clicks, never JS click.
                def click_visible(element_id):
                    el=driver.find_element(By.ID,element_id)
                    driver.execute_script("arguments[0].scrollIntoView({block:'center',behavior:'instant'});",el)
                    def hit(d):
                        return d.execute_script("""
                            const e=arguments[0],r=e.getBoundingClientRect(),
                              x=r.left+r.width/2,y=r.top+r.height/2;
                            return x>=0&&x<innerWidth&&y>=0&&y<innerHeight&&
                              e.contains(document.elementFromPoint(x,y));
                            """,el)
                    try:wait.until(hit)
                    except Exception:
                        report["click_geometry"]=driver.execute_script("""
                            const e=arguments[0],r=e.getBoundingClientRect(),p=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
                            return {id:e.id,rect:r.toJSON(),viewport:[innerWidth,innerHeight],hit:p?.id||p?.tagName||null};
                            """,el)
                        raise
                    el.click()
                click_visible("alternative-view-toggle")
                need(len(shown())==4,"ALL_ROW_COUNT")
                need("95% 기준 낮음" in shown()[-1].text and
                     "95% 우열 미확정" in shown()[1].text,"MIXED_VERDICT_PRESERVATION")
                need("1,124" in shown()[-1].text and "184,500" in shown()[-1].text,
                     "ORIGINAL_MEMBER_VALUES")
                # A regular rerender keeps selection; legacy metadata and
                # inconsistent vectors fail open to the ungrouped list.
                driver.execute_script("renderResult(arguments[0]);",saved_payload)
                need(len(shown())==4,"RERENDER_DISPLAY_CHOICE")
                click_visible("alternative-view-toggle")
                need(len(shown())==3,"REGROUP_ROW_COUNT")
                result=driver.execute_script("""
                    const r=arguments[0], clone=()=>JSON.parse(JSON.stringify(r));
                    const baseline=JSON.stringify(r), original=materialAlternativeGroups(r);
                    const legacy=clone();delete legacy.material_threshold_B_fraction;
                    const bad=clone();bad.material_near_alternatives[0].absolute_rating_T.crit_rating++;
                    const fixed=clone();fixed.fixed_O.haste_rating=32;fixed.final_T+=32;
                    fixed.observed_first_choice.absolute_rating_T.haste_rating+=32;
                    for(const a of fixed.material_near_alternatives)a.absolute_rating_T.haste_rating+=32;
                    const tie=clone();tie.material_near_alternatives[1].observed_dps_mean=tie.material_near_alternatives[0].observed_dps_mean;
                    const tiny={base_B:2,final_T:2,fixed_O:Object.fromEntries(statOrder.map(([k])=>[k,0])),material_threshold_B_fraction:.1,
                      material_near_alternatives:r.material_near_alternatives.slice(0,2)};
                    return {groups:original.length,legacy:materialAlternativeGroups(legacy)===null,
                      invalid:materialAlternativeGroups(bad)===null,
                      oil:JSON.stringify(materialAlternativeGroups(fixed))===JSON.stringify(original),
                      tie:materialAlternativeGroups(tie)?.[0]?.representative===0,
                      tiny:materialAlternativeGroups(tiny)===null,
                      unchanged:JSON.stringify(r)===baseline};
                    """,saved_payload["user_result"])
                need(result==dict(groups=2,legacy=True,invalid=True,oil=True,tie=True,tiny=True,unchanged=True),
                     "GROUPING_EDGE_CASES:"+str(result))
                report["alternative_grouping"]={"representatives":2,"all":3,"mixed_95":True,
                    "edge_cases":result,"real_toggle":True}
                try:
                    wait.until(lambda d:d.find_element(By.ID,"result-best-export").is_displayed())
                except Exception:
                    report["browser_state"]=driver.execute_script("""
                        return {view:currentView,filled:!$('filled-result').hidden,
                          contextKey:!!state.resultContextKey,selection:!!state.resultExportSelection,
                          contextStatus:$('result-context-status').textContent,
                          exportHidden:$('result-best-export').hidden,
                          retryHidden:$('result-context-load').hidden};
                    """)
                    raise
                report["browser_stage"]="EXPORT_VISIBLE"
                need(driver.execute_script("return state.viewedSession")==sid,"EXPORT_WRONG_SESSION")
                need(driver.execute_script("return state.resultExportSelection.caseKey")==rows[1]["case_key"],
                     "EXPORT_WRONG_CASE")
                click_visible("result-best-export")
                target=download/("SSfindout-"+sid+"-best.zip")
                wait.until(lambda d:target.is_file() and not list(download.glob("*.crdownload")))
                with zipfile.ZipFile(target) as z:
                    need(z.testzip() is None and set(z.namelist())=={"input.simc","result.json","observation.json"},
                         "EXPORT_ZIP_ENTRIES")
                    for name in ("input.simc","result.json"):
                        need(z.read(name)==(lr.durable.case_folder(output,1)/name).read_bytes(),"EXPORT_BYTES_"+name)
                    meta=json.loads(z.read("observation.json"))
                    need(meta["case_index"]==1 and meta["case_key"]==rows[1]["case_key"] and
                        meta["iterations"]==320 and meta["native_calls_now"]==0 and
                        meta["sha256"]=={"input.simc":rows[1]["input_sha256"],
                                         "result.json":rows[1]["native_sha256"]},"EXPORT_META")
                after={str(p.relative_to(folder)):digest(p.read_bytes()) for p in folder.rglob("*") if p.is_file()}
                need(before==after,"EXPORT_SESSION_CHANGED")
                requests=[json.loads(x["message"])["message"] for x in driver.get_log("performance")]
                urls=[x["params"]["request"] for x in requests if x["method"]=="Network.requestWillBeSent"]
                exports=[r for r in urls if "/longrun/export-best?" in r["url"]]
                need(len(exports)==1 and exports[0]["method"]=="GET","EXPORT_REQUEST_COUNT")
                need(not any(r["method"]=="POST" and "/longrun/start" in r["url"] for r in urls),"EXPORT_START_POST")
                report.update(status="PASS",browser_stage="ZIP_VERIFIED",browser=driver.capabilities.get("browserVersion"),
                    filename=target.name,zip_bytes=target.stat().st_size,zip_sha256=digest(target.read_bytes()),
                    case_index=1,iterations=320,zip_entries=3,session_files_unchanged=len(before),
                    export_get_requests=1,optimizer_start_requests=0)
    finally:
        if driver is not None:driver.quit()
        if server is not None:server.should_exit=True
        if thread is not None:thread.join(timeout=5)
        (out/"v333_best_export_receipt.json").write_text(
            json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        print("V333_BEST_EXPORT_BROWSER "+json.dumps(report,ensure_ascii=False),flush=True)

if __name__=="__main__":
    if sys.argv[1:]==["--export-only"]:export_only()
    else:main()
