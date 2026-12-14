"""Lab124 developer-only matched report comparison. Six fresh processes, no optimizer/environment or private PC data."""
import argparse
import hashlib
import json
import pathlib
import subprocess
import time
import zipfile
import py7zr

REV = "801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
BUILD = "12.1.7.71423"
CLI_ZIP_SHA = "39de91f467445c2b0fd65d0a1111fb3f93adfeba14ee64434a183b5fd31328b8"
CLI_SHA = "a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
ARCHIVE_SHA = "9d593d58b6daac61c7b8d3859cfe7fa85e247dc3875df9baabb483dc88bd5152"
MODES = {"full": (1,1), "action_off": (1,0), "lean": (0,0)}
CORE = ("name","race","level","specialization","talents","gear","potion","flask","food","augmentation","temporary_enchant")
CAP = 6

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write(path, doc):
    path.write_text(json.dumps(doc,sort_keys=True,indent=2)+"\n",encoding="utf8")

def projection(doc):
    sim = doc["sim"]
    need(len(sim["players"]) == 1, "ACTOR_COUNT")
    actor = sim["players"][0]
    cd = actor["collected_data"]
    dps = cd["dps"]
    need(dps["mean"] > 0 and dps["count"] > 0 and dps["mean_std_dev"] >= 0, "DPS_SAMPLE")
    return {"actor":{k:actor[k] for k in CORE},
            "dps":dps, "buffed_stats":cd["buffed_stats"],
            "total_iterations":cd.get("total_iterations"),
            "options":{k:sim["options"][k] for k in ("iterations","threads","seed")}}

def main():
    p = argparse.ArgumentParser()
    for key in ("cli-zip","archived","out"):
        p.add_argument("--"+key,type=pathlib.Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    result={"schema":"lab124_report_comparison_v1","status":"STARTED","revision":REV,
            "binary_sha256":CLI_SHA,"game_build":BUILD,"native_ceiling":CAP,
            "new_native_attempts":0,"completed":0,"cases":[],"comparison":[],
            "runtime_changed":False,"new_wcl_calls":0,"environment_build_attempts":0}
    def save(): write(out/"receipt.json",result)
    save()
    start=time.perf_counter()
    try:
        need(sha(a.cli_zip.read_bytes())==CLI_ZIP_SHA,"CLI_ZIP_SHA")
        with zipfile.ZipFile(a.cli_zip) as z:
            b=json.loads(z.read("build_receipt.json"))
            need(b["source_sha"]==REV and b["source_game_build"]==BUILD and b["cli_sha256"]==CLI_SHA
                 and b["binary_embedded_build_verified"] is True,"CLI_BUILD_RECEIPT")
            packed=z.read(b["archive_name"])
        need(sha(packed)==b["archive_sha256"],"CLI_ARCHIVE_SHA")
        cli=out.parent/"lab124-cli"
        cli.mkdir()
        (cli/"simc.7z").write_bytes(packed)
        with py7zr.SevenZipFile(cli/"simc.7z") as z:
            need(z.getnames()==["simc.exe"],"CLI_MEMBER")
            z.extractall(path=cli)
        binary=cli/"simc.exe"
        need(sha(binary.read_bytes())==CLI_SHA,"BINARY_SHA")
        arc=a.archived/"craft_change-baseline.zip"
        need(sha(arc.read_bytes())==ARCHIVE_SHA,"DEVELOPER_ARCHIVE_SHA")
        with zipfile.ZipFile(arc) as z:
            prefix="cases/case_00000/native/"
            raw=z.read(prefix+"input.simc")
            old_bytes=z.read(prefix+"result.json")
            old=json.loads(old_bytes)
            receipt=json.loads(z.read(prefix+"native_receipt.json"))
        need(receipt["status"]=="PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT" and
             receipt["input_sha256"]==sha(raw) and receipt["native_json_sha256"]==sha(old_bytes) and
             receipt["native_revision"]==REV and receipt["simc_binary_sha256"]==CLI_SHA,"SOURCE_RECEIPT")
        old_p=projection(old)
        seed=old_p["options"]["seed"]
        need(type(seed) is int and seed>0 and seed==receipt["simc_seed"] and
             old_p["options"]["iterations"]==56 and old_p["options"]["threads"]==1 and
             old_p["actor"]["specialization"]=="Fire Mage","SOURCE_SCOPE")
        lines=raw.decode("utf8").splitlines()
        keys=[x.split("=",1)[0] for x in lines]
        need(all("=" in x for x in lines) and len(keys)==len(set(keys)) and
             keys.count("json2")==1 and keys.count("iterations")==1 and
             "threads=1" in lines and not set(keys)&{"seed","report_details","collect_action_sequence"},
             "SOURCE_INPUT_SHAPE")
        result["source_input_sha256"]=sha(raw)
        result["source_seed"]=seed
        save()
        for n, order in ((56,("full","action_off","lean")),(320,("lean","action_off","full"))):
            group={}
            for mode in order:
                need(result["new_native_attempts"]<CAP,"CAP_EXCEEDED")
                folder=out/str(n)/mode
                folder.mkdir(parents=True)
                d,s=MODES[mode]
                body=[f"iterations={n}" if x.startswith("iterations=") else x
                      for x in lines if not x.startswith("json2=")]
                body += [f"seed={seed}",f"report_details={d}",f"collect_action_sequence={s}",
                         f"json2={folder/'result.json'}"]
                data=("\n".join(body)+"\n").encode("utf8")
                inp=folder/"input.simc"
                inp.write_bytes(data)
                result["new_native_attempts"]+=1
                rec={"iterations":n,"mode":mode,"seed":seed,"input_sha256":sha(data),"status":"STARTED"}
                result["cases"].append(rec)
                save()
                t=time.perf_counter()
                with (folder/"stdout.txt").open("wb") as stdout, (folder/"stderr.txt").open("wb") as stderr:
                    cp=subprocess.run([str(binary),str(inp)],cwd=folder,stdout=stdout,stderr=stderr,timeout=90)
                rec["wall_seconds"]=time.perf_counter()-t
                rec["returncode"]=cp.returncode
                save()
                need(cp.returncode==0,"SIMC_EXIT:"+str(cp.returncode))
                output=(folder/"result.json").read_bytes()
                doc=json.loads(output)
                actual=projection(doc)
                need(REV.startswith(doc["git_revision"]) and len(doc["git_revision"])>=7 and
                     actual["options"]=={"iterations":n,"threads":1,"seed":seed},"RUN_IDENTITY")
                a0=doc["sim"]["players"][0]
                cd=a0["collected_data"]
                seq=len(cd.get("action_sequence",[]))+len(cd.get("action_sequence_precombat",[]))
                details=[k for k in ("buffs","stats","gains","procs","stats_pets") if k in a0]
                need((seq>0 if mode=="full" else seq==0) and (bool(details)==bool(d)),"REPORT_SCOPE:"+mode)
                rec.update({"status":"MEASURED","json_bytes":len(output),"native_sha256":sha(output),
                            "stdout_bytes":(folder/"stdout.txt").stat().st_size,
                            "stderr_bytes":(folder/"stderr.txt").stat().st_size,
                            "dps":actual["dps"]["mean"],"sem":actual["dps"]["mean_std_dev"],
                            "samples":actual["dps"]["count"],"action_records":seq,"detail_keys":details,
                            "simc_statistics":{k:v for k,v in doc["sim"]["statistics"].items()
                                if k.endswith("_seconds")},
                            "core_sha256":sha(json.dumps(actual,sort_keys=True).encode())})
                result["completed"]+=1
                group[mode]=(actual,rec)
                save()
                print("LAB124_CASE",json.dumps(rec,sort_keys=True),flush=True)
            base,baseline=group["full"]
            for mode in ("action_off","lean"):
                actual,rec=group[mode]
                cmp={"iterations":n,"mode":mode,
                     "core_equal":actual==base,
                     "dps_equal":actual["dps"]==base["dps"],
                     "gear_equal":actual["actor"]["gear"]==base["actor"]["gear"],
                     "buffed_stats_equal":actual["buffed_stats"]==base["buffed_stats"],
                     "options_equal":actual["options"]==base["options"],
                     "wall_delta_seconds":baseline["wall_seconds"]-rec["wall_seconds"],
                     "json_saved_bytes":baseline["json_bytes"]-rec["json_bytes"]}
                result["comparison"].append(cmp)
                save()
        need(result["completed"]==CAP and len(result["comparison"])==4,"COMPARISON_COUNT")
        need(all(x["core_equal"] for x in result["comparison"]),"CORE_RESULT_DIFFERENCE")
        result["status"]="PASS_MATCHED_SIX_NATIVE_NOT_PRODUCTION_ADMISSION"
    except Exception as exc:
        result["status"]="FAIL_OR_BLOCKED"
        result["reason"]=str(exc)
        raise
    finally:
        result["probe_wall_seconds"]=time.perf_counter()-start
        save()
        print("LAB124_RECEIPT",json.dumps(result,sort_keys=True),flush=True)

if __name__=="__main__":
    main()
