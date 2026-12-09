"""Read-only discovery of additional SimC inputs; never admits or applies them.

The caller supplies core ownership and source evidence. This is not a full
SimC or Lua parser, a game legality validator, or an effect engine.
"""
import re
from season_input_investigation import _inventory

_KEY = r"[A-Za-z_][A-Za-z0-9_.]*"
_REGISTRY_START = re.compile(r"^\s*local\s+TRAIT_SYSTEMS\s*=\s*\{\s*(?:--.*)?$")
_REGISTRY_END = re.compile(r"^\s*\}\s*(?:--.*)?$")
_REGISTRY_ENTRY = re.compile(
    r"^\s*\{\s*name\s*=\s*(['\"])(" + _KEY + r")\1\s*,\s*"
    r"systemID\s*=\s*([1-9][0-9]*)\s*\}\s*,?\s*(?:--.*)?$")


def addon_trait_systems(source):
    """Read the observed simple registry shape, fail closed on format drift.

    No Lua execution. An absent/changed registry is not evidence that no
    additional content exists. Caller may continue profile-only discovery.
    """
    starts = [i for i, line in enumerate(source.splitlines())
              if _REGISTRY_START.fullmatch(line)]
    if len(starts) != 1:
        raise ValueError("TRAIT_REGISTRY_UNAVAILABLE_OR_AMBIGUOUS")
    entries = {}
    for line in source.splitlines()[starts[0] + 1:]:
        if _REGISTRY_END.fullmatch(line):
            return entries
        if not line.strip() or line.lstrip().startswith("--"):
            continue
        match = _REGISTRY_ENTRY.fullmatch(line)
        if not match:
            raise ValueError("TRAIT_REGISTRY_FORMAT_UNRECOGNIZED")
        key, system_id = match.group(2), int(match.group(3))
        if key in entries or system_id in entries.values():
            raise ValueError("TRAIT_REGISTRY_DUPLICATE")
        entries[key] = system_id
    raise ValueError("TRAIT_REGISTRY_UNTERMINATED")


def discover(profiles, *, owned_keys, excluded_prefixes=(), trait_systems=None):
    """Compare named source texts with explicit core/nonmodule ownership.

    Results are observations, not valid input, legal loadouts or approvals.
    Unknown values are not returned. Trait-system values are evidence only;
    repeated/append assignments retain their order, not a guessed final value.
    Unparsed non-comment lines retain count and locations, never execute.
    """
    owned = frozenset(owned_keys)
    prefixes = tuple(excluded_prefixes)
    evidence = {} if trait_systems is None else dict(trait_systems)
    if any(not p.endswith(".") for p in prefixes):
        raise ValueError("NAMESPACE_PREFIX_MUST_END_IN_DOT")
    observations = {}
    unparsed, locations, excluded = {}, {}, {}
    for source, profile in profiles.items():
        rows, unresolved, skipped = _inventory(profile, prefixes)
        for key, values in rows.items():
            if key in owned:
                continue
            for number, operator, value in values:
                row = {"source": source, "line": number, "operator": operator}
                if key in evidence:
                    row["observed_value"] = value
                observations.setdefault(key, []).append(row)
        if unresolved:
            unparsed[source] = len(unresolved)
            locations[source] = unresolved
        if skipped:
            excluded[source] = skipped
    # Registry-only entries may be supported but absent from these profiles.
    keys = set(observations) | {k for k in evidence if k not in owned
                               and not k.startswith(prefixes)}
    return {"candidates": [
        {"key": key,
         "classification": ("TRAIT_SYSTEM_CANDIDATE" if key in evidence
                            else "UNCLASSIFIED"),
         "system_id": evidence.get(key),
         "observations": observations.get(key, [])}
        for key in sorted(keys)], "unparsed_lines": unparsed,
        "unparsed_locations": locations, "excluded_counts": excluded}
