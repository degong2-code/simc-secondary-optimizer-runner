"""Lab131 actual four-slot group adapter and whole-group receipt replay.
Research requests reconstructed from authenticated prior source, not installed-session admission.
"""
import argparse, hashlib, json, pathlib, subprocess, time, zipfile
import py7zr
import v063_numeric_injection as numeric
import v064_adaptive_evaluator_port as port
import v091_weapon_oil_external_adapter as oil
import lab131_profileset_group as group

REV="801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
BUILD="12.1.7.71423"
CLI_SHA="a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
CLI_ZIP_SHA="39de91f467445c2b0fd65d0a1111fb3f93adfeba14ee64434a183b5fd31328b8"
ORIGINAL_RECEIPT_SHA="f1d219afafe2d4fb45768990aa7bbc6247ba9d1bd8cbd21a7e40d410e2844bec"
ORIGINAL_INPUT_SHA="aff455892c7532ea040056cc4a0f0e56a7348555c492de3229b8eaedecbceeeb"
ORIGINAL_JSON_SHA="803f5d043cf8460cbe533d5fc679c60f67f9a0dda94a29966cae3c7ff7acef34"
N=4
ITERATIONS=56

def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,code):
    if not ok:raise ValueError(code)
def project(doc):
    sim=doc["sim"]; player=sim["players"][0]; cd=player["collected_data"]
    return {"dps":cd["dps"],"buffed_stats":cd["buffed_stats"],
            "gear":player["gear"],"character":{k:player[k] for k in
                ("name","race","level","specialization","talents","flask","food","potion","augmentation","temporary_enchant")},
            "options":{k:sim["options"][k] for k in ("iterations","seed","threads")}}
def file_sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","prior","out"):
        p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    rec={"schema":"lab131_actual_group_adapter_v1","status":"STARTED",
         "revision":REV,"binary_sha256":CLI_SHA,"candidate_ceiling":N,
         "process_ceiling":1,"new_environment_builds":0,"new_wcl_calls":0,
         "compile_attempts":0,"product_cache_writes":0,"product_admission":False}
    def save():
        (out/"receipt.json").write_bytes((json.dumps(rec,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
    save()
    try:
        need(file_sha(a.cli_zip)==CLI_ZIP_SHA,"CLI_ZIP_SHA")
        with zipfile.ZipFile(a.cli_zip) as z:
            meta=json.loads(z.read("build_receipt.json"))
            need(meta["source_sha"]==REV and meta["source_game_build"]==BUILD and
                 meta["cli_sha256"]==CLI_SHA and meta["binary_embedded_build_verified"] is True,"BUILD_RECEIPT")
            packed=z.read(meta["archive_name"])
        need(sha(packed)==meta["archive_sha256"],"CLI_ARCHIVE_SHA")
        cli=out.parent/"lab131-cli";cli.mkdir();(cli/"simc.7z").write_bytes(packed)
        with py7zr.SevenZipFile(cli/"simc.7z") as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER");z.extractall(path=cli)
        binary=cli/"simc.exe";need(file_sha(binary)==CLI_SHA,"BINARY_SHA")
        need(file_sha(a.prior/"receipt.json")==ORIGINAL_RECEIPT_SHA and
             file_sha(a.prior/"dps/input.simc")==ORIGINAL_INPUT_SHA and
             file_sha(a.prior/"dps/result.json")==ORIGINAL_JSON_SHA,"ORIGINAL_ARTIFACT_SHA")
        evidence=json.loads((a.prior/"receipt.json").read_bytes())
        witness=json.loads((a.prior/"dps/native_receipt.json").read_bytes())
        original=json.loads((a.prior/"dps/result.json").read_bytes())
        reference=(a.prior/"dps/input.simc").read_bytes().decode("utf8")
        original_actor=original["sim"]["players"][0]
        need(evidence["status"]=="PASS_ACTUAL_INSTALLED_G_BASELINE_REUSE_AND_ONE_NATIVE" and
             evidence["simc_revision"]==REV and evidence["binary_sha256"]==CLI_SHA and
             witness["status"]=="PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT" and
             witness["input_sha256"]==ORIGINAL_INPUT_SHA and witness["native_json_sha256"]==ORIGINAL_JSON_SHA and
             witness["native_revision"]==REV and witness["simc_binary_sha256"]==CLI_SHA and
             witness["iterations"]==ITERATIONS and witness["target"]==witness["static_rating_verified"] and
             witness["simc_seed"]==original["sim"]["options"]["seed"],"ORIGINAL_BIND")
        need(not any(l.startswith(("seed=","profileset","report_details=","collect_action_sequence=")) for l in reference.splitlines()) and
             "threads=1" in reference.splitlines(),"ORIGINAL_SCOPE")
        zero=dict.fromkeys(numeric.STATS,0)
        need(witness["external_trinkets"]["known_vector"]==zero and original_actor["temporary_enchant"]=="disabled","ZERO_EXTERNAL_SCOPE")
        baseline=dict(witness["target"]);fixed=witness["flask_F_component"]
        B=sum(baseline.values())
        prefix=group.independent_global_prefix([],total=B,
            lower=tuple(fixed[k] for k in group.policy.STATS),upper=(B*60//100,)*4,
            native_calls_used=0,max_native_calls=64,max_group=N,
            invocation_calls_remaining=N,pending_exists=False,
            scout_iterations=ITERATIONS,confirmation_iterations=320,max_iterations=320)
        need(len(prefix["actions"])==N,"PREFIX_COUNT")
        plans=[{"index":x["index"],"phase":x["next_request"]["phase"],
                "target":x["next_request"]["target"],"iterations":x["next_request"]["iterations"],
                "decision":x["decision"]} for x in prefix["actions"]]
        requests=[]
        for i,p in enumerate(plans):
            path=out/"ordinary-proposal-only"/("case_%03d.json"%i)
            rendered=numeric.render_static_chmv_candidate(reference,p["target"],fixed,path,ITERATIONS)
            body=rendered["input"]+"report_details=0\ncollect_action_sequence=0\n"
            requests.append({"schema":port.SCHEMA,"rating_semantics":"STATIC_CHMV_C_V1",
                "case_key":sha(("LAB131_DIAGNOSTIC_ONLY:"+sha(body.encode())).encode()),
                "target":p["target"],"iterations":ITERATIONS,
                "input":body,"input_sha256":sha(body.encode()),"json2_location":str(path),
                "simc_binary_sha256":CLI_SHA,"native_revision":REV,
                "scenario_digest":sha(b"LAB131_DIAGNOSTIC_ONLY"),
                "raw_gear_override":rendered["raw_gear_override"],"static_flask_F_vector":fixed,
                "external_trinkets":witness["external_trinkets"],
                "native_static_target_including_known_trinkets":p["target"],
                "v091_expected_temporary_enchant":"disabled","v091_oil_hands":[],
                "v091_declaration_O":zero,"v092_base_B":B,"v092_final_T":B})
        root=group.group_root(out,0)
        rec["plans"]=plans;save()
        start=time.perf_counter()
        projected,actual,fresh=group.execute_or_replay(root,plans,requests,binary)
        rec["fresh_adapter_wall_seconds"]=time.perf_counter()-start
        rec["physical_cost"]=group.physical_cost(out)
        need(fresh and rec["physical_cost"]=={"group_process_launch_intents":1,
            "group_candidate_slots_requested_including_retries":N},"PHYSICAL_COST")
        need(len(projected)==len(actual)==N,"RESULT_COUNT")
        attempt=root/"attempt_000001"
        batch_sha=file_sha(attempt/"input.simc")
        complete=json.loads((root/"complete.json").read_bytes())
        need(complete["results"]==actual and complete["exit"]["returncode"]==0,"COMPLETE_GROUP")
        before={}
        for i,(req,proj,row) in enumerate(zip(requests,projected,actual)):
            path=attempt/("case_%03d.json"%i)
            raw=path.read_bytes();doc=json.loads(raw);actor=doc["sim"]["players"][0]
            need(row["static_rating_verified"]==req["target"] and
                 row["input_sha256"]==proj["input_sha256"]==batch_sha and
                 row["native_json_sha256"]==sha(raw) and
                 proj["case_key"]!=req["case_key"] and row["case_key"]==proj["case_key"] and
                 row["dps_samples"]==55,"PER_CASE_NATIVE_BIND")
            need(all(actor[k]==original_actor[k] for k in ("name","race","specialization","talents","flask","food","potion","augmentation","temporary_enchant")),"ACTOR_DRIFT")
            need({k:v.get("encoded_item") for k,v in actor["gear"].items()}==
                 {k:v.get("encoded_item") for k,v in original_actor["gear"].items()},"GEAR_DRIFT")
            before[path.name]=sha(raw)
        before["complete.json"]=file_sha(root/"complete.json")
        start=time.perf_counter()
        projected2,actual2,fresh2=group.execute_or_replay(root,plans,requests,binary,cache_only=True)
        rec["cache_only_adapter_wall_seconds"]=time.perf_counter()-start
        need(not fresh2 and projected2==projected and actual2==actual and
             group.physical_cost(out)==rec["physical_cost"],"CACHE_ONLY_PARITY")
        need(all(file_sha(attempt/k)==v for k,v in before.items() if k!="complete.json") and
             file_sha(root/"complete.json")==before["complete.json"],"REPLAY_MUTATED_BYTES")
        rec.update(status="PASS_ACTUAL_GROUP_ADAPTER_AND_CACHE_REPLAY_NOT_PRODUCT_ADMISSION",
            batch_input_sha256=batch_sha,complete_sha256=before["complete.json"],
            process_wall_seconds=complete["exit"]["wall_seconds"],
            distinct_seeds=len({x["simc_seed"] for x in actual}),
            actual_results=actual,cache_replay_new_processes=0,
            original_bytes_preserved=True,ordinary_cache_written=False)
    except Exception as exc:
        rec["status"]="FAIL_OR_BLOCKED";rec["reason"]=str(exc);raise
    finally:
        save();print("LAB131_NATIVE_RECEIPT",json.dumps(rec,sort_keys=True),flush=True)
if __name__=="__main__":main()
