"""Bounded real Windows product HTTP/worker/Native boundary; no season rebuild.
Historical packaged representative path only; not current installed v212 admission.
Three matched 4-candidate v290 prefixes, at most 12 new DPS simulations.
"""
import argparse, hashlib, io, json, pathlib, time, zipfile, re
import py7zr
from fastapi.testclient import TestClient
import v113_local_web_api as web
import v106_user_session_controller as core
import v293_local_longrun_session as local
import v291_durable_multiscale_native_runner as durable
import lab131_profileset_group as group

REV="801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
BUILD="12.1.7.71423"
CLI_SHA="a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
ZIP_SHA="39de91f467445c2b0fd65d0a1111fb3f93adfeba14ee64434a183b5fd31328b8"
INPUT_SHA="aff455892c7532ea040056cc4a0f0e56a7348555c492de3229b8eaedecbceeeb"
N=4
BUDGET=16

def need(ok,code):
    if not ok:raise ValueError(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(p):return json.loads(p.read_bytes())

def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","prior","out"):
        p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"lab154_actual_product_execution_boundary_v1","status":"STARTED",
         "scope":"HISTORICAL_PACKAGED_REPRESENTATIVE_NOT_INSTALLED_V212_OR_USER_PC",
         "revision":REV,"binary_sha256":CLI_SHA,"new_dps_candidate_ceiling":12,
         "environment_builds":0,"compile_attempts":0,"arms":{}}
    def save():
        (out/"receipt.json").write_text(json.dumps(rec,sort_keys=True,indent=2),encoding="utf8")
    save()
    try:
        need(sha(a.cli_zip.read_bytes())==ZIP_SHA,"RETAINED_CLI_ZIP_SHA")
        with zipfile.ZipFile(a.cli_zip) as z:
            meta=json.loads(z.read("build_receipt.json"))
            need(meta["source_sha"]==REV and meta["source_game_build"]==BUILD and
                 meta["cli_sha256"]==CLI_SHA and meta["binary_embedded_build_verified"] is True,
                 "RETAINED_BUILD_RECEIPT")
            packed=z.read(meta["archive_name"])
        need(sha(packed)==meta["archive_sha256"],"CLI_ARCHIVE_SHA")
        cli=out.parent/"lab154-cli";cli.mkdir()
        (cli/"simc.7z").write_bytes(packed)
        with py7zr.SevenZipFile(cli/"simc.7z") as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER");z.extractall(path=cli)
        binary=cli/"simc.exe";need(sha(binary.read_bytes())==CLI_SHA,"CLI_SHA")
        source=(a.prior/"dps/input.simc").read_bytes()
        need(sha(source)==INPUT_SHA,"PRIOR_PUBLIC_INPUT_SHA")
        lines=source.decode("utf8").splitlines()
        talents=next(x.split("=",1)[1] for x in lines if x.startswith("talents="))
        controls=core.standard_controls(("mage","fire"))
        controls.update(race="human",talents=talents,oil_hands=[],
                        trinket_ids=[273796,273649],targets=1,duration_seconds=300)
        root=out/"sessions"
        app=web.create_app(root=root,token="lab154-local-only",update_root=out.parent/"managed")
        client=TestClient(app,base_url="http://127.0.0.1:8765")
        headers={"x-simc-local-token":"lab154-local-only","origin":"http://127.0.0.1:8765"}
        def post(path,payload=None):
            r=client.post(path,json={} if payload is None else payload,headers=headers)
            need(r.status_code==200,"HTTP_POST:"+path+":"+r.text[:800])
            return r.json()
        def get(path):
            r=client.get(path,headers=headers)
            need(r.status_code==200,"HTTP_GET:"+path+":"+r.text[:800])
            return r
        def wait(folder):
            proc=app.state.jobs.children[folder.name]
            # Actual Popen worker, bounded by CI job and native timeout.
            rc=proc.wait(timeout=180)
            need(rc==0,"WORKER_EXIT:"+str(rc)+":"+(folder/"V293_WORKER.log").read_text("utf8",errors="replace")[-2000:])
        setups=[]
        for name,details,action,grouped in (("full",True,True,False),("lean",False,False,False),
                                             ("grouped",False,False,True)):
            c={**controls,"report_options":{"report_details":details,"collect_action_sequence":action}}
            if grouped:c["research_profileset_group_size"]=4
            start=time.monotonic()
            plan=post("/api/v1/sessions/plan",{"controls":c,"binary":str(binary),
                       "revision":REV,"current_season_product":False})
            folder=root/plan["session_id"]
            prepared=local.establish(folder,BUDGET)
            ctx=prepared["context"];identity=ctx["identity"];outdir=prepared["paths"]["output_dir"]
            B,lo,hi=durable.constraints.bounds(ctx["bundle"]["prepared"]["scenario"],
                           durable.adaptive.feasible_budget(ctx,prepared["flask"]))
            prefix=group.independent_global_prefix([],total=B,lower=lo,upper=hi,
              native_calls_used=0,max_native_calls=BUDGET,max_group=N,
              invocation_calls_remaining=N,pending_exists=False,
              scout_iterations=identity["scout_iterations"],
              confirmation_iterations=identity["confirm_iterations"],
              max_iterations=identity["confirm_iterations"])
            plans=[{"index":x["index"],"phase":x["next_request"]["phase"],
                    "target":x["next_request"]["target"],"iterations":x["next_request"]["iterations"],
                    "decision":x["decision"]} for x in prefix["actions"]]
            need(len(plans)==N,"INDEPENDENT_PREFIX")
            requests=[durable._request(ctx,prepared["flask"],outdir,p)[0] for p in plans]
            if grouped:need(all(group.eligible_profile(q) for q in requests),"ACTUAL_PREPARED_PROFILE_INELIGIBLE")
            stable=[l for l in requests[0]["input"].splitlines()
                    if not l.startswith(("report_details=","collect_action_sequence=","json2="))]
            arm={"session_id":folder.name,"prepare_wall_seconds":time.monotonic()-start,
                 "B":B,"T":identity["approved_final_T"],"O":identity["oil_vector"],
                 "iterations":identity["scout_iterations"],"profile_eligible":group.eligible_profile(requests[0]),
                 "common_input_sha256":sha(("\n".join(stable)+"\n").encode()),
                 "plans":plans,"native_calls":0}
            rec["arms"][name]=arm;save()
            setups.append((name,folder,outdir,plans,arm))
        arms=rec["arms"]
        need(len({a["common_input_sha256"] for a in arms.values()})==1 and
             arms["full"]["plans"]==arms["lean"]["plans"]==arms["grouped"]["plans"],
             "MATCHED_SOURCE_AND_POLICY_PREFIX")
        for name,folder,outdir,plans,arm in setups:
            base="/api/v1/sessions/"+folder.name+"/longrun"
            t=time.monotonic()
            post(base+"/resume",{"max_new_native_this_invocation":N,"max_elapsed_seconds":120})
            wait(folder)
            arm["worker_launch_to_exit_wall_seconds"]=time.monotonic()-t
            report=read(outdir/"V291_RESULT.json")
            rows=durable._load_journal(outdir/"V291_JOURNAL.jsonl")
            arm["native_calls"]=report["new_native_this_invocation"];save()
            need(report["completed_cases"]==report["native_attempts_cumulative"]==arm["native_calls"]==N and
                 [{k:r[k] for k in ("index","phase","target","iterations")} for r in rows]==
                 [{k:r[k] for k in ("index","phase","target","iterations")} for r in plans],
                 "V290_EXACT_PREFIX")
            need(len({r["simc_seed"] for r in rows})==N,"ACTUAL_DISTINCT_SEEDS")
            grouped=name=="grouped"
            if grouped:
                need(report["experimental_profileset_group"]["group_process_launch_intents"]==1 and
                     all(r.get("profileset_group_start")==0 for r in rows),"GROUP_PHYSICAL_LOGICAL")
                jsons=[outdir/"groups/group_00000/attempt_000001"/("case_%03d.json"%i) for i in range(N)]
            else:
                need(all("profileset_group_start" not in r for r in rows),"ORDINARY_PATH_DRIFT")
                jsons=[durable.case_folder(outdir,i)/"result.json" for i in range(N)]
            for row,path in zip(rows,jsons):need(sha(path.read_bytes())==row["native_sha256"],"RAW_JSON_HASH")
            arm["json2_bytes"]=sum(p.stat().st_size for p in jsons)
            arm["rows"]=rows
            arm["physical_group"]=report.get("experimental_profileset_group")
            result=get(base+"/result").json()
            ctx=get(base+"/result-context").json()
            need(result["user_result"]==ctx["user_result"] and
                 result["user_result"]["confidence_level"]==.95 and
                 result["user_result"]["global_optimum_proven"] is False,"RESULT_PROJECTION")
            case_key=ctx["candidate"]["case_key"]
            zraw=get(base+"/export-best?case_key="+case_key+"&native_calls="+str(N)).content
            with zipfile.ZipFile(io.BytesIO(zraw)) as z:
                meta=json.loads(z.read("observation.json"))
                for filename,digest in meta["sha256"].items():
                    need(sha(z.read(filename))==digest,"EXPORT_HASH")
                need(("candidate.simc" in z.namelist())==grouped,"EXPORT_PROVENANCE")
                arm["winner_slot"]=(ctx["profileset_evidence"]["slot"] if grouped else None)
            before={str(p.relative_to(outdir)):sha(p.read_bytes()) for p in jsons}
            t=time.monotonic()
            post(base+"/cache-only");wait(folder)
            replay=read(outdir/"V291_RESULT.json")
            need(replay["completed_cases"]==N and replay["new_native_this_invocation"]==0 and
                 replay["summary"]==report["summary"] and all(sha((outdir/k).read_bytes())==v for k,v in before.items()),
                 "CACHE_ONLY_NO_NEW_NATIVE")
            arm["cache_only_worker_wall_seconds"]=time.monotonic()-t
            arm["cache_only_new_native"]=0
            save()
        rec["status"]="PASS_ACTUAL_HISTORICAL_PRODUCT_HTTP_WORKER_NATIVE_NOT_INSTALLED_ADMISSION"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc)[:3000];raise
    finally:
        save();print("LAB154_EXECUTION_RECEIPT",json.dumps(rec,sort_keys=True),flush=True)
if __name__=="__main__":main()
