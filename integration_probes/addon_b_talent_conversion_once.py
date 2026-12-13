"""Exact retained-sample / CLI profile-init QA, no DPS or hash encoder."""
from __future__ import annotations
import argparse, hashlib, json, pathlib, re, shutil, subprocess, urllib.request, zipfile
from addon_b_talent_sample_analysis import PIN, BUILD, TRAIT_BLOB, TRAIT_BYTES, URL, parse_traits, git_blob

SAMPLE_SHA="b62c88644691c72665f0015a5fb6950acfd25432762ca2b86e08be601d5bb068"
CLI_ZIP_SHA="606f3d5bfb1a73bd3073b07a51581f769fa26ab2e7ae8120e43071270f74edce"
CLI_SHA="c3f0294e5d6770a97fce046405b359b8a35dd367125e2de87faa9ce0277c8923"
ARCHIVE="simc-1210.01.8a1213e-win64.7z"
ARCHIVE_SHA="e36fb91be9ef03fa67bd55c53a182ea4f2a49a20f13988d8c8e4dd974ca685c8"
ROWS={1:"20c0bc23d1716f64973c3f19498456ff6dbceba08e9ecce998a6143b1aca34a5",
      3:"a7e97eb720dc0322ad8f81c7a4ede84e0967de3261f28ffdb99ac2c8e4498ef7",
      8:"90c74546f39724a1c96411235b4feba00d7b3942ad71b8d2695394b5dc7b08d3"}
from ssfindout_talent_conversion import (
    need, digest, file_sha, write_json, HASH, TREE_KEYS,
    source_metadata as _source_metadata, project as _project,
    observed_trace, profile, run_init, read_init,
)

def source_metadata(raw):
    need(len(raw)==TRAIT_BYTES and git_blob(raw)==TRAIT_BLOB,"TRAIT_SOURCE_SHA_MISMATCH")
    return _source_metadata(raw,build=BUILD,trait_blob=TRAIT_BLOB,class_id=8)

def project(pairs,index):
    return _project(pairs,index,spec_id=63)

# Exact preserved manual bytes reused in failed validation run 49065909482 / artifact16656205646.
# Its first SimC process returned 0 and saved the profile; only Python
# decoding failed. Reuse the sealed files instead of repeating that process.
PRIOR_FILES={
    "input.simc":"65bc42e8e3204c7392d2ebaefea7ad2a0c34b18f3684f1958f5f3e2b3abdf143",
    "generated.simc":"4efa4f0df1eb0357bc6253dfdbda1cfea255081ce51477e8b2ba6340690aea5a",
    "stdout.log":"f8f63efcd89e29298a1013faf5c6766faec8f8bbc137ee6524325a83e19bf428",
    "stderr.log":"7b820924f264f319ee5b68ac3e46e32c8a39a42e486c08e5fdb6e89d006f0cb8",
}
PRIOR_RECEIPT="91d2d58bc41f891ca6c5c3945f5dc18ab14eaa05f3b15191369940b9ac65d5a2"

def reuse_first(prior,out,p,index,receipt):
    need(file_sha(prior/"receipt.json")==PRIOR_RECEIPT,"PRIOR_RECEIPT_MISMATCH")
    previous=json.loads((prior/"receipt.json").read_bytes())
    need(previous["source_sha"]==PIN and previous["binary_sha256"]==CLI_SHA and
         previous["sample_json_sha256"]==SAMPLE_SHA and previous["profile_init_attempts"]==1 and previous["reused_profile_initializations"]==1 and
         previous["cases"][0]["pairs_sha256"]==ROWS[1],"PRIOR_IDENTITY_MISMATCH")
    src=prior/"row1"/"manual"
    for name,sha in PRIOR_FILES.items(): need(file_sha(src/name)==sha,"PRIOR_FILE_MISMATCH "+name)
    out.mkdir()
    for name in PRIOR_FILES: shutil.copyfile(src/name,out/name)
    code,proof=read_init(out,p,index)
    receipt["reused_profile_initializations"]+=1
    # Preserve original read-only re-import evidence separately; its hash
    # was merely retained, not regenerated, so do not reuse as regen proof.
    legacy=out.parent/"legacy_replay";legacy.mkdir()
    legacy_files={
        "input.simc":"8d7854b32f2bdc996e14f9832f12adb948281dbdd2886bcd0099734c40eaba72",
        "generated.simc":"9581c483dd3d2657bfb743f43ff2bb3e3cddbca5de7cb8715cde60dcc3b76672",
        "stdout.log":"75bd5d4f214cf9a99dc8b70f469270155498bb4ec985703e7f08a9db91730752",
        "stderr.log":"7b820924f264f319ee5b68ac3e46e32c8a39a42e486c08e5fdb6e89d006f0cb8",
    }
    for name,sha in legacy_files.items():
        source=prior/"row1"/"replay"/name
        need(file_sha(source)==sha,"PRIOR_LEGACY_REPLAY_FILE_MISMATCH "+name)
        shutil.copyfile(source,legacy/name)
    need((legacy/"input.simc").read_text(encoding="utf-8")==profile(p,code,regenerate=False),
         "PRIOR_LEGACY_REPLAY_INPUT_CHANGED")
    need(HASH.findall((legacy/"generated.simc").read_text(encoding="utf-8-sig"))==[code],
         "PRIOR_LEGACY_REPLAY_HASH_MISMATCH")
    receipt["retained_prior_readonly_reimports"]=1
    return code,proof

def get_cli(zip_path,scratch):
    need(file_sha(zip_path)==CLI_ZIP_SHA,"CLI_ZIP_SHA_MISMATCH")
    with zipfile.ZipFile(zip_path) as z:
        need(set(z.namelist())=={ARCHIVE,"build_receipt.json","source_proof.json","display_build.txt"},"CLI_ZIP_MEMBERS")
        r=json.loads(z.read("build_receipt.json"))
        need(r["source_sha"]==PIN and r["observed_game_build"]==BUILD and r["cli_sha256"]==CLI_SHA,"CLI_RECEIPT_MISMATCH")
        raw=z.read(ARCHIVE)
    need(digest(raw)==ARCHIVE_SHA,"CLI_ARCHIVE_SHA_MISMATCH")
    archive=scratch/ARCHIVE;archive.write_bytes(raw)
    seven=shutil.which("7z") or r"C:\Program Files\7-Zip\7z.exe"
    subprocess.run([seven,"x","-y",str(archive),"-o"+str(scratch)],check=True,timeout=60,capture_output=True)
    exe=(scratch/"simc.exe").resolve()
    need(file_sha(exe)==CLI_SHA,"EXTRACTED_CLI_SHA_MISMATCH")
    return exe

def main():
    p=argparse.ArgumentParser()
    for k in ("sample","cli-zip","out","scratch"): p.add_argument("--"+k,type=pathlib.Path,required=True)
    p.add_argument("--prior",type=pathlib.Path)
    a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    scratch=a.scratch.resolve();scratch.mkdir(parents=True,exist_ok=False)
    receipt=dict(status="STARTED",source_sha=PIN,game_build=BUILD,sample_json_sha256=SAMPLE_SHA,
                 cli_zip_sha256=CLI_ZIP_SHA,binary_sha256=CLI_SHA,trait_git_blob=TRAIT_BLOB,
                 profile_init_attempts=0,reused_profile_initializations=0,compile_attempts=0,wcl_requests=0,native_dps_calls=0,
                 cases=[],representative_selection_verified=False,production_changed=False)
    try:
        raw=a.sample.read_bytes();need(digest(raw)==SAMPLE_SHA,"SAMPLE_SHA_MISMATCH")
        builds=json.loads(raw)["talent_sample"]["exact_raw_builds"]
        need(len(builds)==49 and sum(b["count"] for b in builds)==72,"SAMPLE_COUNTS")
        req=urllib.request.Request(URL,headers={"User-Agent":"SSfindout-AddonB-ConversionQA/1.0"})
        with urllib.request.urlopen(req,timeout=25) as res:
            need(res.status==200 and res.geturl()==URL,"TRAIT_SOURCE_ENDPOINT")
            index=source_metadata(res.read(TRAIT_BYTES+1))
        projections={}
        for number,expected in ROWS.items():
            pairs=builds[number-1]["talent_pairs"]
            need(digest(json.dumps(pairs,separators=(",",":")).encode())==expected,"ROW_SHA_MISMATCH")
            projections[number]=project(pairs,index)
        exe=get_cli(a.cli_zip,scratch)
        smoke=subprocess.run([str(exe),"display_build=3"],cwd=scratch,capture_output=True,check=True,timeout=20)
        output=smoke.stdout+smoke.stderr;(out/"display_build.txt").write_bytes(output)
        need(BUILD.encode() in output and PIN[:7].encode() in output,"CLI_BUILD_OUTPUT")
        for number,projection in projections.items():
            case=out/f"row{number}";case.mkdir()
            rec=dict(row=number,count=builds[number-1]["count"],pairs_sha256=ROWS[number],
                     status="STARTED",selected_hero=projection["hero"],observed_pairs=sorted(projection["observed"].items()))
            receipt["cases"].append(rec);write_json(out/"receipt.json",receipt)
            if number==1 and a.prior:
                code,manual=reuse_first(a.prior,case/"manual",projection,index,receipt)
            else:
                code,manual=run_init(exe,case/"manual",projection,index,receipt)
            _,replay=run_init(exe,case/"replay",projection,index,receipt,code=code)
            need(manual["effective_pairs"]==replay["effective_pairs"],"REPLAY_ACTIVE_TRAITS_DIFF")
            rec.update(status="PASS",talents=code,manual=manual,replay=replay)
            write_json(out/"receipt.json",receipt)
        need(len({c["talents"] for c in receipt["cases"]})==len(ROWS),"DISTINCT_OBSERVED_BUILDS_COLLAPSED")
        receipt["status"]="PASS_EXACT_SAMPLE_PROFILE_INIT_ROUNDTRIP"
    except Exception as exc:
        receipt["status"]="BLOCKED";receipt["problem"]=repr(exc)[:2000];raise
    finally:
        write_json(out/"receipt.json",receipt)
        print("ADDON_B_CONVERSION_RECEIPT",json.dumps({k:v for k,v in receipt.items() if k!="cases"}),flush=True)

if __name__=="__main__": main()
