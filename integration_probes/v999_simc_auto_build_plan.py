"""Read-only repository-side planner. Never installs or compiles on a user PC."""
from __future__ import annotations
import json
import pathlib
import sys
import tempfile

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v289_retail_live_build_source as retail
import v193_simc_local_updater as updater
import v660_simc_one_click_provision as provision


def plan(manager, *, live_loader=retail.discover, release_loader=None,
         source_loader=None, head_loader=updater.official_source_head_revision):
    live=live_loader(region="KR")
    build=provision._match_live(live)
    result=manager.check_for_retail_compatibility(
        live_loader=lambda region:live,source_loader=source_loader,head_loader=head_loader)
    comp=result["retail_compatibility"]
    if comp["status"]=="SOURCE_BUILD_MATCHED_BINARY_UNVERIFIED" and result.get("candidate"):
        return {"status":"OFFICIAL_CANDIDATE_AVAILABLE","game_build":build}
    # Read errors propagate. A failed API lookup is not a cache miss.
    for item in provision.published_candidates(build,release_loader=release_loader):
        proof=manager._candidate_source_proof(item["source_sha"],build,source_loader=source_loader)
        if proof["source_build"]==build and proof["source_headers_checked"]==3:
            return {"status":"PUBLIC_CACHE_AVAILABLE","game_build":build,
                    "source_sha":item["source_sha"]}
    source=comp.get("source_only_candidate") or {}
    if (source.get("source_build")==build and source.get("source_headers_checked")==3
        and updater.re.fullmatch(r"[a-f0-9]{40}",str(source.get("revision_full","")))):
        return {"status":"BUILD_REQUIRED","game_build":build,"source_sha":source["revision_full"]}
    return {"status":"MATCHING_SOURCE_NOT_VERIFIED","game_build":build}


def main():
    with tempfile.TemporaryDirectory() as tmp:
        doc=plan(updater.SimCManager(tmp,platform="win32"))
    print(json.dumps(doc))
    if len(sys.argv)>1:
        # Closed, typed output for Actions; no executable source or credentials.
        with open(sys.argv[1],"a",encoding="utf8") as out:
            for key in ("status","game_build","source_sha"):
                out.write(key+"="+doc.get(key,"")+"\n")


if __name__=="__main__":
    main()
