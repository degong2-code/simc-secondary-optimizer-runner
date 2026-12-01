#!/usr/bin/env python3
"""Actual same-build optional source failure -> original Build retry -> user DPS.

Only fault-inject the initial optional permanent_enchant.inc GET. All other
source bytes, seals, installed budgets, HTTP responses and SimC calls are
the original product owners. One reference environment, two user DPS cases,
then cache-only. Reuse previously authenticated public raw source artifacts.
No private profiles, data or secrets in the compact output.
"""
from __future__ import annotations
import argparse
import json
import pathlib
import re
import shutil
import tempfile
import time
from unittest.mock import patch

from fastapi.testclient import TestClient
from p1_v769_incremental_environment_once import (
    BUILD,REV,EphemeralActionsCredentials,digest,need,summary)
from p1_v802_selected_mixed_oil_once import observe_real_boundary,_safe_failure
import v113_local_web_api as web
import v216_environment_build_coordinator as owner
import v212_environment_manifest as installed
import v275_pinned_simc_compiler_inputs as compiler
import v289_retail_live_build_source as retail
import v293_local_longrun_session as longrun

TARGET=334
FLASK=241324
TOKEN="v913-local-only"
HEADERS={"x-simc-local-token":TOKEN,"origin":"http://127.0.0.1:8765"}

class Credentials(EphemeralActionsCredentials):
    def status(self):
        return {"supported":True,"configured":self.load() is not None}

def copy_verified_raw(root,prior,category):
    target=root/"_fresh_season_sources"/("wago_"+BUILD)
    receipts={}
    for origin in (prior,category/"source"):
        for path in sorted((origin/".stage_receipts").glob("*.json")):
            stamp=owner.stage_engine._read_receipt(path)
            sid=path.stem
            need(sid=="fresh-wago-db2" or sid=="season-gear-effect-raw" or
                 sid.startswith("season-bonus-raw-") or sid.startswith("season-limit-raw-"),
                 "V913_RAW_STAGE_SCOPE")
            need(sid not in receipts and stamp["status"]=="COMPLETE",
                 "V913_RAW_STAGE_DUPLICATE_OR_INCOMPLETE")
            files={k:(v,origin/v) for k,v in stamp["output_paths"].items()}
            owner.stage_engine._verify_outputs(stamp,files)
            for _,(rel,src) in files.items():
                need(not pathlib.Path(rel).is_absolute() and ".." not in pathlib.Path(rel).parts,
                     "V913_RAW_OUTPUT_PATH")
                dest=target/rel
                dest.parent.mkdir(parents=True,exist_ok=True)
                need(not dest.exists(),"V913_RAW_OUTPUT_DUPLICATE")
                shutil.copyfile(src,dest)
            dest=target/".stage_receipts"/path.name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(path,dest)
            receipts[sid]=stamp["receipt_sha256"]
    need(len(receipts)==8,"V913_RAW_RECEIPT_COUNT")
    return receipts

def run(args):
    out=pathlib.Path(args.out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    report={"status":"STARTED","schema":"p1_v913_real_recovered_enchant_user_once_v1",
            "game_build":BUILD,"simc_revision":REV,"target_ilevel":TARGET,
            "fault_injection":"INITIAL_OPTIONAL_PERMANENT_ENCHANT_HTTP_ONLY",
            "new_dps_native_calls":0,"global_optimum_proven":False,
            "full_product_e2e":"PENDING","real_browser_clicks":False}
    def save(stage=None):
        if stage:report["stage"]=stage
        raw=json.dumps(report,sort_keys=True,ensure_ascii=True,allow_nan=False)
        (out/"V913_REAL_RECOVERED_ENCHANT_USER.json").write_text(raw+"\n","utf8")
        print("V913_RECEIPT "+raw,flush=True)
    def check(code,actual,expected):
        if actual!=expected:
            report["failed_comparison"]={"code":code,"observed":actual,"expected":expected}
            save()
            raise RuntimeError(code)
    def call(client,method,url,**kwargs):
        res=client.request(method,url,headers=HEADERS,**kwargs)
        if res.status_code!=200:
            try:
                detail=res.json().get("detail",{})
                report["http_blocker"]={"status":res.status_code,
                    "code":detail.get("code") if type(detail) is dict else None,
                    "kind":detail.get("kind") if type(detail) is dict else None}
            except ValueError:report["http_blocker"]={"status":res.status_code}
            save()
            raise RuntimeError("V913_ORIGINAL_HTTP_BLOCKED")
        return res.json()
    try:
        save("PINNED_BINARY_AND_BUILD")
        binary=pathlib.Path(args.simc).resolve(strict=True)
        identity=json.loads(pathlib.Path(args.identity).read_text("utf-8-sig"))
        check("V913_BINARY_BUILD",identity["game_build"],BUILD)
        check("V913_BINARY_REV",identity["source_commit"],REV)
        check("V913_BINARY_SHA",digest(binary),identity["binary_sha256"])
        report["binary_sha256"]=identity["binary_sha256"]
        check("V913_LIVE_BUILD",retail.discover(region="KR")["game_build"],BUILD)
        credentials=Credentials()
        need(credentials.load() is not None,"V913_SOURCE_CREDENTIALS_MISSING")
        with tempfile.TemporaryDirectory(prefix="v913-") as tmp:
            root=pathlib.Path(tmp)/"runs";root.mkdir()
            report["reused_raw_receipts"]=copy_verified_raw(root,
                pathlib.Path(args.raw_reuse).resolve(strict=True),
                pathlib.Path(args.category_reuse).resolve(strict=True))
            save("AUTHENTIC_RAW_REUSED")
            app=web.create_app(root=root,token=TOKEN,source_credential_store=credentials)
            with TestClient(app,base_url="http://127.0.0.1:8765") as client, observe_real_boundary(report,root):
                build_url="/api/v1/environment/season-build"
                source_request={"game_build":BUILD,"target_ilevel":TARGET,
                    "native_G_binary":str(binary),"consumable_native_binary":str(binary),
                    "auto_native_F_requested":True,"selected_flask_item_id":FLASK,
                    "selected_oil_item_ids_by_hand":{},"source_target_socket_count":4,
                    "simc_revision_hint":REV}
                fault_count=[0]
                original_collect=compiler.collect
                def failed_optional_only(**kwargs):
                    real_transport=kwargs.get("transport") or compiler.seed.urlopen
                    def transport(req,timeout):
                        if req.full_url.endswith("/permanent_enchant.inc"):
                            fault_count[0]+=1
                            raise OSError("V913_INJECTED_OPTIONAL_PERMANENT_HTTP_FAILURE")
                        return real_transport(req,timeout=timeout)
                    return original_collect(**{**kwargs,"transport":transport})
                save("PARTIAL_REAL_BUILD")
                with patch.object(compiler,"collect",side_effect=failed_optional_only):
                    base=call(client,"POST",build_url,json=source_request)
                report["initial_build"]=summary(base)
                report["injected_optional_requests"]=fault_count[0]
                save()
                need(fault_count[0]>=1,"V913_OPTIONAL_FAULT_NOT_EXERCISED")
                check("V913_BASE_READY",base.get("environment_ready"),True)
                check("V913_BASE_INSTALLED",base.get("environment_installed"),True)
                need(type(base.get("native_calls")) is int and 0<=base["native_calls"]<=24,
                     "V913_BASE_NATIVE_BOUND")
                base_install=base["source_compilation"]["verified_environment_install"]
                path=pathlib.Path(base_install["stage_output_path"])
                original_sha=digest(path)
                doc,_=installed.read_json(path)
                installed.verify_fresh_installed_environment(doc)
                sha=doc["manifest_sha256"]
                stage_root=path.parent.parent
                original_catalog=owner.installed_source_catalog_path(
                    stage_root,owner.find_verified_installed_season_environment(
                        root,TARGET,expected_game_build=BUILD,
                        expected_installed_manifest_sha256=sha,
                        exact_catalog_documents=True)[1])
                original_catalog_sha=digest(original_catalog)
                report["base_install_sha256"]=sha
                report["base_budget"]={k:doc["official_"+k] for k in ("G","J","F","O","B","T")}
                check("V913_BASE_OPTIONS_EMPTY",len(doc["published_verified_options"]),0)
                query={"game_build":BUILD,"target_ilevel":TARGET,"installed_manifest_sha256":sha}
                before=call(client,"GET","/api/v1/season-option-catalog",params=query)
                check("V913_BEFORE_REGISTRATION_EMPTY",
                      before["verified_installed_enchant_registrations"]["items"],[])
                retry={"game_build":BUILD,"target_ilevel":TARGET,"source_target_socket_count":4}
                save("NORMAL_BUILD_RETRY_REAL_SOURCE")
                recovered=call(client,"POST",build_url,json=retry)
                refresh=recovered.get("optional_permanent_enchant_refresh") or {}
                report["recovery"]={k:refresh.get(k) for k in (
                    "status","reason","candidate_count","new_options_registered",
                    "network_calls","native_calls","budget_rebuilt","policy_A_preparation")}
                save()
                check("V913_RECOVERY_STATUS",refresh.get("status"),"PERMANENT_ENCHANT_RECOVERED_OPTIONS_REGISTERED")
                check("V913_RECOVERY_NO_GJFO",refresh.get("budget_rebuilt"),False)
                check("V913_RECOVERY_NATIVE",refresh.get("native_calls"),0)
                attachment=installed.read_recovered_enchant_registration(stage_root,doc)
                need(attachment is not None and bool(attachment["rows"]),"V913_ATTACHMENT_EMPTY")
                check("V913_NEW_OPTIONS_COUNT",refresh["new_options_registered"],len(attachment["rows"]))
                report["attachment_sha256"]=attachment["registry_sha256"]
                report["registered_count"]=len(attachment["rows"])
                save("ACTUAL_MENU_AND_REPEAT_BUILD")
                menu=call(client,"GET","/api/v1/season-option-catalog",params=query)
                registered=menu["verified_installed_enchant_registrations"]
                check("V913_MENU_EXACT_IDS",sorted(r["enchant_id"] for r in registered["items"]),
                    sorted(r["enchant_id"] for r in attachment["rows"]))
                check("V913_MENU_ORIGINAL_SHA",menu["installed_manifest_sha256"],sha)
                repeat=call(client,"POST",build_url,json=retry)
                again=repeat.get("optional_permanent_enchant_refresh") or {}
                report["repeat_recovery"]={k:again.get(k) for k in (
                    "status","network_calls","native_calls","new_options_registered","budget_rebuilt")}
                check("V913_REPEAT_STATUS",again.get("status"),"PERMANENT_ENCHANT_RECOVERED_OPTIONS_REUSED")
                check("V913_REPEAT_COST",[again.get("network_calls"),again.get("native_calls"),
                    again.get("new_options_registered")],[0,0,0])
                # A single deterministic real witness; prefer a signed
                # positive E on a ring, otherwise an ordinary armor slot.
                slots={"finger1/finger2":"finger1","head":"head","neck":"neck",
                       "shoulders":"shoulders","back":"back","chest":"chest",
                       "wrists":"wrists","hands":"hands","waist":"waist","legs":"legs","feet":"feet"}
                rows=[r for r in registered["items"] if r["slot"] in slots and
                      type(r.get("verified_fixed_E")) is dict]
                need(bool(rows),"V913_NO_REAL_ORDINARY_SLOT_SIGNED_CHOICE")
                choice=min(rows,key=lambda r:(not (r["slot"]=="finger1/finger2" and
                    sum(r["verified_fixed_E"].values())>0),r["enchant_id"]!=7957,r["enchant_id"]))
                eid=choice["enchant_id"];slot=slots[choice["slot"]]
                E=choice["verified_fixed_E"]
                report["selected"]={"enchant_id":eid,"slot":slot,
                    "physical_scroll_item_id":choice.get("physical_scroll_item_id"),
                    "fixed_E":E,"quality":choice["highest_verified_quality_rank"]}
                selection={slot:eid}
                selected_E=dict(E)
                if args.incremental_e_once:
                    # Establish a real old session before the extension exists.
                    # No DPS Native on this previously proven route.
                    def request_for(choices,final_T=None):
                        controls=web.sessions.standard_controls(("paladin","retribution"))
                        controls.update(oil_hands=[],final_T=final_T,special_items=[],
                                        embellishments=[],enchant_choices=choices)
                        return {"controls":controls,"binary":str(binary),"revision":REV,
                            "current_season_product":True,"installed_season_game_build":BUILD,
                            "installed_manifest_sha256":sha,"selected_flask_item_id":FLASK,
                            "selected_oil_item_ids_by_hand":{},"user_socket_total":4}
                    old_req=request_for(selection)
                    save("OLD_SESSION_BEFORE_ADDITIVE_RECOVERY")
                    old_plan=call(client,"POST","/api/v1/sessions/plan",json=old_req)
                    check("V954_OLD_PLAN_READY",old_plan.get("status"),"READY_ZERO_NATIVE")
                    old_sid=old_plan["session_id"]
                    old_p=root/old_sid/"generated"/"profile.simc"
                    old_m=root/old_sid/"generated"/"manifest.json"
                    old_bytes=[digest(old_p),digest(old_m)]
                    report["old_session_before"]={"session_id_sha256":digest(old_p),
                        "profile_sha256":old_bytes[0],"manifest_sha256":old_bytes[1],
                        "B":old_plan["plan"]["base_B"],"T":old_plan["plan"]["final_T"]}
                    old_ids={r["enchant_id"] for r in attachment["rows"]}
                    old_registry_sha=attachment["registry_sha256"]
                    pending=attachment["registry"]["prepared"]["other_proofs_pending_by_item_id"]
                    missing={int(k) for k,v in pending.items()
                             if v==["EVIDENCE_MISSING:chmv_budget"] and int(k) not in old_ids}
                    report["exact_missing_E_ids"]=sorted(missing)
                    need(bool(missing),"V954_NO_EXACT_MISSING_E_WITNESS")
                    # The normal automatic Build supplies the internally restored
                    # profile and the same configured SimC. No browser proof/SHA choice.
                    auto_retry={**retry,"auto_initial_core_build":True,
                                "auto_initial_core_simc_binary":str(binary)}
                    save("REAL_ADDITIVE_RECOVERY")
                    extended=call(client,"POST",build_url,json=auto_retry)
                    extra=extended.get("optional_permanent_enchant_refresh") or {}
                    report["additive_recovery"]={k:extra.get(k) for k in (
                        "status","reason","candidate_count","new_options_registered",
                        "network_calls","native_calls","budget_rebuilt","policy_A_preparation")}
                    save()
                    check("V954_BASE_REUSED",extended.get("environment_ready"),True)
                    check("V954_NO_BUDGET_REBUILD",extra.get("budget_rebuilt"),False)
                    check("V954_EXTENSION_REGISTERED",extra.get("status"),
                          "PERMANENT_ENCHANT_RECOVERED_OPTIONS_REGISTERED")
                    check("V954_EXTENSION_NO_SOURCE_REDOWNLOAD",extra.get("network_calls"),0)
                    need(type(extra.get("native_calls")) is int and
                         0<=extra["native_calls"]<=len(missing)+1,
                         "V954_EXACT_E_NATIVE_BOUND")
                    prep_E=extra["policy_A_preparation"]["scaled_E_recovery"]
                    need(set(prep_E["attempted_enchant_ids"])<=missing,
                         "V954_ALREADY_REGISTERED_OR_UNRELATED_E_REMEASURED")
                    first=installed.read_recovered_enchant_registration(stage_root,doc)
                    check("V954_OLD_ATTACHMENT_SHA",first["registry_sha256"],old_registry_sha)
                    extensions=installed.read_recovered_enchant_extensions(stage_root,doc,first)
                    new_rows=[r for batch in extensions for r in batch["rows"]]
                    new_ids={r["enchant_id"] for r in new_rows}
                    need(bool(new_ids) and new_ids<=missing and not (old_ids&new_ids),
                         "V954_EXTENSION_EXACT_NEW_IDS")
                    check("V954_NEW_REGISTERED_COUNT",extra["new_options_registered"],len(new_ids))
                    after_menu=call(client,"GET","/api/v1/season-option-catalog",params=query)
                    check("V954_MERGED_MENU_EXACT_IDS",sorted(r["enchant_id"] for r in
                        after_menu["verified_installed_enchant_registrations"]["items"]),
                        sorted(old_ids|new_ids))
                    report["extension_ids"]=sorted(new_ids)
                    report["extension_registry_sha256"]=[batch["registry_sha256"] for batch in extensions]
                    save("OLD_SESSION_AFTER_ADDITIVE_RECOVERY")
                    old_again=call(client,"POST","/api/v1/sessions/plan",json=old_req)
                    check("V954_OLD_SESSION_ID",old_again["session_id"],old_sid)
                    check("V954_OLD_SESSION_BYTES",[digest(old_p),digest(old_m)],old_bytes)
                    check("V954_OLD_SESSION_B_T",[old_again["plan"]["base_B"],old_again["plan"]["final_T"]],
                          [old_plan["plan"]["base_B"],old_plan["plan"]["final_T"]])
                    # Choose one exact new positive E on a different ordinary
                    # physical slot, including the second ring where applicable.
                    candidates=[]
                    for row in new_rows:
                        if not sum(row["verified_fixed_E"].values()):continue
                        available=(("finger1","finger2") if row["slot"]=="finger1/finger2"
                                   else (slots[row["slot"]],) if row["slot"] in slots else ())
                        for hand in available:
                            if hand not in selection:candidates.append((row["enchant_id"],hand,row))
                    need(bool(candidates),"V954_NO_COMPATIBLE_NEW_POSITIVE_E")
                    new_id,new_slot,new=min(candidates,key=lambda x:(x[0],x[1]))
                    selection[new_slot]=new_id
                    selected_E={k:E[k]+new["verified_fixed_E"][k] for k in E}
                    report["mixed_selected"]=[report["selected"],{"enchant_id":new_id,
                        "slot":new_slot,"fixed_E":new["verified_fixed_E"]}]
                    # Manual T is an inclusive user total, not base+E again.
                    manual_T=doc["official_T"]+sum(selected_E.values())+100
                    manual=call(client,"POST","/api/v1/sessions/plan",
                                json=request_for(selection,manual_T))
                    check("V954_MANUAL_PLAN",manual.get("status"),"READY_ZERO_NATIVE")
                    check("V954_MANUAL_T",manual["plan"]["final_T"],manual_T)
                    report["mixed_manual_T"]=manual_T
                    # Repeating the actual automatic Build cannot remeasure
                    # previously registered E or re-fetch the source.
                    save("REPEAT_AUTOMATIC_BUILD")
                    repeat_auto=call(client,"POST",build_url,json=auto_retry)
                    repeat_extra=repeat_auto.get("optional_permanent_enchant_refresh") or {}
                    report["repeat_auto_recovery"]={k:repeat_extra.get(k) for k in (
                        "status","reason","network_calls","native_calls","new_options_registered")}
                    check("V954_REPEAT_AUTO_COST",[repeat_extra.get("network_calls"),
                        repeat_extra.get("native_calls"),repeat_extra.get("new_options_registered")],[0,0,0])
                    save()
                save("ACTUAL_USER_START_PREPARE")
                controls=web.sessions.standard_controls(("paladin","retribution"))
                controls.update(oil_hands=[],final_T=None,special_items=[],embellishments=[],
                                enchant_choices=selection)
                request={"controls":controls,"binary":str(binary),"revision":REV,
                    "current_season_product":True,"installed_season_game_build":BUILD,
                    "installed_manifest_sha256":sha,"selected_flask_item_id":FLASK,
                    "selected_oil_item_ids_by_hand":{},"user_socket_total":4}
                longreq={**request,"max_native_calls":12,
                         "max_new_native_this_invocation":1,"max_elapsed_seconds":360}
                prep=call(client,"POST","/api/v1/longrun/prepare",json=longreq)
                report["prepare"]={k:prep.get(k) for k in (
                    "status","new_dps_native_calls","static_L_native_calls_this_start")}
                save()
                check("V913_PREPARE",prep.get("status"),"LONGRUN_SOURCE_PREPARED_NO_DPS_NATIVE")
                check("V913_PREPARE_DPS",prep.get("new_dps_native_calls"),0)
                sid=prep["session_id"]
                generated=root/sid/"generated"
                profile=(generated/"profile.simc").read_text("utf8")
                def exact_selected_profile(text):
                    for chosen_slot,chosen_id in selection.items():
                        token="enchant_id="+str(chosen_id)
                        matching=[l for l in text.splitlines() if l.startswith(chosen_slot+"=")]
                        need(len(matching)==1 and matching[0].split(",").count(token)==1 and
                             sum(l.split(",").count(token) for l in text.splitlines())==
                                 list(selection.values()).count(chosen_id),
                             "V913_FINAL_PROFILE_EXACT_ENCHANT")
                exact_selected_profile(profile)
                matching=[l for l in profile.splitlines() if l.startswith(slot+"=")]
                report["profile_sha256"]=digest(generated/"profile.simc")
                report["selected"]["item_id"]=int(next(x.split("=")[1] for x in
                    matching[0].split("=",1)[1].split(",") if x.startswith("id=")))
                manifest_path=generated/"manifest.json"
                manifest=json.loads(manifest_path.read_text("utf8"))
                signed=manifest[web.bootstrap.entry.FRESH_SEASON_FIELD]
                check("V913_MANIFEST_ORIGINAL_INSTALL",signed["installed_manifest_sha256"],sha)
                expected_B=doc["official_B"]+sum(selected_E.values())
                plan=call(client,"POST","/api/v1/sessions/plan",json=request)
                check("V913_PLAN",plan.get("status"),"READY_ZERO_NATIVE")
                check("V913_PLAN_SAME_SESSION",plan.get("session_id"),sid)
                check("V913_PLAN_B_T",[plan["plan"]["base_B"],plan["plan"]["final_T"]],
                    [expected_B,expected_B])
                internal=web.bootstrap.entry.run_manifest(manifest_path,plan_only=True)
                check("V913_INTERNAL_SOURCE",internal["budget_source"],"ADMITTED_FRESH_SEASON_GJFO_V212_V217")
                check("V913_INTERNAL_B_T",[internal["base_B"],internal["final_T"]],
                    [expected_B,expected_B])
                report["plan"]={"B":expected_B,"T":expected_B,"fixed_E":selected_E,
                    "source":internal["budget_source"]}
                save("ACTUAL_TWO_DPS_CASES")
                url="/api/v1/sessions/"+sid
                def wait():
                    deadline=time.monotonic()+420
                    while time.monotonic()<deadline:
                        status=call(client,"GET",url+"/longrun/status")
                        if not status.get("active"):
                            progress=status.get("progress") or {}
                            worker=progress.get("worker") or {}
                            report["last_worker"]={k:progress.get(k) for k in
                                ("status","native_attempts","completed_jobs")}
                            report["last_worker"]["worker_status"]=worker.get("status")
                            report["last_worker"]["reason_code"]=str(worker.get("reason","")).split(":")[0][:100]
                            save()
                            need(worker.get("status") not in ("BLOCKED_OR_PARTIAL","QUEUED","RUNNING"),
                                 "V913_ORIGINAL_WORKER_BLOCKED")
                            return status
                        time.sleep(.5)
                    raise RuntimeError("V913_NATIVE_TIMEOUT")
                def cases():
                    folder=root/sid
                    cfg=longrun.config(folder)
                    base=longrun.stage_path(folder,cfg["native_budget"])/"simc_results"/"cases"
                    out=[]
                    for p in sorted(base.glob("case_*/native")):
                        names=("input.simc","result.json","native_receipt.json")
                        if not all((p/name).is_file() for name in names):continue
                        text=(p/"input.simc").read_text("utf8")
                        exact_selected_profile(text)
                        out.append({name:digest(p/name) for name in names})
                    return out
                seen=[]
                for count in (1,2):
                    save("DPS_NATIVE_"+str(count))
                    call(client,"POST",url+"/longrun/resume",json={
                        "max_new_native_this_invocation":1,"max_elapsed_seconds":360})
                    status=wait()
                    progress=status["progress"]
                    report["new_dps_native_calls"]=progress["native_attempts"]
                    check("V913_DPS_ATTEMPTS",progress["native_attempts"],count)
                    check("V913_DPS_COMPLETED",progress["completed_jobs"],count)
                    current=cases()
                    check("V913_DPS_CASE_COUNT",len(current),count)
                    check("V913_PREVIOUS_CASE_BYTES",current[:len(seen)],seen)
                    seen=current
                save("CACHE_ONLY")
                call(client,"POST",url+"/longrun/cache-only",json={})
                status=wait()
                check("V913_CACHE_ATTEMPTS",status["progress"]["native_attempts"],2)
                check("V913_CACHE_BYTES",cases(),seen)
                result=call(client,"GET",url+"/longrun/result")
                user=result["user_result"];best=user["observed_first_choice"]
                check("V913_RESULT_T",sum(best["absolute_rating_T"].values()),expected_B)
                check("V913_RESULT_95",user["confidence_level"],.95)
                check("V913_NOT_GLOBAL_PROOF",user["global_optimum_proven"],False)
                need(best["observed_dps_mean"]>0 and best["simc_sem"]>=0,"V913_DPS_SEM_INVALID")
                check("V913_ORIGINAL_INSTALL_BYTES",digest(path),original_sha)
                check("V913_ORIGINAL_CATALOG_BYTES",digest(original_catalog),original_catalog_sha)
                report.update(status=("PASS_REAL_ADDITIVE_MIXED_ENCHANT_TWO_DPS_CACHE"
                    if args.incremental_e_once else "PASS_REAL_RECOVERED_ENCHANT_TWO_DPS_CACHE"),
                    dps=best["observed_dps_mean"],sem=best["simc_sem"],
                    rating=best["absolute_rating_T"],confidence=.95,cases=seen,
                    cache_reused=True)
                return 0
    except Exception as exc:
        report["status"]="BLOCKED"
        code=str(exc).split(":",1)[0].split("\n",1)[0]
        report["first_blocker"]=code if re.fullmatch(r"[A-Z][A-Z0-9_]{3,140}",code) else type(exc).__name__
        report.setdefault("probe_failure",_safe_failure(exc))
        return 2
    finally:save()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("simc","identity","out","raw-reuse","category-reuse"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--incremental-e-once",action="store_true")
    raise SystemExit(run(p.parse_args()))
