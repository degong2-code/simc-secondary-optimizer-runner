"""Bounded historical exact-binary diagnostic: report detail and ProfileSet.

Two matched full/compact pairs, one two-candidate ProfileSet. Six DPS
simulations in five processes at most. No environment build, source
collection, optimization policy change, or product-cache admission.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
import time

import v063_numeric_injection as numeric
import v091_weapon_oil_external_adapter as oil
import v113_local_web_api as web
from addon_b_actual_native_71423_once import PIN, BUILD, CLI_SHA, CLI_ZIP_SHA, need
from ssfindout_talent_conversion import file_sha, write_json

ORIGINAL_RECEIPT_SHA="f1d219afafe2d4fb45768990aa7bbc6247ba9d1bd8cbd21a7e40d410e2844bec"
ORIGINAL_INPUT_SHA="aff455892c7532ea040056cc4a0f0e56a7348555c492de3229b8eaedecbceeeb"
ORIGINAL_JSON_SHA="803f5d043cf8460cbe533d5fc679c60f67f9a0dda94a29966cae3c7ff7acef34"
ITERATIONS=56

def sha(raw):return hashlib.sha256(raw).hexdigest()

def describe(path,rendered,original_player,expected_seed=None):
    """Existing numeric and oil validators; no synthetic runtime receipts."""
    row={"file":path.name,"exists":path.is_file()}
    if not path.is_file():
        return {**row,"accepted":False,"reason":"CASE_JSON2_MISSING"}
    try:
        raw=path.read_bytes()
        need(0<len(raw)<50_000_000,"CASE_JSON2_SIZE")
        row.update(bytes=len(raw),sha256=sha(raw))
        doc=json.loads(raw)
        options=doc["sim"]["options"]
        player=doc["sim"]["players"][0]
        value=numeric.validate_static_native(doc,rendered,PIN)
        oil._check_native_oil({"v091_expected_temporary_enchant":original_player["temporary_enchant"]},doc)
        seed=options.get("seed")
        need(type(seed) is int and seed>0,"CASE_ACTUAL_SEED_UNOBSERVED")
        need(expected_seed is None or seed==expected_seed,"CASE_FIXED_SEED_DRIFT")
        need(options.get("iterations")==ITERATIONS,"CASE_ITERATIONS_DRIFT")
        need(value["dps_samples"]>=20,"CASE_SAMPLE_COUNT_INVALID")
        original_gear={k:v.get("encoded_item") for k,v in original_player["gear"].items()}
        actual_gear={k:v.get("encoded_item") for k,v in player.get("gear",{}).items()}
        row.update(accepted=True,actual_seed=seed,iterations=options["iterations"],
            dps_mean=value["dps_mean"],dps_sem=value["dps_sem"],dps_samples=value["dps_samples"],
            static_CHMV=value["verified_static_CHMV_c"],buffed_CHMV=value["actual_buffed_stats_rating"],
            gear_rows=len(actual_gear),gear_encoded_identity_matches=actual_gear==original_gear,
            character_matches=all(player.get(k)==original_player.get(k)
                                  for k in ("race","specialization","talents","name")),
            sim_elapsed=(doc["sim"].get("statistics") or {}).get("elapsed_time_seconds"))
        # Actual existing consumer acceptance and extra diagnostic identity
        # are reported separately. Do not turn absent optional gear into 0.
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError) as exc:
        row.update(accepted=False,reason=str(exc)[:300])
    return row

def main():
    p=argparse.ArgumentParser()
    for name in ("cli-zip","prior","workspace","out"):
        p.add_argument("--"+name,type=pathlib.Path,required=True)
    a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    workspace=a.workspace.resolve();workspace.mkdir(parents=True,exist_ok=False)
    rec={"schema":"p2_native_report_profileset_71423_research_v1","status":"STARTED",
         "source_game_build":BUILD,"simc_revision":PIN,"binary_sha256":CLI_SHA,
         "scope":"HISTORICAL_EXACT_BINARY_DEVELOPER_DIAGNOSTIC",
         "environment_build_attempts":0,"compile_attempts":0,"new_source_network_calls":0,
         "native_process_ceiling":5,"dps_simulation_ceiling":6,
         "native_process_attempts":0,"dps_simulations_requested":0,
         "product_runtime_admitted":False,"cases":{}}
    start=time.monotonic()
    def save():write_json(out/"receipt.json",rec)
    def phase(name):rec["phase"]=name;save();print("P2_REPORT_PHASE",name,flush=True)
    save()
    try:
        phase("VERIFY_RETAINED_ORIGINAL")
        prior=a.prior.resolve()
        need(file_sha(a.cli_zip)==CLI_ZIP_SHA and file_sha(prior/"receipt.json")==ORIGINAL_RECEIPT_SHA
             and file_sha(prior/"dps/input.simc")==ORIGINAL_INPUT_SHA
             and file_sha(prior/"dps/result.json")==ORIGINAL_JSON_SHA,"P2_ORIGINAL_ARTIFACT_DRIFT")
        evidence=json.loads((prior/"receipt.json").read_bytes())
        witness=json.loads((prior/"dps/native_receipt.json").read_bytes())
        raw=(prior/"dps/input.simc").read_bytes()
        original=json.loads((prior/"dps/result.json").read_bytes())
        player=original["sim"]["players"][0]
        need(evidence["status"]=="PASS_ACTUAL_INSTALLED_G_BASELINE_REUSE_AND_ONE_NATIVE"
             and evidence["simc_revision"]==PIN and evidence["binary_sha256"]==CLI_SHA
             and witness["status"]=="PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT"
             and witness["input_sha256"]==sha(raw) and witness["native_json_sha256"]==ORIGINAL_JSON_SHA
             and witness["native_revision"]==PIN and witness["simc_binary_sha256"]==CLI_SHA
             and witness["iterations"]==ITERATIONS and witness["target"]==witness["static_rating_verified"]
             and witness["simc_seed"]==original["sim"]["options"]["seed"],"P2_ORIGINAL_CASE_SCOPE_DRIFT")
        reference=raw.decode("utf8")
        need(not any(l.startswith(("seed=","profileset","report_details=")) for l in reference.splitlines()),
             "P2_UNEXPECTED_ORIGINAL_OPTIONS")
        fixed=witness["flask_F_component"]
        target_a=dict(witness["target"]);target_b=dict(target_a)
        target_b["crit_rating"]+=64;target_b["haste_rating"]-=64
        need(sum(target_a.values())==sum(target_b.values()) and min(target_b.values())>0,
             "P2_CANDIDATE_TOTAL_DRIFT")
        targets={"a":target_a,"b":target_b}
        seeds={"a":witness["simc_seed"],"b":witness["simc_seed"]+1}
        rec["targets"]=targets;rec["iterations"]=ITERATIONS
        rec["original_input_sha256"]=sha(raw);rec["original_native_sha256"]=ORIGINAL_JSON_SHA
        phase("INSTALL_EXACT_RETAINED_CLI")
        app=web.create_app(root=workspace/"runs",update_root=workspace/"managed",
                           token="p2-report-one-shot",update_platform="win32")
        install=app.state.simc_updates.install_self_built(str(a.cli_zip.resolve()),
            sevenzip=__import__("v193_simc_local_updater").PY7ZR_TOOL)
        exe=pathlib.Path(install["active_binary"]).resolve(strict=True)
        need(file_sha(exe)==CLI_SHA and install["installed"]["source_revision_full"]==PIN
             and install["installed"]["source_game_build"]==BUILD,"P2_CLI_IDENTITY")
        rec["install_non_dps_smokes"]=install.get("non_dps_cli_smoke_calls")
        def render(key,path):
            return numeric.render_static_chmv_candidate(reference,targets[key],fixed,path,ITERATIONS)
        def execute(folder,content,sim_count):
            folder.mkdir(parents=True,exist_ok=False)
            file=folder/"input.simc";file.write_bytes(content.encode("utf8"))
            rec["native_process_attempts"]+=1;rec["dps_simulations_requested"]+=sim_count
            need(rec["native_process_attempts"]<=5 and rec["dps_simulations_requested"]<=6,
                 "P2_RESEARCH_CEILING")
            save();t=time.monotonic()
            with (folder/"simc.log").open("wb") as log:
                proc=subprocess.run([str(exe),str(file)],cwd=exe.parent,
                    stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=120)
            return {"wall_seconds":time.monotonic()-t,"returncode":proc.returncode,
                    "input_sha256":file_sha(file),"log_sha256":file_sha(folder/"simc.log")}
        # Matched fixed seeds, reversed A/B order to reduce simple warm bias.
        for key,detail in (("a","full"),("a","compact"),("b","compact"),("b","full")):
            name=key+"-"+detail;phase(name.upper())
            folder=out/name;path=folder/"result.json";rendered=render(key,path)
            text=rendered["input"]+"seed="+str(seeds[key])+"\n"
            if detail=="compact":text+="report_details=0\n"
            call=execute(folder,text,1)
            result=describe(path,rendered,player,seeds[key])
            rec["cases"][name]={**call,**result};save()
        rec["matched_pairs"]={}
        for key in ("a","b"):
            full=rec["cases"][key+"-full"];compact=rec["cases"][key+"-compact"]
            both=all(r["returncode"]==0 and r["accepted"] for r in (full,compact))
            fields=("actual_seed","iterations","dps_mean","dps_sem","dps_samples",
                    "static_CHMV","buffed_CHMV")
            rec["matched_pairs"][key]={"both_existing_validators_pass":both,
                "exact_observation_parity":both and all(full[k]==compact[k] for k in fields),
                "full_bytes":full.get("bytes"),"compact_bytes":compact.get("bytes"),
                "full_seconds":full["wall_seconds"],"compact_seconds":compact["wall_seconds"]}
        save()
        phase("TWO_CANDIDATE_PROFILESET")
        folder=out/"profileset";pa=folder/"a.json";pb=folder/"b.json"
        ra=render("a",pa);rb=render("b",pb)
        text=ra["input"]+"profileset_work_threads=1\nprofileset_init_threads=1\n"
        for stat,value in rb["raw_gear_override"].items():
            text+='profileset."candidate_b"+=gear_'+stat+'='+str(value)+"\n"
        text+='profileset."candidate_b"+=json2='+str(pb.resolve())+"\n"
        call=execute(folder,text,2)
        rec["profileset"]={**call,"a":describe(pa,ra,player),"b":describe(pb,rb,player),
                           "fixed_seed_parity_not_claimed":True}
        arow=rec["profileset"]["a"];brow=rec["profileset"]["b"]
        rec["profileset"]["two_original_consumers_pass"]=(call["returncode"]==0 and
            arow["accepted"] and brow["accepted"])
        rec["profileset"]["distinct_actual_seeds"]=(arow.get("actual_seed") is not None and
            brow.get("actual_seed") is not None and arow["actual_seed"]!=brow["actual_seed"])
        rec["profileset"]["no_adaptive_or_recovery_contract_tested"]=True
        rec["status"]="RESEARCH_COMPLETED_NOT_RUNTIME_ADMITTED"
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc)[:1000];raise
    finally:
        rec["wall_seconds"]=time.monotonic()-start;save()
        print("P2_REPORT_RECEIPT",json.dumps(rec,sort_keys=True),flush=True)

if __name__=="__main__":main()
