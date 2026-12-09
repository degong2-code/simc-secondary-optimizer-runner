"""Locate the reviewed revision in the official Windows nightly distribution.

Metadata only until one exact match is established. At most one download.
No compile or substitute latest. Explicit development test, not a product
installer; the existing validated archive extraction and CLI probe are reused.
"""
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import urllib.request

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import season_module_inputs as modules
import v193_simc_local_updater as updater

def github_archive(d, rev, date_range, receipt):
    """Use public official workflow evidence; no archive guess or broad downloads."""
    publisher="simulationcraft/simc-publish"
    def gh(*args):
        return subprocess.check_output(["gh",*args],stderr=subprocess.PIPE,timeout=35)
    runs=json.loads(gh("api","-X","GET",f"repos/{publisher}/actions/runs",
                       "-f","per_page=6","-f","created="+date_range))
    selected=[]
    for run in runs.get("workflow_runs",[])[:6]:
        if run.get("name")!="Nightly":
            continue
        rid=run["id"]
        artifacts=json.loads(gh("api",f"repos/{publisher}/actions/runs/{rid}/artifacts"))
        if not any(x.get("name")=="simc-nightly-win64-midnight" and
                   not x.get("expired") for x in artifacts.get("artifacts",[])):
            continue
        jobs=json.loads(gh("api",f"repos/{publisher}/actions/runs/{rid}/jobs"))
        for job in jobs.get("jobs",[]):
            name=job.get("name","").lower()
            if "windows nightly" not in name or "x64" not in name or "midnight" not in name:
                continue
            if job.get("conclusion")!="success":
                continue
            # Official checkout log must identify the full pinned source commit.
            # A short version label or same game build is insufficient.
            try:
                log=gh("run","view","--repo",publisher,"--job",str(job["id"]),"--log")
            except subprocess.CalledProcessError:
                receipt.setdefault("unavailable_job_logs",[]).append(job["id"])
                continue
            if re.search(rb"(?<![a-f0-9])"+rev.encode()+rb"(?![a-f0-9])",log):
                selected.append(rid)
    receipt["exact_checkout_run_ids"]=sorted(set(selected))
    if len(set(selected))!=1:
        return None
    rid=selected[0]
    target=d/"official-artifact"
    subprocess.run(["gh","run","download",str(rid),"--repo",publisher,
                    "--name","simc-nightly-win64-midnight","--dir",str(target)],
                   check=True,timeout=180,capture_output=True)
    files=[p for p in target.rglob("*.7z") if updater.nightly_identity(p.name)
           and rev.startswith(updater.nightly_identity(p.name)["revision_short"])]
    if len(files)!=1:
        return None
    archive=files[0]
    assert archive.is_file() and not archive.is_symlink()
    assert 100000 < archive.stat().st_size <= updater.MAX_ARCHIVE
    receipt["github_run_id"]=rid
    receipt["archive_sha256"]=updater.sha256(archive)
    return archive


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=pathlib.Path,required=True)
    p.add_argument("--definition",required=True)
    p.add_argument("--variant",required=True)
    p.add_argument("--github-date-range")
    a=p.parse_args()
    d=a.out.resolve()
    d.mkdir(parents=True,exist_ok=True)
    r={"status":"WINDOWS_EXACT_ARCHIVE_UNAVAILABLE","native_attempts":0}
    def save():
        (d/"receipt.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf8")
        print("WINDOWS_NATIVE_ACQUISITION",json.dumps(r))
    doc,_=modules.load(a.definition)
    rev,build=doc["simc_revision"],doc["game_build"]
    r.update(source_revision=rev,game_build=build)
    if a.github_date_range:
        r["transport"]="OFFICIAL_GITHUB_ACTIONS_ARTIFACT"
        try:
            archive=github_archive(d,rev,a.github_date_range,r)
        except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
            r["status"]="WINDOWS_GITHUB_ARTIFACT_UNAVAILABLE"
            r["problem"]=type(exc).__name__
            save()
            return
        if archive is None:
            r["status"]="WINDOWS_GITHUB_EXACT_ARTIFACT_UNCONFIRMED"
            save()
            return
    else:
        try:
            choices=updater.candidate_urls(updater.fetch_index())
            r["official_index_count"]=len(choices)
            matching=[x for x in choices if rev.startswith(x["revision_short"])]
            r["matching_archives"]=[x["filename"] for x in matching]
        except (OSError,ValueError) as exc:
            r["status"]="WINDOWS_OFFICIAL_INDEX_UNAVAILABLE"
            r["problem"]=updater.index_error_code(exc)
            save()
            return
        if len(matching)!=1:
            save()
            return
        candidate=matching[0]
        archive=d/"official.7z"
        result=updater.fetch_archive(candidate["url"],archive)
        r["archive_sha256"]=result["sha256"]
    # Exact source headers and existing bounded safe extractor, no compile.
    proof=updater.generated_source_build(rev)
    r["source_header_build"]=proof
    assert proof["source_build"]==build and proof["source_revision"]==rev,"SOURCE_BUILD_MISMATCH"
    extracted=d/"extracted"
    extracted.mkdir()
    exe=updater.extract_safe(archive,extracted,updater.find_sevenzip())
    r["archive_extract_result"]=str(exe)
    exes=list(extracted.rglob("simc.exe"))
    assert len(exes)==1,"EXACT_WINDOWS_CLI_REQUIRED"
    updater.probe_cli(exes[0],expected_build=build)
    r["binary_sha256"]=updater.sha256(exes[0])
    variant=next(v for v in doc["variants"] if v["id"]==a.variant)
    source=variant["source"]
    url=updater.SOURCE_BASE+rev+"/"+source["path"]
    with urllib.request.urlopen(url,timeout=20) as res:
        assert res.status==200 and res.geturl()==url
        raw=res.read(1024*1024+1)
    assert len(raw)<=1024*1024
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==source["blob_sha"]
    path=d/"source.simc"
    path.write_bytes(raw)
    (d/"binary_path.txt").write_text(str(exes[0]),encoding="utf8")
    r["status"]="WINDOWS_EXACT_ARCHIVE_ACQUIRED"
    save()

if __name__=="__main__":
    main()
