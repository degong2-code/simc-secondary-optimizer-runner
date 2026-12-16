"""Actual Chrome, real B HTTP/evidence/campaign SQLite, synthetic core I/O.
No Native, WCL or installed user-PC acceptance.
"""
import json,os,pathlib,sqlite3,subprocess,sys,tempfile,time
from contextlib import closing
from urllib.request import urlopen
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runner"),str(ROOT)]
from selenium import webdriver
from selenium.common.exceptions import ElementClickInterceptedException,TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select,WebDriverWait
import test_ssfindout_addon_b_web as web_fixture
import test_ssfindout_addon_b as fixture

def server(home):
    import uvicorn
    import v113_local_web_api as web
    import ssfindout_addon_b_web as ext
    f=fixture.AddonB();f.setUp()
    home=pathlib.Path(home)
    (home/"request.json").write_text(json.dumps(f.request))
    (home/"evidence.json").write_text(json.dumps(web_fixture.evidence_fixture(f.request)))
    app=web.create_app(root=home/"runs",optional_web_extension=ext)
    jobs=app.state.jobs;ext.admitted_converter=lambda *a,**k:f.converter
    ext.wcl.season_scope=lambda jobs,req:dict(raid_name="Fixture raid",encounters=[dict(id=3421,name="Fixture encounter")],difficulty=req.difficulty)
    def observed(jobs,updater,req):
        assert req.encounter_id==3421 and req.character_class=="mage" and req.spec=="fire"
        assert req.difficulty==4
        doc=web_fixture.evidence_fixture(f.request)
        doc["source"]["difficulty"]=req.difficulty
        saved=ext.evidence.save(jobs,doc)
        return dict(evidence=saved,diagnostics=dict(ranking_rows=5,mapped_observations=5,unmapped_observations=0,held_observations=1))
    ext.wcl.collect=observed
    prepares=0;launches=0
    def prepare(request):
        nonlocal prepares,launches
        prepares+=1;launches=0;f.sid="%020x"%prepares
        f.core_state("NOT_STARTED")
        folder=jobs.root/f.sid;folder.mkdir(parents=True,exist_ok=True)
        (folder/"V106_SESSION_IDENTITY.json").write_text("{}")
        f.jobs.longrun_prepare.return_value={"session_id":f.sid,"native_attempt_ceiling_cumulative":64,"new_dps_native_calls":0}
        return f.jobs.longrun_prepare(request)
    def launch(folder,**kw):
        nonlocal launches
        assert folder.name==f.sid
        launches+=1
        if prepares==1 and launches==1:
            f.core_state("CHECKPOINTED",active=True,worker="RUNNING",completed=2,attempts=2)
        else:f.complete_core(mean=123456 if prepares==1 else 123000,T=3200)
        return {"session_id":folder.name}
    def cancel(folder):
        assert folder.name==f.sid
        f.core_state("PAUSED_USER_CANCEL",worker="PAUSED_USER_CANCEL",completed=2,attempts=2)
        return {"session_id":folder.name}
    jobs.longrun_prepare=prepare;jobs.longrun_launch=launch;jobs.longrun_cancel=cancel
    jobs.inputs=f.jobs.inputs;jobs.is_active=f.jobs.is_active
    jobs.longrun_status=f.jobs.longrun_status;jobs.longrun_result=f.jobs.longrun_result
    jobs.longrun_result_context=f.jobs.longrun_result_context
    try:uvicorn.run(app,host="127.0.0.1",port=8766,access_log=False)
    finally:f.doCleanups()

def main():
    with tempfile.TemporaryDirectory(prefix="addon-b-browser-") as td:
        home=pathlib.Path(td);url="http://127.0.0.1:8766/"
        env=dict(os.environ,HOME=td,USERPROFILE=td)
        with (home/"server.log").open("w") as log:
            proc=subprocess.Popen([sys.executable,"-u",str(pathlib.Path(__file__).resolve()),"--server",td],
                                  cwd=ROOT,env=env,stdout=log,stderr=log)
        driver=None
        try:
            for _ in range(150):
                assert proc.poll() is None,(home/"server.log").read_text()
                try:
                    with urlopen(url+"api/v1/health",timeout=1) as response:
                        if response.status==200:break
                except OSError:time.sleep(.1)
            else:raise AssertionError("server not ready")
            options=Options()
            for arg in ("--headless=new","--no-sandbox","--disable-dev-shm-usage","--window-size=1440,1000"):
                options.add_argument(arg)
            driver=webdriver.Chrome(options=options);wait=WebDriverWait(driver,45)
            request=json.loads((home/"request.json").read_text())
            def find(id):return driver.find_element(By.ID,id)
            def click(id):
                # Match the A browser test's actual scroll/hit-test path.
                # Smooth scrolling can move a target between hit-test and
                # WebDriver click. Never bypass a blocked hit with JS click.
                e=wait.until(lambda d:find(id) if find(id).is_enabled() else False)
                probe="""
                    const e=arguments[0],r=e.getBoundingClientRect();
                    const l=Math.max(0,r.left),t=Math.max(0,r.top);
                    const right=Math.min(innerWidth,r.right),bottom=Math.min(innerHeight,r.bottom);
                    const hit=right>l&&bottom>t?document.elementFromPoint((l+right)/2,(t+bottom)/2):null;
                    return {ok:!!hit&&(hit===e||e.contains(hit)),rect:r.toJSON(),
                            viewport:[innerWidth,innerHeight],scrollY,
                            hit:hit?.outerHTML.slice(0,240)};
                """
                for where in ("center","end","start"):
                    driver.execute_script(
                        "arguments[0].scrollIntoView({block:arguments[1],inline:'nearest',behavior:'instant'})",e,where)
                    try:
                        WebDriverWait(driver,4).until(lambda d:d.execute_script(probe,e)["ok"])
                        e.click()
                        return
                    except (TimeoutException,ElementClickInterceptedException):
                        continue
                raise AssertionError("Actual B click target unreachable: "+id+" "+
                    json.dumps(driver.execute_script(probe,e),ensure_ascii=False))
            def consent(title):
                dialog=wait.until(lambda d:d.find_element(By.CSS_SELECTOR,"dialog.lab118-consent[open]"))
                assert title in dialog.text,dialog.text
                dialog.find_element(By.CSS_SELECTOR,".lab118-actions .primary").click()
            def ready():
                wait.until(lambda d:d.execute_script("return !!state.token&&state.pollTimer!==null&&!state.busy"))
                driver.execute_script("""
                     switchView('home');window.confirm=()=>true;
                     window.addonBPreparationCalls=0;
                     validateOptimizerPreparationInput=()=>{};
                     prepareSeasonBeforeOptimizerStart=async()=>{window.addonBPreparationCalls++;return false;};
                     prepareMissingCraftedDefault=async()=>{};
                     retrySelectedCommonOptionCatalogBeforeStart=async()=>{};
                     repairSelectedOptionalBeforeStart=async()=>{};
                     buildRequest=()=>arguments[0];
                 """,request)
                # Arrow captures Selenium script arguments.
                click("addon-b-open")
                wait.until(lambda d:find("addon-b-import").is_enabled())
                assert find("addon-a-panel")
                assert find("addon-b-panel").is_displayed()
            driver.get(url);ready()
            driver.execute_script("document.getElementById('addon-b-file').closest('details').open=true")
            driver.execute_script("""
                const spec=document.getElementById('spec');
                if(!Array.from(spec.options).some(o=>o.value==='mage/fire')){
                    spec.add(new Option('Fire','mage/fire'));
                }
                spec.value='mage/fire';
                if(!state.defaults.some(d=>d.class==='mage'&&d.spec==='fire'))
                    state.defaults.push({class:'mage',spec:'fire'});
                document.getElementById('ilevel').value=String(arguments[0].controls.ilevel);
                document.getElementById('season-game-build').value=arguments[0].installed_season_game_build;
                state.verifiedInstalledBuildFromThisPage=arguments[0].installed_season_game_build;
                state.seasonGear={...state.seasonGear,installed_manifest_sha256:arguments[0].installed_manifest_sha256};
                verifiedInstalledGearScopeMatchesRun=()=>true;
            """,request)
            click("addon-b-wcl-scope")
            wait.until(lambda d:"Fixture raid" in find("addon-b-panel").text or "확인 필요" in find("addon-b-status").text)
            assert "Fixture raid" in find("addon-b-panel").text,find("addon-b-status").text
            assert "영웅" in find("addon-b-panel").text
            click("addon-b-wcl-collect")
            wait.until(lambda d:"조회 완료" in find("addon-b-status").text or "확인 필요" in find("addon-b-status").text)
            assert "조회 완료" in find("addon-b-status").text,find("addon-b-status").text
            # Source provenance lives in a collapsed detail, not a second
            # copy of the main source headline.
            driver.execute_script("document.getElementById('addon-b-source').closest('details').open=true")
            assert "3종 / 5관측" in find("addon-b-source").text
            assert "난이도 ID 4 (영웅)" in find("addon-b-source").text
            find("addon-b-file").send_keys(str(home/"evidence.json"))
            click("addon-b-import")
            wait.until(lambda d:"난이도 ID 5 (신화)" in find("addon-b-source").text)
            assert "미확정" in find("addon-b-source").text
            assert "선택 0/3" in find("addon-b-selected").text
            click("addon-b-diversity")
            assert find("addon-b-row-1").is_selected() and find("addon-b-row-2").is_selected()
            assert not find("addon-b-row-3").is_enabled()
            assert "전체 최다 관측 #1" in find("addon-b-reference").text
            assert "추가 1 · 제외 1 · 투자 단계 변경 0" in find("addon-b-selected-detail").text
            search=driver.find_element(By.CSS_SELECTOR,'input[aria-label="관측 특성 검색"]')
            driver.execute_script("arguments[0].closest('details').open=true",search)
            search.send_keys("#2")
            assert find("addon-b-search-count").text=="1 / 3종 표시"
            # Checkbox inputs are intentionally transparent. Verify visible
            # card labels rather than Selenium visibility of the raw input.
            assert find("addon-b-row-2").find_element(By.XPATH,"..").is_displayed()
            assert not find("addon-b-row-1").find_element(By.XPATH,"..").is_displayed()
            assert find("addon-b-row-1").is_selected() and find("addon-b-row-2").is_selected()
            from selenium.webdriver.common.keys import Keys
            search.send_keys(Keys.CONTROL,"a",Keys.BACKSPACE)
            wait.until(lambda d:find("addon-b-search-count").text=="3 / 3종 표시")
            for width in (390,1024,1440):
                driver.set_window_size(width,1000)
                assert driver.execute_script("const e=document.getElementById('addon-b-panel');return e.scrollWidth<=e.clientWidth+2"),width
            mode=Select(find("addon-b-combat-mode"))
            mode.select_by_value("single")
            assert not find("addon-b-targets").is_displayed()
            mode.select_by_value("multi")
            assert find("addon-b-targets").is_displayed()
            find("addon-b-targets").clear();find("addon-b-targets").send_keys("3")
            find("addon-b-duration").clear();find("addon-b-duration").send_keys("240")
            # Verify an explicit different B plan without launching it.
            mode.select_by_value("single")
            find("addon-b-duration").clear();find("addon-b-duration").send_keys("180")
            assert "특성 변환 및 비교 계획" in find("addon-b-create").text
            driver.execute_script("""
                const actualApi=api;window.addonBPlanCalls=[];window.addonBConvertTrace=[];
                api=async (path,opts)=>{
                    if(path.startsWith("/api/v1/addon-b"))window.addonBPlanCalls.push([path,opts?.method||"GET"]);
                    if(path!=="/api/v1/addon-b/convert")return actualApi(path,opts);
                    const entry={method:opts?.method||"GET",selected:opts?.payload?.selected_pairs?.length,
                        targets:opts?.payload?.base_request?.controls?.targets,
                        duration:opts?.payload?.base_request?.controls?.duration_seconds};
                    window.addonBConvertTrace.push(entry);
                    try{const d=await actualApi(path,opts);entry.conversions=d?.conversions?.length;
                        entry.newDps=d?.new_dps_native_calls;entry.counters=d?.counters;return d;}
                    catch(e){entry.error=e.message;entry.httpStatus=e.httpStatus;throw e;}
                };
            """)
            click("addon-b-create")
            wait.until(lambda d:"단일 대상 · 180초" in find("addon-b-plan").text)
            assert driver.execute_script("return performance.getEntriesByType('resource').filter(e=>e.name.endsWith('/convert')).length") == 0
            first=list((home/"runs"/"_addon_b_campaigns").glob("*/campaign.sqlite3"))
            assert len(first)==1
            assert driver.execute_script("return window.addonBPlanCalls")==[["/api/v1/addon-b/campaigns","POST"]]
            with closing(sqlite3.connect(first[0])) as db:
                for (raw,) in db.execute("SELECT plan FROM candidates"):
                    c=json.loads(raw)["start_request"]["controls"]
                    assert c==dict(request["controls"],talents=c["talents"],targets=1,duration_seconds=180)
            assert find("addon-b-history-panel").is_displayed()
            click("addon-b-tab-setup")
            mode.select_by_value("multi")
            find("addon-b-duration").clear();find("addon-b-duration").send_keys("240")
            driver.execute_script("document.getElementById('addon-b-convert').closest('details').open=true")
            # Capture the real click, common preparation and response without
            # bypassing UI actions or relaxing the existing visible success check.
            driver.execute_script("""
                window.addonBConvertClicks=[];
                document.getElementById('addon-b-convert').addEventListener('click',e=>{
                    window.addonBConvertClicks.push({trusted:e.isTrusted,view:currentView,
                        coreBusy:state.busy,coreRunning:state.running});
                },true);
            """)
            def convert_observation():
                return driver.execute_script("""
                    const s=document.getElementById('addon-b-status');
                    const c=document.getElementById('addon-b-convert');
                    return {view:currentView,status:s.textContent,visible:s.getClientRects().length>0,
                        parent:s.parentElement?.className,disabled:c.disabled,
                        selected:[...document.querySelectorAll('#addon-b-candidates input:checked')].map(e=>e.id),
                        preparationCalls:window.addonBPreparationCalls,
                        clicks:window.addonBConvertClicks,requests:window.addonBConvertTrace,
                        pointerTrace:window.addonBPointerTrace||[],
                        coreBusy:state.busy,coreRunning:state.running,
                        pendingStart:!!state.pendingStartId,uncertain:!!state.executionStatusUncertain};
                """)
            # The prior run returned from element.click() without delivering
            # even a trusted click to this button. Check settled hit geometry
            # and use a single real viewport pointer click, with no implicit
            # WebDriver element scrolling or second mutating click.
            from selenium.webdriver.common.actions.action_builder import ActionBuilder
            target=find("addon-b-convert")
            driver.execute_script("""
                window.addonBPointerTrace=[];
                for(const type of ['pointerdown','pointerup','click']){
                    document.addEventListener(type,e=>{
                        if(window.addonBPointerTrace.length<12)window.addonBPointerTrace.push({
                            type:e.type,trusted:e.isTrusted,target:e.target.id||e.target.tagName,
                            x:e.clientX,y:e.clientY});
                    },true);
                }
                arguments[0].scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});
            """,target)
            def hit_geometry():
                return driver.execute_script("""
                    const e=arguments[0],r=e.getBoundingClientRect();
                    const x=Math.floor((Math.max(0,r.left)+Math.min(innerWidth,r.right))/2);
                    const y=Math.floor((Math.max(0,r.top)+Math.min(innerHeight,r.bottom))/2);
                    const hit=document.elementFromPoint(x,y);
                    return {ok:e.isConnected&&!e.disabled&&!!hit&&(hit===e||e.contains(hit)),
                        x,y,rect:r.toJSON(),scrollY,hit:hit?.id||hit?.tagName};
                """,target)
            previous=None
            stable_count=0
            def settled(_):
                nonlocal previous,stable_count
                sample=hit_geometry()
                stable_count=stable_count+1 if sample["ok"] and sample==previous else 0
                previous=sample
                return sample if stable_count>=2 else False
            point=WebDriverWait(driver,8,poll_frequency=.1).until(settled)
            pointer=ActionBuilder(driver,duration=0)
            pointer.pointer_action.move_to_location(point["x"],point["y"])
            pointer.perform()
            assert hit_geometry()==point,("B_CONVERT_POINTER_TARGET_MOVED",point,hit_geometry())
            pointer.pointer_action.click()
            pointer.perform()
            try:
                wait.until(lambda d:"변환 완료 2개" in find("addon-b-status").text
                    or "확인 필요" in find("addon-b-status").text)
            except TimeoutException as exc:
                raise AssertionError("B_CONVERT_COMPLETION_TIMEOUT "+json.dumps(
                    convert_observation(),ensure_ascii=False)) from exc
            observed=convert_observation()
            assert "변환 완료 2개" in find("addon-b-status").text,observed
            assert len(observed["clicks"])==1 and observed["clicks"][0]["trusted"],observed
            assert len(observed["requests"])==1,observed
            conversion=observed["requests"][0]
            assert (conversion.get("method"),conversion.get("selected"),conversion.get("targets"),
                    conversion.get("duration"),conversion.get("conversions"),conversion.get("newDps"))==(
                    "POST",2,3,240,2,0),observed
            assert set((home/"runs"/"_addon_b_campaigns").glob("*/campaign.sqlite3"))==set(first)
            print("ADDON_B_EXPLICIT_CONVERSION_HTTP_PASS",json.dumps(observed,ensure_ascii=False),flush=True)
            click("addon-b-create")
            wait.until(lambda d:"대기 2" in find("addon-b-status").text)
            wait.until(lambda d:"다중 대상 3명 · 240초" in find("addon-b-plan").text)
            assert "저장된 특성 2개" in find("addon-b-plan").text
            assert driver.execute_script("return window.addonBPreparationCalls")==3
            files=list((home/"runs"/"_addon_b_campaigns").glob("*/campaign.sqlite3"))
            files=[p for p in files if p!=first[0]]
            assert len(files)==1,files
            with closing(sqlite3.connect(files[0])) as db:
                plans=[json.loads(x[0]) for x in db.execute("SELECT plan FROM candidates ORDER BY ordinal")]
            for plan in plans:
                expected=dict(request["controls"],talents=plan["controls"]["talents"])
                assert plan["start_request"]["controls"]==expected
                assert plan["start_request"]["max_native_calls"]==64
                assert plan["evidence"]["observations"]==5
            assert driver.execute_script("return performance.getEntriesByType('resource').filter(e=>e.name.includes('/advance')).length")==0
            key=files[0].parent.name
            click("addon-b-run")
            consent("특성 비교 시작")
            wait.until(lambda d:d.execute_script("return currentView==='results'"))
            wait.until(lambda d:"계산 중" in find("lab160-title").text)
            click("lab160-stop")
            wait.until(lambda d:"일시 중지" in find("lab160-title").text)
            driver.refresh()
            # A saved campaign is reachable directly from the top history
            # menu; do not open the setup page and launch a second list GET.
            wait.until(lambda d:d.execute_script("return !!state.token&&state.pollTimer!==null&&!state.busy"))
            driver.find_element(By.CSS_SELECTOR,".nav-item[data-view=history]").click()
            driver.find_element(By.CSS_SELECTOR,"#addon-b-history-panel > summary").click()
            # The actual list endpoint replaces options asynchronously.
            # Read one atomic DOM snapshot only after the select is enabled;
            # then perform the original real WebDriver selection.
            wait.until(lambda d:d.execute_script("""
                const e=document.getElementById('addon-b-restore');
                return !e.disabled&&Array.from(e.options).some(o=>o.value===arguments[0]);
            """,key))
            Select(find("addon-b-restore")).select_by_value(key)
            wait.until(lambda d:"일시 중지" in find("addon-b-status").text)
            assert "다중 대상 3명 · 240초" in find("addon-b-plan").text
            assert "저장 관측 출처 · Fixture encounter · 신화" in find("addon-b-plan").text
            assert driver.execute_script("return performance.getEntriesByType('resource').filter(e=>e.name.includes('/advance')).length")==0
            click("addon-b-run")
            # Reload restores the real app-owned confirmation dialog.
            consent("특성 비교 재개")
            wait.until(lambda d:len(find("addon-b-results").find_elements(By.CSS_SELECTOR,".lab90-b-result"))==2)
            wait.until(lambda d:not find("addon-b-cancel").is_enabled())
            assert not find("addon-b-run").is_enabled()
            click("results-nav-btn")
            text=find("addon-b-results").text
            assert "다중 대상 3명 · 240초" in text
            assert "123,456" in text and "123,000" in text and "합계 3,200 rating" in text and "관측 1위" in text,text
            with closing(sqlite3.connect(files[0])) as db:
                assert db.execute("SELECT state,session_id FROM candidates ORDER BY ordinal").fetchall()==[
                    ("COMPLETE","00000000000000000001"),("COMPLETE","00000000000000000002")]
            print("ADDON_B_ACTUAL_CHROME_IMPORT_SELECT_CONVERT_PLAN_CANCEL_RESTORE_COMPARE_PASS widths=390/1024/1440 synthetic_core=1 Native=0")
        except Exception:
            print("B_BROWSER_SERVER_TAIL",(home/"server.log").read_text(errors="replace")[-3000:],flush=True)
            raise
        finally:
            if driver:driver.quit()
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=="__main__":
    if len(sys.argv)>1:server(sys.argv[2])
    else:main()
