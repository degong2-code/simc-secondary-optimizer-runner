"""Lab126: two developer-only actual v065 calls, exact prior profile/seed.
Instrument existing functions in-process; no production code change, no private
PC archive, no product admission or adaptive scheduler benchmark.
"""
import argparse, hashlib, json, pathlib, time, zipfile
from contextlib import ExitStack
from unittest import mock
import py7zr
import v065_original_scheduler_native_bridge as engine
import v064_adaptive_evaluator_port as port
import v063_numeric_injection as numeric
import v291_durable_multiscale_native_runner as durable

REV="801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
CLI_SHA="a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
CLI_ZIP_SHA="39de91f467445c2b0fd65d0a1111fb3f93adfeba14ee64434a183b5fd31328b8"
ARCHIVE_SHA="9d593d58b6daac61c7b8d3859cfe7fa85e247dc3875df9baabb483dc88bd5152"
LAB124_SHA="0e15613a1848563bd720c1dfa4f3b6c63b32fb44493c600fc26e02e52c59fb43"
CORE=("name","race","level","specialization","talents","gear","potion","flask","food","augmentation","temporary_enchant")
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,reason):
    if not ok:raise ValueError(reason)
def project(doc):
    sim=doc["sim"]; a=sim["players"][0]; cd=a["collected_data"]
    need(len(sim["players"])==1,"ACTOR_COUNT")
    return {"actor":{k:a[k] for k in CORE},"dps":cd["dps"],
            "buffed_stats":cd["buffed_stats"],
            "total_iterations":cd.get("total_iterations"),
            "options":{k:sim["options"][k] for k in ("iterations","threads","seed")}}
def timed_call(req,binary,folder,cache_only,progress):
    times={}; calls={}
    def count(name,elapsed):
        times[name]=times.get(name,0.0)+elapsed
        calls[name]=calls.get(name,0)+1
    def wrap(fn,name):
        def call(*a,**kw):
            key=name(*a,**kw) if callable(name) else name
            start=time.perf_counter()
            try:return fn(*a,**kw)
            finally:count(key,time.perf_counter()-start)
        return call
    with ExitStack() as stack:
        stack.enter_context(mock.patch.object(engine,"write_atomic",wrap(engine.write_atomic,lambda dest,*a,**k:"atomic_"+pathlib.Path(dest).name)))
        stack.enter_context(mock.patch.object(engine.subprocess,"run",wrap(engine.subprocess.run,"subprocess_wall")))
        stack.enter_context(mock.patch.object(port,"ingest_native_bytes",wrap(port.ingest_native_bytes,"first_parse_validate")))
        stack.enter_context(mock.patch.object(port,"verify_disk_cache",wrap(port.verify_disk_cache,"cache_parse_validate")))
        stack.enter_context(mock.patch.object(pathlib.Path,"read_bytes",wrap(pathlib.Path.read_bytes,lambda self,*a,**k:"read_"+self.name)))
        stack.enter_context(mock.patch.object(pathlib.Path,"write_bytes",wrap(pathlib.Path.write_bytes,lambda self,*a,**k:"write_"+self.name)))
        start=time.perf_counter()
        receipt=engine.execute_one(req,{"native_revision":REV},binary,folder,progress,cache_only=cache_only)
        elapsed=time.perf_counter()-start
    # Independent second v291 acceptance is deliberately outside engine timing.
    start=time.perf_counter()
    actual=durable._accept_execution_result(req,folder,receipt,"LAB126_DOUBLE_ACCEPTANCE_DRIFT")
    acceptance=time.perf_counter()-start
    return receipt,actual,{"engine_wall_seconds":elapsed,"phase_seconds":times,"phase_calls":calls,
          "unattributed_engine_seconds":elapsed-sum(times.values()),"second_acceptance_seconds":acceptance}

def main():
    p=argparse.ArgumentParser()
    for k in ("cli-zip","archived","lab124","out"):
        p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    result={"schema":"lab126_native_boundary_research_v1","status":"STARTED","revision":REV,
            "binary_sha256":CLI_SHA,"new_native_ceiling":2,"new_native_attempts":0,
            "completed":0,"new_wcl_calls":0,"environment_build_attempts":0,
            "product_cache_writes":0,"cases":[]}
    def save(): (out/"receipt.json").write_bytes((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    save()
    try:
        need(sha(a.cli_zip.read_bytes())==CLI_ZIP_SHA,"CLI_ZIP_SHA")
        with zipfile.ZipFile(a.cli_zip) as z:
            meta=json.loads(z.read("build_receipt.json"))
            need(meta["source_sha"]==REV and meta["source_game_build"]=="12.1.7.71423" and meta["cli_sha256"]==CLI_SHA and meta["binary_embedded_build_verified"] is True,"BUILD_RECEIPT")
            packed=z.read(meta["archive_name"])
        need(sha(packed)==meta["archive_sha256"],"CLI_ARCHIVE_SHA")
        cli=out.parent/"lab126-cli";cli.mkdir();(cli/"simc.7z").write_bytes(packed)
        with py7zr.SevenZipFile(cli/"simc.7z") as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER");z.extractall(path=cli)
        binary=cli/"simc.exe"
        with binary.open("rb") as f:need(hashlib.file_digest(f,"sha256").hexdigest()==CLI_SHA,"BINARY_SHA")
        arc=a.archived/"craft_change-baseline.zip"
        need(sha(arc.read_bytes())==ARCHIVE_SHA,"ORIGIN_ARCHIVE_SHA")
        with zipfile.ZipFile(arc) as z:
            pre="cases/case_00000/native/"
            origin=json.loads(z.read(pre+"native_receipt.json"))
            old_input=z.read(pre+"input.simc");old_json=z.read(pre+"result.json")
        need(sha(old_input)==origin["input_sha256"] and sha(old_json)==origin["native_json_sha256"] and origin["native_revision"]==REV and origin["simc_binary_sha256"]==CLI_SHA and origin["status"]=="PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT","ORIGIN_BIND")
        seed=origin["simc_seed"];zero=dict.fromkeys(numeric.STATS,0)
        need(origin["external_trinkets"]["known_vector"]==zero and "temporary_enchant=disabled" in old_input.decode().splitlines(),"ORIGIN_SCOPE")
        raw_receipt=(a.lab124/"receipt.json").read_bytes()
        need(sha(raw_receipt)==LAB124_SHA,"LAB124_RECEIPT_SHA")
        prior=json.loads(raw_receipt)
        need(prior["completed"]==6 and prior["source_seed"]==seed and prior["source_input_sha256"]==sha(old_input),"LAB124_SCOPE")
        # Authenticate both archived comparison cases before any execution.
        inputs=[]
        for n in (56,320):
            record=next(c for c in prior["cases"] if c["iterations"]==n and c["mode"]=="lean")
            old=a.lab124/str(n)/"lean"
            source=(old/"input.simc").read_bytes();raw=(old/"result.json").read_bytes()
            need(sha(source)==record["input_sha256"] and sha(raw)==record["native_sha256"],"ARCHIVED_LEAN_BYTES")
            expected=project(json.loads(raw))
            need(expected["options"]=={"iterations":n,"threads":1,"seed":seed},"ARCHIVED_OPTIONS")
            folder=out/str(n)/"native";folder.mkdir(parents=True)
            lines=source.decode().splitlines()
            need(sum(l.startswith("json2=") for l in lines)==1 and "report_details=0" in lines and "collect_action_sequence=0" in lines,"REPORT_INPUT")
            body="\n".join("json2="+str(folder/"result.json") if l.startswith("json2=") else l for l in lines)+"\n"
            part=numeric.input_parts(body)
            need(part["gear_override"]==origin["raw_gear_override"],"ARCHIVED_RAW_CHMV")
            key=sha(("LAB126_DIAGNOSTIC_ONLY:"+sha(body.encode())).encode())
            req={"schema":port.SCHEMA,"rating_semantics":"STATIC_CHMV_C_V1","case_key":key,
                 "target":origin["target"],"iterations":n,"input":body,"input_sha256":sha(body.encode()),
                 "json2_location":str(folder/"result.json"),"simc_binary_sha256":CLI_SHA,
                 "scenario_digest":sha(("LAB126_DIAGNOSTIC:"+str(n)).encode()),
                 "raw_gear_override":part["gear_override"],"static_flask_F_vector":origin["flask_F_component"],
                 "native_revision":REV,"external_trinkets":origin["external_trinkets"],
                 "native_static_target_including_known_trinkets":origin["native_static_rating_including_known_trinkets"],
                 "v091_expected_temporary_enchant":"disabled","v091_oil_hands":[],"v091_declaration_O":zero,
                 "v092_base_B":sum(origin["target"].values()),"v092_final_T":sum(origin["target"].values())}
            inputs.append((n,req,folder,expected,record))
        for n,req,folder,expected,previous in inputs:
            need(result["new_native_attempts"]<2,"NATIVE_CAP")
            rec={"iterations":n,"status":"STARTED","input_sha256":req["input_sha256"]}
            result["cases"].append(rec);result["new_native_attempts"]+=1;save()
            progress={"native_attempts":0}
            receipt,actual,timing=timed_call(req,binary,folder,False,progress)
            rec["fresh"]=timing
            need(receipt["source"]=="NEW_NATIVE" and progress["native_attempts"]==1 and timing["phase_calls"]["subprocess_wall"]==1,"ACTUAL_NEW_NATIVE")
            doc=json.loads((folder/"result.json").read_bytes())
            observed=project(doc)
            need(observed==expected,"ARCHIVED_CORE_DRIFT")
            need(actual["simc_seed"]==seed and actual["static_rating_verified"]==origin["target"],"ACTUAL_STATIC_SEED")
            reported=doc["sim"]["statistics"]["elapsed_time_seconds"]
            rec.update(status="ACTUAL_VERIFIED",simc_elapsed_seconds=reported,
                       subprocess_minus_simc_seconds=timing["phase_seconds"]["subprocess_wall"]-reported,
                       engine_minus_subprocess_seconds=timing["engine_wall_seconds"]-timing["phase_seconds"]["subprocess_wall"],
                       json_bytes=(folder/"result.json").stat().st_size,
                       native_sha256=actual["native_json_sha256"],dps=actual["dps_mean"],
                       sem=actual["dps_sem"],samples=actual["dps_samples"],core_equal_to_lab124=True,
                       historical_lab124_direct_wall_seconds=previous["wall_seconds"])
            save()
            cache_progress={"native_attempts":1}
            cached,replayed,cache_time=timed_call(req,binary,folder,True,cache_progress)
            need(cached["source"]=="CACHED_VERIFIED_NATIVE" and cache_progress["native_attempts"]==1
                 and cache_time["phase_calls"].get("subprocess_wall",0)==0 and actual==replayed,"CACHE_REPLAY")
            rec["cache"]=cache_time;rec["status"]="PASS";result["completed"]+=1;save()
            print("LAB126_CASE",json.dumps(rec,sort_keys=True),flush=True)
        result["status"]="PASS_TWO_ACTUAL_BOUNDARIES_AND_CACHE_NOT_PRODUCT_ADMISSION"
    except Exception as exc:
        result["status"]="FAIL_OR_BLOCKED";result["reason"]=str(exc);raise
    finally:
        save();print("LAB126_RECEIPT",json.dumps(result,sort_keys=True),flush=True)
if __name__=="__main__":main()
