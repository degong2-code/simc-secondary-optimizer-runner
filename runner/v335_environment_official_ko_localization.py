#!/usr/bin/env python3
"""v335: official ko_KR names as an incremental Environment Build stage.

Only item IDs from already installed v212 original source/Policy-A choices and
validated *user-visible* seasonal gear can enter the worklist.  Name retrieval
never approves an item or alters G/J/F/O, SimC tokens or DPS-cache identity.
Unresolved optional names never turn a valid numeric environment into BLOCKED.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor

import v212_environment_manifest as manifests
import v167_product_season_gear_adapter as gear
import v332_blizzard_ko_item_labels as official
import v155_season_api_probe as blizzard

SCHEMA="v335_incremental_environment_ko_KR_names_v1"
BUILD=re.compile(r"\d+(?:\.\d+){3}\Z")
MAX_IDS=2048
MAX_FETCH=128
MAX_FILE=900_000
MAX_DISPLAY_CACHE_FILE=8_000_000
PREVIEW_ROLES=frozenset(("trinket","special_effect_gear_candidate"))
PREVIEW_FIELD="official_item_preview"
ROLES=frozenset((
    "trinket","special_effect_gear_candidate","selectable_stat_craft",
    "flask","ordinary_gem","special_gem","weapon_oil",
    "verified_enchant","verified_other_item","food","potion","augmentation",
    "embellishment_material"))
DETAIL_ROLES=frozenset(("food","potion","augmentation","flask","weapon_oil",
                        "ordinary_gem","special_gem","embellishment_material","verified_enchant"))
DETAIL_FIELDS=frozenset(("official_effect_ko","official_effect_source"))
NAME_FIELDS=frozenset(("item_id","name_ko","api_url",
                       "response_canonical_sha256"))
STATUS_READY="VERIFIED_OFFICIAL_NAMES_COMPLETE"
STATUS_PARTIAL="VERIFIED_NAMES_PARTIAL_PENDING"

class LocalizationBlocked(ValueError):
    pass

def need(ok,code):
    if not ok:raise LocalizationBlocked(code)

def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,
                      separators=(",",":"),allow_nan=False)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def _path(root,build):
    need(type(build) is str and BUILD.fullmatch(build) is not None,
         "GAME_BUILD_INVALID")
    root=pathlib.Path(root).resolve()
    return (root/"_fresh_season_sources"/("wago_"+build)/
            "localization"/"v335_official_ko_KR.json")

def _validate_row(row,allowed=None):
    need(type(row) is dict and NAME_FIELDS<=set(row) and
         set(row)<=(NAME_FIELDS|DETAIL_FIELDS|{PREVIEW_FIELD}) and
         (not DETAIL_FIELDS.intersection(row) or DETAIL_FIELDS<=set(row)),
         "ROW_FIELDS")
    if PREVIEW_FIELD in row:
        preview=row[PREVIEW_FIELD]
        need(type(preview) is dict and set(preview)=={"item_id","name","lines","preview_ilevel"}
             and preview["item_id"]==row["item_id"] and preview["name"]==row["name_ko"]
             and type(preview["lines"]) is list and len(preview["lines"])<=32
             and all(type(v) is str and 0<len(v)<=1200 for v in preview["lines"])
             and (preview["preview_ilevel"] is None or
                  type(preview["preview_ilevel"]) is int and preview["preview_ilevel"]>=0),
             "ROW_OFFICIAL_PREVIEW_INVALID")
    if DETAIL_FIELDS<=set(row):
        need(type(row["official_effect_ko"]) is str and
             len(row["official_effect_ko"])<=600 and
             row["official_effect_source"] in ("PREVIEW_ITEM_SPELL_DESCRIPTIONS",
                 "ITEM_DESCRIPTION","NO_COMPACT_OFFICIAL_DESCRIPTION") and
             bool(row["official_effect_ko"])==
                 (row["official_effect_source"]!="NO_COMPACT_OFFICIAL_DESCRIPTION"),
             "ROW_OFFICIAL_EFFECT_FIELDS_INVALID")
    i=row["item_id"]
    need(type(i) is int and 0<i<=999999999 and
         (allowed is None or i in allowed) and
         type(row["name_ko"]) is str and
         1<=len(row["name_ko"].strip())<=200 and
         row["name_ko"]==row["name_ko"].strip() and
         row["api_url"]==official.url_for(i) and
         type(row["response_canonical_sha256"]) is str and
         re.fullmatch("[a-f0-9]{64}",
                      row["response_canonical_sha256"]) is not None,
         "ROW_OFFICIAL_ID_OR_PROVENANCE_INVALID")
    return i

def _read(root,build):
    path=_path(root,build)
    if not path.exists():return None
    need(path.is_file() and not path.is_symlink() and
         0<path.stat().st_size<=MAX_DISPLAY_CACHE_FILE,"CACHE_FILE_INVALID")
    try:doc=json.loads(path.read_text(encoding="utf8"))
    except (OSError,ValueError) as exc:
        raise LocalizationBlocked("CACHE_JSON_INVALID") from exc
    need(type(doc) is dict and doc.get("schema")==SCHEMA and
         doc.get("game_build")==build and
         doc.get("locale")=="ko_KR" and
         doc.get("provider")=="BLIZZARD_OFFICIAL_GAME_DATA_API" and
         doc.get("api_namespace")=="static-kr" and
         type(doc.get("items")) is list and
         len(doc["items"])<=MAX_IDS and
         type(doc.get("requested_item_ids")) is list and
         type(doc.get("source_membership_sha256")) is str,
         "CACHE_SCHEMA_INVALID")
    seen=set()
    for row in doc["items"]:
        i=_validate_row(row)
        need(i not in seen,"CACHE_DUPLICATE_ITEM")
        seen.add(i)
    need(doc["items"]==sorted(doc["items"],key=lambda r:r["item_id"]) and
         doc["requested_item_ids"]==
             sorted(set(doc["requested_item_ids"])) and
         all(type(i) is int and 0<i<=999999999
             for i in doc["requested_item_ids"]),
         "CACHE_ORDER_OR_IDS_INVALID")
    digest=doc.get("manifest_sha256")
    body={k:v for k,v in doc.items() if k!="manifest_sha256"}
    need(type(digest) is str and digest==sha(canonical(body).encode("utf8")),
         "CACHE_MANIFEST_DRIFT")
    return doc

def read_display(root,build,ids):
    """Read-only exact ID/name/official description, never a runtime proof."""
    try:
        need(type(ids) in (set,list,tuple) and len(ids)<=MAX_IDS,
             "REQUESTED_IDS_INVALID")
        allowed=set(ids)
        need(all(type(i) is int and 0<i<=999999999 for i in allowed),
             "REQUESTED_ID_INVALID")
        doc=_read(root,build)
        if doc is None:return {}
        return {r["item_id"]:{"official_name_ko":r["name_ko"],
                    **({k:r[k] for k in DETAIL_FIELDS} if DETAIL_FIELDS<=set(r) else {}),
                    **({PREVIEW_FIELD:r[PREVIEW_FIELD]} if PREVIEW_FIELD in r else {})}
                for r in doc["items"] if r["item_id"] in allowed}
    except (LocalizationBlocked,OSError,TypeError,ValueError):
        return {}

def read_names(root,build,ids):
    """Compatibility name projection; same existing cache, no network."""
    return {i:r["official_name_ko"] for i,r in read_display(root,build,ids).items()}

def effect_display_status(row):
    """Conservative display classification, not a mechanic or language proof.

    Keep original source rows intact, including negative observations.
    A Hangul-bearing complete-looking description is a usable candidate,
    not proof of correct target-ilvl effect values.
    """
    if not DETAIL_FIELDS<=set(row):return "NOT_OBSERVED"
    text=row.get("official_effect_ko","")
    if not text.strip():return "EMPTY"
    if re.search(r"\$@|\$(?:s|d|t|m|o|a|b|h|u|k)\d+|\$\d+s\d+",text,re.I):
        return "UNRESOLVED_REFERENCE"
    if not re.search(r"[가-힣]",text):return "KOREAN_UNCONFIRMED"
    rest=re.sub(r"경매장에서 거래할 수 있습니다[.!]?","",text)
    rest=re.sub(r"[가-힣]+[을를] 보유한 플레이어가 제작합니다[.!]?","",rest).strip()
    if not rest or rest==row.get("official_name_ko",row.get("name_ko")):
        return "BOILERPLATE_ONLY"
    return "KOREAN_TEXT_AVAILABLE"



def _linked_material_spell_ids(source,options,wanted):
    """Exact selected material -> sealed bonus/effect -> generated spell ID."""
    result={}
    for token,row in options.items():
        iid=row.get("material_item_id")
        if iid not in wanted:continue
        matches=[]
        for family in source["material_options"]:
            if family.get("preferred_physical_item_id")!=iid:continue
            if len(family.get("simc_rows",[]))!=1:continue
            effect=family["simc_rows"][0]
            if (effect.get("name_enUS")!=row.get("name") or
                effect.get("bonus_id")!=row.get("bonus_id") or
                effect.get("item_effect_id")!=row.get("item_effect_id") or
                family.get("bonus_effect_ids")!=[row["item_effect_id"]] or
                family.get("bonus_types")!=[23] or
                sum(m["physical"]["item_id"]==iid for m in family["physical_family"])!=1):
                continue
            sid=effect.get("spell_id")
            if type(sid) is int and sid>0:matches.append(sid)
        if len(matches)==1:
            if iid in result and result[iid]!=matches[0]:return {}
            result[iid]=matches[0]
    return result


def _literal_linked_spell_detail(spell_id,texts):
    """Display only; do not evaluate numeric coefficients or conditionals."""
    import v211_enchant_source_effect_classification as classifier
    raw=classifier.resolve_spelltext(spell_id,texts)
    if not isinstance(raw,str):return None
    # Simple numeric placeholders have no independently verified value.
    # Leave the surrounding source wording intact, reject other grammar.
    text=re.sub(r"\$(?:\d+)?(?:[sdmtobahuk])\d+\b","[수치 미확인]",raw,flags=re.I)
    text=" ".join(text.split())
    if not text or "$" in text or len(text)>600:return None
    return text


def linked_embellishment_display(root,build,installed_sha,wanted):
    """Read only existing sealed sources. No arbitrary URLs, DB2, or Native.

    The exact v848 installed registry authenticates the material and original
    projection. Verify only the v275 manifest and spelltext bytes, not all
    the large compiler inputs. Failure leaves the original display untouched.
    """
    import v848_embellishment_recipe_source as emb
    import v217_stage_execution_engine as stages
    import v275_pinned_simc_compiler_inputs as pinned
    import v211_enchant_source_effect_classification as classifier
    try:
        if not wanted or len(wanted)>MAX_IDS:return {}
        stage_root=pathlib.Path(root)/"_fresh_season_sources"/("wago_"+build)
        install_path=stage_root/"fresh_source"/("v212_installed_"+installed_sha[:20]+".json")
        doc,_=manifests.read_json(install_path)
        manifests.verify_fresh_installed_environment(doc)
        need(doc["manifest_sha256"]==installed_sha and doc["game_build"]==build,
             "LINKED_DISPLAY_INSTALL_SCOPE")
        registry=doc.get("installed_embellishments")
        if registry is None:registry=emb.read_installed_attachment(stage_root,doc)
        if not registry:return {}
        emb.verify_installed_options(registry,game_build=build,
            simc_revision=doc["simc_revision"],catalog_sha=doc["source_catalog_manifest_sha256"])
        candidates=sorted((stage_root/".stage_receipts").glob("embellishment-source-*.json"))
        if len(candidates)>64:return {}
        source=None
        for path in candidates:
            sid=path.stem
            if not re.fullmatch(r"embellishment-source-[a-f0-9]{24}",sid):continue
            stamp=stages._read_receipt(path)
            if stamp.get("receipt_sha256")!=registry["source_receipt_sha256"]:continue
            rel="source/"+sid+".json"
            files,_=stages._safe_paths(stage_root,sid,{"candidate":rel})
            p=files["candidate"][1]
            need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=25_000_000,
                 "LINKED_DISPLAY_SOURCE_SIZE")
            raw=p.read_bytes()
            need(stamp.get("status")=="COMPLETE" and
                 stamp.get("outputs",{}).get("candidate")=={
                     "path":rel,"size":len(raw),"sha256":sha(raw)} and
                 sha(raw)==registry["source_candidate_sha256"],"LINKED_DISPLAY_SOURCE_SHA")
            source=json.loads(raw)
            identity=source["source_identity"]
            need(source["schema"]==emb.SCHEMA and
                 source["status"]=="RECIPE_OUTPUT_SOURCE_PROJECTED" and
                 source["game_build"]==build and source["simc_revision"]==doc["simc_revision"] and
                 identity["game_build"]==build and identity["simc_revision"]==doc["simc_revision"] and
                 sid=="embellishment-source-"+sha(stages.canonical(identity).encode("utf8"))[:24],
                 "LINKED_DISPLAY_SOURCE_SCOPE")
            stages._check_identity(stamp,sid,"embellishment-recipe-source-v1",
                stages._input_sha(sid,"embellishment-recipe-source-v1",identity),files)
            break
        if source is None:return {}
        links=_linked_material_spell_ids(source,registry["options"],wanted)
        if not links:return {}
        variants=(("fresh-pinned-v211-and-permanent-inputs","v275-git-tree-reuse-v1"),
            ("fresh-pinned-v211-from-four-subclass-consumables","v275-git-tree-reuse-four-class-v1"),
            ("fresh-pinned-v211-from-other-consumables","v275-git-tree-reuse-real-other-v1"))
        for sid,version in variants:
            path=stage_root/".stage_receipts"/(sid+".json")
            if not path.is_file():continue
            stamp=stages._read_receipt(path)
            if (stamp.get("status")!="COMPLETE" or stamp.get("stage_id")!=sid or
                stamp.get("stage_version")!=version or stamp.get("output_paths")!=pinned.OUTPUTS):
                continue
            files,_=stages._safe_paths(stage_root,sid,pinned.OUTPUTS)
            # Read each of the two required outputs only once; the raw
            # SHA serves both the sealed-stage and Git manifest checks.
            manifest_rel,manifest_path=files["manifest"]
            if (not manifest_path.is_file() or manifest_path.is_symlink() or
                    not 0<manifest_path.stat().st_size<=MAX_FILE):continue
            manifest_raw=manifest_path.read_bytes()
            if stamp["outputs"].get("manifest")!={"path":manifest_rel,
                "size":len(manifest_raw),"sha256":sha(manifest_raw)}:continue
            manifest=json.loads(manifest_raw)
            if (manifest.get("schema")!=classifier.FRESH_SOURCE_SCHEMA or
                manifest.get("game_build")!=build or
                manifest.get("simc_revision")!=doc["simc_revision"]):continue
            record=manifest["files"]["spelltext_data.inc"]
            spell_rel,spell_path=files["spelltext_data.inc"]
            if (not spell_path.is_file() or spell_path.is_symlink() or
                not 0<spell_path.stat().st_size<=classifier.MAX_SOURCE):continue
            raw=spell_path.read_bytes()
            spell_sha=sha(raw)
            if stamp["outputs"].get("spelltext_data.inc")!={"path":spell_rel,
                "size":len(raw),"sha256":spell_sha}:continue
            need(len(raw)<=classifier.MAX_SOURCE and len(raw)==record["size_bytes"] and
                 spell_sha==record["sha256"] and classifier.git_blob_sha(raw)==record["git_blob_sha1"] and
                 record["source_path"]==classifier.FRESH_FIXED_PATHS["spelltext_data.inc"],
                 "LINKED_DISPLAY_SPELLTEXT_SHA")
            text=raw.decode("utf8")
            need(classifier.build_from_header(text,"spelltext_data.inc")==build,
                 "LINKED_DISPLAY_SPELLTEXT_BUILD")
            descriptions=classifier.parse_spelltexts(text)
            result={}
            for iid,spell in links.items():
                detail=_literal_linked_spell_detail(spell,descriptions)
                if detail:result[iid]=detail
            return result
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError,
            stages.StageExecutionBlocked):
        pass
    return {}


def official_description(document):
    """Retain complete compact official text; never parse or scale effects."""
    def localized(value):
        if type(value) is dict:value=value.get("ko_KR")
        return " ".join(value.split()) if type(value) is str else ""
    preview=document.get("preview_item")
    preview=preview if type(preview) is dict else {}
    spells=preview.get("spells")
    lines=[]
    if type(spells) is list and spells:
        if len(spells)<=24:
            for row in spells:
                desc=localized(row.get("description")) if type(row) is dict else ""
                if not desc:
                    lines=[]
                    break
                if desc not in lines:lines.append(desc)
        text=" / ".join(lines)
        if text and len(text)<=600:
            return {"official_effect_ko":text,
                    "official_effect_source":"PREVIEW_ITEM_SPELL_DESCRIPTIONS"}
    else:
        text=localized(preview.get("description")) or localized(document.get("description"))
        if text and len(text)<=600:
            return {"official_effect_ko":text,"official_effect_source":"ITEM_DESCRIPTION"}
    return {"official_effect_ko":"","official_effect_source":"NO_COMPACT_OFFICIAL_DESCRIPTION"}

def verified_enchant_scroll_ids(stage_root,installed,source_catalog):
    """Recover only the physical scroll whose existing quality proof matches.

    Callers already authenticated the exact v212 and v213. Old installs
    contain the quality SHA, not the physical item ID. Reuse v607's original
    comparison against sealed compact v191/v583 outputs; no DB2 or Native.
    """
    if type(source_catalog) is not dict:
        return {}
    try:
        import v216_environment_build_coordinator as build
        import v217_stage_execution_engine as stages
        stage_root=pathlib.Path(stage_root)
        if (stage_root.is_symlink() or
            any(source_catalog.get(k)!=installed.get(k)
                for k in ("game_build","simc_revision")) or
            source_catalog.get("manifest_sha256")!=
                installed.get("source_catalog_manifest_sha256")):
            return {}
        wanted={r["enchant_id"]:r["quality_source_sha256"]
                for r in installed["published_verified_options"]
                if r.get("ui_selectable") is True}
        if not wanted:return {}
        receipt_root=stage_root/".stage_receipts"
        if receipt_root.is_symlink():return {}
        v191=stages._read_receipt(receipt_root/"fresh-v191.json")
        source=stage_root/"fresh_source"/"v191_candidate.json"
        if (v191.get("status")!="COMPLETE" or
            v191.get("stage_id")!="fresh-v191" or
            v191.get("receipt_sha256")!=installed.get(
                "original_v217_stage_receipts",{}).get("v191_stage") or
            v191.get("output_paths")!={"candidate":"fresh_source/v191_candidate.json"} or
            not source.is_file() or source.is_symlink() or
            source.stat().st_size>25_000_000):return {}
        original_raw=source.read_bytes()
        original_sha=sha(original_raw)
        if (v191.get("outputs",{}).get("candidate",{}).get("sha256")!=original_sha or
            source_catalog["source_provenance"]["v191"]["sha256"]!=original_sha):
            return {}
        original=json.loads(original_raw)
        # Bound the number of historical projections inspected. No arbitrary
        # first match on the latest revision; each installed SHA is checked.
        receipts=sorted(receipt_root.glob("fresh-v583-enchant-join-*.json"))
        if len(receipts)>32:return {}
        found={}
        conflicts=set()
        for receipt_path in receipts:
            try:
                stage_id=receipt_path.stem
                if not re.fullmatch(r"fresh-v583-enchant-join-[a-f0-9]{20}",stage_id):
                    continue
                receipt=stages._read_receipt(receipt_path)
                relative="source/v583_permanent_join_"+stage_id.rsplit("-",1)[1]+".json"
                candidate=stage_root/relative
                if (receipt.get("status")!="COMPLETE" or
                    receipt.get("stage_id")!=stage_id or
                    receipt.get("stage_version")!="v583-source-only-join-v1" or
                    receipt.get("output_paths")!={"candidate":relative} or
                    not candidate.is_file() or candidate.is_symlink() or
                    candidate.stat().st_size>25_000_000):continue
                raw=candidate.read_bytes()
                if receipt.get("outputs",{}).get("candidate",{}).get("sha256")!=sha(raw):
                    continue
                physical=json.loads(raw)
                projected={}
                quality=build._v607_sealed_highest_crafting_quality(
                    catalog=source_catalog,original_v191=original,
                    physical_v583=physical,v191_sha=v191["receipt_sha256"],
                    v583_sha=receipt["receipt_sha256"],display_item_ids=projected)
                for eid,proof in quality.items():
                    if wanted.get(eid)!=proof["quality_source_sha256"]:continue
                    iid=projected[eid]
                    if eid in found and found[eid]!=iid:conflicts.add(eid)
                    else:found[eid]=iid
            except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError):
                continue
            if set(found)==set(wanted):break
        return {eid:iid for eid,iid in found.items() if eid not in conflicts}
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError):
        return {}


def verified_environment_items(installed,physical_layout=None,
                               *,catalog=None,enchant_scroll_ids=None,embellishments=None,
                               optional_registry=None):
    """Worklist is source-owned; *no* new selection/admission from names."""
    manifests.verify_fresh_installed_environment(installed)
    roles={}
    def add(role,i):
        need(role in ROLES and type(i) is int and 0<i<=999999999,
             "SOURCE_ITEM_ID_INVALID")
        roles.setdefault(i,set()).add(role)
    f=installed.get("official_F_physical_source")
    if type(f) is dict:add("flask",f["physical_item_id"])
    oil=installed.get("official_O_physical_source")
    if type(oil) is dict:
        for i in oil["selected_oil_item_ids_by_hand"].values():
            add("weapon_oil",i)
    if type(physical_layout) is dict:
        for i in physical_layout.get("ordinary_gem_ids") or []:
            add("ordinary_gem",i)
        special=physical_layout.get("special_gem_id")
        if special is not None:add("special_gem",special)
    # Optional consumables already own exact physical ItemIDs in the
    # verified v212 installed registry. Pending quality candidates are NOT
    # in options; never localize them as an admitted menu.
    optional=optional_registry if optional_registry is not None else installed.get("installed_optional_consumables")
    if type(optional) is dict:
        for role in ("food","potion","augmentation"):
            for row in optional["categories"][role]["options"]:
                add(role,row["item_id"])
    # Only the already verified registry/attachment, not pending recipes.
    if embellishments is None:
        embellishments=(installed.get("installed_embellishments") or {}).get("options",{})
    for row in embellishments.values():
        add("embellishment_material",row["material_item_id"])
    for opt in installed["published_verified_options"]:
        if type(opt) is dict and opt.get("ui_selectable") is True:
            i=opt.get("physical_item_id",opt.get("item_id"))
            if type(i) is int:add("verified_enchant",i)
    if enchant_scroll_ids:
        for i in enchant_scroll_ids.values():
            add("verified_enchant",i)
    if catalog is not None:
        need(type(catalog) is dict and
             catalog.get("status")=="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY" and
             catalog.get("season_build")==installed["game_build"],
             "GEAR_CATALOG_BUILD_OR_STATUS_MISMATCH")
        for role in ("trinket","special_effect_gear_candidate",
                     "selectable_stat_craft"):
            for row in catalog["choices"][role]:
                add(role,row["item_id"])
    need(len(roles)<=MAX_IDS,"LOCALIZATION_WORKLIST_TOO_LARGE")
    return {i:sorted(value) for i,value in sorted(roles.items())}

def exact_product_catalog(game_build):
    """Optional current-season *validated* user-visible roles only."""
    try:
        doc=gear.read()
        if doc["season_build"]!=game_build:return None
        result=gear.public_options(doc)
        if result["status"]!="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY":
            return None
        return result
    except (gear.GearBlocked,ValueError,OSError,KeyError):
        return None

def _static_seed(build,roles):
    """Historical 77/77 is reused only in its matching source/build scope."""
    if build!=_static_build():return []
    # Static 77 receipt is sealed to ITS original 77-item selection set.
    # Intersect later with the build worklist; never spoof its expected IDs.
    source_build,source_ids=official.selected_ids()
    need(source_build==build,"STATIC_SOURCE_BUILD_DRIFT")
    names=official.installed_names(build,set(source_ids))
    try:
        doc=json.loads(official.DEST.read_text(encoding="utf8"))
        rows=doc.get("items") if names else []
        return [row for row in rows if row["item_id"] in names and
                row["item_id"] in roles]
    except (OSError,ValueError,TypeError,KeyError):
        return []

def _static_build():
    try:
        doc=gear.read()
        return doc["season_build"]
    except (gear.GearBlocked,OSError,ValueError,KeyError):
        return None

def _fetch_ids(ids,*,token=None,credentials=None,detail_ids=(),preview_ids=()):
    """No automatic auth call when the worklist is already fully cached."""
    need(len(ids)<=MAX_IDS,"FETCH_LIMIT")
    if not ids:return [],[],0
    if not token:
        token=os.environ.get("BLIZZARD_ACCESS_TOKEN")
    if not token:
        # Production Windows credentials are passed in memory, not copied
        # into process environment, the name cache, or API responses.
        supplied=credentials if isinstance(credentials,dict) else {}
        client=supplied.get("BLIZZARD_CLIENT_ID") or os.environ.get("BLIZZARD_CLIENT_ID")
        secret=supplied.get("BLIZZARD_CLIENT_SECRET") or os.environ.get("BLIZZARD_CLIENT_SECRET")
        if not client or not secret:return [],[{"item_id":i,
                               "code":"CREDENTIALS_UNAVAILABLE"} for i in ids],0
        try:token=blizzard.oauth_token(blizzard.BLIZZARD_TOKEN_URL,
                                      client,secret)
        except Exception:return [],[{"item_id":i,
                               "code":"OAUTH_UNAVAILABLE"} for i in ids],1
        auth_calls=1
    else:auth_calls=0
    def work(i):
        try:
            doc=blizzard.request_json(official.url_for(i),
                headers={"Authorization":"Bearer "+token})
            row=official.row_from_api(i,doc)
            if i in detail_ids:row.update(official_description(doc))
            if i in preview_ids:
                from v665_official_item_icons import verified_item_preview,IconBlocked
                try:
                    row[PREVIEW_FIELD]=verified_item_preview(i,doc)
                except IconBlocked:
                    pass  # A missing optional preview never discards a valid name.
            _validate_row(row,{i})
            return row,None
        except Exception as exc:
            # No HTTP error contents or tokens in the receipt.
            return None,{"item_id":i,"code":type(exc).__name__}
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses=list(pool.map(work,ids))
    return ([x for x,e in responses if x is not None],
            [e for x,e in responses if e is not None],
            auth_calls+len(ids))

def _store(root,build,rows,requested,roles):
    """Atomic, source-sealed local receipt; only mutate on actual changes."""
    path=_path(root,build)
    body={"schema":SCHEMA,"game_build":build,
          "locale":"ko_KR","provider":"BLIZZARD_OFFICIAL_GAME_DATA_API",
          "api_namespace":"static-kr",
          "requested_item_ids":sorted(requested),
          "source_membership_sha256":sha(canonical(roles).encode("utf8")),
          "items":sorted(rows,key=lambda r:r["item_id"])}
    payload={**body,"manifest_sha256":sha(canonical(body).encode("utf8"))}
    data=(json.dumps(payload,indent=2,ensure_ascii=False,sort_keys=True)+"\n").encode("utf8")
    need(len(data)<=MAX_DISPLAY_CACHE_FILE,"CACHE_SIZE_EXCEEDED")
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and path.read_bytes()==data:return False
    with tempfile.NamedTemporaryFile(mode="wb",dir=path.parent,
                                    prefix=".v335-",delete=False) as output:
        tmp=pathlib.Path(output.name)
        try:
            output.write(data);output.flush();os.fsync(output.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
    return True

def build_from_verified_install(root,installed,physical_layout=None,
                                *,catalog=None,allow_network=True,credentials=None,
                                enchant_scroll_ids=None,embellishments=None,
                                preparation_roles=None,optional_registry=None):
    """Automatic Environment Build stage: never another item-admission gate."""
    game_build=installed["game_build"]
    roles=verified_environment_items(installed,physical_layout,catalog=catalog,
                                     enchant_scroll_ids=enchant_scroll_ids,
                                     embellishments=embellishments,
                                     optional_registry=optional_registry)
    for i,extra in (preparation_roles or {}).items():
        roles[i]=sorted(set(roles.get(i,[]))|set(extra))
    need(len(roles)<=MAX_IDS,"LOCALIZATION_WORKLIST_TOO_LARGE")
    return _build_for_roles(root,game_build,roles,allow_network=allow_network,
                            credentials=credentials)

def build_for_verified_gear(root,game_build,catalog,*,credentials=None):
    """Only the server's already admitted exact installed gear projection.

    Refreshed additions are not necessarily present in the original v213.
    Use the same name store and fetch owner; no new item admission.
    """
    need(type(catalog) is dict and
         catalog.get("status")=="CURRENT_SEASON_CANDIDATE_SELECTION_ONLY" and
         catalog.get("source_scope")=="VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES" and
         catalog.get("season_build")==game_build and
         re.fullmatch("[a-f0-9]{64}",catalog.get("installed_manifest_sha256") or "")
            is not None,"GEAR_LOCALIZATION_EXACT_SCOPE_REQUIRED")
    roles={}
    for role in ("trinket","special_effect_gear_candidate"):
        for row in catalog["choices"][role]:
            i=row["item_id"]
            need(type(i) is int and 0<i<=999999999,"SOURCE_ITEM_ID_INVALID")
            roles.setdefault(i,set()).add(role)
    for row in (catalog.get("embellishments") or {}).values():
        i=row["material_item_id"]
        need(type(i) is int and 0<i<=999999999,"SOURCE_ITEM_ID_INVALID")
        roles.setdefault(i,set()).add("embellishment_material")
    need(len(roles)<=MAX_IDS,"LOCALIZATION_WORKLIST_TOO_LARGE")
    return _build_for_roles(root,game_build,
        {i:sorted(v) for i,v in sorted(roles.items())},credentials=credentials)

def preparation_display_roles(data,game_build,target_ilevel):
    """Exact server-owned menu, including preparation-only consumables.
    
    No runtime approval from this display worklist. The caller is the
    existing read-only installed_oil_loadouts projection, never a request body.
    """
    need(type(data) is dict and data.get("schema")==
         "v113_verified_installed_oil_loadouts_v1" and
         data.get("game_build")==game_build and
         data.get("target_ilevel")==target_ilevel,
         "CONSUMABLE_DISPLAY_SCOPE_INVALID")
    roles={}
    def add(role,i):
        if type(i) is int and 0<i<=999999999:
            roles.setdefault(i,set()).add(role)
    for key,role in (("flask_preparation_source","flask"),
                     ("gem_preparation_source","special_gem"),
                     ("oil_preparation_source","weapon_oil")):
        for row in (data.get(key) or {}).get("items",[]):
            if (row.get("status")=="SOURCE_IDENTIFIED_PREPARATION_ONLY" and
                    row.get("user_selectable") is False):
                add(role,row.get("physical_item_id"))
    for row in data.get("verified_flasks",[]):
        add("flask",row.get("physical_item_id"))
    for row in data.get("verified_gem_installs",[]):
        add("special_gem",row.get("special_gem_id"))
    for row in data.get("items",[]):
        for i in row.get("selected_oil_item_ids_by_hand",{}).values():
            add("weapon_oil",i)
    need(len(roles)<=MAX_IDS,"LOCALIZATION_WORKLIST_TOO_LARGE")
    return {i:sorted(v) for i,v in sorted(roles.items())}


def _build_for_roles(root,game_build,roles,*,allow_network=True,credentials=None,
                     retry_incomplete_ids=()):
    chosen=set(roles)
    cached=_read(root,game_build)
    old={r["item_id"]:r for r in cached["items"]} if cached else {}
    # Preserve identical-season historical name records even if currently
    # not selected, for incremental same-season future option updates.
    for r in _static_seed(game_build,roles):
        old.setdefault(r["item_id"],r)
    prior_names=set(old)
    detail_ids={i for i in chosen if DETAIL_ROLES.intersection(roles[i])}
    preview_ids={i for i in chosen if PREVIEW_ROLES.intersection(roles[i])}
    missing_names=chosen-prior_names
    retry=set(retry_incomplete_ids)&detail_ids
    missing_details={i for i in detail_ids if not DETAIL_FIELDS<=set(old.get(i,{})) or
                     (i in retry and effect_display_status(old.get(i,{}))!="KOREAN_TEXT_AVAILABLE")}
    missing_previews={i for i in preview_ids if PREVIEW_FIELD not in old.get(i,{})}
    priority=DETAIL_ROLES|{"verified_enchant"}
    ordered=sorted(missing_names|missing_details|missing_previews,key=lambda i:(
        not bool(priority.intersection(roles[i])),i not in missing_names,i))
    # The already bounded visible source roster is the worklist, not a
    # 128-item truncation that requires users to rebuild repeatedly.
    query=ordered if allow_network else []
    collected,errors,network_calls=(
        _fetch_ids(query,detail_ids=detail_ids|{i for i in query
                       if DETAIL_FIELDS<=set(old.get(i,{}))},
                   preview_ids=preview_ids|{i for i in query
                       if PREVIEW_FIELD in old.get(i,{})},
                   **({"credentials":credentials} if credentials is not None else {}))
        if query else ([],[],0))
    new_names=0
    new_details=0
    for row in collected:
        i=row["item_id"]
        existing=old.get(i)
        if existing is not None and existing["name_ko"]!=row["name_ko"]:
            errors.append({"item_id":i,"code":"EXISTING_OFFICIAL_NAME_CONFLICT"})
            continue
        if existing is None:new_names+=1
        if existing and effect_display_status(existing)=="KOREAN_TEXT_AVAILABLE" and \
                effect_display_status(row)!="KOREAN_TEXT_AVAILABLE":
            errors.append({"item_id":i,"code":"EXISTING_USABLE_EFFECT_PRESERVED"})
            continue
        if existing and i in retry and DETAIL_FIELDS<=set(existing) and \
                effect_display_status(row)!="KOREAN_TEXT_AVAILABLE":
            # The retry was not an improvement; keep the complete old receipt.
            continue
        if DETAIL_FIELDS<=set(row) and not DETAIL_FIELDS<=set(existing or {}):
            new_details+=1
        # Keep previously acquired display fields if a later partial API
        # response cannot replace them. Never mix response hashes.
        if existing and not set(existing)<=set(row):
            errors.append({"item_id":i,"code":"EXISTING_OFFICIAL_FIELDS_PRESERVED"})
            continue
        old[i]=row
    if chosen or old:
        _store(root,game_build,list(old.values()),chosen,roles)
    complete=sum(i in old for i in chosen)
    status=(STATUS_READY if complete==len(chosen) and chosen else
            "PENDING_VERIFIED_CHOICE_SOURCE" if not chosen else STATUS_PARTIAL)
    return {"schema":SCHEMA,"status":status,"game_build":game_build,
            "selected_item_count":len(chosen),"verified_names":complete,
            "pending_names":len(chosen)-complete,
            "pending_item_ids":sorted(chosen-set(old)),
            "selected_categories":{k:sum(k in value for value in roles.values())
                 for k in sorted({r for v in roles.values() for r in v})},
            "source_membership_sha256":sha(canonical(roles).encode("utf8")),
            "existing_same_build_name_records_reused":len(chosen.intersection(prior_names)),
            "new_official_name_records":new_names,
            "new_official_description_observations":new_details,
            "official_description_observations":sum(
                DETAIL_FIELDS<=set(old.get(i,{})) for i in detail_ids),
            "pending_official_description_observations":sum(
                not DETAIL_FIELDS<=set(old.get(i,{})) for i in detail_ids),
            "effect_display_status_counts":{status:sum(
                effect_display_status(old.get(i,{}))==status for i in detail_ids)
                for status in ("NOT_OBSERVED","EMPTY","UNRESOLVED_REFERENCE",
                               "KOREAN_UNCONFIRMED","BOILERPLATE_ONLY","KOREAN_TEXT_AVAILABLE")},
            "official_item_previews":sum(PREVIEW_FIELD in old.get(i,{}) for i in preview_ids),
            "pending_official_item_previews":sum(PREVIEW_FIELD not in old.get(i,{}) for i in preview_ids),
            "network_calls_now":network_calls,"native_calls_now":0,
            "source_only_names_not_item_approval":True,
            "errors":errors[:MAX_FETCH]}


def cache_status(root,build):
    """No network: provider/status/count metadata only, not raw item contents."""
    try:
        doc=_read(root,build)
        if doc is None:
            return {"schema":SCHEMA,"status":"OFFICIAL_KO_CACHE_NOT_INSTALLED",
                    "game_build":build,"verified_item_names":0,
                    "native_calls_now":0,"network_calls_now":0}
        return {"schema":SCHEMA,"status":"READ_ONLY_VERIFIED_OFFICIAL_NAMES",
                "game_build":build,"verified_item_names":len(doc["items"]),
                "source_membership_sha256":doc["source_membership_sha256"],
                "native_calls_now":0,"network_calls_now":0}
    except (LocalizationBlocked,OSError,ValueError,TypeError):
        return {"schema":SCHEMA,"status":"OFFICIAL_KO_CACHE_INVALID",
                "game_build":build,"verified_item_names":0,
                "native_calls_now":0,"network_calls_now":0}

def build_for_environment(root,game_build,result,*,target_ilevel,credentials=None,
                          preparation_roles=None):
    """v113 bridge for an already verified v212 installation or reuse.

    Verifies the existing original v212 receipt again only to obtain its
    official IDs; does not reconstruct a G/J/F/O or effects engine.
    """
    if result.get("environment_ready") is not True or \
       result.get("environment_installed") is not True:
        return {"schema":SCHEMA,"status":"WAITING_FOR_VERIFIED_ENVIRONMENT",
                "game_build":game_build,"native_calls_now":0,"network_calls_now":0}
    compilation=result.get("source_compilation") or {}
    install=compilation.get("verified_environment_install") or {}
    path=install.get("stage_output_path")
    if not path:
        manifest=result.get("installed_manifest_sha256")
        if type(manifest) is str and re.fullmatch("[a-f0-9]{64}",manifest):
            path=(pathlib.Path(root)/"_fresh_season_sources"/
                  ("wago_"+game_build)/"fresh_source"/
                  ("v212_installed_"+manifest[:20]+".json"))
    if not path:
        return {"schema":SCHEMA,"status":"WAITING_FOR_INSTALLED_ITEM_SOURCE",
                "game_build":game_build,"native_calls_now":0,"network_calls_now":0}
    path=pathlib.Path(path)
    need(path.is_file() and not path.is_symlink() and
         path.stat().st_size<=MAX_FILE,"V212_SOURCE_FILE_INVALID")
    doc=json.loads(path.read_text(encoding="utf8"))
    manifests.verify_fresh_installed_environment(doc)
    need(doc["game_build"]==game_build and
         doc["target_ilevel"]==target_ilevel,
         "V212_INSTALLED_SCOPE_DRIFT")
    source=result.get("installed_manifest_sha256") or install.get("manifest_sha256")
    need(source==doc["manifest_sha256"],"V212_SOURCE_MANIFEST_DRIFT")
    physical=compilation.get("physical_gem_layout_unadmitted")
    # The packaged v167 catalogue is browsing/history, not the actual
    # installed v213 choice list. Only use the original same-SHA catalogue
    # belonging to this v212 receipt; the old static *names* may still seed
    # the intersection of this exact current worklist.
    catalog=None
    scroll_ids={}
    catalog_path=path.parent/"v213_candidate_catalog.json"
    if catalog_path.is_file() and not catalog_path.is_symlink():
        try:
            installed_catalog,raw_sha=manifests.read_json(catalog_path)
            if (raw_sha==doc.get("source_catalog_artifact_sha256") and
                installed_catalog.get("manifest_sha256")==
                    doc.get("source_catalog_manifest_sha256") and
                installed_catalog.get("game_build")==game_build):
                catalog=gear.public_installed_v213_candidates(
                    installed_catalog,installed_manifest_sha256=source)
                scroll_ids=verified_enchant_scroll_ids(
                    path.parent.parent,doc,installed_catalog)
        except (OSError,ValueError,KeyError,TypeError):
            # Optional translation must not invalidate core installation.
            catalog=None
    embellishments=None
    try:
        import v848_embellishment_recipe_source as embellishment_source
        embellishments=embellishment_source.effective_installed_options(path,doc)
    except (OSError,ValueError,KeyError,TypeError):
        embellishments={}
    from v996_supplemental_enchant_registration import optional_registrations
    for additional in optional_registrations(path.parent.parent,doc):
        scroll_ids.update({int(k):v for k,v in additional["registry"]["scroll_item_ids"].items()})
    from v995_optional_consumable_refresh import effective_registry
    return build_from_verified_install(root,doc,physical,catalog=catalog,
        optional_registry=effective_registry(path,doc),
        enchant_scroll_ids=scroll_ids,embellishments=embellishments,
        preparation_roles=preparation_roles,
        **({"credentials":credentials} if credentials is not None else {}))
