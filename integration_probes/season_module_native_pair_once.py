"""One paired real-CLI smoke on reviewed official representative source.

Not a user installed-environment, adaptive optimizer, or effect certification
test. Two real Native calls max; no retries, compile, remote game DB, gear
recollection, or transfer of numeric calibration between profiles.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import pathlib
import re
import subprocess
import sys

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import season_module_inputs as modules
import v063_numeric_injection as numeric


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--definition",required=True)
    p.add_argument("--variant",required=True)
    target=p.add_mutually_exclusive_group(required=True)
    target.add_argument("--image")
    target.add_argument("--simc",type=pathlib.Path)
    p.add_argument("--source-profile",type=pathlib.Path)
    p.add_argument("--out",type=pathlib.Path,required=True)
    a=p.parse_args()
    doc,digest=modules.load(a.definition)
    variant=next(v for v in doc["variants"] if v["id"]==a.variant)
    rev,build=doc["simc_revision"],doc["game_build"]
    # Exact official profile shipped inside the image; authenticate its raw
    # Git blob against the independently reviewed pinned upstream identity.
    prefix=["docker","run","--rm","--network=none"]
    source=variant["source"]
    assert re.fullmatch(r"profiles/[A-Za-z0-9_./-]+\.simc",source["path"])
    if a.image:
        raw=subprocess.check_output(prefix+["--entrypoint","cat",a.image,
            "/app/SimulationCraft/"+source["path"]],timeout=30)
    else:
        assert a.source_profile is not None,"PINNED_SOURCE_PROFILE_REQUIRED"
        raw=a.source_profile.read_bytes()
        a.simc=a.simc.resolve()
    actual=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    assert actual==source["blob_sha"],"OFFICIAL_PROFILE_BLOB_MISMATCH"
    profile=raw.decode("utf8")
    # Strip only the exact observed module assignment. This is the OFF
    # reference, not a new production profile generator.
    for k,v in variant["assignments"].items():
        exact=k+"="+v
        lines=profile.splitlines()
        assert lines.count(exact)==1,"MODULE_SOURCE_ASSIGNMENT_DRIFT"
        profile="\n".join(x for x in lines if x!=exact)+"\n"
    # Test the actual existing numeric profile/identity machinery with a
    # controlled same four gear overrides. They are test inputs, NOT B/T.
    assert not any(line.startswith(("gear_","iterations=","json2=","threads="))
                   for line in profile.splitlines()),"SOURCE_ALREADY_HAS_OVERRIDES"
    profile+="item_db_source=local\niterations=100\nthreads=2\nfight_style=Patchwerk\n"
    profile+="desired_targets=1\nmax_time=300\nfixed_time=1\nvary_combat_length=0\n"
    profile+="".join("gear_"+k+"=700\n" for k in numeric.STATS)
    profile+="json2=/proof/result.json\n"
    ref={"definition_id":a.definition,"definition_sha256":digest,"variant_id":a.variant}
    verified=modules.verify_scope(modules.resolve_choices([ref]),build,rev)
    off=modules.apply_profile(profile,[])
    on=modules.apply_profile(profile,verified)
    assert off==profile
    assert on==off+"".join(k+"="+v+"\n" for k,v in sorted(variant["assignments"].items()))
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    evidence={"status":"STARTED","source_revision":rev,"game_build":build,
              "source_blob":actual,"definition_sha256":digest,"native_attempts":0,
              "cases":{}}
    receipt=out/"receipt.json"
    def save():
        receipt.write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf8")
    save()
    # The image tag is not binary attestation. Record image digest, hash the
    # exact executable and verify the actual JSON2 revision/build.
    if a.image:
        image_info=json.loads(subprocess.check_output(["docker","image","inspect",a.image],timeout=30))[0]
        evidence["image_id"]=image_info["Id"]
        evidence["image_repo_digests"]=image_info["RepoDigests"]
        evidence["binary_sha256"]=subprocess.check_output(prefix+["--entrypoint","sha256sum",
            a.image,"/app/SimulationCraft/simc"],timeout=30,text=True).split()[0]
    else:
        import v193_simc_local_updater as updater
        updater.probe_cli(a.simc,expected_build=build)
        evidence["binary_sha256"]=updater.sha256(a.simc)
        evidence["execution_transport"]="OFFICIAL_WINDOWS_CLI"
    save()
    for name,text in (("off",off),("on",on)):
        d=out/name
        d.mkdir(exist_ok=True)
        if a.simc:
            text=text.replace("json2=/proof/result.json\n", "json2="+str(d/"result.json").replace("\\","/")+"\n")
        (d/"input.simc").write_bytes(text.encode("utf8"))
        evidence["native_attempts"]+=1
        save()
        with (d/"simc.log").open("wb") as log:
            command=(prefix+["-v",str(d)+":/proof",a.image,"/proof/input.simc"] if a.image
                     else [str(a.simc),str(d/"input.simc")])
            result=subprocess.run(command,cwd=None if a.image else a.simc.parent,
                stdout=log,stderr=subprocess.STDOUT,timeout=150)
        assert result.returncode==0,(name,"SIMC_RETURN_CODE",result.returncode)
        report=json.loads((d/"result.json").read_text(encoding="utf8"))
        observed=numeric.from_native(text,report)
        rr=observed["native_revision"]
        assert isinstance(rr,str) and len(rr)>=7 and rev.startswith(rr),"NATIVE_REVISION_MISMATCH"
        # SimC report includes the build in its version fields; preserve raw
        # fields and check actual reported build, not merely the Docker tag.
        metadata={k:v for k,v in report.items() if k!="sim"}
        assert build in json.dumps(metadata) or build in (d/"simc.log").read_text(errors="replace"),"NATIVE_GAME_BUILD_MISMATCH"
        player=report["sim"]["players"][0]
        dps=player["collected_data"]["dps"]
        mean=dps["mean"]
        sem=dps.get("mean_std_dev")
        assert type(mean) in (int,float) and math.isfinite(mean) and mean>0
        assert type(sem) in (int,float) and math.isfinite(sem) and sem>=0
        evidence["cases"][name]={"rating":observed["final_native"],"offset":observed["offset"],
            "stable_profile_sha256":observed["source"]["stable_sha256"],
            "native_revision":rr,"dps":mean,"sem":sem,
            "json2_sha256":hashlib.sha256((d/"result.json").read_bytes()).hexdigest()}
        save()
    assert evidence["cases"]["off"]["rating"]==evidence["cases"]["on"]["rating"],"MODULE_STATIC_RATING_DELTA"
    assert evidence["cases"]["off"]["stable_profile_sha256"]!=evidence["cases"]["on"]["stable_profile_sha256"]
    evidence["status"]="PASS_REAL_OFF_ON_SAME_STATIC_RATING"
    save()
    print("SEASON_MODULE_NATIVE_PAIR",json.dumps(evidence,sort_keys=True))


if __name__=="__main__":
    main()
