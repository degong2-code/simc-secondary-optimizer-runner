#!/usr/bin/env python3
"""One new real browser oil preparation + crafted-only auto-T boundary.

Reuse existing actual CLI, one same-build workspace and original v216/v113
owners. Base O=0 Build then selected named oil Build via ordinary browser
controls; reuse the BASE install for the previously untested automatic
crafted G delta + bounded DPS. Do not repeat the v806 mixed-weapon proof.
Only compact, allowlisted evidence leaves this isolated run.
"""
import argparse,hashlib,json,re,tempfile,shutil
from urllib.parse import quote
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support import expected_conditions as EC
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select,WebDriverWait
from p1_v769_incremental_environment_once import (
    BUILD,REV,EphemeralActionsCredentials,digest,summary,need)
from p1_v580_windows_real_oil_chrome_manual_t_once import (
    start_http,browser_open,navigate,clickable,input_text,wait_idle)
from p1_v581_real_positive_oil_two_dps_native_cache_once import wait_quiet
from p1_v802_selected_mixed_oil_once import _safe_failure,observe_real_boundary
import v113_local_web_api as web
import v289_retail_live_build_source as retail
import v293_local_longrun_session as longrun

TARGET=334
FLASK=241324
OIL=243734
CRAFT=244579
MAX_BASE_NATIVE=24
MAX_VARIANT_NATIVE=24

# Exact app.js buildSeasonEnvironment(true) consent for the tested F+O
# selection, not a general acceptance rule for other dialogs or future UI.
SELECTED_ENVIRONMENT_CONFIRM = (
    "기존 검증 시즌 환경을 우선 재사용하고, 없으면 원본 구축을 시작할까요? "
    "필요 시 외부 네트워크를 사용할 수 있습니다."
    " 기존 G Native 최대 1회 실행될 수 있습니다."
    " 영약 F 후보만 최대 8회 신규 Native로 관측할 수 있습니다. 기름은 Native를 실행하지 않습니다."
    " 선택한 기름의 스케일링 값은 기존 실행 캐시를 먼저 재사용하고, 필요한 손에만 SimC 측정을 수행합니다."
)

def accept_selected_environment_confirm(browser, evidence, timeout=15):
    """Read the actual modal before any execute_script polling; accept once
    only for this exact stage. Unknown text is not logged or approved."""
    evidence.update(expected_code="SELECTED_F_O_BUILD_CONFIRM",
                    expected_text=SELECTED_ENVIRONMENT_CONFIRM,
                    status="WAITING")
    try:
        dialog=WebDriverWait(browser,timeout).until(EC.alert_is_present())
    except TimeoutException:
        evidence["status"]="MISSING"
        raise RuntimeError("V814_EXPECTED_SELECTED_ENVIRONMENT_CONFIRM_MISSING")
    actual=dialog.text
    evidence["observed_text_sha256"]=hashlib.sha256(actual.encode("utf8")).hexdigest()
    evidence["observed_text_length"]=len(actual)
    if actual!=SELECTED_ENVIRONMENT_CONFIRM:
        evidence["status"]="UNEXPECTED_NOT_ACCEPTED"
        raise RuntimeError("V814_UNEXPECTED_SELECTED_ENVIRONMENT_CONFIRM")
    evidence["observed_text"]=actual
    evidence["status"]="MATCHED"
    dialog.accept()
    evidence["status"]="ACCEPTED"

def preflight_selected_environment_confirm(evidence):
    """Real Chrome fixture, no season app/API/source/SimC calls. Exercise
    the same click, alert wait and exact comparison used by the real probe."""
    options=Options()
    for flag in ("--headless=new","--no-sandbox","--disable-dev-shm-usage",
                 "--window-size=1440,950"):
        options.add_argument(flag)
    browser=webdriver.Chrome(options=options)
    try:
        browser.get("data:text/html;charset=utf-8,"+quote(
            '<button id="prepare">Prepare</button>'))
        def click_confirm(message):
            browser.execute_script("""
                window.confirmResult=null;
                document.getElementById("prepare").onclick=()=>{
                    window.confirmResult=window.confirm(arguments[0]);
                };
            """,message)
            clickable(browser,browser.find_element(By.ID,"prepare"))
        click_confirm(SELECTED_ENVIRONMENT_CONFIRM)
        evidence["expected"]={}
        accept_selected_environment_confirm(browser,evidence["expected"])
        WebDriverWait(browser,10).until(lambda d:d.execute_script(
            "return window.confirmResult===true"))
        click_confirm("V814 unrelated confirmation fixture")
        evidence["unexpected"]={}
        try:
            accept_selected_environment_confirm(browser,evidence["unexpected"])
        except RuntimeError as exc:
            if str(exc)!="V814_UNEXPECTED_SELECTED_ENVIRONMENT_CONFIRM":
                raise
            # Fixture only: verify refusal left the unexpected alert open,
            # then dismiss it to clean up the test browser.
            dialog=browser.switch_to.alert
            need(dialog.text=="V814 unrelated confirmation fixture",
                 "V814_UNEXPECTED_FIXTURE_NOT_PRESERVED")
            dialog.dismiss()
            WebDriverWait(browser,10).until(lambda d:d.execute_script(
                "return window.confirmResult===false"))
        else:
            raise RuntimeError("V814_UNEXPECTED_FIXTURE_WAS_ACCEPTED")
        evidence["status"]="PASS_REAL_CHROME_EXPECTED_AND_UNEXPECTED_CONFIRM"
    finally:
        browser.quit()

class Credentials(EphemeralActionsCredentials):
    def status(self):
        return {"supported":True,"configured":self.load() is not None}

def safe_code(value):
    code=str(value).split(":",1)[0].split("\n",1)[0]
    return code if re.fullmatch(r"[A-Z][A-Z0-9_]{3,140}",code) else None

def run(args):
    inherent_mode=args.inherent_craft or args.inherent_variable_craft or args.crafted_set
    base_only=args.crafted_only or args.fury_only or args.source_owned_craft or inherent_mode
    out=Path(args.out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    report={"status":"STARTED","build":BUILD,"revision":REV,
            "target_ilevel":TARGET,"full_product_e2e":"PENDING",
            "quality_equivalence_verified":False,"global_optimum_proven":False,
            "dps_native":0,"browser_actual":False,"builds":[],
            "mode":"CRAFTED_COMBAT_SET" if args.crafted_set else "INHERENT_VARIABLE_CRAFT" if args.inherent_variable_craft else "INHERENT_CRAFT" if args.inherent_craft else "SOURCE_OWNED_CRAFT" if args.source_owned_craft else "FURY_ONLY" if args.fury_only else "CRAFTED_ONLY" if args.crafted_only else "OIL_AND_CRAFTED"}
    if args.crafted_only:
        report["reused_historical_oil_registration"]={
            "run_id":46003074859,"job_id":140519373927,
            "head":"a0f7e59542c86f7b5844890b11fb0c088c6653b0",
            "oil_id":OIL,"O_total":32,
            "current_run_repeats_oil_registration":False}
    browser=server=thread=None
    def save(stage=None):
        if stage:report["stage"]=stage
        # Lossless JSON escapes keep the receipt safe on Windows CP1252 stdout.
        # Use the same bytes for file and console; readers recover the exact text.
        raw=json.dumps(report,sort_keys=True,ensure_ascii=True,allow_nan=False)
        (out/"V813_OIL_NAME_CRAFTED_AUTO_T.json").write_text(raw+"\n",encoding="utf8")
        print("V813_RECEIPT "+raw,flush=True)
    def check(code,actual,expected):
        if actual!=expected:
            report["failed_comparison"]={"code":code,"observed":actual,"expected":expected}
            save()
            raise RuntimeError(code)
    def api(method,path,payload=None):
        browser.set_script_timeout(180)
        result=browser.execute_async_script("""
          const [method,path,payload]=arguments,done=arguments[arguments.length-1];
          api(path,{method,payload}).then(value=>done({ok:true,value}))
            .catch(e=>done({ok:false,error:String(e?.message||e),
                           kind:e?.safeKind||null,status:e?.httpStatus||null}));
        """,method,path,payload)
        if not result.get("ok"):
            report["http_blocker"]={"code":safe_code(result.get("error")),
                "kind":result.get("kind"),"status":result.get("status")}
            save()
            raise RuntimeError("V813_ORIGINAL_HTTP_BLOCKED")
        return result["value"]
    def select(id,value):
        node=browser.find_element(By.ID,id)
        check("V813_CONTROL_VISIBLE_"+id.upper().replace("-","_"),node.is_displayed(),True)
        check("V813_CONTROL_ENABLED_"+id.upper().replace("-","_"),node.is_enabled(),True)
        Select(node).select_by_value(str(value))
    def open_fold(id):
        node=browser.find_element(By.ID,id)
        if not node.get_attribute("open"):
            clickable(browser,node.find_element(By.TAG_NAME,"summary"))
    def evidence(env):
        # Read existing source projections only; do not calculate effects.
        comp=env.get("source_compilation") or {}
        plan=comp.get("automatic_F_O_measurement_candidates_unadmitted") or {}
        raw=comp.get("unbuffed_oil_original_simc_source_unadmitted") or {}
        by_id={row["enchant_id"]:row for row in raw.get("items",[])}
        return [{"item_id":r["physical_item_id"],"quality":r["crafting_quality"],
                 "token":r["simc_input_token"],"enchant_id":r["simc_enchant_id"],
                 "raw_numeric_status":by_id.get(r["simc_enchant_id"],{}).get("status"),
                 "raw_numeric_reasons":by_id.get(r["simc_enchant_id"],{}).get("source_reason_codes"),
                 "min_ilevel":by_id.get(r["simc_enchant_id"],{}).get("source_min_ilevel"),
                 "max_ilevel":by_id.get(r["simc_enchant_id"],{}).get("source_max_ilevel")}
                for r in plan.get("oil",[]) if r.get("selected_hand")=="main_hand"][:32]
    try:
        if not base_only:
            report["confirmation_preflight"]={}
            save("CONFIRMATION_PREFLIGHT_NO_SOURCE_OR_NATIVE")
            preflight_selected_environment_confirm(report["confirmation_preflight"])
        save("PINNED_BINARY_AND_LIVE_BUILD")
        binary=Path(args.simc).resolve(strict=True)
        identity=json.loads(Path(args.identity).read_text("utf-8-sig"))
        check("V813_BINARY_BUILD",identity["game_build"],BUILD)
        check("V813_BINARY_REV",identity["source_commit"],REV)
        check("V813_BINARY_SHA",digest(binary),identity["binary_sha256"])
        report["binary_sha256"]=identity["binary_sha256"]
        check("V813_LIVE_BUILD",retail.discover(region="KR")["game_build"],BUILD)
        credentials=Credentials()
        need(credentials.load() is not None,"V813_SOURCE_CREDENTIALS_MISSING")
        with tempfile.TemporaryDirectory(prefix="v813-") as tmp:
            root=Path(tmp)/"runs";root.mkdir()
            if inherent_mode:
                # Only authentic public raw receipts, never an old candidate
                # catalog, budget, installed manifest, or derived generation.
                import v216_environment_build_coordinator as owner
                target=root/"_fresh_season_sources"/("wago_"+BUILD)
                prior=Path(args.raw_reuse).resolve(strict=True)
                category=Path(args.category_reuse).resolve(strict=True)/"source"
                receipts={}
                for origin in (prior,category):
                    for path in sorted((origin/".stage_receipts").glob("*.json")):
                        raw=owner.stage_engine._read_receipt(path)
                        stage=path.stem
                        need(stage=="fresh-wago-db2" or stage=="season-gear-effect-raw" or
                             stage.startswith("season-bonus-raw-") or
                             stage.startswith("season-limit-raw-"),"V879_RAW_STAGE_SCOPE")
                        need(stage not in receipts and raw["status"]=="COMPLETE",
                             "V879_RAW_STAGE_DUPLICATE_OR_INCOMPLETE")
                        files={k:(v,origin/v) for k,v in raw["output_paths"].items()}
                        owner.stage_engine._verify_outputs(raw,files)
                        for _,(rel,src) in files.items():
                            need(not Path(rel).is_absolute() and ".." not in Path(rel).parts,
                                 "V879_RAW_OUTPUT_PATH")
                            dest=target/rel;dest.parent.mkdir(parents=True,exist_ok=True)
                            need(not dest.exists(),"V879_RAW_OUTPUT_DUPLICATE")
                            shutil.copyfile(src,dest)
                        dest=target/".stage_receipts"/path.name
                        dest.parent.mkdir(parents=True,exist_ok=True)
                        shutil.copyfile(path,dest)
                        receipts[stage]=raw["receipt_sha256"]
                need(len(receipts)==8,"V879_RAW_RECEIPT_COUNT")
                report["reused_raw_receipts"]=receipts
                save("VERIFIED_PUBLIC_RAW_REUSED")
            app=web.create_app(root=root,token="v813-local-only",
                               source_credential_store=credentials)
            jobs=app.state.jobs
            original=jobs.build_season_environment
            # Observer only: original method executes and returns unchanged.
            def observed_build(*a,**kw):
                try:env=original(*a,**kw)
                except Exception as exc:
                    report.setdefault("original_build_failure",_safe_failure(exc))
                    save()
                    raise
                report["builds"].append(summary(env))
                if len(report["builds"])==1:
                    report["oil_quality_source_observations"]=evidence(env)
                save()
                return env
            jobs.build_season_environment=observed_build
            save("BASE_O_ZERO_BUILD")
            base=jobs.build_season_environment(game_build=BUILD,target_ilevel=TARGET,
                native_G_binary=str(binary),consumable_native_binary=str(binary),
                auto_native_F_requested=True,selected_flask_item_id=FLASK,
                selected_oil_item_ids_by_hand={},source_target_socket_count=4,
                simc_revision_hint=REV,
                reference_G_track="fury_dual_2h" if args.fury_only else "general")
            check("V813_BASE_READY",base.get("environment_ready"),True)
            check("V813_BASE_INSTALLED",base.get("environment_installed"),True)
            check("V813_BASE_O",sum(base["O"].values()),0)
            need(0<=base["native_calls"]<=MAX_BASE_NATIVE,"V813_BASE_NATIVE_BOUND")
            base_install=base["source_compilation"]["verified_environment_install"]
            base_sha=base_install["manifest_sha256"]
            base_path=Path(base_install["stage_output_path"])
            base_bytes=digest(base_path)
            report["base_sha"]=base_sha
            selected_token="arcanoweave_lining"
            if args.source_owned_craft:
                save("SOURCE_OWNED_REGISTRY")
                installed,_=web.environment_manifest.read_json(base_path)
                web.environment_manifest.verify_fresh_installed_environment(installed)
                registry=installed.get("installed_embellishments")
                report["embellishment_source"]={
                    "embedded":type(registry) is dict,
                    "pending":installed.get("installed_embellishments_pending",False),
                    "option_count":len((registry or {}).get("options",{})),
                    "source_stage_status":(base.get("source_compilation",{}).get(
                        "source_owned_embellishments") or {}).get("source_candidate_sha256"),
                    "pending_reasons":(registry or {}).get("pending",{})}
                save()
                need(type(registry) is dict,"V854_SOURCE_OWNED_EMBELLISHMENTS_NOT_INSTALLED")
                # Must exercise a real new token, not the already proven
                # two-name v188 fallback. Reuse the exact historical head
                # to isolate this changed choice from unrelated gear.
                from v188_user_choice_metadata import KNOWN_EMBELLISHMENTS
                candidates=[token for token,row in registry["options"].items()
                    if token not in KNOWN_EMBELLISHMENTS and CRAFT in row["item_ids"]]
                need(bool(candidates),"V854_NO_NEW_SOURCE_TOKEN_FOR_EXACT_CRAFT")
                selected_token=sorted(candidates)[0]
                report["embellishment_source"].update(
                    selected_token=selected_token,item_id=CRAFT,
                    material_item_id=registry["options"][selected_token]["material_item_id"],
                    bonus_id=registry["options"][selected_token]["bonus_id"],
                    source_receipt_sha256=registry["source_receipt_sha256"],
                    source_candidate_sha256=registry["source_candidate_sha256"])
                save()
            if args.fury_only:
                installed,_=web.environment_manifest.read_json(base_path)
                web.environment_manifest.verify_fresh_installed_environment(installed)
                report["fury_install"]={k:installed.get(k) for k in
                    ("official_G_reference_track","official_G_profile_receipt_sha256",
                     "official_G","official_J","official_F","official_B","official_T")}
                save()
                check("V817_FURY_G_TRACK",installed.get("official_G_reference_track"),"fury_dual_2h")
                check("V817_FURY_G_EXACT_NATIVE",installed["trusted_budget_component_source_identities"]["G"]["source_verification"],"EXACT_NATIVE")
                check("V817_FURY_AUTO_B",base["B"],base["G"]+base["J"]+base["F"])
                check("V817_FURY_AUTO_T",base["T"],base["B"])
            with observe_real_boundary(report,root):
                if not base_only:
                    save("SOURCE_NAME_CHOICES_BEFORE_INSTALL")
                    data=jobs.installed_oil_loadouts(TARGET,BUILD)
                    prep=data.get("oil_preparation_source") or {}
                    check("V813_PREPARATION_SOURCE_STATUS",prep.get("status"),
                          "OIL_PREPARATION_SOURCE_IDENTIFIED")
                    check("V813_PREPARATION_NATIVE",prep.get("native_calls"),0)
                    check("V813_PREPARATION_NETWORK",prep.get("network_calls"),0)
                    row=[r for r in prep["items"] if r["physical_item_id"]==OIL]
                    check("V813_EXACT_PHYSICAL_SOURCE_COUNT",len(row),1)
                    check("V813_UNVERIFIED_SOURCE_NOT_REGISTERED",row[0]["user_selectable"],False)
                    check("V813_NO_POSITIVE_INSTALL_BEFORE_SELECTION",len(data["items"]),0)
                    report["preparation_candidate_count"]=len(prep["items"])
                    report["preparation_source_sha"]=prep["source_candidate_sha256"]
                    save("REAL_CHROME_INPUT")
                    server,thread=start_http(app)
                    browser=browser_open()
                    report["browser_actual"]=True
                    browser.execute_script("""
                      const n=$("season-game-build");
                      n.value=arguments[0];
                      n.dispatchEvent(new Event("input",{bubbles:true}));
                      n.dispatchEvent(new Event("change",{bubbles:true}));
                    """,BUILD)
                    WebDriverWait(browser,120).until(lambda b:b.execute_script("""
                       return !state.busy && installedConsumableScopeMatches(state.oilCatalog)
                         && Array.from($("oil-preparation-main").options).some(
                           x=>x.value===String(arguments[0]));
                    """,OIL))
                    select("optimizer-oil-use-mode","off")
                    wait_idle(browser,60)
                    select("season-verified-flask",FLASK)
                    wait_idle(browser,60)
                    # Re-dispatch real DOM change if a unique F was already chosen.
                    if browser.execute_script("return state.seasonGear?.installed_manifest_sha256")!=base_sha:
                        browser.execute_script('$("season-verified-flask").dispatchEvent(new Event("change",{bubbles:true}))')
                        wait_idle(browser,60)
                    check("V813_BROWSER_BASE_BIND",browser.execute_script(
                        "return state.seasonGear?.installed_manifest_sha256||null"),base_sha)
                    navigate(browser,"settings")
                    open_fold("simc-technical-panel")
                    input_text(browser,"binary",str(binary))
                    input_text(browser,"revision",REV)
                    wait_idle(browser,60)
                    navigate(browser,"optimizer")
                    open_fold("env-oil-options")
                    open_fold("oil-preparation-panel")
                    check("V813_NAME_CONTROL_OUTSIDE_EXPERT",browser.execute_script("""
                        return !$("optimizer-season-itemid-expert").contains($("oil-preparation-main"));
                    """),True)
                    select("oil-preparation-main",OIL)
                    selected=browser.execute_script("""return {
                        id:field("optimizer-oil-main-id"),flask:field("season-selected-flask-id"),
                        intent:oilUseIntent,ready:state.seasonGearTargetIlevel,
                        old_budget:field("season-verified-budget")
                    }""")
                    report["browser_selected_intent"]=selected
                    check("V813_BROWSER_PHYSICAL_OIL",selected["id"],str(OIL))
                    check("V813_BROWSER_F_PRESERVED",selected["flask"],str(FLASK))
                    check("V813_BROWSER_OIL_INTENT",selected["intent"],True)
                    check("V813_BROWSER_OLD_READY_REVOKED",selected["ready"],None)
                    check("V813_BROWSER_OLD_BUDGET_REVOKED",selected["old_budget"],"")
                    check("V813_NAME_SELECTION_NO_BUILD",len(report["builds"]),1)
                    save("BROWSER_SELECTED_ENVIRONMENT_PREPARE")
                    report["selected_environment_confirmation"]={}
                    clickable(browser,browser.find_element(By.ID,"user-variant-prepare-btn"))
                    accept_selected_environment_confirm(
                        browser,report["selected_environment_confirmation"])
                    save("BROWSER_SELECTED_ENVIRONMENT_CONFIRM_ACCEPTED")
                    wait_idle(browser,720)
                    report["browser_preparation_technical_code"]=safe_code(
                        browser.execute_script("return state.lastUserBlocker?.technical||null"))
                    check("V813_ONE_SELECTED_BUILD",len(report["builds"]),2)
                    variant=report["builds"][1]
                    check("V813_VARIANT_READY",variant["environment_ready"],True)
                    check("V813_VARIANT_INSTALLED",variant["environment_installed"],True)
                    need(type(variant["native_calls"]) is int and
                         0<=variant["native_calls"]<=MAX_VARIANT_NATIVE,
                         "V813_VARIANT_NATIVE_BOUND")
                    oil_sha=variant["installed_manifest_sha256"]
                    need(type(oil_sha) is str and oil_sha!=base_sha,"V813_POSITIVE_INSTALL_SHA_REQUIRED")
                    check("V813_POSITIVE_O",sum(variant["budget"]["O"].values())>0,True)
                    check("V813_REGISTERED_BROWSER_OIL",browser.execute_script(
                        "return !!selectedFullVerifiedOil()"),True)
                    check("V813_BROWSER_BOUND_POSITIVE_SHA",browser.execute_script(
                        "return state.seasonGear?.installed_manifest_sha256||null"),oil_sha)
                    check("V813_BASE_INSTALL_BYTES_UNCHANGED",digest(base_path),base_bytes)
                    report["oil_registration_pass"]=True
                else:
                    # Reuse the tested original HTTP/Chrome transport only;
                    # no oil choice/preflight/positive O Build is repeated.
                    save("CRAFTED_HTTP_TRANSPORT")
                    server,thread=start_http(app)
                    browser=browser_open()
                    report["browser_actual"]=True
                label="FURY" if args.fury_only else "CRAFTED"
                if args.source_owned_craft:
                    save("EXACT_INSTALLED_MENU")
                    menu=api("GET","/api/v1/season-gear?game_build="+BUILD+
                        "&target_ilevel="+str(TARGET)+"&installed_manifest_sha256="+base_sha)
                    check("V854_MENU_INSTALLED_SHA",menu.get("installed_manifest_sha256"),base_sha)
                    check("V854_MENU_REGISTRY",menu.get("embellishments"),registry["options"])
                    compatible=[r for r in menu["choices"]["selectable_stat_craft"]
                        if r["item_id"]==CRAFT and
                           "hunter/survival" in r.get("compatible_dps_specs",[])]
                    check("V854_MENU_COMPATIBLE_ITEM_COUNT",len(compatible),1)
                    report["embellishment_source"]["menu_verified"]=True
                if inherent_mode:
                    save("INHERENT_INSTALLED_MENU")
                    role=("selectable_stat_craft" if args.inherent_variable_craft
                          else "special_effect_gear_candidate")
                    refresh_key=("inherent_variable_craft_items" if args.inherent_variable_craft
                                 else "new_special_items")
                    menu_url="/api/v1/season-gear?game_build="+BUILD+                        "&target_ilevel="+str(TARGET)+"&installed_manifest_sha256="+base_sha
                    menu=api("GET",menu_url)
                    check("V879_MENU_INSTALL",menu.get("installed_manifest_sha256"),base_sha)
                    def marked_input(r):
                        return (r.get("inherent_crafted_input") and
                                (not args.crafted_set or r.get("crafted_set_input",{}).get("item_set_id")==1966))
                    marked=[r for r in menu["choices"][role] if marked_input(r)]
                    # Explicit refresh exercises the same existing source owner,
                    # not a second Build. Re-read restored GET afterwards.
                    refresh=api("POST",menu_url.replace("/season-gear?","/season-gear/refresh?")+
                                "&refresh_embellishments=false",{})
                    check("V879_REFRESH_NATIVE",refresh.get("native_calls_now"),0)
                    check("V879_REFRESH_BUDGET",refresh.get("budget_rebuilt"),False)
                    check("V879_REFRESH_STATUS",refresh.get("status"),"SEASON_TRINKET_SOURCE_REFRESHED")
                    restored=api("GET",menu_url)
                    restored_marked=[r for r in restored["choices"][role] if marked_input(r)]
                    report["inherent_menu"]={"initial_ids":sorted(r["item_id"] for r in marked),
                        "restored_ids":sorted(r["item_id"] for r in restored_marked),
                        "refresh_ids":sorted(r["item_id"] for r in refresh.get(refresh_key,[])
                                             if marked_input(r)),
                        "crafted_set_source_status":refresh.get("crafted_set_input_source_status"),
                        "generation_sha":restored.get("source_generation_sha256"),
                        "pending":refresh.get("new_special_pending_items"),
                        "refresh_network":refresh.get("network_calls_now")}
                    save()
                    if args.crafted_set:
                        for phase in ("initial_ids","restored_ids","refresh_ids"):
                            check("V887_COMBAT_SET_"+phase.upper(),
                                  report["inherent_menu"][phase],[244612,244613,244614])
                    keys=(sorted(restored["weapon_forms"]) if (args.inherent_variable_craft or args.crafted_set)
                          else ["hunter/survival"])
                    choices=[(r,slot,key) for r in restored_marked for key in keys
                             if key in r.get("compatible_dps_specs",[])
                             for slot,types in restored["selected_slot_inventory"][
                                 restored["weapon_forms"][key]].items()
                             if r["inventory_type"] in types]
                    need(bool(choices),"V879_NO_ACTUAL_COMPATIBLE_INHERENT_CRAFT")
                    # Prefer a pair that can coexist with class four-piece.
                    # This is a test-only deterministic witness, not a product
                    # gear recommendation or a search over DPS combinations.
                    if args.crafted_set:
                        import itertools
                        tier_slots={"head","shoulders","chest","hands","legs"}
                        pairs=[(a,b) for a,b in itertools.combinations(choices,2)
                               if a[2]==b[2] and a[0]["item_id"]!=b[0]["item_id"]
                               and a[1]!=b[1] and len({a[1],b[1]}&tier_slots)<=1
                               and a[0]["crafted_set_input"]==b[0]["crafted_set_input"]
                               and any(x["threshold"]==2 for x in a[0]["crafted_set_input"]["bonuses"])]
                        need(bool(pairs),"V887_NO_COMPATIBLE_TWO_SET_WITH_TIER")
                        pair=min(pairs,key=lambda xs:(xs[0][2],sorted(x[0]["item_id"] for x in xs)))
                        selected_spec=pair[0][2]
                        chosen=[(r,s) for r,s,k in pair]
                    else:
                        selected,slot,selected_spec=min(choices,key=lambda x:(
                            x[1] not in ("back","wrists","waist","feet","finger1","finger2","neck"),
                            x[2]!="hunter/survival",x[0]["item_id"],x[1],x[2]))
                        chosen=[(selected,slot)]
                    selected,slot=chosen[0]
                    proof=selected["inherent_crafted_input"]
                    report["inherent_selected"]={"item_id":selected["item_id"],"slot":slot,
                        "proof":proof,"spec":selected_spec}
                    if args.crafted_set:
                        report["crafted_set_selected"]=[{"item_id":r["item_id"],"slot":s,
                            "proof":r["inherent_crafted_input"],"set":r["crafted_set_input"]}
                            for r,s in chosen]
                    save()
                save(label+"_ONLY_AUTO_T_PREPARE")
                # Same exact BASE install, no additional environment Build.
                # Real HTTP/Native test, not a claim of browser crafting.
                controls=web.sessions.standard_controls(
                    tuple(selected_spec.split("/")) if (args.inherent_variable_craft or args.crafted_set) else
                    ("warrior","fury") if args.fury_only else ("hunter","survival"))
                controls.update(oil_hands=[],final_T=None)
                if not (args.inherent_variable_craft or args.crafted_set):controls["race"]="human"
                if args.inherent_variable_craft:
                    controls["special_items"]=[]
                    controls["embellishments"]=[{"slot":slot,"item_id":selected["item_id"],
                        "options":{"crafted_stats":"32/36"}}]
                elif args.inherent_craft or args.crafted_set:
                    controls["special_items"]=[{"slot":s,"item_id":r["item_id"],
                                                 "options":{}} for r,s in chosen]
                    controls["embellishments"]=[]
                elif not args.fury_only:
                    controls["embellishments"]=[{"slot":"head","item_id":CRAFT,
                         "options":{"crafted_stats":"32/36","embellishment":selected_token}}]
                request={"controls":controls,"binary":str(binary),"revision":REV,
                    "current_season_product":True,"installed_season_game_build":BUILD,
                    "installed_manifest_sha256":base_sha,"selected_flask_item_id":FLASK,
                    "selected_oil_item_ids_by_hand":{},"user_socket_total":4}
                longreq={**request,"max_native_calls":12,
                          "max_new_native_this_invocation":1,"max_elapsed_seconds":360}
                p=api("POST","/api/v1/longrun/prepare",longreq)
                report[label.lower()+"_prepare"]={k:p.get(k) for k in (
                    "status","new_dps_native_calls","static_L_native_calls_this_start",
                    "selected_G_delta_native_calls_this_start",
                    "selected_static_native_calls_this_start","selected_oil_native_calls_this_start")}
                receipt=p.get("static_L_start_receipt") or {}
                report[label.lower()+"_prepare"]["selected_special_count"]=receipt.get("selected_special_count")
                report[label.lower()+"_prepare"]["selected_G_delta"]=receipt.get("selected_G_delta")
                save()
                check("V813_CRAFTED_PREPARE_STATUS",p.get("status"),
                      "LONGRUN_SOURCE_PREPARED_NO_DPS_NATIVE")
                check("V813_CRAFTED_PREPARE_DPS",p.get("new_dps_native_calls"),0)
                if not (args.inherent_craft or args.crafted_set):
                    check("V813_CRAFTED_NO_LOCKED_L",p.get("static_L_native_calls_this_start"),0)
                sid=p["session_id"]
                profile=root/sid/"generated"/"profile.simc"
                if args.fury_only:
                    manifest=json.loads((profile.parent/"manifest.json").read_text("utf8"))
                    check("V817_FURY_WEAPON_LAYOUT",manifest["weapon_layout"],"dual_two_hand")
                    report["fury_weapon_layout"]=manifest["weapon_layout"]
                    lines=profile.read_text("utf8").splitlines()
                    weapon_ids=[]
                    for hand in ("main_hand","off_hand"):
                        line=next((x for x in lines if x.startswith(hand+"=")),"")
                        match=re.search(r"(?:^|,)id=([0-9]+)(?:,|$)",line)
                        need(match is not None,"V817_FURY_WEAPON_ID_MISSING")
                        weapon_ids.append(int(match.group(1)))
                    report["fury_weapon_ids"]=weapon_ids
                    save()
                elif inherent_mode:
                    check("V879_SELECTED_SPECIAL_COUNT",receipt.get("selected_special_count"),
                          0 if args.inherent_variable_craft else len(chosen))
                    lines=profile.read_text("utf8").splitlines()
                    for picked,picked_slot in chosen:
                        picked_proof=picked["inherent_crafted_input"]
                        line=next((x for x in lines if x.startswith(picked_slot+"=")),"")
                        check("V879_EXACT_ITEM",bool(re.search(r"(?:^|,)id="+
                              str(picked["item_id"])+r"(?:,|$)",line)),True)
                        check("V879_EXACT_LEVEL","ilevel="+str(TARGET) in line,True)
                        if picked_proof.get("required_bonus_id"):
                            match=re.search(r"(?:^|,)bonus_id=([^,]+)",line)
                            check("V879_REQUIRED_BONUS",bool(match and
                                  picked_proof["required_bonus_id"] in match.group(1).split("/")),True)
                        check("V879_NO_DUPLICATE_EFFECT_TOKEN","embellishment=" in line,False)
                        check("V884_VARIABLE_STAT_TOKEN","crafted_stats=32/36" in line,
                              args.inherent_variable_craft)
                        if not args.inherent_variable_craft:
                            check("V879_NO_VARIABLE_STATS","crafted_stats=" in line,False)
                    if args.crafted_set:
                        scenario=json.loads((profile.parent/"scenario.json").read_text("utf8"))
                        check("V887_FOUR_TIER_COUNT",len(scenario["equipment"]["tier"]),4)
                        check("V887_SET_SPECIAL_COUNT",len(scenario["equipment"]["special"]),2)
                        report["crafted_set_four_tier_verified"]=True
                    report["inherent_profile_verified"]=True
                    save()
                else:
                    check("V813_CRAFTED_NO_SELECTED_SPECIAL",receipt.get("selected_special_count"),0)
                    delta=p.get("selected_G_delta_native_calls_this_start")
                    need(type(delta) is int and 0<=delta<=2,"V813_CRAFTED_G_DELTA_NATIVE_BOUND")
                    sid=p["session_id"]
                    profile=root/sid/"generated"/"profile.simc"
                    line=next((x for x in profile.read_text("utf8").splitlines()
                               if x.startswith("head=")),"")
                    check("V813_CRAFTED_HEAD_PRESENT",bool(re.search(r"(?:^|,)id="+str(CRAFT)+r"(?:,|$)",line)),True)
                    check("V813_CRAFTED_STATS_PRESENT","crafted_stats=32/36" in line,True)
                    check("V813_CRAFTED_EMBELLISHMENT_PRESENT",
                          ("embellishment="+selected_token) in line,True)
                save(label+"_READ_ONLY_AUTO_T_PLAN")
                plan=api("POST","/api/v1/sessions/plan",request)
                check("V813_CRAFTED_PLAN_STATUS",plan.get("status"),"READY_ZERO_NATIVE")
                check("V813_CRAFTED_PLAN_NATIVE",plan.get("native_calls"),0)
                check("V813_CRAFTED_PLAN_SESSION",plan.get("session_id")==sid,True)
                budget=plan["plan"]
                if args.fury_only:
                    manifest_path=profile.parent/"manifest.json"
                    manifest=json.loads(manifest_path.read_text("utf8"))
                    sealed=manifest[web.bootstrap.entry.FRESH_SEASON_FIELD]
                    check("V817_FURY_INSTALLED_SHA",sealed["installed_manifest_sha256"],base_sha)
                    internal=web.bootstrap.entry.run_manifest(manifest_path,plan_only=True)
                    report["fury_public_plan"]={k:budget[k] for k in ("base_B","fixed_O","final_T","native_called")}
                    report["fury_internal_plan"]={k:internal.get(k) for k in
                        ("base_B","fixed_O","final_T","native_called","budget_source","class","spec")}
                    save()
                    check("V817_FURY_SOURCE",internal["budget_source"],"ADMITTED_FRESH_SEASON_GJFO_V212_V217")
                    check("V817_FURY_SPEC",[internal["class"],internal["spec"]],["warrior","fury"])
                    check("V817_FURY_MANUAL_T_ABSENT","user_manual_final_T" in internal,False)
                    check("V817_FURY_INTERNAL_NO_NATIVE",internal["native_called"],False)
                    check("V817_FURY_PUBLIC_BOT",[budget["base_B"],budget["fixed_O"],budget["final_T"]],
                          [base["B"],base["O"],base["T"]])
                    check("V817_FURY_INTERNAL_BOT",[internal["base_B"],internal["fixed_O"],internal["final_T"]],
                          [base["B"],base["O"],base["T"]])
                else:
                    report["crafted_public_plan"]={k:budget.get(k) for k in
                        ("base_B","fixed_O","final_T","native_called")}
                    report["crafted_public_profile_stage"]=(plan.get("profile_stage") or {}).get("status")
                    save()
                    check("V816_CRAFTED_PROFILE_STAGE",report["crafted_public_profile_stage"],
                          "SELECTED_FRESH_SOURCE_REPLAY_VERIFIED_NO_NATIVE")
                    # v113 deliberately projects B/O/T, not v096 provenance.
                    # Verify that exact same sealed manifest via its original
                    # plan_only owner; never add fields to or change public API.
                    manifest_path=profile.parent/"manifest.json"
                    manifest=json.loads(manifest_path.read_text("utf8"))
                    selected=manifest[web.bootstrap.entry.SELECTED_FRESH_SEASON_FIELD]
                    check("V816_CRAFTED_INSTALLED_SHA",selected["installed_manifest_sha256"],base_sha)
                    internal=web.bootstrap.entry.run_manifest(manifest_path,plan_only=True)
                    report["crafted_internal_plan"]={k:internal.get(k) for k in
                        ("budget_source","base_B","fixed_O","final_T","native_called",
                         "selected_source_replay_recomputed_at_native_entry")}
                    report["crafted_internal_plan"]["manual_T_key_present"]="user_manual_final_T" in internal
                    save()
                    check("V813_CRAFTED_AUTO_BUDGET_SOURCE",internal["budget_source"],
                          "ADMITTED_SELECTED_FRESH_SEASON_B8_V436")
                    check("V816_CRAFTED_SOURCE_REPLAY",internal["selected_source_replay_recomputed_at_native_entry"],True)
                    check("V816_CRAFTED_INTERNAL_NO_NATIVE",internal["native_called"],False)
                    check("V816_CRAFTED_NO_MANUAL_INPUT",request["controls"]["final_T"],None)
                    check("V813_CRAFTED_NO_MANUAL_T","user_manual_final_T" in internal,False)
                    check("V816_CRAFTED_PUBLIC_INTERNAL_BOT",
                          {k:budget[k] for k in ("base_B","fixed_O","final_T")},
                          {k:internal[k] for k in ("base_B","fixed_O","final_T")})
                    check("V816_CRAFTED_O_ZERO",sum(budget["fixed_O"].values()),0)
                    check("V813_CRAFTED_AUTO_T_ACCOUNTING",budget["final_T"],budget["base_B"]+sum(budget["fixed_O"].values()))
                    report["crafted_B"]=budget["base_B"];report["crafted_T"]=budget["final_T"]
                save(label+"_REPREPARE_CACHE")
                replay=api("POST","/api/v1/longrun/prepare",longreq)
                check("V813_CRAFTED_REPREPARE_SAME_SESSION",replay.get("session_id")==sid,True)
                if args.fury_only:
                    check("V817_FURY_REPREPARE_STATIC_L",replay.get("static_L_native_calls_this_start"),0)
                else:
                    check("V813_CRAFTED_REPREPARE_STATIC_NATIVE",replay.get("selected_static_native_calls_this_start"),0)
                url="/api/v1/sessions/"+sid
                def cases():
                    cfg=longrun.config(root/sid)
                    folder=longrun.stage_path(root/sid,cfg["native_budget"])/"simc_results"/"cases"
                    return [{name:digest(p/name) for name in ("input.simc","result.json","native_receipt.json")}
                            for p in sorted(folder.glob("case_*/native"))
                            if all((p/name).is_file() for name in
                                   ("input.simc","result.json","native_receipt.json"))]
                seen=[]
                for count in (1,2):
                    save(label+"_DPS_NATIVE_"+str(count))
                    api("POST",url+"/longrun/resume",{"max_new_native_this_invocation":1,
                                                     "max_elapsed_seconds":360})
                    status=wait_quiet(browser,sid)
                    progress=status["progress"]
                    report["dps_native"]=progress["native_attempts"]
                    check("V813_CRAFTED_DPS_ATTEMPTS",progress["native_attempts"],count)
                    check("V813_CRAFTED_DPS_COMPLETED",progress["completed_jobs"],count)
                    current=cases()
                    check("V813_CRAFTED_DPS_CASE_COUNT",len(current),count)
                    check("V813_CRAFTED_DPS_OLD_BYTES",current[:len(seen)]==seen,True)
                    seen=current
                save(label+"_CACHE_ONLY")
                api("POST",url+"/longrun/cache-only",{})
                status=wait_quiet(browser,sid)
                check("V813_CRAFTED_CACHE_ATTEMPTS",status["progress"]["native_attempts"],2)
                check("V813_CRAFTED_CACHE_BYTES",cases()==seen,True)
                result=api("GET",url+"/longrun/result")
                user=result["user_result"];best=user["observed_first_choice"]
                check("V813_CRAFTED_RESULT_T",sum(best["absolute_rating_T"].values()),budget["final_T"])
                check("V813_CRAFTED_RESULT_95",user["confidence_level"],.95)
                check("V813_CRAFTED_RESULT_NOT_GLOBAL_PROOF",user["global_optimum_proven"],False)
                need(best["observed_dps_mean"]>0 and best["simc_sem"]>=0,"V813_CRAFTED_DPS_OR_SEM_INVALID")
                check("V813_NO_ADDITIONAL_BUILDS",len(report["builds"]),1 if base_only else 2)
                check("V816_BASE_INSTALL_UNCHANGED_AFTER_CACHE",digest(base_path),base_bytes)
                report.update(status=("PASS_REAL_CRAFTED_COMBAT_SET_TWO_DPS_CACHE" if args.crafted_set else
                    "PASS_REAL_INHERENT_VARIABLE_CRAFT_TWO_DPS_CACHE"
                    if args.inherent_variable_craft else
                    "PASS_REAL_INHERENT_CRAFT_TWO_DPS_CACHE" if args.inherent_craft else
                    "PASS_REAL_FURY_AUTO_T_TWO_DPS_CACHE" if args.fury_only else
                    "PASS_REAL_SOURCE_OWNED_EMBELLISHMENT_TWO_DPS_CACHE" if args.source_owned_craft
                    else "PASS_REAL_CRAFTED_AUTO_T_TWO_DPS_CACHE" if args.crafted_only
                    else "PASS_REAL_OIL_NAME_REGISTRATION_CRAFTED_AUTO_T_TWO_DPS_CACHE"),
                    cases=seen,dps=best["observed_dps_mean"],sem=best["simc_sem"],
                    rating=best["absolute_rating_T"])
                return 0
    except Exception as exc:
        report["status"]="BLOCKED"
        report["first_blocker"]=safe_code(exc) or type(exc).__name__
        report.setdefault("probe_failure",_safe_failure(exc))
        return 2
    finally:
        if browser:
            try:browser.quit()
            except Exception:pass
        if server:
            server.should_exit=True
            if thread:thread.join(timeout=30)
        save()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("simc","identity","out"):p.add_argument("--"+name,required=True)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument("--crafted-only",action="store_true")
    modes.add_argument("--fury-only",action="store_true")
    modes.add_argument("--source-owned-craft",action="store_true")
    modes.add_argument("--inherent-craft",action="store_true")
    modes.add_argument("--inherent-variable-craft",action="store_true")
    modes.add_argument("--crafted-set",action="store_true")
    p.add_argument("--raw-reuse")
    p.add_argument("--category-reuse")
    raise SystemExit(run(p.parse_args()))
