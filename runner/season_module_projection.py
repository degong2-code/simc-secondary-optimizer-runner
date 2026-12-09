"""Project exact observed configurations into NON-executable module drafts.

The source investigator owns immutable blob acquisition. Grouping is an
explicit research input: co-occurrence alone does not establish semantics.
Never infer OFF, static CHMV ownership, gameplay legality or applicability.
No content name, option-helper type or value grammar is hardcoded here.
"""
from __future__ import annotations
import hashlib
import json

import season_investigation_core as core
import season_module_inputs as modules


def _sha(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False).encode("utf8")).hexdigest()


def validate_groups(groups):
    modules.need(type(groups) is list and len(groups) <= 4,
                 "MODULE_PROJECTION_GROUPS_INVALID")
    output, seen = [], set()
    for group in groups:
        modules.need(type(group) is list and 1 <= len(group) <= 16
                     and all(type(key) is str and 0 < len(key) <= 120
                             and key.isprintable() and key == key.strip() for key in group),
                     "MODULE_PROJECTION_GROUP_INVALID")
        folded = {key.lower() for key in group}
        modules.need(len(folded) == len(group) and not (seen & folded),
                     "MODULE_PROJECTION_GROUP_OVERLAP")
        seen.update(folded)
        output.append(sorted(group))
    return sorted(output)


def project(*, revision, game_build, groups, profiles, declarations, actor_keys):
    """profiles: verified source path -> {identity,text,status} from investigator.

    Drafts contain public upstream values only. Profiles with missing, duplicate,
    append, case-conflicting or ambiguous actor assignments are not variants.
    Unknown syntax is retained in the source report and summarized here. Exact
    literal registration is lexical evidence, not semantic permission.
    """
    groups = validate_groups(groups)
    actors = {key.lower() for key in actor_keys}
    parsed = {}
    for path, row in sorted(profiles.items()):
        if row["text"] is None:
            parsed[path] = None
            continue
        entries, unresolved, _ = core._inventory(row["text"], ())
        by_case = {}
        for key in entries:
            by_case.setdefault(key.lower(), []).append(key)
        ambiguous = (sum(len(entries[key]) for key in entries if key.lower() in actors) > 1
                     or any(k.lower() in {"copy", "active", "armory", "local_json", "enemy", "pet"}
                            for k in entries))
        parsed[path] = entries, unresolved, by_case, ambiguous
    output = []
    for keys in groups:
        exact = {key: [row for row in declarations if row["literal"] == key] for key in keys}
        missing = [key for key in keys if not exact[key]]
        eligible = all(modules._key(key) for key in keys)
        observations, unique = [], {}
        for path, row in sorted(profiles.items()):
            if parsed[path] is None:
                observations.append({"path": path, "status": row["status"]})
                continue
            entries, unresolved, by_case, ambiguous = parsed[path]
            absent = [key for key in keys if key not in entries]
            conflict = [key for key in keys if by_case.get(key.lower(), []) != [key]
                        and key.lower() in by_case]
            malformed = [key for key in keys if key in entries and
                         (len(entries[key]) != 1 or entries[key][0][1] != "=" or
                          not modules._value(entries[key][0][2]))]
            obs = {"path": path, "identity": row["identity"],
                   "unparsed_line_count": len(unresolved)}
            if ambiguous or conflict or malformed or absent or not eligible:
                obs.update(status="PROFILE_REVIEW_REQUIRED", missing_keys=absent,
                           ambiguous_keys=sorted(set(conflict + malformed)),
                           ambiguous_actor_scope=ambiguous,
                           unsupported_group=not eligible)
            else:
                assignments = {key: entries[key][0][2] for key in keys}
                digest = _sha(assignments)
                source = {"path": path, "blob_sha": row["identity"].split()[-1]}
                witness = {**source, "lines": {key: entries[key][0][0] for key in keys},
                           "unparsed_line_count": len(unresolved)}
                if digest not in unique:
                    unique[digest] = {"id": "observed_" + digest,
                                      "label": "원본 관측 설정 " + digest[:10],
                                      "assignments": assignments, "source": source,
                                      "witnesses": []}
                unique[digest]["witnesses"].append(witness)
                obs.update(status="EXACT_ASSIGNMENT_OBSERVED", variant_id=unique[digest]["id"])
            observations.append(obs)
        variants = [unique[digest] for digest in sorted(unique)]
        evidence = {(row["path"], row["identity"].split()[-1])
                    for rows in exact.values() for row in rows}
        evidence.update((w["path"], w["blob_sha"]) for v in variants for w in v["witnesses"])
        unresolved_reasons = ["CORE_OWNERSHIP_UNVERIFIED", "ACTOR_APPLICABILITY_UNVERIFIED",
                              "OFF_SEMANTICS_UNVERIFIED", "STATIC_CHMV_UNVERIFIED"]
        if missing:
            unresolved_reasons.append("EXACT_REGISTRATION_UNCORRELATED")
        if not eligible:
            unresolved_reasons.append("ASSIGNMENT_ADAPTER_UNSUPPORTED")
        if any(row["status"] != "EXACT_ASSIGNMENT_OBSERVED" or row.get("unparsed_line_count")
               for row in observations):
            unresolved_reasons.append("INCOMPLETE_OR_UNPARSED_PROFILE_EVIDENCE")
        if not variants:
            unresolved_reasons.append("NO_EXACT_VARIANTS_OBSERVED")
        # A deterministic module-shaped draft, deliberately rejected by runtime
        # schema until actual ownership/OFF/static/applicability are resolved.
        draft = None
        if eligible and variants and not missing and len(evidence) <= 32:
            group_id = _sha(keys)
            draft = {"schema": modules.SCHEMA,
                "definition_id": "candidate_" + _sha([game_build, revision, keys]),
                "module_key": "candidate_" + group_id,
                "label": " / ".join(keys)[:160], "game_build": game_build,
                "simc_revision": revision, "adapter": "EXACT_ACTOR_ASSIGNMENTS",
                "off_state": None, "static_CHMV_policy": None,
                "source_evidence": [{"path": p, "blob_sha": s} for p, s in sorted(evidence)],
                "variants": [{k: v for k, v in row.items() if k != "witnesses"} for row in variants]}
        output.append({"option_keys": keys, "status": "MODULE_DRAFT_REVIEW_REQUIRED",
            "missing_exact_registration": missing, "registration_evidence": exact,
            "observations": observations, "variants": variants, "definition_draft": draft,
            "unresolved_reasons": unresolved_reasons, "module_admitted": False})
    return output
