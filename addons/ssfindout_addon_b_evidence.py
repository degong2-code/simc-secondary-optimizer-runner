"""Compact, explicit user-provided observation evidence, never a WCL authority.

No player identifiers, downloads, automatic representative admission or DPS.
Imported source assertions are not independently authenticated. Exact pair,
count, group partition, scope and selected-row bindings are checked locally.
"""
from __future__ import annotations
import json,pathlib,re
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,StrictInt,StrictBool,StrictStr
from ssfindout_talent_conversion import ACTORS,normalized_pairs,canonical,digest,need
from ssfindout_addon_b_source import _atomic,_safe_dir

HEX=r"^[a-f0-9]{64}$"
class StrictModel(BaseModel):
    model_config=ConfigDict(extra="forbid")
class Source(StrictModel):
    provider:Literal["Warcraft Logs"]
    observed_at:StrictStr=Field(min_length=1,max_length=64)
    encounter_id:StrictInt=Field(gt=0)
    encounter_name:StrictStr=Field(min_length=1,max_length=120)
    difficulty:StrictInt=Field(gt=0)
    page:StrictInt=Field(gt=0)
    partition:StrictStr=Field(min_length=1,max_length=120)
    observation_unit:StrictStr=Field(min_length=1,max_length=120)
    sample_sha256:StrictStr=Field(pattern=HEX)
    analysis_sha256:StrictStr=Field(pattern=HEX)
    period:StrictStr|None=Field(default=None,max_length=120)
    game_build_verified:Literal[False]=False
    has_more_pages:StrictBool|None=None

class Build(StrictModel):
    row:StrictInt=Field(gt=0)
    count:StrictInt=Field(gt=0,le=1000000)
    pairs:list[tuple[StrictInt,StrictInt]]=Field(min_length=1,max_length=256)
    hero_id:StrictInt=Field(gt=0)
    hero_label:StrictStr=Field(min_length=1,max_length=64)
    hold:StrictStr|None=Field(default=None,max_length=120)
    spec_group:StrictStr=Field(pattern=HEX)
    hero_group:StrictStr=Field(pattern=HEX)
    joint_group:StrictStr=Field(pattern=HEX)
class Evidence(StrictModel):
    schema:Literal["addon_b_observed_evidence_v1"]
    character_class:StrictStr
    spec:StrictStr
    mapped_game_build:StrictStr=Field(pattern=r"^\d+\.\d+\.\d+\.\d{5,6}$")
    source_revision:StrictStr=Field(pattern=r"^[a-f0-9]{40}$")
    source:Source
    observations:StrictInt=Field(gt=0,le=1000000)
    builds:list[Build]=Field(min_length=1,max_length=128)
    proposals:dict[Literal["joint_frequency","distinct_specialization"],list[StrictInt]]

def validate(value):
    doc=Evidence.model_validate(value).model_dump(mode="json")
    need((doc["character_class"],doc["spec"]) in ACTORS,"ADDON_B_EVIDENCE_SPEC")
    seen=set();rows={};group_maps={k:{} for k in ("spec_group","hero_group","joint_group")}
    joint_axes={};hero_axes={}
    for row in doc["builds"]:
        row["pairs"]=normalized_pairs(row["pairs"])
        sig=digest(canonical(row["pairs"]).encode())
        need(sig not in seen and row["row"] not in rows,"ADDON_B_EVIDENCE_DUPLICATE_BUILD")
        seen.add(sig);rows[row["row"]]=row
        for k,m in group_maps.items():m[row[k]]=m.get(row[k],0)+row["count"]
        axes=(row["spec_group"],row["hero_group"])
        need(joint_axes.setdefault(row["joint_group"],axes)==axes,"ADDON_B_EVIDENCE_GROUP_DRIFT")
        hero=(row["hero_id"],row["hero_label"])
        need(hero_axes.setdefault(row["hero_group"],hero)==hero,"ADDON_B_EVIDENCE_HERO_DRIFT")
    need(len(set(joint_axes.values()))==len(joint_axes),"ADDON_B_EVIDENCE_GROUP_DRIFT")
    need(sum(r["count"] for r in rows.values())==doc["observations"],"ADDON_B_EVIDENCE_COUNT_DRIFT")
    for ids in doc["proposals"].values():
        need(1<=len(ids)<=3 and len(set(ids))==len(ids) and
             all(i in rows and rows[i]["hold"] is None for i in ids),"ADDON_B_EVIDENCE_PROPOSAL_INVALID")
    doc["builds"].sort(key=lambda r:r["row"])
    need(len(canonical(doc).encode())<=120000,"ADDON_B_EVIDENCE_SIZE")
    return doc,group_maps

def _root(jobs):
    return jobs.root/"_addon_b_evidence"

def load(jobs,key):
    need(type(key) is str and re.fullmatch(HEX,key),"ADDON_B_EVIDENCE_ID")
    root=_root(jobs);path=root/(key+".json")
    need(not root.is_symlink() and path.is_file() and not path.is_symlink() and
         0<path.stat().st_size<=120000,"ADDON_B_EVIDENCE_NOT_FOUND")
    raw=path.read_bytes()
    need(digest(raw)==key,"ADDON_B_EVIDENCE_SHA_DRIFT")
    doc,groups=validate(json.loads(raw))
    need(canonical(doc).encode()==raw,"ADDON_B_EVIDENCE_CANONICAL_DRIFT")
    return doc,groups

def save(jobs,value):
    doc,groups=validate(value)
    raw=canonical(doc).encode();key=digest(raw)
    root=_safe_dir(_root(jobs));path=root/(key+".json")
    need(not path.is_symlink(),"ADDON_B_EVIDENCE_PATH_INVALID")
    if path.exists():load(jobs,key)
    else:_atomic(path,raw)
    return public(key,doc,groups)

def public(key,doc,groups):
    # Count labels are claims from the imported source, not a population estimate.
    return dict(evidence_id=key,**doc,origin_authenticated=False,
                population_usage_estimated=False,group_counts=groups)

def get(jobs,key):
    doc,groups=load(jobs,key);return public(key,doc,groups)

def list_ids(jobs):
    root=_root(jobs)
    need(not root.is_symlink(),"ADDON_B_EVIDENCE_PATH_INVALID")
    if not root.is_dir():return []
    paths=[p for p in root.iterdir() if re.fullmatch(r"[a-f0-9]{64}\.json",p.name)
           and p.is_file() and not p.is_symlink()]
    return [p.stem for p in sorted(paths,key=lambda p:(-p.stat().st_mtime,p.name))]

def bind(jobs,key,request,pairs):
    if key is None:return None
    doc,groups=load(jobs,key)
    need((doc["character_class"],doc["spec"])==(request.controls.get("class"),request.controls.get("spec"))
         and doc["mapped_game_build"]==request.installed_season_game_build
         and doc["source_revision"].startswith(request.revision.lower()),"ADDON_B_EVIDENCE_SCOPE_MISMATCH")
    by_sig={digest(canonical(row["pairs"]).encode()):row for row in doc["builds"]}
    out={}
    for p in pairs:
        sig=digest(canonical(p).encode());row=by_sig.get(sig)
        need(row is not None and row["hold"] is None,"ADDON_B_EVIDENCE_SELECTION_HELD_OR_ABSENT")
        out[sig]=dict(evidence_id=key,source=doc["source"],mapped_game_build=doc["mapped_game_build"],
                      source_revision=doc["source_revision"],row=row["row"],count=row["count"],
                      observations=doc["observations"],hero_id=row["hero_id"],hero_label=row["hero_label"],
                      joint_support=groups["joint_group"][row["joint_group"]],
                      spec_support=groups["spec_group"][row["spec_group"]],
                      origin_authenticated=False,population_usage_estimated=False)
    return out
