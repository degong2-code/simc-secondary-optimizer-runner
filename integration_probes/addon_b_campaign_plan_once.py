"""Verify the three actual retained candidate codes enter the B-only plan, no init/DPS."""
import argparse, json, pathlib, sqlite3, urllib.request
from contextlib import closing
import ssfindout_talent_conversion as converter
import ssfindout_addon_b as b
import v106_user_session_controller as core
from addon_b_talent_conversion_once import PIN,BUILD,TRAIT_BLOB,TRAIT_BYTES,URL,SAMPLE_SHA,CLI_SHA,get_cli
RECEIPT_SHA="13b71950255274b769f73531ab5650f8738be32516e3943ee21baf7981ca3554"

def main():
    p=argparse.ArgumentParser()
    for name in ("sample","prior","cli-zip","out","scratch"):
        p.add_argument("--"+name,type=pathlib.Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    need=converter.need
    need(converter.file_sha(a.prior/"receipt.json")==RECEIPT_SHA,"PRIOR_RECEIPT_SHA")
    prior=json.loads((a.prior/"receipt.json").read_bytes())
    need(prior["status"]=="PASS_REUSABLE_EXACT_CONVERSION_CACHE" and
         prior["source_sha"]==PIN and prior["binary_sha256"]==CLI_SHA and prior["game_build"]==BUILD,
         "PRIOR_CONVERSION_IDENTITY")
    need(converter.file_sha(a.sample)==SAMPLE_SHA,"SAMPLE_SHA")
    builds=json.loads(a.sample.read_bytes())["talent_sample"]["exact_raw_builds"]
    with urllib.request.urlopen(URL,timeout=25) as response:
        need(response.status==200 and response.geturl()==URL,"TRAIT_ENDPOINT")
        raw=response.read(TRAIT_BYTES+1)
    need(len(raw)==TRAIT_BYTES and converter.git_blob(raw)==TRAIT_BLOB,"TRAIT_SHA")
    a.scratch.mkdir(parents=True,exist_ok=False)
    exe=get_cli(a.cli_zip,a.scratch.resolve())
    # Copy the retained database to a disposable location; historical bytes unchanged.
    import shutil
    cache=a.scratch/"conversion.sqlite3";shutil.copyfile(a.prior/"conversion.sqlite3",cache)
    c=converter.Converter(executable=exe,revision=PIN,game_build=BUILD,binary_sha256=CLI_SHA,
                         trait_raw=raw,trait_git_blob=TRAIT_BLOB,cache_path=cache)
    rows=[1,3,17]
    need([v["row"] for v in prior["cases"]]==rows,"PROPOSAL_ROWS")
    selected=[builds[i-1]["talent_pairs"] for i in rows]
    # Illustrative request only. No installed source manifest or gear admission claimed.
    request=dict(controls=core.standard_controls(("mage","fire")),binary=str(exe),revision=PIN,
                 installed_season_game_build=BUILD,installed_manifest_sha256="b"*64,
                 max_native_calls=64,continuous=True)
    request["controls"].update(embellishments=[],final_T=3200,targets=3,power_infusion=True)
    need(b.create_campaign(out/"campaign",request,selected,converter=c)==3,"B_PLAN_COUNT")
    plans=b.read_plan(out/"campaign")
    for row,expected in zip(plans,prior["cases"]):
        need(row["state"]=="PENDING" and row["plan"]["conversion_key"]==expected["key"]
             and row["plan"]["controls"]["talents"]==expected["talents"],"ACTUAL_CACHE_PLAN_DRIFT")
    need(c.counters["cache_hits"]==3 and c.counters["profile_init_attempts"]==0
         and c.counters["build_smokes"]==0,"PLANNING_COST")
    # No delivery of CI absolute paths or fictional environment SHA as a runnable plan.
    receipt=dict(status="PASS_ACTUAL_CACHED_CODES_B_PLAN",rows=rows,
                 keys=[v["key"] for v in prior["cases"]],states=[p["state"] for p in plans],
                 cache=c.counters,prepare_calls=0,launch_calls=0,native_dps_calls=0,
                 wcl_requests=0,illustrative_request_only=True,production_integration=False)
    converter.write_json(out/"receipt.json",receipt)
    print("ADDON_B_ACTUAL_PLAN "+json.dumps(receipt,sort_keys=True),flush=True)
if __name__=="__main__":main()
