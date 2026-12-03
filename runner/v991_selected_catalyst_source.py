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
        return _document_observations(doc,build) or ()
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return ()


def _document_observations(doc,build,revision=None):
    try:
        if (doc.get("schema")!=SCHEMA or doc.get("game_build")!=build or
                (revision is not None and doc.get("source_commit")!=revision) or
                doc.get("source_scope")!=SCOPE or
                doc.get("source_repository")!="simulationcraft/simc" or
                HEX.fullmatch(doc.get("source_commit","")) is None or
                re.fullmatch(r"[A-Z][A-Z0-9]{1,15}",doc.get("season_tag","")) is None):
            return None
        header=doc.get("build_header_source",{})
        if (header.get("path")!="engine/dbc/generated/item_set_bonus.inc" or
                HEX.fullmatch(header.get("git_blob_sha","")) is None):return None
        sources=doc["sources"]
        if not isinstance(sources,list) or len(sources)>13:return None
        result=[];seen=set()
        for source in sources:
            cls=source["character_class"]
            tag=doc["season_tag"]
            if (cls not in CLASS_FILES or cls in seen or
                    source["path"]!=f"profiles/generators/{tag}/{tag}_Generate_{CLASS_FILES[cls]}.simc" or
                    HEX.fullmatch(source["git_blob_sha"]) is None):return None
            seen.add(cls)
            rows=source["observations"]
            if not isinstance(rows,list) or len(rows)>300:return None
            for row in rows:
                if (row["slot"] not in TIER_SLOTS or
                        any(type(row[k]) is not int or row[k]<=0 for k in
                            ("line","origin_id","tier_id")) or
                        row["origin_id"]==row["tier_id"] or
                        not isinstance(row["bonus_ids"],list) or
                        not 1<=len(row["bonus_ids"])<=40 or
                        any(type(v) is not int or v<=0 for v in row["bonus_ids"])):
                    return None
                result.append((cls,row["slot"],row["origin_id"],row["tier_id"],
                               frozenset(row["bonus_ids"])))
        return tuple(result)
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return None


def eligible_effect_bonus(*,key,slot,source,physical,tier,build,armor_classes,
                          observations=None,observation_loader=None):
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
    def matched(rows):
        return any(wslot==slot and origin==source["item_id"] and int(token) in bonuses
                   and armor_classes.get(witness)==armor_classes[cls] and
                   classes.get(witness,{}).get("pieces",{}).get(slot)==output
                   for witness,wslot,origin,output,bonuses in rows)
    if matched(reviewed_observations(build) if observations is None else observations):
        return token
    # A direct/unknown effect or malformed option never requests the
    # dynamic observation stage. Both explicit and automatic redirects
    # reach this same source rule.
    if (observations is None and observation_loader is not None and
            matched(observation_loader())):
        return token
    return None


# v992: optional fresh-season observation source. The active 13x5 tier
# map and v229 build-bound set source select the generator tag; do not guess
# it from patch numbers, directory ordering, or historical season names.
def _tier_pieces(tier,build):
    if tier.get("retail_build")!=build or set(tier.get("classes",{}))!=set(CLASS_FILES):
        raise ValueError("V992_ACTIVE_TIER_MAP_REQUIRED")
    pieces={cls:tier["classes"][cls]["pieces"] for cls in CLASS_FILES}
    if any(set(row)!=TIER_SLOTS or
           any(type(v) is not int or v<=0 for v in row.values())
           for row in pieces.values()):
        raise ValueError("V992_ACTIVE_TIER_PIECES_INVALID")
    if len({v for row in pieces.values() for v in row.values()})!=65:
        raise ValueError("V992_ACTIVE_TIER_IDS_NOT_DISTINCT")
    return pieces


def active_generator_tag(tier,build,set_bytes):
    import v229_simc_only_source_seed as seed
    pieces=_tier_pieces(tier,build)
    groups=seed.parse_set_bonus(set_bytes,build)["candidate_groups"]
    matching_tags=None
    for row in pieces.values():
        ids=set(row.values())
        tags={g["tier"] for g in groups
              if set(g["item_ids"])==ids and {2,4}<=set(g["observed_bonus_sizes"])
              and re.fullmatch(r"[A-Z][A-Z0-9]{1,15}",g["tier"])}
        matching_tags=tags if matching_tags is None else matching_tags & tags
    if not matching_tags or len(matching_tags)!=1:
        raise ValueError("V992_ACTIVE_GENERATOR_TAG_NOT_UNIQUE")
    return next(iter(matching_tags))


def _stage_contract(root,tier,build,revision):
    import v229_simc_only_source_seed as seed
    if type(build) is not str or BUILD.fullmatch(build) is None or (
            type(revision) is not str or HEX.fullmatch(revision) is None):
        raise ValueError("V992_EXACT_BUILD_REVISION_REQUIRED")
    inputs={"game_build":build,"simc_revision":revision,
            "tier_pieces":_tier_pieces(tier,build)}
    key=seed.digest(seed.canonical(inputs).encode("utf8"))[:24]
    return dict(root=Path(root),stage_id="fresh-v992-catalyst-observations-"+key,
        stage_version="v992-generator-source-v1",inputs=inputs,
        outputs={"observations":"source/v992_catalyst_observations_"+key+".json"})


def _seed_set_source(seed_directory,root,build,revision):
    import v229_simc_only_source_seed as seed
    directory=Path(seed_directory)
    if directory.is_symlink() or not directory.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError("V992_SEED_DIRECTORY_OUTSIDE_BUILD")
    receipt=json.loads(seed.bounded_read(directory/seed.RECEIPT,2_000_000))
    if (receipt.get("schema")!=seed.SCHEMA or
            receipt.get("simc_revision")!=revision or
            receipt.get("simc_generated_build")!=build or
            receipt.get("provenance_tree_blob_authenticated") is not True):
        raise ValueError("V992_PINNED_SET_SOURCE_IDENTITY_DRIFT")
    name="item_set_bonus.inc"
    raw=seed.bounded_read(directory/name,seed.SOURCE_FILES[name])
    fact=receipt["source_files"][name]
    if (fact["bytes"]!=len(raw) or fact["sha256"]!=seed.digest(raw) or
            fact["git_blob_sha1"]!=seed.git_blob(raw)):
        raise ValueError("V992_PINNED_SET_SOURCE_BYTES_DRIFT")
    return raw,fact["git_blob_sha1"]


def _generator_sources(revision,tag,transport):
    """One bounded exact Git tree traversal, then the 13 small class files."""
    import v229_simc_only_source_seed as seed
    from urllib.request import Request
    from urllib.error import HTTPError
    import base64
    def tree_rows(sha):
        doc=seed._http_json(seed.BASE+sha,transport)
        rows=doc.get("tree")
        if type(rows) is not list or doc.get("truncated") is True:
            raise ValueError("V992_GENERATOR_TREE_INCOMPLETE")
        return rows
    sha=revision
    for component in ("profiles","generators",tag):
        matches=[row for row in tree_rows(sha)
                 if row.get("path")==component and row.get("type")=="tree"]
        if len(matches)!=1 or HEX.fullmatch(matches[0].get("sha","")) is None:
            raise ValueError("V992_GENERATOR_TREE_PATH_PENDING:"+component)
        sha=matches[0]["sha"]
    entries=tree_rows(sha)
    sources=[]
    for cls,stem in CLASS_FILES.items():
        name=tag+"_Generate_"+stem+".simc"
        found=[r for r in entries if r.get("path")==name and r.get("type")=="blob"]
        if len(found)!=1:
            raise ValueError("V992_CLASS_GENERATOR_SOURCE_PENDING:"+cls)
        blob,size=found[0].get("sha"),found[0].get("size")
        if type(blob) is not str or HEX.fullmatch(blob) is None or (
                type(size) is not int or not 0<size<=250_000):
            raise ValueError("V992_CLASS_GENERATOR_SOURCE_SIZE_OR_SHA_INVALID")
        path="profiles/generators/"+tag+"/"+name
        request=Request(seed.RAW_BASE+revision+"/"+path,
                        headers={"User-Agent":"SIMC-Secondary-source-cold-start/1.0"})
        try:
            with transport(request,timeout=25) as response:
                if response.status!=200:
                    raise ValueError("V992_GENERATOR_RAW_HTTP")
                raw=response.read(size+1)
        except HTTPError as exc:
            if exc.code!=403:raise
            # Same exact Git blob as the pinned tree, no alternate source.
            doc=seed._http_json(seed.GIT_BLOB_BASE+blob,transport)
            if (doc.get("sha")!=blob or doc.get("size")!=size or
                    doc.get("encoding")!="base64"):
                raise ValueError("V992_GENERATOR_BLOB_IDENTITY_DRIFT")
            raw=base64.b64decode(doc["content"],validate=False)
        if len(raw)!=size or seed.git_blob(raw)!=blob:
            raise ValueError("V992_GENERATOR_BLOB_BYTES_DRIFT:"+cls)
        sources.append({"character_class":cls,"path":path,"git_blob_sha":blob,
                        "observations":parse_generator_observations(raw.decode("utf8"))})
    return sources


def collect_for_build(*,root,tier,build,revision,seed_directory,transport=None):
    """Optional Environment Build source; never a requirement for BASE READY."""
    import v229_simc_only_source_seed as seed
    import v217_stage_execution_engine as stage
    packaged=reviewed_observations(build)
    # A build number alone is not a season identity. At least all observed
    # class/slot output IDs must still belong to the active verified map.
    # A changed active map may require newly collected evidence even when
    # the build number stayed the same.
    if (packaged and tier.get("retail_build")==build and
            all(tier.get("classes",{}).get(cls,{}).get("pieces",{}).get(slot)==output
                for cls,slot,_,output,_ in packaged)):
        return {"status":"PACKAGED_SAME_BUILD_OBSERVATIONS_REUSED",
                "network_calls":0,"native_calls":0}
    calls=0
    def fetch(req,timeout):
        nonlocal calls
        calls+=1
        return (transport or seed.urlopen)(req,timeout=timeout)
    try:
        contract=_stage_contract(root,tier,build,revision)
        path=Path(root)/contract["outputs"]["observations"]
        def valid(doc):
            # Empty observation sets are legitimate (no conversions present).
            # Validate source roster and document independently of row count.
            if (not isinstance(doc,dict) or doc.get("game_build")!=build or
                    doc.get("source_commit")!=revision or
                    doc.get("schema")!=SCHEMA or doc.get("source_scope")!=SCOPE or
                    doc.get("source_repository")!="simulationcraft/simc" or
                    len(doc.get("sources",[]))!=len(CLASS_FILES) or
                    {x["character_class"] for x in doc["sources"]}!=set(CLASS_FILES)):
                return False
            return _document_observations(doc,build,revision) is not None
        def execute():
            raw,blob=_seed_set_source(seed_directory,root,build,revision)
            tag=active_generator_tag(tier,build,raw)
            sources=_generator_sources(revision,tag,fetch)
            doc={"schema":SCHEMA,"game_build":build,"source_scope":SCOPE,
                 "source_repository":"simulationcraft/simc","source_commit":revision,
                 "season_tag":tag,"build_header_source":{
                     "path":"engine/dbc/generated/item_set_bonus.inc","git_blob_sha":blob},
                 "sources":sources}
            if not valid(doc):raise ValueError("V992_GENERATOR_DOCUMENT_INVALID")
            stage._atomic_write(path,(seed.canonical(doc)+"\n").encode("utf8"))
        result=stage.execute_stage(**contract,execute=execute,
            validate=lambda outputs:valid(json.loads(seed.bounded_read(
                outputs["observations"],250_000))))
        return {"status":result["status"],"network_calls":calls,"native_calls":0,
                "stage_receipt_sha256":result["receipt_sha256"]}
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RuntimeError) as exc:
        return {"status":"OPTIONAL_CATALYST_SOURCE_PENDING",
                "reason":type(exc).__name__+":"+str(exc).split(":",1)[0][:160],
                "network_calls":calls,"native_calls":0}


def installed_observations(*,root,tier,build,revision):
    """Read only the matching COMPLETE stage, no HTTP, Native or writes."""
    import v229_simc_only_source_seed as seed
    import v217_stage_execution_engine as stage
    try:
        contract=_stage_contract(root,tier,build,revision)
        stage.verify_stage(**contract)
        path=Path(root)/contract["outputs"]["observations"]
        doc=json.loads(seed.bounded_read(path,250_000))
        return _document_observations(doc,build,revision) or ()
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RuntimeError):
        return ()
