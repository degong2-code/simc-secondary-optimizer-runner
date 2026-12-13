"""One read-only current Live/official availability observation after B mismatch.
Never install, compile, fetch a binary, alter environment or run SimC.
"""
import argparse,json,pathlib,re
import v193_simc_local_updater as updater
import v660_simc_one_click_provision as provision
from v289_retail_live_build_source import discover
import v229_simc_only_source_seed as seed
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=pathlib.Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    record=dict(status="STARTED",compile_attempts=0,binary_downloads=0,native_dps_calls=0)
    try:
        manager=updater.SimCManager(a.out/"unused-managed")
        # Use the actual normal product discovery, not an injected source.
        result=manager.check_for_retail_compatibility()
        compatibility=result["retail_compatibility"]
        record["official"]={k:result.get(k) for k in
          ("candidate","direct_install_available","official_index_problem","github_alternative")}
        record["compatibility"]=compatibility
        build=compatibility.get("kr_game_build")
        if build and not result.get("direct_install_available"):
            try:
                choices=provision.published_candidates(build)
                record["matching_project_cache_candidates"]=choices
            except Exception as exc:
                record["project_cache_problem"]=type(exc).__name__
        if result.get("direct_install_available"):
            record["status"]="MATCHING_OFFICIAL_OFFER_NOT_INSTALLED"
        elif record.get("matching_project_cache_candidates"):
            record["status"]="MATCHING_PROJECT_OFFER_NOT_INSTALLED"
        elif compatibility.get("source_only_candidate"):
            record["status"]="MATCHING_OFFICIAL_SOURCE_ONLY"
        else:
            record["status"]="NO_VERIFIED_MATCHING_BINARY_OFFER"
    except Exception as exc:
        record["status"]="BLOCKED"
        record["problem_type"]=type(exc).__name__
        reason=str(exc)
        record["problem"]=reason if re.fullmatch(r"[A-Z][A-Z0-9_]{2,150}",reason) else "DISCOVERY_FAILED"
    finally:
        (a.out/"receipt.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n",encoding="utf8")
        print("B_LIVE_COMPATIBILITY",json.dumps(record,sort_keys=True),flush=True)
if __name__=="__main__":main()
