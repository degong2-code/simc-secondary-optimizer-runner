"""Explicit local B collection from the existing season scope and WCL API.

One encounter / one page, no report downloads, no automatic calculations.
Ranking identities are used transiently only for deduplication. No raw names,
tokens or ranking payloads are written or returned.
"""
from __future__ import annotations
import collections,datetime,json,os,pathlib,re,urllib.request
from pydantic import BaseModel,ConfigDict,Field,StrictInt
import v155_season_api_probe as provider
import v163_zero_seed_db2_join as join
import v217_stage_execution_engine as stages
import v242_authenticated_season_source_stage as season
import v212_environment_manifest as manifest
import v229_simc_only_source_seed as simc_source
from ssfindout_talent_conversion import ACTORS,source_metadata,project,canonical,digest,need
from ssfindout_addon_b_source import trait_bytes,_safe_dir,_atomic
from ssfindout_wcl_observed_sample import summarize
from ssfindout_observed_groups import analyze
import ssfindout_addon_b_evidence as evidence

QUERY="""query AddonBShape($encounter:Int!,$difficulty:Int!,$className:String!,
$specName:String!,$page:Int!) {
 worldData { encounter(id:$encounter) {
   id name
   characterRankings(difficulty:$difficulty,className:$className,
     specName:$specName,page:$page,metric:dps,includeCombatantInfo:true)
 } }
}"""

DEFAULT_DIFFICULTY=4  # Heroic; explicit Mythic remains available for historical replay.

class Scope(BaseModel):
    model_config=ConfigDict(extra="forbid")
    character_class:str=Field(min_length=1,max_length=32)
    spec:str=Field(min_length=1,max_length=32)
    game_build:str=Field(pattern=r"^\d+\.\d+\.\d+\.\d{5,6}$")
    manifest_sha256:str=Field(pattern=r"^[a-f0-9]{64}$")
    target_ilevel:StrictInt=Field(ge=1,le=1000)
    difficulty:StrictInt=Field(default=DEFAULT_DIFFICULTY,ge=4,le=5)
class Collect(Scope):
    encounter_id:StrictInt=Field(gt=0)

def names(cls,spec):
    need((cls,spec) in ACTORS,"ADDON_B_WCL_SPEC")
    classes={"deathknight":"DeathKnight","demonhunter":"DemonHunter"}
    return classes.get(cls,cls.title()),"".join(s.title() for s in spec.split("_"))

def season_scope(jobs,request):
    names(request.character_class,request.spec)
    root=jobs.root/"_fresh_season_sources"/("wago_"+request.game_build)
    path=root/"fresh_source"/("v212_installed_"+request.manifest_sha256[:20]+".json")
    need(not root.is_symlink() and not path.is_symlink() and path.is_file(),"ADDON_B_WCL_INSTALL_REQUIRED")
    doc,_=manifest.read_json(path);manifest.verify_fresh_installed_environment(doc)
    need(doc["manifest_sha256"]==request.manifest_sha256 and doc["game_build"]==request.game_build
         and doc["target_ilevel"]==request.target_ilevel,"ADDON_B_WCL_INSTALL_SCOPE")
    found=season.reuse_complete(stage_root=root,expected_game_build=request.game_build)
    need(found is not None,"ADDON_B_WCL_SEASON_SOURCE_REQUIRED")
    rel="source/v163_unapproved_candidates_token_provenance.json"
    files,p=stages._safe_paths(root,"fresh-v163-token-provenance",{"candidate":rel})
    receipt=stages._read_receipt(p)
    need(receipt.get("stage_id")=="fresh-v163-token-provenance" and receipt.get("status")=="COMPLETE"
         and receipt.get("output_paths")=={"candidate":rel},"ADDON_B_WCL_JOIN_REQUIRED")
    linked,_=manifest.read_json(root/rel)
    need(linked.get("schema")==join.SCHEMA and linked.get("build")==request.game_build
         and linked.get("source_provider")=="WAGO_TOOLS_PINNED_DB2_WCL_LIVE","ADDON_B_WCL_JOIN_SCOPE")
    report,_=manifest.read_json(found["source_report_path"])
    scope=linked["auto_source_scope"]
    # Bind the original v163 candidate to the verified v155 report and its
    # original Wago receipt, without fetching source or hashing DB2 tables.
    report_sha=digest(pathlib.Path(found["source_report_path"]).read_bytes())
    wago=stages._read_receipt(root/".stage_receipts"/"fresh-wago-db2.json")
    need(wago.get("stage_id")=="fresh-wago-db2" and wago.get("status")=="COMPLETE",
         "ADDON_B_WCL_WAGO_SCOPE")
    code=stages.module_dependency_fingerprint([pathlib.Path(join.__file__),pathlib.Path(stages.__file__)])
    stages.verify_stage(root=root,stage_id="fresh-v163-token-provenance",
        stage_version="live-unique-scope-token-provenance-1",
        inputs={"game_build":request.game_build,"wago_receipt_sha256":wago["receipt_sha256"],
                "v155_sha256":report_sha,"scope":scope,"code_sha256":code["sha256"]},
        outputs={"candidate":rel})
    raid=join.named_zone(report,scope["raid_zone"],wcl_expansion_id=scope.get("wcl_expansion_id"))
    need(raid["zone_id"]==linked["wcl_zone_ids"]["raid"],"ADDON_B_WCL_RAID_SCOPE")
    bosses=[dict(id=e["wcl_encounter_id"],name=e["name"]) for e in raid["encounters"]]
    need(0<len(bosses)<=80 and len({e["id"] for e in bosses})==len(bosses),"ADDON_B_WCL_BOSS_SCOPE")
    return dict(raid_id=raid["zone_id"],raid_name=raid["zone_name"],encounters=bosses,
                difficulty=request.difficulty,page=1,partition="provider_default_not_verified")

def credentials(jobs):
    saved=jobs.source_credential_store.load()
    # An existing local credential record is authoritative as a pair.
    values=saved if saved is not None else os.environ
    ident=values.get("WCL_CLIENT_ID");secret=values.get("WCL_CLIENT_SECRET")
    need(bool(ident) and bool(secret),"ADDON_B_WCL_CREDENTIALS_REQUIRED")
    return ident,secret

def fetch_sample(request,encounter,ident,secret,*,transport=urllib.request.urlopen):
    cls,spec=names(request.character_class,request.spec)
    variables=dict(encounter=encounter["id"],difficulty=request.difficulty,className=cls,specName=spec,page=1)
    proof={}
    try:
        token=provider.oauth_token(provider.WCL_BASE+"/oauth/token",ident,secret,transport=transport)
        payload=canonical(dict(query=QUERY,variables=variables)).encode()
        doc=provider.request_json(provider.WCL_BASE+"/api/v2/client",method="POST",data=payload,
            headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"},
            transport=transport,source_proof=proof)
        need(not doc.get("errors"),"ADDON_B_WCL_GRAPHQL_ERRORS")
        returned=doc["data"]["worldData"]["encounter"]
        need(returned["id"]==encounter["id"] and returned["name"]==encounter["name"],"ADDON_B_WCL_ENCOUNTER_DRIFT")
        summary=summarize(returned["characterRankings"],class_name=cls,spec_name=spec)
        need(summary["provider_page"] in (None,1),"ADDON_B_WCL_PAGE_DRIFT")
        return summary,proof
    except provider.ProbeBlocked as exc:
        code=str(exc)
        if re.fullmatch(r"(?:HTTP_\d{3}|NETWORK_UNAVAILABLE|RESPONSE_TOO_LARGE|OAUTH_TOKEN_NOT_RETURNED)",code):
            raise ValueError("ADDON_B_WCL_"+code) from None
        raise ValueError("ADDON_B_WCL_PROVIDER_FAILED") from None
    except (KeyError,TypeError,AttributeError,json.JSONDecodeError):
        raise ValueError("ADDON_B_WCL_RESPONSE_INVALID") from None

def compile_sample(summary,proof,request,encounter,revision,index,*,observed_at=None,hero_labels=None):
    spec_id=ACTORS[(request.character_class,request.spec)][1]
    eligible=[];rejected=collections.Counter()
    for row in summary["exact_raw_builds"]:
        try:project(row["talent_pairs"],index,spec_id=spec_id)
        except ValueError as exc:
            rejected[str(exc)]+=row["count"];continue
        eligible.append(row)
    need(bool(eligible),"ADDON_B_WCL_NO_MAPPABLE_BUILDS")
    # Lower total than the modal observed allocation is a review signal,
    # not a game legality claim. Keep those rows and exclude from proposals.
    totals=collections.Counter()
    for row in eligible:totals[sum(r for _,r in row["talent_pairs"])]+=row["count"]
    modal=max(totals,key=lambda n:(totals[n],n))
    from ssfindout_observed_groups import signature,sig_sha
    held={sig_sha(signature(row["talent_pairs"])):"LOWER_RANK_TOTAL_THAN_SAMPLE_MODE_UNVERIFIED"
          for row in eligible if sum(r for _,r in row["talent_pairs"])<modal}
    report=analyze(eligible,index,held=held,spec_id=spec_id)
    groups={k:{sid:g["signature_sha256"] for g in report["groups"][k] for sid in g["members"]}
            for k in ("spec","hero","joint")}
    labels=hero_labels or {}
    rows=[]
    for row in report["full_rows"]:
        sid=row["id"];hero=row["selected_hero"]
        rows.append(dict(row=row["row"],count=row["count"],pairs=row["canonical_pairs"],
            hero_id=hero,hero_label=labels.get(hero,"Hero "+str(hero)),hold=row["hold"],
            spec_group=groups["spec"][sid],hero_group=groups["hero"][sid],joint_group=groups["joint"][sid]))
    diagnostics=dict(ranking_rows=summary["rows"],valid_proxy_observations=summary["valid_unique_rank_observations"],
        mapped_observations=report["observations"],unmapped_observations=sum(rejected.values()),
        mapping_rejections=dict(rejected),rejected_rows=summary["rejected_rows"],
        conflicting_proxy_identities=summary["conflicting_proxy_identities"],
        held_observations=report["held_observations"],modal_rank_total=modal,
        raw_response_sha256=proof["raw_response_sha256"],raw_response_bytes=proof["raw_response_bytes"],
        query_count=1,oauth_count=1,native_calls=0,profile_init_attempts=0,
        current_log_game_build_verified=False,population_usage_estimated=False)
    proposals={k:[c["row"] for c in report[key]["candidates"]] for k,key in
        (("joint_frequency","joint_frequency_proposal"),("distinct_specialization","distinct_specialization_proposal"))
        if report[key]["candidates"]}
    doc=dict(schema="addon_b_observed_evidence_v1",character_class=request.character_class,spec=request.spec,
        mapped_game_build=request.game_build,source_revision=revision,
        source=dict(provider="Warcraft Logs",observed_at=observed_at or datetime.datetime.now(datetime.timezone.utc).isoformat(),
          encounter_id=encounter["id"],encounter_name=encounter["name"],difficulty=request.difficulty,page=1,
          partition="provider_default_not_verified",observation_unit=summary["identity_kind"],
          sample_sha256=digest(canonical(summary).encode()),
          analysis_sha256=digest(canonical(dict(report=report,diagnostics=diagnostics)).encode()),
          period=None,game_build_verified=False,has_more_pages=summary["provider_has_more_pages"]),
        observations=report["observations"],builds=rows,proposals=proposals)
    validated,_=evidence.validate(doc)
    return validated,diagnostics

def collect(jobs,updater,request):
    scope=season_scope(jobs,request)
    enc=next((e for e in scope["encounters"] if e["id"]==request.encounter_id),None)
    need(enc is not None,"ADDON_B_WCL_ENCOUNTER_NOT_IN_SCOPE")
    ident,secret=credentials(jobs)
    # Reuse exact active managed binary identity without starting SimC.
    with updater.lock:
        active=updater._read()["active"]
        need(isinstance(active,dict) and active.get("source_game_build")==request.game_build,
             "ADDON_B_MANAGED_SIMC_BUILD_UNVERIFIED")
        updater._binary(active)
    revision=active.get("source_revision_full") or simc_source.resolve_exact_commit(active.get("revision_short",""))
    need(simc_source.REV.fullmatch(revision) and revision.startswith(active.get("revision_short","!")),
         "ADDON_B_MANAGED_SIMC_REVISION_MISMATCH")
    raw,blob=trait_bytes(jobs.root/"_addon_b_sources",revision,request.game_build)
    cls_id=ACTORS[(request.character_class,request.spec)][0]
    index=source_metadata(raw,build=request.game_build,trait_blob=blob,class_id=cls_id)
    # Exact hero selection names are source labels, not inferred spell effects.
    labels={}
    for line in raw.decode("utf8").splitlines():
        m=re.match(r'^\s*\{\s*4\s*,\s*(\d+)\s*,\s*(\d+)\s*,[^"]*"([^"]+)"',line)
        if m and int(m[1])==cls_id and int(m[2]) in index:
            label=m[3]
            if 0<len(label)<=64:labels[index[int(m[2])]["hero"]]=label
    summary,proof=fetch_sample(request,enc,ident,secret)
    doc,diagnostics=compile_sample(summary,proof,request,enc,revision,index,hero_labels=labels)
    saved=evidence.save(jobs,doc)
    # Separate anonymous receipt; old evidence canonical bytes stay unchanged.
    audit=dict(schema="addon_b_wcl_collection_receipt_v1",evidence_id=saved["evidence_id"],
               source_revision=revision,game_build=request.game_build,
               encounter_id=enc["id"],difficulty=doc["source"]["difficulty"],
               diagnostics=diagnostics,anonymous_sample=summary)
    root=_safe_dir(jobs.root/"_addon_b_wcl_receipts")
    path=root/(saved["evidence_id"]+".json")
    need(not path.is_symlink(),"ADDON_B_WCL_RECEIPT_PATH")
    _atomic(path,canonical(audit).encode())
    return dict(evidence=saved,diagnostics=diagnostics)
