"""Addon B observed-build grouping and two transparent candidate proposals.
Research only: no DPS equivalence, automatic admission, WCL call, or fixed distance
threshold. All full observed builds survive; group membership is descriptive.
"""
from __future__ import annotations
import argparse
import collections
import hashlib
import json
import pathlib
import urllib.request

from addon_b_talent_conversion_once import (
    PIN, BUILD, TRAIT_BLOB, TRAIT_BYTES, URL, SAMPLE_SHA, CLI_SHA,
    source_metadata, project, need, write_json, file_sha,
)

# One specific previously observed incomplete sample; never a universal point cap.
HELD={"d25e460233448479294f2d441b1865cb09746dd1f32da8df242370b232bb91b7":
      "OBSERVED_81_RANK_CAUSE_UNRESOLVED"}
CONVERSION_RECEIPT="caf2167414646207794eef1f968f37eb13adbe96470b1b9bf2f0491200753935"
from ssfindout_observed_groups import AXES,signature,sig_sha,delta,distance,report_groups,analyze

def read_conversion(root,builds):
    need(file_sha(root/"receipt.json")==CONVERSION_RECEIPT,"CONVERSION_RECEIPT_SHA")
    doc=json.loads((root/"receipt.json").read_bytes())
    need(doc["status"]=="PASS_EXACT_SAMPLE_PROFILE_INIT_ROUNDTRIP" and doc["source_sha"]==PIN
         and doc["game_build"]==BUILD and doc["binary_sha256"]==CLI_SHA
         and doc["sample_json_sha256"]==SAMPLE_SHA and doc["trait_git_blob"]==TRAIT_BLOB,"CONVERSION_IDENTITY")
    out={}
    for c in doc["cases"]:
        pairs=builds[c["row"]-1]["talent_pairs"];sid=sig_sha(signature(pairs))
        need(c["status"]=="PASS" and c["pairs_sha256"]==sid,"CONVERSION_PAIR_BINDING")
        for phase in ("manual","replay"):
            proof=c[phase];directory=root/f"row{c['row']}"/phase
            need(signature(proof["effective_pairs"])==signature(pairs)
                 and proof["talents"]==c["talents"],"CONVERSION_PROOF_BINDING")
            for name,key in (("input.simc","input_sha256"),("generated.simc","generated_sha256"),
                             ("stdout.log","stdout_sha256"),("stderr.log","stderr_sha256")):
                need(file_sha(directory/name)==proof[key],"CONVERSION_RAW_SHA")
        need(c["replay"]["native_hash_regenerated"] is True,"CONVERSION_REGEN_PROOF")
        out[sid]=dict(talents=c["talents"],source_sha=PIN,game_build=BUILD,binary_sha256=CLI_SHA,
                      exact_build_sha256=sid,receipt_sha256=CONVERSION_RECEIPT)
    return out

def main():
    ap=argparse.ArgumentParser()
    for name in ("sample","conversion","out"): ap.add_argument("--"+name,type=pathlib.Path,required=True)
    a=ap.parse_args()
    raw=a.sample.read_bytes();need(hashlib.sha256(raw).hexdigest()==SAMPLE_SHA,"SAMPLE_SHA")
    original=json.loads(raw);builds=original["talent_sample"]["exact_raw_builds"]
    need(len(builds)==49 and sum(b["count"] for b in builds)==72,"SAMPLE_COUNTS")
    converted=read_conversion(a.conversion,builds)
    req=urllib.request.Request(URL,headers={"User-Agent":"SSfindout-AddonB-GroupingQA/1.0"})
    with urllib.request.urlopen(req,timeout=25) as response:
        need(response.status==200 and response.geturl()==URL,"TRAIT_ENDPOINT")
        index=source_metadata(response.read(TRAIT_BYTES+1))
    report=analyze(builds,index,held=HELD,converted=converted)
    report.update(schema="addon_b_observed_group_research_v1",scope=original["scope"],
                  source_sha=PIN,game_build=BUILD,trait_git_blob=TRAIT_BLOB,
                  sample_json_sha256=SAMPLE_SHA,conversion_receipt_sha256=CONVERSION_RECEIPT,
                  wcl_requests=0,profile_init_attempts=0,native_dps_calls=0,
                  production_changed=False)
    a.out.parent.mkdir(parents=True,exist_ok=True);write_json(a.out,report)
    print("ADDON_B_GROUP_RESEARCH",json.dumps(dict(
        observations=report["observations"],builds=report["full_builds"],held=report["held_observations"],
        groups={k:[g["observations"] for g in v] for k,v in report["groups"].items()},
        joint=report["joint_frequency_proposal"],spec=report["distinct_specialization_proposal"],
        hero_alternatives=report["hero_alternatives"],native_dps_calls=0),sort_keys=True),flush=True)

if __name__=="__main__": main()
