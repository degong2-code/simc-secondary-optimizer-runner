"""Lab182/183 bounded public mixed-option experiment, not a product adapter.
Reuse preserved CLI and one archived balanced Fire root. No compilation, private
profile, season/cache writes, new production admission or default changes.
"""
import argparse
import hashlib
import json
import math
import pathlib
import re
import subprocess
import time

STATS = ("crit_rating", "haste_rating", "mastery_rating", "versatility_rating")
REV = "5f689a44c26a55470987f4213b6bee4031f9baac"
BUILD = "12.1.7.71423"
CLI_SHA = "1f9d3dfb95be3ebe68eb33bdcb3b64f6d94468e9dbb16d0d112309242af494ad"
PREFIX = "cubic24/groups/group_00000/"
PIN = {
    "attempt_000001/input.simc": "38339c14e6d75978b850ba7842f6ce9745573caad50a9427f2dcca0bad7de4ec",
    "attempt_000001/case_000.json": "caaa452e8326a355881a282adfa30eb1d46092d359d4ea0f2cf89a311d3f9a7a",
    "complete.json": "c2bd28b9c8a6567a400ae7bef52bdae803108f22a6f01c768667aed2239bffa7",
}
TARGET = dict(zip(STATS, (736, 736, 735, 900)))
FLASKS = ("flask_of_thalassian_resistance_2", "flask_of_the_blood_knights_2")
PAIRS = ("49/36", "49/32")
ARMS = ((0,0), (1,0), (0,1), (1,1))
# Research tolerance, not product policy. Archived sd ~6300-6800 at ~177k DPS.
# 1600 samples/arm gives anticipated unpaired 95% halfwidth ~470 DPS,
# against ~880 DPS (0.5% baseline); no automatic increase or repeat.
MARGIN = .005

def need(ok, why):
    if not ok:
        raise ValueError(why)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def file_sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def save(p, x):
    p.write_text(json.dumps(x, indent=2, sort_keys=True, allow_nan=False)+"\n", encoding="utf8")

def read(p):
    return json.loads(p.read_bytes())

def replace_one(lines, key, value):
    matches = [i for i,s in enumerate(lines) if s.startswith(key+"=")]
    need(len(matches)==1, "ROOT_OPTION_COUNT:"+key)
    lines[matches[0]] = key+"="+value

def value(lines, key):
    rows = [s.partition("=")[2] for s in lines if s.startswith(key+"=")]
    need(len(rows)==1, "ROOT_OPTION_COUNT:"+key)
    return rows[0]

def load_root(prior, cli):
    files = {k:prior/PREFIX/k for k in PIN}
    for k,p in files.items():
        need(file_sha(p)==PIN[k], "ARCHIVED_SOURCE_SHA:"+k)
    witness = read(files["complete.json"])["results"][0]
    original = read(files["attempt_000001/case_000.json"])
    need(witness["input_sha256"]==PIN["attempt_000001/input.simc"]
         and witness["native_json_sha256"]==PIN["attempt_000001/case_000.json"]
         and witness["target"]==TARGET and witness["base_B"]==3107
         and witness["static_rating_verified"]==TARGET
         and not any(witness["external_trinkets"]["known_vector"].values())
         and not any(witness["O_external_declared_not_double_injected"].values()),
         "ARCHIVED_WITNESS_SCOPE")
    binary = cli/"simc.exe"
    ident = read(cli/"identity.json")
    need(ident["source_revision"]==REV and ident["game_build"]==BUILD
         and ident["binary_sha256"]==CLI_SHA==file_sha(binary), "CLI_IDENTITY")
    lines = [s for s in files["attempt_000001/input.simc"].read_text(encoding="utf8").splitlines()
             if not s.startswith(("profileset.", "profileset_"))]
    actor = original["sim"]["players"][0]
    need(value(lines,"flask")==FLASKS[0] and value(lines,"temporary_enchant")=="disabled"
         and value(lines,"threads")=="1" and value(lines,"report_details")=="0"
         and value(lines,"collect_action_sequence")=="0"
         and "id=239649," in value(lines,"waist") and "crafted_stats=49/36" in value(lines,"waist")
         and "id=239648," in value(lines,"wrists") and "crafted_stats=49/36" in value(lines,"wrists")
         and not any(s.startswith("seed=") for s in lines), "ARCHIVED_ROOT_SCOPE")
    need(actor["gear"]["waist"]["haste_rating"]==75 and actor["gear"]["waist"]["mastery_rating"]==75
         and actor["gear"]["wrists"]["haste_rating"]==57 and actor["gear"]["wrists"]["mastery_rating"]==57,
         "ARCHIVED_PHYSICAL_WITNESS")
    return lines, binary, ident, witness

def proposal(root, flask, craft, output, iterations, threads):
    lines = root.copy()
    replace_one(lines,"flask",FLASKS[flask])
    waist = value(lines,"waist")
    need(waist.count("crafted_stats=49/36")==1, "WAIST_FIELD")
    replace_one(lines,"waist",waist.replace("crafted_stats=49/36","crafted_stats="+PAIRS[craft]))
    f = dict.fromkeys(STATS,0)
    f["haste_rating" if flask else "versatility_rating"]=165
    # Real chosen option feasibility, not general gear/gem realization.
    p = dict(zip(STATS, (75 if craft else 0, 57 if craft else 132, 132, 0)))
    need(all(TARGET[k]-f[k]-p[k]>=0 for k in STATS), "SELECTED_OPTION_RESIDUAL")
    for k in STATS:
        replace_one(lines,"gear_"+k,str(TARGET[k]-f[k]))
    replace_one(lines,"json2",str(output))
    replace_one(lines,"iterations",str(iterations))
    replace_one(lines,"threads",str(threads))
    return lines, f, p

def rating(actor):
    s=actor["collected_data"]["buffed_stats"]["stats"]
    need(any(k in s for k in STATS), "RATING_UNOBSERVED")
    return {k:s.get(k,0) for k in STATS}

def observed_gear(gear):
    return {k:gear.get(k,0) for k in STATS}

def wave(out, binary, root, workers, iterations, receipt):
    out.mkdir()
    props = [proposal(root,f,c,out/("case_%03d.json"%i),iterations,workers if i==0 else 1)
             for i,(f,c) in enumerate(ARMS)]
    for i,(lines,_,_) in enumerate(props):
        (out/("proposal_%03d.simc"%i)).write_bytes(("\n".join(lines)+"\n").encode())
    body = props[0][0].copy()+["profileset_work_threads=1","profileset_init_threads=1"]
    for i,(flask,craft) in enumerate(ARMS[1:],1):
        lines=props[i][0]
        keys=["gear_"+k for k in STATS]+["json2"]
        if flask: keys.append("flask")
        if craft: keys.append("waist")
        for key in keys:
            body.append('profileset."candidate_%03d"+=%s=%s'%(i,key,value(lines,key)))
    inp=out/"input.simc"
    inp.write_bytes(("\n".join(body)+"\n").encode())
    record={"workers":workers,"requested_per_candidate":iterations,"candidate_count":4,
            "requested_iterations":4*iterations,"batch_sha256":file_sha(inp),
            "status":"LAUNCH_REQUESTED","rows":[]}
    receipt["waves"].append(record)
    receipt["native_launch_requests"]+=1
    save(out.parent/"receipt.json",receipt)
    started=time.monotonic()
    with (out/"stdout.txt").open("wb") as stdout,(out/"stderr.txt").open("wb") as stderr:
        proc=subprocess.run([str(binary),str(inp)],cwd=binary.parent,stdin=subprocess.DEVNULL,
                            stdout=stdout,stderr=stderr,timeout=420)
    record.update(returncode=proc.returncode,wall_seconds=time.monotonic()-started,
                  stdout_sha256=file_sha(out/"stdout.txt"),stderr_sha256=file_sha(out/"stderr.txt"))
    save(out.parent/"receipt.json",receipt)
    need(proc.returncode==0,"SIMC_EXIT:"+str(proc.returncode))
    docs=[read(out/("case_%03d.json"%i)) for i in range(4)]
    actors=[d["sim"]["players"][0] for d in docs]
    base=actors[0]; opts0=docs[0]["sim"]["options"]
    # Preserve raw observations before assertions; failure receipts are useful too.
    for i,((flask,craft),(lines,f,p),d,a) in enumerate(zip(ARMS,props,docs,actors)):
        opts=d["sim"]["options"]; dps=a["collected_data"]["dps"]
        row={"slot":i,"flask_requested":FLASKS[flask],"flask_observed":a.get("flask"),
             "waist_requested":value(lines,"waist"),"waist_observed":a["gear"]["waist"],
             "wrists_observed":a["gear"]["wrists"],"target":TARGET,
             "declared_F":f,"expected_crafts":p,
             "raw_override":{k:int(value(lines,"gear_"+k)) for k in STATS},
             "buffed_rating":rating(a),"reported":opts["iterations"],"threads":opts["threads"],
             "seed":opts["seed"],"samples":dps["count"],"dps_mean":dps["mean"],"dps_sem":dps["mean_std_dev"],
             "raw_sha256":file_sha(out/("case_%03d.json"%i)),
             "proposal_sha256":file_sha(out/("proposal_%03d.simc"%i))}
        record["rows"].append(row)
    save(out.parent/"receipt.json",receipt)
    summary=docs[0]["sim"]["profilesets"]["results"]
    by_name={r["name"]:r for r in summary}
    need(len(summary)==3 and set(by_name)=={"candidate_%03d"%i for i in range(1,4)},"CHILD_NAMES")
    seeds=set()
    for i,((flask,craft),d,a,row) in enumerate(zip(ARMS,docs,actors,record["rows"])):
        opts=d["sim"]["options"]; threads=workers if i==0 else 1
        need(d.get("report_version")=="2.0.0" and isinstance(d.get("git_revision"),str)
             and len(d["git_revision"])>=7 and REV.startswith(d["git_revision"])
             and opts["dbc"]["Live"]["wow_version"]==BUILD and len(d["sim"]["players"])==1,
             "NATIVE_IDENTITY:"+str(i))
        need(row["seed"]>0 and row["seed"] not in seeds and row["threads"]==threads
             and iterations<=row["reported"]<=iterations+threads-1
             and row["samples"]==row["reported"]-threads==iterations-1
             and opts["target_error"]==0 and opts["deterministic"]==0
             and math.isfinite(row["dps_mean"]) and row["dps_mean"]>0
             and math.isfinite(row["dps_sem"]) and row["dps_sem"]>=0,"SAMPLE_OR_THREAD_SCOPE:"+str(i))
        seeds.add(row["seed"])
        need(all(opts[k]==opts0[k] for k in ("max_time","vary_combat_length","fixed_time","optimal_raid",
             "desired_targets","fight_style","target_error","deterministic","confidence","dbc","rng"))
             and d["sim"]["overrides"]==docs[0]["sim"]["overrides"],"COMBAT_DRIFT:"+str(i))
        need(all(a[k]==base[k] for k in ("name","race","specialization","talents","food","potion","augmentation",
             "temporary_enchant","level","role","position") if k in base)
             and a["flask"]==FLASKS[flask],"ACTOR_OR_FLASK_DRIFT:"+str(i))
        need(set(a["gear"])==set(base["gear"]) and all(a["gear"][k]==base["gear"][k]
             for k in base["gear"] if k!="waist"),"NON_TARGET_GEAR_DRIFT:"+str(i))
        waist=a["gear"]["waist"]; root_waist=base["gear"]["waist"]
        expected=dict(zip(STATS,(75 if craft else 0,0 if craft else 75,75,0)))
        need(waist["ilevel"]==334 and observed_gear(waist)==expected
             and observed_gear(a["gear"]["wrists"])==dict(zip(STATS,(0,57,57,0)))
             and waist["encoded_item"]==root_waist["encoded_item"].replace("crafted_stats=49/36","crafted_stats="+PAIRS[craft])
             and "id=239649," in waist["encoded_item"] and "embellishment=arcanoweave_lining" in waist["encoded_item"]
             and all(waist.get(k)==root_waist.get(k) for k in set(waist)|set(root_waist)
                     if k not in STATS and k!="encoded_item"),"WAIST_PHYSICAL_DRIFT:"+str(i))
        need(row["buffed_rating"]==rating(base)
             and a["collected_data"]["buffed_stats"]==base["collected_data"]["buffed_stats"],
             "BUFFED_STAT_DRIFT:"+str(i))
        if i:
            child=by_name["candidate_%03d"%i]
            need(child["mean"]==row["dps_mean"] and child["mean_stddev"]==row["dps_sem"]
                 and child["iterations"]==iterations,"PARENT_CHILD_ATTRIBUTION:"+str(i))
    comparisons=[]
    baseline=record["rows"][0]
    for row in record["rows"][1:]:
        delta=row["dps_mean"]-baseline["dps_mean"]
        half=1.96*math.hypot(row["dps_sem"],baseline["dps_sem"])
        bound=MARGIN*baseline["dps_mean"]
        comparisons.append({"slot":row["slot"],"delta":delta,"nominal95":[delta-half,delta+half],
             "research_margin_dps":bound,"nominal95_within_margin":abs(delta)+half<=bound,
             "multiple_comparison_adjusted":False})
    record.update(status="PASS_SCOPED_INPUT_AND_OBSERVATION",comparisons=comparisons,
                  reported_iterations=sum(r["reported"] for r in record["rows"]),
                  samples=sum(r["samples"] for r in record["rows"]),
                  artifact_bytes=sum(p.stat().st_size for p in out.iterdir() if p.is_file()))
    save(out.parent/"receipt.json",receipt)
    print("LAB182_WAVE",workers,json.dumps(record),flush=True)
    return record

def main():
    p=argparse.ArgumentParser()
    for key in ("prior","cli","out"):
        p.add_argument("--"+key,type=pathlib.Path,required=True)
    a=p.parse_args(); out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    receipt={"schema":"lab182_183_static_native_v1","status":"STARTED","revision":REV,"build":BUILD,
             "margin_fraction":MARGIN,"native_launch_requests":0,"compile_attempts":0,
             "candidate_ceiling":8,"requested_iteration_ceiling":7680,"waves":[],
             "source_pins":PIN,"product_change":False,"private_inputs":False,
             "peak_memory_measured":False,"physical_recipe_legality_proven":False}
    save(out/"receipt.json",receipt)
    try:
        root,binary,ident,witness=load_root(a.prior.resolve(),a.cli.resolve())
        receipt["binary_identity"]=ident
        receipt["historical_target"]=TARGET
        serial=wave(out/"serial",binary,root,1,1600,receipt)
        parallel=wave(out/"parallel",binary,root,4,320,receipt)
        receipt["status"]="PASS_SCOPED_MIXED_PROFILESET_NOT_PRODUCT_ADMISSION"
        receipt["serial_all_nominal95_within_margin"]=all(c["nominal95_within_margin"] for c in serial["comparisons"])
        receipt["parallel_is_integrity_only"]=True
        save(out/"receipt.json",receipt)
    except Exception as e:
        receipt["status"]="FAIL_OR_BLOCKED"
        receipt["problem"]=str(e)
        save(out/"receipt.json",receipt)
        raise

if __name__=="__main__":
    main()
