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
import sys
import urllib.request

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import season_module_inputs as modules
import v193_simc_local_updater as updater

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=pathlib.Path,required=True)
    p.add_argument("--definition",required=True)
    p.add_argument("--variant",required=True)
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
    # Use existing source proof and existing bounded safe extractor.
    proof=updater.generated_source_build(rev)
    r["source_header_build"]=proof
    assert proof==build or (isinstance(proof,dict) and proof.get("source_build")==build),"SOURCE_BUILD_MISMATCH"
    archive=d/"official.7z"
    result=updater.fetch_archive(candidate["url"],archive)
    r["archive_sha256"]=result["sha256"]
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
