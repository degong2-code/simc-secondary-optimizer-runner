"""Exact selected special source -> class tier + inherited effect input.

Reviewed same-build SimC generator observations are a bounded source of
conversion examples, not an acquisition DB or an independent proc test.
The current sealed gear row must independently supply a single unconditional
effect-only bonus and the current tier catalog must supply the tier IDs.
No network, Native, or writes on a normal selection or on a cache hit.
"""
from __future__ import annotations
from functools import lru_cache
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
SCHEMA="v991_reviewed_catalyst_profile_observations_v1"
SCOPE="OFFICIAL_SIMC_GENERATOR_INPUT_OBSERVATIONS_NOT_GAME_VARIANT_ATTESTATION"
TIER_SLOTS=frozenset(("head","shoulders","chest","hands","legs"))
HEX=re.compile(r"[a-f0-9]{40}\Z")
BUILD=re.compile(r"[0-9]+(?:\.[0-9]+){3}\Z")
CLASS_FILES={"deathknight":"Deathknight","demonhunter":"Demonhunter",
    "druid":"Druid","evoker":"Evoker","hunter":"Hunter","mage":"Mage",
    "monk":"Monk","paladin":"Paladin","priest":"Priest","rogue":"Rogue",
    "shaman":"Shaman","warlock":"Warlock","warrior":"Warrior"}


def parse_generator_observations(text):
    """Extract only exact redirect/ID/bonus tuples, never full item options."""
    observations=[]
    for n,line in enumerate(text.splitlines(),1):
        m=re.match(r"^(head|shoulders?|chest|hands|legs)=",line)
        if not m:continue
        fields={}
        for part in line.split(",")[1:]:
            k,sep,value=part.partition("=")
            if not sep:continue
            if k in fields:break
            fields[k]=value
        else:
            origin=fields.get("redirected_base_stats","")
            tier=fields.get("id","")
            bonus=fields.get("bonus_id","")
            level=fields.get("ilevel")
            if not all(re.fullmatch(r"[1-9][0-9]{0,9}",v) for v in (origin,tier)):
                continue
            if origin==tier or not re.fullmatch(r"[1-9][0-9]{0,9}(?:/[1-9][0-9]{0,9})*",bonus):
                continue
            if level is not None and not re.fullmatch(r"[1-9][0-9]{0,3}",level):
                continue
            observations.append({"line":n,"slot":"shoulders" if m[1]=="shoulder" else m[1],
                "origin_id":int(origin),"tier_id":int(tier),
                "bonus_ids":[int(x) for x in bonus.split("/")],
                "explicit_ilevel":int(level) if level is not None else None})
    return observations


@lru_cache(maxsize=4)
def reviewed_observations(build):
    """Read a reviewed build-keyed compact derivative, never an older season."""
    if type(build) is not str or BUILD.fullmatch(build) is None:return ()
    path=ROOT/"data"/"season_catalyst_profile_observations"/(build+".json")
    try:
        if not path.is_file() or path.is_symlink() or not 0<path.stat().st_size<=250000:
            return ()
        doc=json.loads(path.read_text("utf8"))
        if (doc.get("schema")!=SCHEMA or doc.get("game_build")!=build or
                doc.get("source_scope")!=SCOPE or
                doc.get("source_repository")!="simulationcraft/simc" or
                HEX.fullmatch(doc.get("source_commit","")) is None or
                re.fullmatch(r"[A-Z][A-Z0-9]{1,15}",doc.get("season_tag","")) is None):
            return ()
        header=doc.get("build_header_source",{})
        if (header.get("path")!="engine/dbc/generated/item_set_bonus.inc" or
                HEX.fullmatch(header.get("git_blob_sha","")) is None):return ()
        sources=doc["sources"]
        if not isinstance(sources,list) or len(sources)>13:return ()
        result=[];seen=set()
        for source in sources:
            cls=source["character_class"]
            tag=doc["season_tag"]
            if (cls not in CLASS_FILES or cls in seen or
                    source["path"]!=f"profiles/generators/{tag}/{tag}_Generate_{CLASS_FILES[cls]}.simc" or
                    HEX.fullmatch(source["git_blob_sha"]) is None):return ()
            seen.add(cls)
            rows=source["observations"]
            if not isinstance(rows,list) or len(rows)>300:return ()
            for row in rows:
                if (row["slot"] not in TIER_SLOTS or
                        any(type(row[k]) is not int or row[k]<=0 for k in
                            ("line","origin_id","tier_id")) or
                        row["origin_id"]==row["tier_id"] or
                        not isinstance(row["bonus_ids"],list) or
                        not 1<=len(row["bonus_ids"])<=40 or
                        any(type(v) is not int or v<=0 for v in row["bonus_ids"])):
                    return ()
                result.append((cls,row["slot"],row["origin_id"],row["tier_id"],
                               frozenset(row["bonus_ids"])))
        return tuple(result)
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return ()


def eligible_effect_bonus(*,key,slot,source,physical,tier,build,armor_classes,observations=None):
    """Only preserve an exact, already admitted effect bonus.

    A same-armor class witness suffices for the class-specific output
    chosen from the current verified tier map: 12.1 inheritance is a
    property of the original item, not a DPS specialization effect.
    The source bonus is the one sealed effect-only input, NOT the
    witness's upgrade, socket, appearance, enchant or level options.
    """
    if slot not in TIER_SLOTS or not isinstance(source,dict):return None
    if (source.get("category")!="special_effect_gear_candidate" or
            source.get("season_list_basis")!="SEALED_CONTEXT_FREE_EFFECT_OPTION" or
            source.get("class_id")!=4 or source.get("item_set_id")!=0 or
            source.get("item_id")!=physical.get("item_id")):return None
    kinds=set(source.get("source_kinds",[]))
    if not kinds or not kinds<={"raid_journal","mplus_journal"}:return None
    if not source.get("source_evidence"):return None
    if any(e.get("source") not in kinds for e in source["source_evidence"]):return None
    required=source.get("required_options",{})
    if set(required)!={"bonus_id"}:return None
    token=required["bonus_id"]
    if type(token) is not str or re.fullmatch(r"[1-9][0-9]{0,9}",token) is None:
        return None
    options=physical.get("options",{})
    if (options.get("bonus_id")!=token or
            not set(options)<={"bonus_id","gem_id","enchant","enchant_id"}):return None
    cls=key[0]
    if (tier.get("retail_build")!=build or cls not in armor_classes):return None
    classes=tier.get("classes",{})
    # The active class's tier ID remains authoritative, never a generator's
    # other-class ID. Cross-class evidence is limited to the same armor type.
    for witness,wslot,origin,output,bonuses in (
            reviewed_observations(build) if observations is None else observations):
        if (wslot==slot and origin==source["item_id"] and int(token) in bonuses
                and armor_classes.get(witness)==armor_classes[cls] and
                classes.get(witness,{}).get("pieces",{}).get(slot)==output):
            return token
    return None
