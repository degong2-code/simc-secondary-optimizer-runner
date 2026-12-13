"""One-shot actual reusable converter QA, historical artifact pins stay HERE."""
import argparse, hashlib, json, pathlib, urllib.request
import ssfindout_talent_conversion as runtime
from addon_b_talent_conversion_once import PIN,BUILD,TRAIT_BLOB,TRAIT_BYTES,URL,SAMPLE_SHA,CLI_SHA,get_cli
from addon_b_candidate_research import CONVERSION_RECEIPT,read_conversion
REPORT_SHA="4a635e2512c2057137ee0fd0fe8771f101259ce2e4ac3cca1e348c1fc7ae1fcc"

def main():
    p=argparse.ArgumentParser()
    for name in ("sample","prior","report","cli-zip","out","scratch"):
        p.add_argument("--"+name,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    receipt=dict(status="STARTED",wcl_requests=0,compile_attempts=0,native_dps_calls=0,
                 source_sha=PIN,game_build=BUILD,binary_sha256=CLI_SHA,trait_git_blob=TRAIT_BLOB,
                 profile_init_attempts=0,cases=[],production_integration=False)
    c=None
    try:
        raw=a.sample.read_bytes();runtime.need(runtime.digest(raw)==SAMPLE_SHA,"SAMPLE_SHA")
        builds=json.loads(raw)["talent_sample"]["exact_raw_builds"]
        runtime.need(len(builds)==49 and sum(b["count"] for b in builds)==72,"SAMPLE_COUNTS")
        verified=read_conversion(a.prior,builds)
        prior=json.loads((a.prior/"receipt.json").read_bytes())
        report_raw=a.report.read_bytes();runtime.need(runtime.digest(report_raw)==REPORT_SHA,"REPORT_SHA")
        report=json.loads(report_raw)
        selected=report["distinct_specialization_proposal"]["candidates"]
        runtime.need([r["row"] for r in selected]==[1,3,17],"PROPOSAL_SCOPE")
        request=urllib.request.Request(URL,headers={"User-Agent":"SSfindout-AddonB-ReusableQA/1.0"})
        with urllib.request.urlopen(request,timeout=25) as response:
            runtime.need(response.status==200 and response.geturl()==URL,"SOURCE_ENDPOINT")
            trait_raw=response.read(TRAIT_BYTES+1)
        runtime.need(len(trait_raw)==TRAIT_BYTES and runtime.git_blob(trait_raw)==TRAIT_BLOB,"TRAIT_IDENTITY")
        a.scratch.mkdir(parents=True,exist_ok=False);exe=get_cli(a.cli_zip,a.scratch.resolve())
        args=dict(executable=exe,revision=PIN,game_build=BUILD,binary_sha256=CLI_SHA,
                  trait_raw=trait_raw,trait_git_blob=TRAIT_BLOB,cache_path=out/"conversion.sqlite3")
        c=runtime.Converter(**args)
        for candidate in selected:
            n=candidate["row"];pairs=builds[n-1]["talent_pairs"]
            key,identity,_,_,_=c._prepare("mage","fire",pairs)
            runtime.need(runtime.digest(json.dumps(identity["exact_pairs"],separators=(",",":")).encode())==candidate["id"],
                         "SELECTED_BUILD_IDENTITY")
            if candidate["id"] in verified:
                old=next(x for x in prior["cases"] if x["row"]==n)
                # Bind exact previous receipt to current runtime identity.
                old_identity=dict(schema=runtime.SCHEMA,source_sha=prior["source_sha"],
                    game_build=prior["game_build"],binary_sha256=prior["binary_sha256"],
                    trait_git_blob=prior["trait_git_blob"],character_class="mage",spec="fire",
                    class_id=8,spec_id=63,dummy_race="human",
                    exact_pairs=runtime.normalized_pairs(old["observed_pairs"]))
                result=c.import_evidence("mage","fire",pairs,manual_dir=a.prior/f"row{n}"/"manual",
                     replay_dir=a.prior/f"row{n}"/"replay",prior_identity=old_identity,prior_proof=old,
                     receipt_sha256=CONVERSION_RECEIPT)
                runtime.need(result["talents"]==verified[candidate["id"]]["talents"],"REUSED_HASH_DRIFT")
            else:
                result=c.convert("mage","fire",pairs,evidence_dir=out/f"row{n}")
            receipt["cases"].append(dict(row=n,key=key,origin=result["origin"],talents=result["talents"],
                pairs=len(identity["exact_pairs"]),rank_sum=sum(r for e,r in identity["exact_pairs"])))
        runtime.need(c.counters["imported"]==2 and c.counters["profile_init_attempts"]==2 and
                     c.counters["build_smokes"]==1,"INITIAL_COST")
        receipt.update(c.counters)
        # New converter (new DB connection and independent binary hash check):
        # same identities must reuse all three without CLI initialization/smoke.
        reopened=runtime.Converter(**args)
        for rec in receipt["cases"]:
            result=reopened.convert("mage","fire",builds[rec["row"]-1]["talent_pairs"][::-1])
            runtime.need(result["key"]==rec["key"] and result["talents"]==rec["talents"],"PERSISTENT_CACHE_DRIFT")
        runtime.need(reopened.counters["cache_hits"]==3 and reopened.counters["profile_init_attempts"]==0
                     and reopened.counters["build_smokes"]==0,"REOPEN_CACHE_COST")
        runtime.need(len({rec["talents"] for rec in receipt["cases"]})==3,"DISTINCT_HASH_COLLAPSE")
        receipt["reopen_counters"]=reopened.counters
        receipt["status"]="PASS_REUSABLE_EXACT_CONVERSION_CACHE"
    except Exception as exc:
        receipt["status"]="BLOCKED";receipt["problem"]=repr(exc)[:2000];raise
    finally:
        if c:receipt.update(c.counters)
        runtime.write_json(out/"receipt.json",receipt)
        print("ADDON_B_REUSABLE_CONVERSION "+json.dumps(receipt,sort_keys=True),flush=True)
if __name__=="__main__":main()
