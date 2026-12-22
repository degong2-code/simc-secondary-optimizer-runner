#!/usr/bin/env python3
"""Unbuffed temporary weapon-oil CHMV directly from the season-pinned SimC DBC.

v269/v278 JSON2 buffed_stats include talent/rounding; they are observations,
NOT O component ownership. Reuse v275's already sealed/generated same-build
spell_item_enchantment.inc and v211 source parser, not a new collector or
a spell/proc effect interpreter. Unrecognized/scaled effects remain pending.
"""
from __future__ import annotations
import hashlib,json,pathlib,re
import v211_enchant_source_effect_classification as enchant
import v266_gem_enchant_raw_stat_source as rawstat
import v275_pinned_simc_compiler_inputs as pinned

SCHEMA="v296_pinned_simc_raw_oil_static_rating_v1"
STATUS="SAME_BUILD_SIMC_RAW_OIL_STATIC_SOURCE_ONLY"
PENDING="SIMC_RAW_OIL_NONSTATIC_OR_UNAVAILABLE"
STATS=("crit_rating","haste_rating","mastery_rating","versatility_rating")
REV=re.compile(r"[a-f0-9]{40}\Z")
SHA=re.compile(r"[a-f0-9]{64}\Z")
MAPPING=rawstat.CHMV
KIND=rawstat.STAT_ENCHANT_EFFECT

class OilSourceBlocked(ValueError):pass
def need(ok,code):
    if not ok:raise OilSourceBlocked(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(row):
    return json.dumps(row,sort_keys=True,ensure_ascii=False,
                      separators=(",",":"),allow_nan=False)

def extract(*,generated_text,game_build,simc_revision,enchant_ids,
            original_git_blob_sha1=None,oil_application=False,
            include_source_rows=False):
    """One pass of v211's exact generated DBC for selected original v281 IDs.

    Return only integer, unscaled ITEM_ENCHANTMENT_STAT points. Any mixed,
    scaled, unknown, absent or zero-only record stays explicitly unadmitted.
    oil_application selects the actual player-overload stat enchant path.
    The shared gem raw-source caller retains its separate existing policy.
    """
    need(type(oil_application) is bool and type(include_source_rows) is bool and
         type(generated_text) is str and bool(generated_text) and
         len(generated_text.encode("utf8"))<=enchant.MAX_SOURCE
         and type(game_build) is str and bool(game_build)
         and type(simc_revision) is str and REV.fullmatch(simc_revision)
         and type(enchant_ids) in (set,list,tuple) and
         0<len(enchant_ids)<=128 and
         all(type(x) is int and 0<x<10_000_000 for x in enchant_ids),
         "O_RAW_SOURCE_INPUT_INVALID")
    need(enchant.build_from_header(generated_text,
         "spell_item_enchantment.inc")==game_build,
         "O_RAW_SOURCE_GENERATED_GAME_BUILD_DRIFT")
    wanted=set(enchant_ids)
    # Existing parser authenticates the *complete exact selected ID subset*
    # and the array representation; a partial/duplicate source is rejected.
    try: rows=enchant.parse_dbc_rows(generated_text,wanted)
    except enchant.SourceBlocked as exc:
        raise OilSourceBlocked("O_RAW_SOURCE_PARSER:"+str(exc)) from exc
    raw=generated_text.encode("utf8")
    if original_git_blob_sha1 is not None:
        need(type(original_git_blob_sha1) is str and
             re.fullmatch("[a-f0-9]{40}",original_git_blob_sha1) and
             enchant.git_blob_sha(raw)==original_git_blob_sha1,
             "O_RAW_SOURCE_GIT_BLOB_DRIFT")
    options=[]
    for ident in sorted(wanted):
        row=rows[ident]
        vector={stat:0 for stat in STATS}
        exact=(row["req_skill"]==0 and row["req_skill_value"]==0)
        reasons=[]
        if not exact:reasons.append("REQUIRED_PROFESSION_CONDITION_PENDING")
        scaled={}
        # In initialize_item_enchant, STAT calls the player-overload of
        # item_enchantment_effect_stats, NOT the DAMAGE branch that treats
        # -1 as fixed. The player-overload first tries an associated
        # E_ENCHANT_ITEM spell, then id_scaling==0 or player-level scaling.
        # Do not assume a nonzero spell has no override; reuse v297 for
        # just the selected item/hand rather than implement spell effects.
        needs_player_numeric=(oil_application and
            (row["id_scaling"]!=0 or row["id_spell"]>0))
        known_stat_count=0
        for typ,amount,property_id,coeff in zip(
                row["ench_type"],row["ench_amount"],
                row["ench_prop"],row["ench_coeff"]):
            if typ==0:continue
            if (typ!=KIND or property_id not in MAPPING or
                    amount<0 or coeff<0 or
                    (amount==0 and coeff==0 and not (
                        oil_application and row["id_spell"]>0))):
                exact=False
                reasons.append("NOT_A_PURE_STATIC_CHMV_COMPONENT")
                continue
            known_stat_count+=1
            stat=MAPPING[property_id]
            if needs_player_numeric or row["id_scaling"] not in (0,-1):
                # v296 must never approximate the SimC-owned negative
                # spell-scaling ID/coefficient, even when a tooltip says 16.
                exact=False
                reasons.append("SIMC_ITEM_ENCHANT_SCALING_REQUIRED")
                scaled[stat]={"dbc_base_amount":amount,
                              "simc_scaling_id":row["id_scaling"],
                              "simc_coefficient":coeff,
                              **({"simc_enchant_spell_id":row["id_spell"]}
                                 if oil_application else {})}
            else:
                vector[stat]+=amount
        if not known_stat_count:
            exact=False;reasons.append("NO_STATIC_CHMV_COMPONENT")
        # This rejects a generated row with a minimum/maximum item level
        # outside its actual game's usable range only at application time.
        # Do not infer player weapon eligibility from the numerical record.
        options.append({
          "enchant_id":ident,
          "status":STATUS if exact else PENDING,
          "static_CHMV_vector":dict(vector) if exact else None,
          "unresolved_simc_scaled_static_stats":scaled,
          "source_min_ilevel":row["min_ilevel"],
          "source_max_ilevel":row["max_ilevel"],
          "source_reason_codes":sorted(set(reasons)),
          "source_unbuffed":True,
          "native_buffed_stats_not_used_for_O":True,
          "weapon_hand_verified":False,
          "physical_item_verified":False,
          "user_selectable":False,
        })
    doc={"schema":SCHEMA,"game_build":game_build,
         "simc_revision":simc_revision,
         "source_path":enchant.FRESH_FIXED_PATHS[
             "spell_item_enchantment.inc"],
         "source_sha256":sha(raw),
         "source_git_blob_sha1":enchant.git_blob_sha(raw),
         "selected_enchant_ids":sorted(wanted),
         "items":options,
         "native_calls":0,"network_calls":0,
         **({"exact_enchant_source_rows":[rows[i] for i in sorted(wanted)]}
            if include_source_rows else {}),
         "source_unbuffed":True,
         "no_effect_mechanism_reimplementation":True,
         "user_selectable":False,"O":None,"environment_ready":False}
    return {**doc,"manifest_sha256":sha(canonical(doc).encode("utf8"))}

def has_pinned_dbc(source):
    return (type(source) is dict and
            (source.get("status")=="PINNED_V211_AND_GENERATED_SOURCES_SEALED" or
             (type(source.get("shared_dbc")) is dict and
              source["shared_dbc"].get("status")=="PINNED_SHARED_DBC_SEALED")))


def from_v275(*,pinned_source,stage_root,game_build,
              simc_revision,enchant_ids,oil_application=False,
              include_source_rows=False):
    """Consume the original v275 compiled source from its v217 workspace.

    Fail-closed on source drift. No network, Native, new DB, or extra Gate.
    """
    if (has_pinned_dbc(pinned_source) and
            pinned_source.get("status")!="PINNED_V211_AND_GENERATED_SOURCES_SEALED"):
        shared=pinned_source["shared_dbc"]
        stage=shared.get("source_stage") or {}
        need(shared.get("game_build")==game_build and
             shared.get("simc_revision")==simc_revision and
             stage.get("status") in ("EXECUTED_AND_SEALED","REUSED_VERIFIED",
                                      "RECOVERED_VERIFIED") and
             type(stage.get("receipt_sha256")) is str and
             SHA.fullmatch(stage["receipt_sha256"]),
             "O_RAW_PINNED_SHARED_DBC_IDENTITY_REQUIRED")
        try:
            raw,record,_=pinned.load_shared_dbc(root=pathlib.Path(stage_root).resolve(),
                build=game_build,revision=simc_revision,
                expected_receipt=stage["receipt_sha256"])
        except (ValueError,OSError,KeyError,TypeError) as exc:
            raise OilSourceBlocked("O_RAW_SHARED_DBC_INVALID:"+str(exc)) from exc
        answer=extract(generated_text=raw.decode("utf8"),game_build=game_build,
            simc_revision=simc_revision,enchant_ids=enchant_ids,
            original_git_blob_sha1=record["git_blob_sha1"],
            oil_application=oil_application,include_source_rows=include_source_rows)
        need(answer["source_sha256"]==record["sha256"],"O_RAW_SHARED_DBC_SHA_DRIFT")
        return answer
    need(type(pinned_source) is dict and
         pinned_source.get("status")=="PINNED_V211_AND_GENERATED_SOURCES_SEALED"
         and pinned_source.get("simc_revision")==simc_revision
         and type(pinned_source.get("source_stage")) is dict
         and pinned_source["source_stage"].get("status") in
             ("EXECUTED_AND_SEALED","REUSED_VERIFIED","RECOVERED_VERIFIED"),
         "O_RAW_PINNED_V275_SOURCE_REQUIRED")
    root=pathlib.Path(stage_root).resolve()
    folder=pathlib.Path(pinned_source["source_dir"]).resolve()
    path=pathlib.Path(pinned_source["manifest_path"]).resolve()
    need(folder.is_dir() and not folder.is_symlink() and
         path.is_file() and not path.is_symlink() and
         path.parent==folder and folder.is_relative_to(root),
         "O_RAW_SOURCE_FILES_OUTSIDE_STAGE")
    manifest=json.loads(path.read_text(encoding="utf8"))
    # Reuse v211's original full v275 source SHA/build authentication.
    sources,receipts=enchant.load_fresh_sources(
        folder,manifest,game_build=game_build,
        simc_revision=simc_revision)
    original=receipts["spell_item_enchantment.inc"]
    answer=extract(
        generated_text=sources["spell_item_enchantment.inc"],
        game_build=game_build,simc_revision=simc_revision,
        enchant_ids=enchant_ids,
        original_git_blob_sha1=original["git_blob_sha1"],
        oil_application=oil_application,include_source_rows=include_source_rows)
    need(answer["source_sha256"]==original["sha256"],
         "O_RAW_V275_SOURCE_SHA_DRIFT")
    return answer


# Research-only dependency projection. No admission, numeric calculation,
# cache writes or changes to the default extract/project paths. The revision
# is supplied by the developer after reviewing its SimC dependency chain.
def research_player_scaled_scope(*,source,enchant_id,effective_player_level,
                                 audited_revision):
    """Candidate reuse key for pure player-level-scaled CHMV enchantments.

    Caller must supply the actual effective player level (including timewalk),
    not a weapon ilevel. Source must be the original authenticated v296
    extraction with include_source_rows=True. This does not authenticate the
    binary, certify applicability, or prove equality of measured vectors.
    Keep the old Native pair as the numeric owner and provenance.
    """
    if (type(source) is not dict or source.get("schema")!=SCHEMA
            or source.get("source_unbuffed") is not True
            or type(audited_revision) is not str
            or REV.fullmatch(audited_revision) is None
            or source.get("simc_revision")!=audited_revision
            or type(effective_player_level) is not int
            or not 1<=effective_player_level<=100
            or type(enchant_id) is not int):
        return None
    if source.get("manifest_sha256")!=sha(canonical({
            k:v for k,v in source.items() if k!="manifest_sha256"
            }).encode("utf8")):
        return None
    originals=[r for r in source.get("exact_enchant_source_rows",[])
               if r.get("id")==enchant_id]
    options=[r for r in source.get("items",[])
             if r.get("enchant_id")==enchant_id]
    if len(originals)!=1 or len(options)!=1:
        return None
    row,option=originals[0],options[0]
    # Only the audited no-linked-spell fallback of
    # item_database::item_enchantment_effect_stats(player,...). A linked
    # spell, mixed effect or profession condition needs its original route.
    if (row["id_spell"]!=0 or row["id_gem"]!=0
            or row["req_skill"]!=0 or row["req_skill_value"]!=0
            or row["id_scaling"]==0
            or option.get("source_reason_codes")!=[
                "SIMC_ITEM_ENCHANT_SCALING_REQUIRED"]
            or not option.get("unresolved_simc_scaled_static_stats")):
        return None
    cap=row["max_scaling_level"]
    level=min(effective_player_level,cap) if cap>0 else effective_player_level
    # The exact DBC source is retained as provenance. Weapon masks, hand
    # and min/max weapon ilevel still need the existing applicability check.
    # No character name, spec, race, talents, other gear or full profile SHA.
    return {"schema":"research_player_scaled_CHMV_scope_v1",
            "game_build":source["game_build"],
            "simc_revision":audited_revision,
            "enchant_id":enchant_id,
            "scaling_id":row["id_scaling"],
            "effective_scaling_level":level,
            "enchant_source_sha256":source["source_sha256"]}


# Source path audit, not an item/season rating whitelist. Unknown revisions
# keep the original Native path until the dependency chain is reviewed.
AUDITED_PLAYER_SCALING_REVISIONS=frozenset((
    "ad4ae62e518c48fa2f7306c58f968a4d9bbb2eec",
    "801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e",
    # PERF56: 75d9aed audited against 801e4fd (32 commits). Pure
    # player-level STAT path and precombat item sum unchanged; class/APL/
    # buff/pet changes do not alter that calculation. Same-build source
    # row and original measured level/binary/hand proof still required.
    "75d9aed5cea43212684dc3a05ee7f008ae2c40b7",
))
REUSABLE_SCOPE_SCHEMA="v296_measured_player_scaled_CHMV_scope_v1"


# Research-only successor to the revision allowlist. These are exact Git
# blob identities of the reviewed dependency files at the actual installed
# 801e4fd trial, not expected item values. Other code (including class
# modules) can still change behavior; equal files are a candidate, NOT
# automatic runtime approval. Keep v297 and the existing binary binding.
PLAYER_SCALING_DEPENDENCY_ANCHOR = "801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
PLAYER_SCALING_DEPENDENCY_BLOBS = {
    "engine/dbc/sc_item_data.cpp": "7c043b5c68b0d5dbb85fa3d3ccb08f34a6464776",
    "engine/dbc/sc_const_data.cpp": "a26486161e22a1a0f950ede863e11b1dd924a093",
    "engine/item/enchants.cpp": "4876fc816c275844ad6da9be3ca026cdb4a52090",
    "engine/item/item.cpp": "714ff10ae2b988b0fa9c340cf83f731c313acb22",
    "engine/player/player.cpp": "80785e8f050b429f28c8d537c72955b767079dee",
    "engine/util/util.cpp": "66e74317a9934494ce94c98fe54f61f7cf2ee410",
    "engine/sc_enums.hpp": "8afd35934b0ddfdec399841d45f8ed83c524f457",
    "engine/dbc/spell_item_enchantment.hpp": "2240b612698da2a08a1f2e7d31cb6f4dfaa99bbf",
    "engine/dbc/generated/spell_item_enchantment.inc": "15988e648b94becc602003a0148982865d49ecd7",
    "engine/dbc/generated/sc_scale_data.inc": "ae3d998d677dd1401c4ab18dc7fad36f9384bd19",
    "engine/dbc/generated/temporary_enchant.inc": "bd58624bea27ab3c5ba546a2c1b3a82fd4412a2b",
}

def classify_player_scaling_dependency_blobs(*,revision,metadata):
    """Compare exact relevant source paths, not a revision-name whitelist.

    Input is original v275 pinned_git_blobs metadata. This is an offline
    classification, not authentication of arbitrary caller metadata,
    numeric ownership, installed proof or permission to cross binary reuse.
    """
    need(type(revision) is str and REV.fullmatch(revision),
         "O_DEPENDENCY_REVISION_INVALID")
    expected=PLAYER_SCALING_DEPENDENCY_BLOBS
    observed={}; missing=[]
    for path in sorted(expected):
        row=metadata.get(path) if type(metadata) is dict else None
        if (type(row) is not dict or row.get("path")!=path or
                type(row.get("sha")) is not str or not REV.fullmatch(row["sha"]) or
                type(row.get("size")) is not int or not 0<row["size"]<=enchant.MAX_SOURCE):
            missing.append(path)
        else:
            observed[path]=row["sha"]
    unexpected=sorted(set(metadata)-set(expected)) if type(metadata) is dict else []
    changed=[path for path in observed if observed[path]!=expected[path]]
    code=[path for path in changed if not path.startswith("engine/dbc/generated/")]
    data=[path for path in changed if path.startswith("engine/dbc/generated/")]
    status=("DEPENDENCY_EVIDENCE_INCOMPLETE" if missing or unexpected else
            "DEPENDENCY_CODE_CHANGED" if code else
            "DEPENDENCY_DATA_CHANGED" if data else
            "DEPENDENCY_FILES_IDENTICAL_CANDIDATE_ONLY")
    doc={"schema":"v296_player_scaling_dependency_candidate_v1",
         "anchor_revision":PLAYER_SCALING_DEPENDENCY_ANCHOR,
         "target_revision":revision,"status":status,
         "observed_git_blobs":observed,"missing_paths":missing,
         "unexpected_paths":unexpected,"changed_code_paths":code,
         "changed_data_paths":data,
         "runtime_reuse_authorized":False,"numeric_owner_changed":False,
         "native_calls":0}
    return {**doc,"manifest_sha256":sha(canonical(doc).encode("utf8"))}

def inspect_player_scaling_dependencies(*,revision,transport=None,tree_cache=None):
    """Developer/environment-time candidate lookup via the existing v275 tree.

    No raw blob download, native measurement, file writes or per-user calls.
    Pass an existing tree_cache to reuse directory lookups. A failed optional
    lookup must remain pending at its future caller, never block base Build.
    """
    need(type(revision) is str and REV.fullmatch(revision),
         "O_DEPENDENCY_REVISION_INVALID")
    paths={path:path for path in PLAYER_SCALING_DEPENDENCY_BLOBS}
    calls=0
    def fetch(req,timeout):
        nonlocal calls
        calls+=1
        return (pinned.seed.urlopen if transport is None else transport)(req,timeout=timeout)
    try:
        metadata=pinned.pinned_git_blobs(revision=revision,paths=paths,
                                       transport=fetch,tree_cache=tree_cache)
    except (OSError,ValueError,TypeError,KeyError):
        metadata={}
    return {"candidate":classify_player_scaling_dependency_blobs(
                revision=revision,metadata=metadata),"network_calls":calls}

def player_level_mode(profile):
    """Narrow generated-profile scope; reject effective-level/data overrides."""
    if type(profile) is not str:return None
    levels=[]
    for line in profile.splitlines():
        key,sep,value=line.strip().partition("=")
        key=key.strip().lower()
        if not sep:continue
        if key=="level":
            if not re.fullmatch(r"[1-9]\d?",value.strip()):return None
            levels.append(int(value.strip()))
        elif (key in ("timewalk","ptr","copy","scale_to_itemlevel",
                      "scale_itemlevel_down_only","spell_data","dbc_override")
              or key.startswith(("profileset.","override.spell","override.item",
                                 "dbc.","hotfix.","spell_data."))):
            return None
    if len(levels)>1:return None
    return {"mode":"explicit","level":levels[0]} if levels else {"mode":"compiled_default"}

def measured_player_scaled_scope(*,source,measurement,oil):
    """Project only existing v297 evidence after its normal owner checks."""
    rev=source.get("simc_revision")
    observed=measurement.get("observed_player_level_scope")
    if rev not in AUDITED_PLAYER_SCALING_REVISIONS or type(observed) is not dict:
        return None
    key=research_player_scaled_scope(source=source,
        enchant_id=measurement.get("enchant_id"),
        effective_player_level=observed.get("effective_player_level"),
        audited_revision=rev)
    if key is None:return None
    proof={"schema":REUSABLE_SCOPE_SCHEMA,"numeric_key":key,
           "observed_level_scope":observed,
           "binary_sha256":measurement.get("binary_sha256"),
           "source_profile_sha256":measurement.get("source_profile_sha256"),
           "native_case_receipt_sha256":measurement.get("native_case_receipt_sha256"),
           "physical_item_id":oil.get("physical_item_id"),
           "simc_input_token":oil.get("simc_input_token"),
           "static_CHMV_vector":measurement.get("static_CHMV_vector_unadmitted")}
    if (measurement.get("status")!="SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY"
            or measurement.get("talent_buffed_stats_not_used") is not True
            or measurement.get("game_build")!=source.get("game_build")
            or measurement.get("simc_revision")!=rev
            or measurement.get("simc_input_token")!=oil.get("simc_input_token")
            or not valid_measured_player_scaled_scope(proof,oil)):
        return None
    return proof

def valid_measured_player_scaled_scope(proof,oil,*,game_build=None,revision=None):
    """Structural check inside the existing authenticated v212 owner."""
    if type(proof) is not dict or set(proof)!={"schema","numeric_key",
        "observed_level_scope","binary_sha256","source_profile_sha256",
        "native_case_receipt_sha256","physical_item_id","simc_input_token",
        "static_CHMV_vector"} or proof.get("schema")!=REUSABLE_SCOPE_SCHEMA:
        return False
    k=proof["numeric_key"]; observed=proof["observed_level_scope"]
    if type(k) is not dict or set(k)!={"schema","game_build","simc_revision",
        "enchant_id","scaling_id","effective_scaling_level","enchant_source_sha256"}:
        return False
    if type(observed) is not dict or set(observed)!={"mode","effective_player_level"}:
        return False
    level=observed["effective_player_level"]
    receipts=proof["native_case_receipt_sha256"]
    return (k["schema"]=="research_player_scaled_CHMV_scope_v1"
        and type(k["simc_revision"]) is str
        and k["simc_revision"] in AUDITED_PLAYER_SCALING_REVISIONS
        and (revision is None or k["simc_revision"]==revision)
        and type(k["game_build"]) is str and bool(k["game_build"])
        and (game_build is None or k["game_build"]==game_build)
        and type(k["enchant_id"]) is int and k["enchant_id"]>0
        and type(k["scaling_id"]) is int and k["scaling_id"]!=0
        and type(level) is int and 1<=level<=100
        and observed["mode"] in ("compiled_default","explicit")
        and type(k["effective_scaling_level"]) is int
        and 1<=k["effective_scaling_level"]<=level
        and type(receipts) is list and len(receipts)==2
        and all(type(x) is str and SHA.fullmatch(x) for x in
            [proof["binary_sha256"],proof["source_profile_sha256"],
             k["enchant_source_sha256"],*receipts])
        and all(proof[name]==oil.get(name) for name in
            ("physical_item_id","simc_input_token","static_CHMV_vector")))

def reusable_player_scaled_scope_reason(proof,oil,*,profile,binary_sha256,
                                        game_build,revision):
    """No numeric recalculation; a mismatch retains the existing pair."""
    if not valid_measured_player_scaled_scope(proof,oil,
            game_build=game_build,revision=revision):
        return "SCOPED_SOURCE_MISSING_OR_MISMATCH"
    if proof["binary_sha256"]!=binary_sha256:return "SCOPED_BINARY_MISMATCH"
    mode=player_level_mode(profile)
    if mode is None:return "SCOPED_LEVEL_OR_DATA_OVERRIDE"
    observed=proof["observed_level_scope"]
    if mode["mode"]=="compiled_default":
        if observed["mode"]!="compiled_default":return "SCOPED_LEVEL_MODE_MISMATCH"
    elif mode["level"]!=observed["effective_player_level"]:
        # Keep the first runtime version narrow. The source-level key may
        # prove equal caps later; an unequal explicit level uses old path.
        return "SCOPED_EFFECTIVE_LEVEL_MISMATCH"
    return "REUSE_VERIFIED_STATIC_SCOPE"

def project_source_oils(*,source,worklist,native_numeric,
                        scaled_simc_gear_measurements=None):
    """Replace buffed-JSON2 oil candidates with original unbuffed DBC points.

    Reuses exact v281 physical-item work orders. Other v278 numeric families
    (including F) remain on their unchanged native path. No product admission.
    """
    need(type(source) is dict and source.get("schema")==SCHEMA and
         source.get("source_unbuffed") is True and
         type(source.get("items")) is list and
         type(worklist) is dict and type(worklist.get("oil")) is list and
         type(native_numeric) is dict and
         native_numeric.get("status")==
             "PHYSICAL_ITEM_SIMC_F_O_CANDIDATES_UNADMITTED",
         "O_RAW_PROJECT_SOURCE_AND_NATIVE_REQUIRED")
    # Optional original SimC precombat gear measurements are stage-owned,
    # never user-provided rating inputs. Their only use here is to resolve
    # v296's explicitly scaled DBC rows without copying talent-buffed JSON2.
    native=scaled_simc_gear_measurements or []
    need(type(native) is list and len(native)<=2,
         "O_RAW_PROJECT_NATIVE_GEAR_MEASUREMENTS_INVALID")
    by_native={}
    for sample in native:
        need(type(sample) is dict and
             type(sample.get("physical_item_id")) is int and
             sample.get("selected_hand") in ("main_hand","off_hand") and
             type(sample.get("measurement")) is dict,
             "O_RAW_PROJECT_NATIVE_GEAR_SELECTION_INVALID")
        key=(sample["physical_item_id"],sample["selected_hand"])
        need(key not in by_native,"O_RAW_PROJECT_NATIVE_GEAR_DUPLICATE")
        by_native[key]=sample["measurement"]
    by_id={r["enchant_id"]:r for r in source["items"]}
    need(len(by_id)==len(source["items"]) and
         set(by_id)==set(source["selected_enchant_ids"]),
         "O_RAW_PROJECT_SOURCE_ID_DRIFT")
    old={ (r["physical_item_id"],r["selected_hand"]):r
          for r in native_numeric.get("oil",[]) }
    need(len(old)==len(native_numeric.get("oil",[])),
         "O_RAW_PROJECT_DUPLICATE_OLD_NATIVE")
    result=[];seen=set()
    for selected in worklist["oil"]:
        need(type(selected) is dict and
             selected.get("kind")=="temporary_enchant" and
             selected.get("selected_hand") in ("main_hand","off_hand") and
             type(selected.get("physical_item_id")) is int and
             selected["physical_item_id"]>0 and
             type(selected.get("simc_enchant_id")) is int and
             selected["simc_enchant_id"]>0 and
             type(selected.get("source_candidate_sha256")) is str and
             SHA.fullmatch(selected["source_candidate_sha256"]) and
             type(selected.get("source_stage_receipt_sha256")) is str and
             SHA.fullmatch(selected["source_stage_receipt_sha256"]) and
             type(selected.get("simc_input_token")) is str and
             type(selected.get("crafting_quality")) is int,
             "O_RAW_PROJECT_V281_PHYSICAL_IDENTITY_REQUIRED")
        key=(selected["physical_item_id"],selected["selected_hand"])
        need(key not in seen,"O_RAW_PROJECT_DUPLICATE_PHYSICAL_HAND")
        seen.add(key)
        origin=by_id.get(selected["simc_enchant_id"])
        need(origin is not None,
             "O_RAW_PROJECT_ENCHANT_ID_NOT_IN_SEALED_SOURCE")
        prev=old.get(key)
        if prev is not None:
            need(all(prev.get(k)==v for k,v in (
                ("simc_enchant_id",selected["simc_enchant_id"]),
                ("simc_input_token",selected["simc_input_token"]),
                ("crafting_quality",selected["crafting_quality"]),
                ("physical_item_source_candidate_sha256",
                 selected["source_candidate_sha256"]),
                ("physical_item_source_stage_sha256",
                 selected["source_stage_receipt_sha256"]))),
                 "O_RAW_PROJECT_ORIGINAL_V281_V278_IDENTITY_DRIFT")
        vector=origin["static_CHMV_vector"]
        from_simc=None
        if vector is None and key in by_native:
            from_simc=by_native[key]
            need(origin["source_reason_codes"]==[
                    "SIMC_ITEM_ENCHANT_SCALING_REQUIRED"] and
                 from_simc.get("schema")==
                    "v297_sealed_simc_oil_precombat_gear_delta_v1" and
                 from_simc.get("status")==
                    "SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY" and
                 from_simc.get("game_build")==source["game_build"] and
                 from_simc.get("simc_revision")==source["simc_revision"] and
                 from_simc.get("enchant_id")==selected["simc_enchant_id"] and
                 from_simc.get("simc_input_token")==selected["simc_input_token"] and
                 from_simc.get("selected_hand")==selected["selected_hand"] and
                 type(from_simc.get("representative_weapon_id")) is int and
                 from_simc["representative_weapon_id"]>0 and
                 type(from_simc.get("target_ilevel")) is int and
                 1<=from_simc["target_ilevel"]<=1000 and
                 from_simc.get("talent_buffed_stats_not_used") is True and
                 type(from_simc.get("binary_sha256")) is str and
                 SHA.fullmatch(from_simc["binary_sha256"]) and
                 type(from_simc.get("source_profile_sha256")) is str and
                 SHA.fullmatch(from_simc["source_profile_sha256"]) and
                 type(from_simc.get("native_case_receipt_sha256")) is list and
                 len(from_simc["native_case_receipt_sha256"])==2 and
                 all(type(h) is str and SHA.fullmatch(h)
                     for h in from_simc["native_case_receipt_sha256"]),
                 "O_RAW_PROJECT_SIMC_SCALED_SOURCE_IDENTITY_DRIFT")
            measured=from_simc["static_CHMV_vector_unadmitted"]
            need(type(measured) is dict and set(measured)==set(STATS) and
                 all(type(v) is int and v>=0 for v in measured.values()) and
                 sum(measured.values())>0 and
                 set(k for k,v in measured.items() if v>0)==
                    set(origin["unresolved_simc_scaled_static_stats"]),
                 "O_RAW_PROJECT_SIMC_SCALED_STAT_KIND_DRIFT")
            vector=dict(measured)
        # Preserve the discrepancy for diagnosis; NEVER use the 16/17-like
        # buffed delta as the selected static O rating or force equality.
        observed=prev.get("buffed_CHMV_observation_unadmitted") if prev else None
        result.append({
          "kind":"temporary_enchant",
          "physical_item_id":selected["physical_item_id"],
          "crafting_quality":selected["crafting_quality"],
          "simc_input_token":selected["simc_input_token"],
          "simc_enchant_id":selected["simc_enchant_id"],
          "selected_hand":selected["selected_hand"],
          "game_build":source["game_build"],
          "simc_revision":source["simc_revision"],
          "physical_item_source_stage_sha256":
              selected["source_stage_receipt_sha256"],
          "physical_item_source_candidate_sha256":
              selected["source_candidate_sha256"],
          "status":("SIMC_PRECOMBAT_GEAR_NUMBER_SOURCE_ONLY"
                    if from_simc is not None else
                    "SIMC_RAW_STATIC_NUMBER_SOURCE_ONLY"
                    if vector is not None else
                    "SIMC_RAW_NONSTATIC_OIL_SOURCE_PENDING"),
          "rating_candidate_unadmitted":dict(vector) if vector else None,
          "static_CHMV_vector_unadmitted":dict(vector) if vector else None,
          "static_O_unbuffed_source_sha256":source["source_sha256"],
          "source_min_ilevel":origin["source_min_ilevel"],
          "source_max_ilevel":origin["source_max_ilevel"],
          "buffed_CHMV_observation_unadmitted":observed,
          "buffed_snapshot_disagrees_with_raw_source":
              (observed != vector if observed is not None
               and vector is not None else None),
          "simc_native_receipt_sha256":(
              list(from_simc["native_case_receipt_sha256"])
              if from_simc is not None else
              list(prev.get("simc_native_receipt_sha256",[])) if prev else []),
          "static_O_original_SimC_precombat_binary_sha256":(
              from_simc["binary_sha256"] if from_simc is not None else None),
          "same_effect_quality_group_verified":False,
          "weapon_and_hand_applicability_verified":False,
          "budget_ownership_verified":False,
          "source_admitted":False,
          "environment_ready":False,
        })
    return {**native_numeric,"oil":result,
            "oil_O_source":"PINNED_SIMC_RAW_ITEM_ENCHANTMENT_NOT_BUFFED_JSON2",
            "oil_raw_source_sha256":source["source_sha256"],
            "O":None,"environment_ready":False}
