"""Read-only historical observed evidence rebind for exact identical trait records.

Research-only: no WCL acquisition, binary, Native or production source mutation.
A mapped build is NOT the game build of the original WCL observations.
"""
import argparse,copy,json,pathlib,re,urllib.request
from ssfindout_addon_b_evidence import validate
from ssfindout_talent_conversion import digest,git_blob,canonical,need,source_metadata
from v193_simc_local_updater import SOURCE_BASE

OLD="8a1213ee4484879044d5f045170de770d44aef7c"
NEW="801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
OLD_BUILD="12.1.7.71401"
NEW_BUILD="12.1.7.71423"
OLD_BLOB="acbfd685bc82b0ac79079de9b778ed4cbbec0b37"
NEW_BLOB="87a07a7d229bdee230f8646f49dbf8421c1f1bf8"
EVIDENCE_SHA="4c4169086e5b4af30b9c8ef1e3f3699c7f1f8589da3eeafca093c7a169da381b"

def live_rows(raw,build):
    lines=raw.splitlines()
    need(len(lines)>3 and lines[0]==b"// Player trait definitions, wow build "+build.encode(),
         "REBIND_SOURCE_BUILD")
    match=re.fullmatch(rb"static constexpr std::array<trait_data_t, (\d+)> __trait_data_data \{ \{",lines[1])
    need(match is not None,"REBIND_ARRAY_DECLARATION")
    n=int(match[1]);need(0<n<=20000 and len(lines)>n+2 and lines[n+2]==b"} };","REBIND_ARRAY_LENGTH")
    rows=lines[2:n+2]
    need(len(rows)==n and all(r.lstrip().startswith(b"{") for r in rows),"REBIND_ARRAY_RECORD")
    return rows

def fetch(revision,blob,*,transport=urllib.request.urlopen):
    url=SOURCE_BASE+revision+"/engine/dbc/generated/trait_data.inc"
    req=urllib.request.Request(url,headers={"User-Agent":"SSfindout-Observed-Rebind/1.0"})
    with transport(req,timeout=25) as r:
        need(r.status==200 and r.geturl()==url,"REBIND_SOURCE_ENDPOINT")
        raw=r.read(4_000_001)
    need(0<len(raw)<=4_000_000 and git_blob(raw)==blob,"REBIND_SOURCE_BLOB")
    return raw

def rebind(document,old_raw,new_raw,*,old_revision=OLD,new_revision=NEW,
           old_build=OLD_BUILD,new_build=NEW_BUILD):
    original,groups=validate(document)
    need(original["mapped_game_build"]==old_build and original["source_revision"]==old_revision,
         "REBIND_OLD_SCOPE")
    rows=live_rows(old_raw,old_build)
    need(rows==live_rows(new_raw,new_build),"REBIND_LIVE_RECORDS_DIFFER")
    result=copy.deepcopy(original)
    # The source claim, exact observations, hold and group counts NEVER change.
    result["mapped_game_build"]=new_build;result["source_revision"]=new_revision
    rebound,rebound_groups=validate(result)
    need(groups==rebound_groups and original["source"]==rebound["source"] and
         original["builds"]==rebound["builds"] and original["proposals"]==rebound["proposals"],
         "REBIND_OBSERVATION_DRIFT")
    return rebound,dict(live_records=len(rows),live_record_sha256=digest(b"\n".join(rows)),
                         original_observation_source=original["source"],
                         observed_game_build_verified=False,groups_unchanged=True,
                         original_mapped_game_build=old_build,original_source_revision=old_revision,
                         new_mapped_game_build=new_build,new_source_revision=new_revision)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--evidence",type=pathlib.Path,required=True)
    p.add_argument("--out",type=pathlib.Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    raw=a.evidence.read_bytes()
    need(digest(raw)==EVIDENCE_SHA,"REBIND_PRIOR_EVIDENCE_SHA")
    old=fetch(OLD,OLD_BLOB);new=fetch(NEW,NEW_BLOB)
    doc,proof=rebind(json.loads(raw),old,new)
    need(proof["live_records"]==3437 and len(doc["builds"])==49 and doc["observations"]==72,"REBIND_ACTUAL_SCOPE")
    # Same exact semantic metadata for all class entries; source_metadata is
    # the actual conversion module, not a second handwritten trait parser.
    a_index=source_metadata(old,build=OLD_BUILD,trait_blob=OLD_BLOB,class_id=8)
    b_index=source_metadata(new,build=NEW_BUILD,trait_blob=NEW_BLOB,class_id=8)
    need(a_index==b_index,"REBIND_RUNTIME_METADATA_DIFFERS")
    out=(json.dumps(doc,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    (a.out/"ADDON_B_FIRE_OBSERVED_EVIDENCE_MAPPED_71423_20261213.json").write_bytes(out)
    # Store exact pinned new source bytes for later actual conversion; retain
    # the old source Git identity and original source/evidence digests.
    (a.out/"trait_data.inc").write_bytes(new)
    receipt=dict(status="PASS_HISTORICAL_OBSERVATIONS_REBOUND_IDENTICAL_LIVE_TRAITS",
        **proof,old_trait_blob=OLD_BLOB,new_trait_blob=NEW_BLOB,
        prior_evidence_sha256=EVIDENCE_SHA,rebound_evidence_sha256=digest(out),
        rebound_evidence_bytes=len(out),full_builds=49,observations=72,
        runtime_class_entries=len(a_index),native_dps_calls=0,profile_init_attempts=0,
        wcl_requests=0,compile_attempts=0,new_binary_verified=False)
    (a.out/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n",encoding="utf8")
    print("B_REBIND",json.dumps(receipt,sort_keys=True),flush=True)

if __name__=="__main__":main()
