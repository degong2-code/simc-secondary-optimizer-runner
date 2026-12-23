"""Addon A: bounded-scope exhaustive control combinations, not a DPS engine.

Only Python control planning and optional existing read-only source reuse.
No Native, budget prediction, API launch, or source admission here. The existing core must authenticate
each surviving scenario (including installed physical item and trinket limits)
before its normal independent CHMV optimization. Not in the core package.
"""
from __future__ import annotations

import copy
import itertools

import v106_user_session_controller as core
from ssfindout_code_fingerprint import preparation_import_scope


MODES=("trinkets","embellishments","joint","consumables")


def _trinket_pool(base_controls,trinket_ids,mode):
    core.need(mode in MODES,"ADDON_A_UNKNOWN_MODE")
    if mode in ("embellishments","consumables"):
        core.need(trinket_ids is None,"ADDON_A_FIXED_TRINKETS_NO_POOL")
        ids=base_controls.get("trinket_ids")
    else:
        ids=trinket_ids
    core.need(type(ids) is list and all(type(i) is int and i>0 for i in ids),
              "ADDON_A_EXACT_TRINKET_IDS_REQUIRED")
    if mode in ("embellishments","consumables"):
        core.need(len(ids)==2 and len(set(ids))==2,
                  "ADDON_A_TWO_FIXED_DISTINCT_TRINKETS_REQUIRED")
        return list(ids)
    ids=list(dict.fromkeys(ids))
    core.need(len(ids)>=2,"ADDON_A_TWO_DISTINCT_TRINKETS_REQUIRED")
    return ids


def _pin_indices(pool,pins,key,code):
    """Exact inclusion constraints on the already selected candidate pool."""
    keys=[key(x) for x in pool]
    pinned=[key(x) for x in pins]
    core.need(len(pinned)<=2 and len(set(pinned))==len(pinned),code+"_INVALID")
    core.need(all(k in keys for k in pinned),code+"_NOT_IN_POOL")
    return tuple(i for i,k in enumerate(keys) if k in pinned)


def _choose_with_pins(pool,n,pinned):
    # Construct only requested subsets, not a full cross-product then filter.
    if n<len(pinned) or n>len(pool):
        return
    if not pinned:
        yield from itertools.combinations(pool,n)
        return
    required=set(pinned)
    remaining=(i for i in range(len(pool)) if i not in required)
    for extra in itertools.combinations(remaining,n-len(pinned)):
        yield tuple(pool[i] for i in sorted((*pinned,*extra)))


def iter_control_candidates(base_controls, trinket_ids=None,
                            embellishment_candidates=None, *, mode="joint",
                            locked_trinket_ids=None, locked_embellishments=None,
                            _source_counts=None, locked_effect_tokens=None,
                            auto_craft_stats=False):
    """Yield plans for one explicit independent comparison mode.

    trinkets: enumerate pairs, preserve the exact two fixed craft rows.
    embellishments: preserve the ordered fixed trinkets, enumerate craft pairs.
    joint: enumerate both. Default joint preserves the earlier internal API.
    A pool for a fixed dimension is an error, never silently ignored.
    Default source-free scope remains two selected craft rows. The internal
    source-backed caller may add smaller physical-row selections ONLY for
    positively observed inherent effects; actual legal total is core-owned.
    Optional locked IDs/physical craft rows are inclusion constraints, not
    new gear or slot assignments. Zero/one/two locks are allowed, each must
    already belong to the corresponding pool or fixed selection. Inherent
    fixed effects still consume slots; a smaller selection cannot drop a lock.
    Unordered distinct pairs use stable first-seen slot order; reversed
    trinket-slot performance is not established equivalent. Fixed selections
    are copied without normalization, reordering, or implicit substitutions.
    """
    core.need(type(base_controls) is dict,"ADDON_A_CONTROL_OBJECT_REQUIRED")
    ids=_trinket_pool(base_controls,trinket_ids,mode)
    fixed=copy.deepcopy(base_controls)
    field=core.bootstrap.entry.JOINT_FIELD
    core.need(type(auto_craft_stats) is bool and
              (not auto_craft_stats or mode not in ("trinkets","consumables")),"ADDON_A_AUTO_CRAFT_SCOPE")
    if mode not in ("trinkets","consumables") and field in fixed:
        core.need(type(fixed[field]) is dict and fixed[field].get("crafted")=={},
                  "ADDON_A_SEARCH_CRAFT_INTENT_SCOPE")
    if auto_craft_stats and field not in fixed:
        fixed[field]={"flask":"locked","crafted":{}}
    if mode in ("trinkets","consumables"):
        core.need(embellishment_candidates is None,"ADDON_A_FIXED_CRAFTS_NO_POOL")
        rows=fixed.get("embellishments")
        core.need(type(rows) is list and
                  (len(rows)==2 or ((mode=="consumables" or _source_counts is not None) and len(rows)<2)),
                  "ADDON_A_TWO_FIXED_CRAFT_ROWS_REQUIRED")
        core.validated_selected_gear(rows,"crafted",2,allow_inherent_variable=True)
    else:
        core.need(type(embellishment_candidates) is list,
                  "ADDON_A_EXACT_CRAFT_ROWS_REQUIRED")
        rows=[];seen=set()
        for raw in embellishment_candidates:
            row=core.validated_selected_gear([copy.deepcopy(raw)],"crafted",2,
                                             allow_inherent_variable=True)[0]
            key=core.canonical(row)
            if key not in seen:
                seen.add(key);rows.append(row)
        core.need(len(rows)>=2 or _source_counts is not None,
                  "ADDON_A_TWO_DISTINCT_CRAFT_ROWS_REQUIRED")
        fixed["embellishments"]=[]
    locked_ids=[] if locked_trinket_ids is None else locked_trinket_ids
    core.need(type(locked_ids) is list and all(type(i) is int and i>0 for i in locked_ids),
              "ADDON_A_LOCKED_TRINKETS_INVALID")
    t_pins=_pin_indices(ids,locked_ids,lambda x:x,"ADDON_A_LOCKED_TRINKETS")
    locked_rows=[] if locked_embellishments is None else locked_embellishments
    core.need(type(locked_rows) is list and len(locked_rows)<=2,
              "ADDON_A_LOCKED_EMBELLISHMENTS_INVALID")
    normalized_locks=[core.validated_selected_gear([copy.deepcopy(raw)],"crafted",2,
                                   allow_inherent_variable=True)[0] for raw in locked_rows]
    # Fixed rows remain untouched; canonical normalized keys identify locks.
    def row_key(raw):
        # Search rows and pins already passed the exact parser.
        # Fixed legacy rows remain unmodified in controls.
        return core.canonical(raw if mode not in ("trinkets","consumables") else
            core.validated_selected_gear([copy.deepcopy(raw)],"crafted",2,
                                        allow_inherent_variable=True)[0])
    e_pins=_pin_indices(rows,normalized_locks,row_key,"ADDON_A_LOCKED_EMBELLISHMENTS")
    locks={"trinket_ids":[ids[i] for i in t_pins],
           "embellishments":[copy.deepcopy(rows[i]) for i in e_pins]}
    # A new effect pin is an inclusion constraint, not a physical row pin.
    # Preserve all legacy records/requests when this optional field is absent.
    effect_pins=[] if locked_effect_tokens is None else locked_effect_tokens
    core.need(type(effect_pins) is list and len(effect_pins)<=2 and
              all(type(t) is str and t for t in effect_pins) and
              len(set(effect_pins))==len(effect_pins),
              "ADDON_A_LOCKED_EFFECT_TOKENS_INVALID")
    core.need(not effect_pins or mode not in ("trinkets","consumables"),
              "ADDON_A_FIXED_CRAFTS_NO_EFFECT_PINS")
    def effect_token(row):
        return row["options"].get("embellishment","inherent_craft_"+str(row["item_id"]))
    core.need(set(effect_pins)<={effect_token(row) for row in rows},
              "ADDON_A_LOCKED_EFFECT_TOKENS_NOT_IN_POOL")
    if effect_pins:locks["effect_tokens"]=list(effect_pins)
    required_effects=set(effect_pins)
    if mode not in ("embellishments","consumables"):
        fixed["trinket_ids"]=ids[:2]
    core.user_scenario(fixed,allow_inherent_variable=True,
                       default_ordinary_combat=True)
    ordinal=0
    fixed_slots={r["slot"] for r in fixed.get("special_items",[])}
    pairs=(iter((tuple(ids),)) if mode in ("embellishments","consumables")
           else _choose_with_pins(ids,2,t_pins))
    for pair in pairs:
        counts=(2,) if _source_counts is None else _source_counts(pair)
        selections=(iter((tuple(rows),)) if mode in ("trinkets","consumables")
                    else itertools.chain.from_iterable(
                        _choose_with_pins(rows,n,e_pins) for n in counts))
        for selected in selections:
            if required_effects and not required_effects.issubset(
                    effect_token(row) for row in selected):
                continue
            ordinal+=1
            controls=copy.deepcopy(fixed)
            controls["trinket_ids"]=list(pair)
            controls["embellishments"]=copy.deepcopy(list(selected))
            if mode not in ("trinkets","consumables") and field in fixed:
                controls[field]={"flask":fixed[field]["flask"],
                    "crafted":{r["slot"]:"auto" if auto_craft_stats else "locked"
                               for r in selected if "crafted_stats" in r["options"]}}
            # Individual rows and fixed controls were validated above.
            # Keep exclusion records/ordinals, without repeating full
            # scenario validation on a positively known physical conflict.
            slots={r["slot"] for r in selected}
            if len(slots)!=len(selected):
                reason="V106_DUPLICATE_SELECTED_GEAR_SLOT"
            elif slots & fixed_slots:
                reason="V106_SELECTED_SPECIAL_AND_CRAFTED_SLOT_CONFLICT"
            else:
                reason=None
                core.user_scenario(controls,allow_inherent_variable=True,
                                   default_ordinary_combat=True)
            if reason is not None:
                yield {"ordinal":ordinal,"mode":mode,"status":"STRUCTURAL_CONFLICT",
                       "reason":reason,"controls":controls,"locks":copy.deepcopy(locks)}
            else:
                yield {"ordinal":ordinal,"mode":mode,
                       "status":"PENDING_CORE_SOURCE_VALIDATION",
                       "controls":controls,"locks":copy.deepcopy(locks)}
    core.need(ordinal>0,"ADDON_A_EXACT_TWO_SOURCE_OR_POOL_PENDING")


def _installed_original_gear(root,catalog,build):
    """Locate the exact v167 bytes already bound by the installed v191/v213.

    v191's menu projection omits source evidence and inherent markers.
    Match the original input digest, not the latest catalogue or its name.
    Reuse v217's receipt/path checks and v216's bounded compact reader.
    No collection, writes, Native, or independent item authority.
    """
    import v216_environment_build_coordinator as owner
    original=(catalog.get("source_provenance",{}).get("v191",{})
              .get("sha256_by_input",{}) or {}).get("gear")
    if not isinstance(original,str) or len(original)!=64:return None
    stamps=root/".stage_receipts"
    if not stamps.is_dir() or stamps.is_symlink():return None
    paths=sorted(stamps.glob("season-gear-catalog-*.json"))
    if len(paths)>64:return None
    paths.extend(stamps/(sid+".json") for sid in
                 ("fresh-ordinary-gear-source-candidates",
                  "fresh-selectable-gear-with-delve-v697"))
    stages=owner.stage_engine
    for path in paths:
        try:
            stamp=stages._read_receipt(path)
            if (stamp.get("stage_id")!=path.stem or
                stamp.get("status")!="COMPLETE" or
                stamp.get("outputs",{}).get("candidate",{}).get("sha256")!=original):
                continue
            relative=stamp["output_paths"]["candidate"]
            files,_=stages._safe_paths(root,path.stem,{"candidate":relative})
            gear=owner._read_verified_compact_gear_json(stamp,"candidate",files["candidate"])
            owner.product_gear_db.validate(gear)
            if (gear.get("season_build")==build and
                gear.get("expansion_id")==catalog.get("expansion_id")):
                return gear
        except (OSError,ValueError,TypeError,KeyError,AttributeError,
                stages.StageExecutionBlocked):
            continue
    return None


@preparation_import_scope()
def _observed_sources(sessions_root, request, trinket_ids, *, craft_ids=(), exact_user=None,
                      pinned_refresh=None, inspect_added_crafts=False):
    """Positive planning evidence, not full admission.

    Reuse the exact installed catalogue, its original v167 and existing
    sealed A7 readers. Fixed special choices are resolved once, not once
    per combination. Newly selected trinkets use the same-season A7 source.
    Core preparation remains authoritative for all physical selections.
    """
    import pathlib
    import v216_environment_build_coordinator as owner
    import v098_target_user_scenario_bootstrap as bootstrap

    build=request.installed_season_game_build
    matched=owner.find_verified_installed_season_environment(
        sessions_root,request.controls["ilevel"],expected_game_build=build,
        expected_installed_manifest_sha256=request.installed_manifest_sha256,
        exact_catalog_documents=True)
    if matched is None:
        return None
    installed,catalog=matched
    root=pathlib.Path(sessions_root).expanduser().resolve()/"_fresh_season_sources"/("wago_"+build)
    # Same authenticated registry used by v098, once per planning request.
    # None preserves the pre-registry compatibility path.
    embellishment_options=None
    if craft_ids:
        from v848_embellishment_recipe_source import effective_installed_options
        installed_path=root/"fresh_source"/(
            "v212_installed_"+request.installed_manifest_sha256[:20]+".json")
        embellishment_options=effective_installed_options(installed_path,installed)
    gear=_installed_original_gear(root,catalog,build)
    rows=(gear["items"] if gear is not None else
          [r for group in catalog["catalog"]["gear"]["slot_groups"].values() for r in group])
    indexed={r["item_id"]:r for r in rows}
    original_ids=set(indexed)
    fixed=request.controls.get("special_items",[])
    binding=None
    fixed_pending=False
    imports_primed=False

    def prime_imports():
        # Same release-owned, exact-byte import observations as v098.
        # Share only parsing within this call; both readers still verify
        # current files, receipts and source generation independently.
        nonlocal imports_primed
        if not imports_primed:
            from v218_v098_profile_stage_adapter import _profile_import_memo
            _profile_import_memo(pathlib.Path(bootstrap.__file__).resolve().parent)
            imports_primed=True

    if (fixed or exact_user is not None and exact_user["embellishments"]) and gear is not None:
        # The actual v098 selected-source binder checks exact fixed options,
        # eligibility and season scope. Do not merge the entire A7 catalogue.
        user=(exact_user if exact_user is not None else
              core.user_scenario({**request.controls,"trinket_ids":list(trinket_ids)[:2],
                                  "embellishments":[]},allow_inherent_variable=True,
                                  default_ordinary_combat=True))
        try:
            prime_imports()
            refreshed,binding=bootstrap._selected_refresh_special_source(
                user=user,gear=gear,stage_root=root,
                **({"pinned":pinned_refresh} if pinned_refresh is not None else {}))
            indexed.update({r["item_id"]:r for r in refreshed})
        except bootstrap.UserScenarioBlocked as exc:
            if exact_user is not None:
                raise core.SessionBlocked("V106_"+str(exc)) from exc
            fixed_pending=True
        for row in user["special_items"]:
            origin=row["options"].get("redirected_base_stats",row["item_id"])
            if not str(origin).isdigit() or int(origin) not in indexed:
                fixed_pending=True
    elif fixed or exact_user is not None and any(
            "embellishment" not in row["options"] for row in exact_user["embellishments"]):
        # A display projection is not proof of inherent effects.
        fixed_pending=True

    ids=set(trinket_ids)
    known={i:r for i,r in indexed.items() if i in ids and r.get("category")=="trinket"}
    trinket_generation=None
    refreshed_trinket_ids=set()
    craft_generation=None
    craft_markers={}
    # One read for the selected craft pool plus newly selected trinkets.
    # Never reopen a sealed generation for each Cartesian-product candidate.
    if (ids-set(known) or craft_ids) and gear is not None:
        prime_imports()
        refreshed=owner.read_sealed_selectable_gear_generation(stage_root=root,build=build,
            **({"generation_sha256":pinned_refresh["source_generation_sha256"]}
               if pinned_refresh is not None else {}))
        candidate=(refreshed or {}).get("candidate",{})
        if all(candidate.get(k)==gear.get(k) for k in
               ("season_build","db2_display_season_id","expansion_id")):
            additions={r["item_id"]:r for r in candidate.get("items",[])
                       if r["item_id"] in ids-set(known) and r.get("category")=="trinket"}
            known.update(additions)
            if additions:
                trinket_generation=refreshed["source_generation_sha256"]
                refreshed_trinket_ids=set(additions)
            if craft_ids:
                from v101_common_representative_equipment import inherent_variable_crafted_input
                wanted=set(craft_ids)
                craft_markers={r["item_id"]:r for r in candidate.get("items",[])
                               if r["item_id"] in wanted and inherent_variable_crafted_input(r) is not None}
                if craft_markers:craft_generation=refreshed["source_generation_sha256"]
    crafted={i for i,r in known.items() if
        {"crafted_fixed_gear","selectable_stat_craft"}.intersection(
            set(r.get("source_kinds",[]))|
            {e.get("source") for e in r.get("source_evidence",[])})}
    # A registered added reagent has only the direct type-23 effect bonus
    # (v848). The existing sealed physical-limit projection also supports
    # positive base/category quantities for exact default recipe outputs.
    # It requires the craft recipe-root evidence for these extra IDs.
    # Read the union once; never pass craft observations into trinket
    # accounting or infer a cap from an absent projection.
    registered_ids=set()
    if inspect_added_crafts and embellishment_options is not None:
        for entry in embellishment_options.values():
            registered_ids.update(entry["item_ids"])
    selected_crafts={i for i in set(craft_ids)&registered_ids
                     if indexed.get(i,{}).get("category")=="selectable_stat_craft"}
    physical=owner.read_trinket_equipment_limits(
        stage_root=root,build=build,item_ids=set(known)|selected_crafts,
        crafted_ids=crafted|selected_crafts)
    limits={i:p for i,p in physical.items() if i in known}
    craft_limits={i:p for i,p in physical.items() if i in selected_crafts}
    return {"indexed":indexed,"limits":limits,"fixed_pending":fixed_pending,
            "added_craft_physical_limits":craft_limits,
            "fixed_refresh_binding":binding,"trinket_refresh_generation":trinket_generation,
            "refreshed_trinket_ids":refreshed_trinket_ids,
            "original_ids":original_ids,"craft_markers":craft_markers,
            "craft_refresh_generation":craft_generation,
            "embellishment_options":embellishment_options}


def _added_craft_physical_check(controls,sources):
    """Positive exact physical restrictions; NOT an effect stacking gate.

    Registered direct reagents on distinct compatible items follow the
    existing combined two-embellishment rule. An identical physical ItemID
    in two slots is a different question: require a positive quantity
    observation for that output, or hold just that ambiguous combination.
    Do not assert unrestricted equip from a missing record. Explicit bonus
    variants cannot borrow a default physical proof.
    """
    rows=controls["embellishments"]
    options=(sources or {}).get("embellishment_options")
    if options is None:
        # Old saved campaigns and source-free structural unit planning stay
        # untouched. A new installed-source search may not treat missing
        # registry evidence as approval to duplicate a physical ItemID.
        repeated=len({r["item_id"] for r in rows})<len(rows)
        return None,("ADDON_A_REPEAT_PHYSICAL_ITEM_SOURCE_PENDING"
                     if repeated else None),[],2
    limits=sources.get("added_craft_physical_limits",{})
    ids={}
    groups={}
    observed=[]
    def add(proof):
        cid=proof["limit_category_id"];quantity=proof["equipment_quantity"]
        n,cap=groups.get(cid,(0,quantity))
        groups[cid]=(n+1,min(cap,quantity))
    cap=2
    for row in rows:
        iid=row["item_id"];raw=row["options"]
        ids.setdefault(iid,[]).append(row)
        token=raw.get("embellishment")
        entry=options.get(token) if token else None
        if not entry or iid not in entry["item_ids"] or "bonus_id" in raw:continue
        proof=limits.get(iid)
        if proof is None:continue
        observed.append(iid)
        if proof["kind"]=="unique_equipped":add(proof)
        elif proof["kind"]=="embellishment":
            # These crafted rows already consume one each; never count
            # their limit-category observations as extra effects.
            cap=min(cap,proof["equipment_quantity"])
    # Only cross-category groups that actually include a craft here.
    # Pure trinket conflicts keep their existing validator and reason.
    for iid in controls["trinket_ids"]:
        proof=sources["limits"].get(iid)
        if (proof is not None and proof["kind"]=="unique_equipped" and
                proof["limit_category_id"] in groups):add(proof)
    if any(n>q for n,q in groups.values()):
        return "ADDON_A_CRAFT_UNIQUE_EQUIPPED_LIMIT_EXCEEDED",None,sorted(set(observed)),cap
    if len(rows)>cap:
        return "V106_COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED",None,sorted(set(observed)),cap
    for iid,copies in ids.items():
        if len(copies)<2:continue
        if not all("embellishment" in r["options"] and
                   "bonus_id" not in r["options"] and
                   iid in options.get(r["options"]["embellishment"],{}).get("item_ids",[])
                   for r in copies) or iid not in limits:
            return None,"ADDON_A_REPEAT_PHYSICAL_ITEM_SOURCE_PENDING",sorted(set(observed)),cap
    return None,None,sorted(set(observed)),cap


def _positive_total(user,sources):
    """Core's observed count, never assert that missing effects are zero."""
    from v101_common_representative_equipment import validate_combined_inherent_embellishments
    core.need(not sources["fixed_pending"],"ADDON_A_FIXED_SPECIAL_SOURCE_PENDING")
    binding=sources["fixed_refresh_binding"]
    selected={row["item_id"] for row in user.get("trinkets",[])}
    generations=set()
    if binding is not None:
        generations.add(binding["source_generation_sha256"])
    if selected & sources["refreshed_trinket_ids"]:
        generations.add(sources["trinket_refresh_generation"])
    marked=[row for row in user["embellishments"]
            if row["item_id"] in sources["craft_markers"]]
    if marked:generations.add(sources["craft_refresh_generation"])
    core.need(len(generations)<=1,"ADDON_A_REFRESH_SOURCE_GENERATION_DRIFT")
    indexed=sources["indexed"]
    if marked:
        # Same v098 ownership rule: only an existing variable craft ID may
        # gain an inherent marker. An added reagent on a marked variant is
        # a positive conflict even if the recipe itself is not yet admitted.
        for row in marked:
            core.need("embellishment" not in row["options"],
                      "INHERENT_VARIABLE_CRAFTED_ADDED_EFFECT_CONFLICT")
            core.need(row["item_id"] in sources["original_ids"],
                      "ADDON_A_VARIABLE_CRAFT_ORIGINAL_SOURCE_PENDING")
        # Overlay selected rows only. This small per-selection view does
        # not copy the full catalog or infer any missing effect.
        from collections import ChainMap
        indexed=ChainMap({r["item_id"]:sources["craft_markers"][r["item_id"]]
                          for r in marked},indexed)
    return validate_combined_inherent_embellishments(
        user,indexed,core.need,trinket_limits=sources["limits"])


def _inherited_count(controls,pair,sources):
    if sources is None:
        return None
    user=core.user_scenario({**controls,"trinket_ids":list(pair),"embellishments":[]},
                            allow_inherent_variable=True,default_ordinary_combat=True)
    try:
        return _positive_total(user,sources)
    except core.SessionBlocked:
        # A base subset cannot authorize smaller rows when its positive
        # evidence is invalid or unresolved. Full candidates use core below.
        return None


def verify_exact_two(sessions_root,request,*,pinned_refresh=None):
    """Re-observe the exact selected scope with the actual v098 binder.

    Used only when the addon needs positive source evidence, never on
    ordinary core starts. Return the selected refresh binding, not a new
    admission receipt. Core's prepared manifest remains authoritative.
    """
    user=core.user_scenario(request.controls,allow_inherent_variable=True,
                            default_ordinary_combat=True)
    sources=_observed_sources(sessions_root,request,request.controls["trinket_ids"],
                              exact_user=user,pinned_refresh=pinned_refresh)
    core.need(sources is not None and _positive_total(user,sources)==2,
              "ADDON_A_EXACT_TWO_EFFECT_SOURCE_PENDING")
    binding=sources["fixed_refresh_binding"]
    core.need(pinned_refresh is None or binding==pinned_refresh,
              "ADDON_A_PREPARED_REFRESH_BINDING_DRIFT")
    return binding


def verify_smaller_exact_two(sessions_root,request):
    """Compatibility wrapper for the original smaller-row caller."""
    if len(request.controls.get("embellishments",[]))<2:
        return verify_exact_two(sessions_root,request)
    return None


def _iter_gear_start_requests(base_request, trinket_ids=None, embellishment_candidates=None,
                        *, mode="joint", sessions_root=None,
                        locked_trinket_ids=None, locked_embellishments=None,
                        locked_effect_tokens=None,auto_craft_stats=False):
    """Build exact existing v113 request payloads; no HTTP or worker launch.

    Base request is an ordinary current-season LongRunStartRequest. Only
    candidate controls change; the exact binary, environment SHA, physical
    consumables, runtime budget and all other outer fields remain the same.
    Optional sessions_root enables read-only reuse of existing sealed trinket
    limit observations. The existing combined-limit validator checks a subset
    of positive source constraints, never admits a full scenario. Missing
    evidence is not zero/unlimited. Call core start only at execution time.
    """
    from v113_local_web_api import LongRunStartRequest

    request=LongRunStartRequest.model_validate(base_request)
    core.need(request.current_season_product and
              request.installed_season_game_build is not None and
              request.installed_manifest_sha256 is not None,
              "ADDON_A_EXACT_INSTALLED_SEASON_REQUIRED")
    fixed=request.model_dump(mode="json")
    sources=None
    source_loaded=sessions_root is not None
    if source_loaded:
        pool=(fixed["controls"].get("embellishments",[]) if mode in ("trinkets","consumables")
              else embellishment_candidates)
        # Malformed candidate rows still receive the normal parser's exact
        # error below. This source lookup never legitimizes a candidate.
        craft_ids={row["item_id"] for row in (pool if type(pool) is list else [])
                   if type(row) is dict and type(row.get("item_id")) is int}
        sources=_observed_sources(sessions_root,request,
                                  _trinket_pool(fixed["controls"],trinket_ids,mode),
                                  craft_ids=craft_ids,
                                  inspect_added_crafts=mode not in ("trinkets","consumables"))
    limits=None if sources is None else sources["limits"]
    def counts(pair):
        inherited=_inherited_count(fixed["controls"],pair,sources)
        # Do not enumerate speculative zero/one-effect scenarios. Add a
        # smaller physical-row count only on positive source evidence.
        return (2,2-inherited) if inherited in (1,2) else (2,)
    for candidate in iter_control_candidates(fixed["controls"],trinket_ids,
            embellishment_candidates,mode=mode,
            locked_trinket_ids=locked_trinket_ids,
            locked_embellishments=locked_embellishments,
            _source_counts=counts if source_loaded else None,
            locked_effect_tokens=locked_effect_tokens,auto_craft_stats=auto_craft_stats):
        if candidate["status"]!="PENDING_CORE_SOURCE_VALIDATION":
            yield candidate
            continue
        # Exact token/item membership is positive source evidence. Missing
        # tokens in an explicit registry are unresolved, not unlimited.
        options=None if sources is None else sources.get("embellishment_options")
        missing=None
        if options is not None:
            conflict=None
            for row in candidate["controls"]["embellishments"]:
                token=row["options"].get("embellishment")
                if token is None:continue
                entry=options.get(token)
                if entry is None:
                    missing="ADDON_A_EMBELLISHMENT_SOURCE_PENDING"
                elif row["item_id"] not in entry["item_ids"]:
                    conflict="CURRENT_SEASON_EMBELLISHMENT_WRONG_PHYSICAL_ITEM:"+row["slot"]
            if conflict:
                yield {**candidate,"status":"OBSERVED_SOURCE_CONFLICT","reason":conflict}
                continue
        physical_ids=[];craft_cap=2
        if source_loaded and mode not in ("trinkets","consumables"):
            conflict,repeat_pending,physical_ids,craft_cap=_added_craft_physical_check(
                candidate["controls"],sources)
            if conflict:
                yield {**candidate,"status":"OBSERVED_SOURCE_CONFLICT",
                       "reason":conflict,"observed_craft_limit_item_ids":physical_ids}
                continue
            missing=missing or repeat_pending
        payload=LongRunStartRequest.model_validate(
            {**fixed,"controls":candidate["controls"]}).model_dump(mode="json")
        small=len(payload["controls"]["embellishments"])<2
        if source_loaded:
            pair=payload["controls"]["trinket_ids"]
            observed={i:limits[i] for i in pair if limits is not None and i in limits}
            source_check={"status":("EXACT_INSTALL_NOT_FOUND" if limits is None
                                    else "OBSERVED_TRINKET_LIMIT_SUBSET"),
                          "observed_limit_item_ids":list(observed),
                          **({"observed_craft_limit_item_ids":physical_ids} if physical_ids else {}),
                          **({k:sources[k] for k in ("fixed_refresh_binding","trinket_refresh_generation")
                              if sources[k] is not None} if sources is not None else {})}
            user=(core.user_scenario(payload["controls"],allow_inherent_variable=True,
                                     default_ordinary_combat=True)
                  if small or sources is not None else None)
            if observed:
                # Apply only positive trinket restrictions and explicitly
                # added craft effects. Omitting unresolved additional effects
                # in this lower-bound check cannot authorize admission. The
                # exact untouched full request still goes to v098/v101.
                import v101_common_representative_equipment as common
                subset={**user,"special_items":[],
                        "embellishments":[r for r in user["embellishments"]
                                          if "embellishment" in r["options"]]}
                try:
                    common.validate_combined_inherent_embellishments(
                        subset,{},core.need,trinket_limits=observed)
                except core.SessionBlocked as exc:
                    reason=str(exc)
                    if reason not in ("V106_TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED",
                                      "V106_INHERENT_EMBELLISHMENT_CATEGORY_CONFLICT",
                                      "V106_COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED"):
                        raise
                    yield {**candidate,"status":"OBSERVED_SOURCE_CONFLICT",
                           "reason":reason,"source_check":source_check}
                    continue
            candidate={**candidate,"source_check":source_check}
            if small or sources is not None:
                try:
                    count=None if sources is None else _positive_total(user,sources)
                except core.SessionBlocked as exc:
                    reason=str(exc)
                    if reason in ("V106_TRINKET_UNIQUE_EQUIPPED_LIMIT_EXCEEDED",
                                  "V106_INHERENT_EMBELLISHMENT_CATEGORY_CONFLICT",
                                  "V106_COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED",
                                  "V106_INHERENT_VARIABLE_CRAFTED_ADDED_EFFECT_CONFLICT"):
                        yield {**candidate,"status":"OBSERVED_SOURCE_CONFLICT","reason":reason}
                        continue
                    count=None
                if count is not None and count>craft_cap:
                    yield {**candidate,"status":"OBSERVED_SOURCE_CONFLICT",
                           "reason":"V106_COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED"}
                    continue
                if small and mode!="consumables" and count!=2:
                    yield {**candidate,"status":"EXACT_TWO_SOURCE_PENDING",
                           "reason":"ADDON_A_EXACT_TWO_EFFECT_SOURCE_PENDING"}
                    continue
                if count==2:
                    selected_crafts={r["item_id"] for r in user["embellishments"]}
                    variable=bool(selected_crafts & sources["craft_markers"].keys())
                    candidate={**candidate,"source_check":{**source_check,
                        "positive_total_embellishment_count":2,
                        **({"selected_craft_refresh_generation":sources["craft_refresh_generation"]}
                           if variable else {})}}
        # An explicit known equipment conflict takes precedence over a
        # missing effect source. No missing-source candidate gets a start request.
        if missing:
            yield {**candidate,"status":"EMBELLISHMENT_SOURCE_PENDING","reason":missing}
            continue
        yield {**candidate,"start_request":payload}


def _gem_fixed_install_scope(doc):
    """Compare fixed physical choices, not environment-specific evidence IDs.
    Each v212 is separately verified; J is the only searched budget owner.
    """
    f=doc.get("official_F_physical_source") or {}
    o=doc.get("official_O_physical_source") or {}
    return (doc.get("simc_revision"),doc.get("official_G_reference_track","general"),
            doc.get("official_G"),doc.get("official_F"),doc.get("official_O"),
            {k:f.get(k) for k in ("physical_item_id","simc_input_token","crafting_quality","static_CHMV_vector")},
            o.get("selected_oil_item_ids_by_hand",{}),o.get("oil_by_hand",{}))


def iter_start_requests(base_request, trinket_ids=None, embellishment_candidates=None,
                        *, mode="joint", sessions_root=None,
                        locked_trinket_ids=None, locked_embellishments=None,
                        locked_effect_tokens=None, auto_craft_stats=False,
                        gem_variants=None, potion_tokens=None):
    """Optional outer axes: exact installed J variant and approved potion token.
    No new SimC effect engine or implicit environment substitution. Gear plans
    are reused for each potion, with the ordinary core admitting each request.
    """
    import re
    from v113_local_web_api import LongRunStartRequest
    kwargs=dict(mode=mode,sessions_root=sessions_root,locked_trinket_ids=locked_trinket_ids,
                locked_embellishments=locked_embellishments,locked_effect_tokens=locked_effect_tokens,
                auto_craft_stats=auto_craft_stats)
    if gem_variants is None and potion_tokens is None:
        core.need(mode!="consumables","ADDON_A_CONSUMABLE_POOL_REQUIRED")
        yield from _iter_gear_start_requests(base_request,trinket_ids,embellishment_candidates,**kwargs)
        return
    base=LongRunStartRequest.model_validate(base_request)
    core.need(sessions_root is not None,"ADDON_A_CONSUMABLE_EXACT_INSTALL_REQUIRED")
    core.need(gem_variants is None or type(gem_variants) is list and 1<=len(gem_variants)<=64,
              "ADDON_A_GEM_POOL_INVALID")
    core.need(potion_tokens is None or type(potion_tokens) is list and 1<=len(potion_tokens)<=64
              and all(type(t) is str and re.fullmatch(r"[a-zA-Z0-9_]+",t) for t in potion_tokens)
              and len(set(potion_tokens))==len(potion_tokens),"ADDON_A_POTION_POOL_INVALID")
    if potion_tokens is not None:
        core.need(type(base.controls.get("consumable_choices")) is dict,"ADDON_A_EXPLICIT_CONSUMABLE_CHOICES_REQUIRED")
    if gem_variants is not None:
        from v113_local_web_api import _v680_exact_installed_optional_document
        from v143_specialization_contracts import representative_scope_key, representative_scope_matches
        from v212_environment_manifest import installed_J_layout_scope
        expected_scope=representative_scope_key(base.controls["class"],base.controls["spec"],base.controls.get("weapon_form"))
        default_scope=representative_scope_matches(None,expected_scope)
        core.need(base.user_socket_total is not None,"ADDON_A_GEM_SOCKET_TOTAL_REQUIRED")
        # Gear-search base can contain placeholder gear; document lookup needs
        # target only. The gear planner validates the actual candidate user.
        user={"target":{"ilevel":base.controls["ilevel"]}}
        original=_v680_exact_installed_optional_document(sessions_root,base,user)
        core.need(original is not None,"ADDON_A_CONSUMABLE_EXACT_INSTALL_REQUIRED")
        original_scope=(installed_J_layout_scope(original) or {}).get("representative_spec")
        core.need(representative_scope_matches(expected_scope,original_scope) or
                  (default_scope and representative_scope_matches(None,original_scope)),
                  "ADDON_A_GEM_LAYOUT_DRIFT")
    variants=gem_variants if gem_variants is not None else [{
        "special_gem_id":base.user_special_gem_id,"installed_manifest_sha256":base.installed_manifest_sha256}]
    seen=set();ordinal=0
    for variant in variants:
        core.need(type(variant) is dict and set(variant)=={"special_gem_id","installed_manifest_sha256"},
                  "ADDON_A_GEM_VARIANT_INVALID")
        gem,sha=variant["special_gem_id"],variant["installed_manifest_sha256"]
        core.need((gem is None or type(gem) is int and 0<gem<=999999999 and (base.user_socket_total or 0)>=4)
                  and type(sha) is str and re.fullmatch(r"[a-f0-9]{64}",sha) and gem not in seen,
                  "ADDON_A_GEM_VARIANT_INVALID")
        seen.add(gem)
        variant_request=LongRunStartRequest.model_validate({**base.model_dump(mode="json"),
                         "user_special_gem_id":gem,"installed_manifest_sha256":sha})
        if gem_variants is not None:
            doc=_v680_exact_installed_optional_document(sessions_root,variant_request,user)
            core.need(doc is not None and _gem_fixed_install_scope(doc)==_gem_fixed_install_scope(original),
                      "ADDON_A_GEM_FIXED_INSTALL_SCOPE_DRIFT")
            j=installed_J_layout_scope(doc) or {}
            scope=j.get("representative_spec")
            # Legacy/default original pin can lack its own physical-J override.
            # Alternate forms must always use the exact sealed layout scope.
            core.need((j.get("socket_total")==base.user_socket_total and
                       j.get("special_gem_id")==gem and
                       representative_scope_matches(expected_scope,scope))
                       or (default_scope and representative_scope_matches(None,scope) and
                           sha==base.installed_manifest_sha256 and gem==base.user_special_gem_id),
                      "ADDON_A_GEM_LAYOUT_DRIFT")
        if potion_tokens is not None:
            # One verified token registry per J variant, never one lookup per
            # Cartesian-product candidate.
            import pathlib
            from v113_local_web_api import _v680_exact_installed_optional_document
            from v218_v098_profile_stage_adapter import current_season_approved_optional_choices
            if gem_variants is None:
                doc=_v680_exact_installed_optional_document(sessions_root, variant_request,
                    {"target":{"ilevel":base.controls["ilevel"]}})
            core.need(doc is not None,"ADDON_A_CONSUMABLE_EXACT_INSTALL_REQUIRED")
            path=(pathlib.Path(sessions_root)/"_fresh_season_sources"/("wago_"+doc["game_build"])/
                  "fresh_source"/("v212_installed_"+sha[:20]+".json"))
            approved=current_season_approved_optional_choices(doc,installed_path=path)["potion"]
            core.need(all(t=="disabled" or t in approved for t in potion_tokens),
                      "ADDON_A_POTION_NOT_INSTALLED")
        for plan in _iter_gear_start_requests(variant_request.model_dump(mode="json"),
                          trinket_ids,embellishment_candidates,**kwargs):
            original_potion=(plan["controls"].get("consumable_choices") or {}).get("potion","source_default")
            for potion in (potion_tokens if potion_tokens is not None else [original_potion]):
                row=copy.deepcopy(plan);ordinal+=1;row["ordinal"]=ordinal
                row["consumable_search"]={"gem":gem_variants is not None,"potion":potion_tokens is not None}
                row["consumable_variant"]={"special_gem_id":gem,"potion":potion}
                if potion_tokens is not None:
                    row["controls"].setdefault("consumable_choices",{})["potion"]=potion
                    if "start_request" in row:
                        core.user_scenario(row["controls"],allow_inherent_variable=True,default_ordinary_combat=True)
                        row["start_request"]["controls"]=row["controls"]
                yield row
