"""Read-only research over SimC input evidence, not a module admission engine.

Explicit comparable inputs and ownership come from the caller. Syntax adapters
may be incomplete; unresolved source locations are first-class evidence.
No content names, IDs, known option types or fixed value grammar are required.
"""
from collections import Counter, defaultdict
import hashlib
import re

_ASSIGNMENT = re.compile(r'^\s*([A-Za-z_][A-Za-z0-9_.]*)\s*(\+=|=)\s*(.*)$')
_HELPER = re.compile(r'\b(opt_[A-Za-z0-9_]+)\s*\(')
_LITERAL = re.compile(r'\s*"([A-Za-z_][A-Za-z0-9_.+]*?)"\s*,')
_ATOMS = re.compile(r'\d+|[^\W\d_]+|_+|\s+|.', re.UNICODE)


def _shape(value):
    # Lexical fingerprint, NOT a semantic type or a valid input schema.
    # Do not include user-supplied words or numbers in research output.
    return ''.join('N' if p.isdecimal() else 'W' if p.isalpha() else
                   '_' if p.startswith('_') else ' ' if p.isspace() else p
                   for p in _ATOMS.findall(value))


def _inventory(profile, excluded_prefixes):
    rows, unresolved, excluded = defaultdict(list), [], defaultdict(int)
    for number, line in enumerate(profile.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        match = _ASSIGNMENT.fullmatch(line)
        if not match:
            unresolved.append(number)
            continue
        key, operator, value = match.groups()
        prefix = next((p for p in excluded_prefixes if key.startswith(p)), None)
        if prefix is not None:
            excluded[prefix] += 1
            continue
        rows[key].append((number, operator, value))
    return rows, unresolved, dict(excluded)


def compare_profiles(current, *, owned_keys, baseline=None, excluded_prefixes=()):
    """Observe differences for a caller-selected comparable profile pair.

    Owned keys are not dropped: new values/forms are visible for research.
    A changed value is not proof of a new feature, invalidity or season content.
    No raw values, actor-scope inference, execution or mutation.
    """
    prefixes = tuple(excluded_prefixes)
    if any(not p.endswith('.') for p in prefixes):
        raise ValueError('NAMESPACE_PREFIX_MUST_END_IN_DOT')
    owned = frozenset(owned_keys)
    new, unresolved, excluded = _inventory(current, prefixes)
    old, old_unresolved, old_excluded = _inventory(baseline or '', prefixes)
    observations = []
    for key in sorted(new.keys() | old.keys()):
        a, b = old.get(key, []), new.get(key, [])
        exact = lambda rows: [(op, value) for _, op, value in rows]
        shape = lambda rows: [(op, _shape(value)) for _, op, value in rows]
        if baseline is None:
            change = 'OBSERVED'
        elif not a:
            change = 'ADDED_KEY'
        elif not b:
            change = 'REMOVED_KEY'
        elif exact(a) == exact(b):
            change = 'UNCHANGED'
        elif shape(a) == shape(b):
            change = 'VALUE_CHANGED'
        else:
            change = 'FORM_CHANGED'
        if change == 'UNCHANGED':
            continue
        observations.append({'key': key, 'ownership': 'CORE' if key in owned else 'UNRESOLVED',
                             'change': change, 'baseline_lines': [n for n, _, _ in a],
                             'current_lines': [n for n, _, _ in b],
                             'baseline_forms': shape(a), 'current_forms': shape(b)})
    # Same unresolved line numbers do not imply the same unparsed input.
    def unresolved_text(text, positions):
        lines = text.splitlines()
        return [lines[n - 1] for n in positions]
    unresolved_changed = None if baseline is None else (
        unresolved_text(current, unresolved) != unresolved_text(baseline, old_unresolved))
    return {'observations': observations, 'current_unresolved_lines': unresolved,
            'baseline_unresolved_lines': old_unresolved,
            'current_excluded_counts': excluded, 'baseline_excluded_counts': old_excluded,
            'source_changed': None if baseline is None else current != baseline,
            'unresolved_content_changed': unresolved_changed}


def inspect_option_source(source, *, registration_markers=('add_option',)):
    """Inspect caller-selected C++ source scope, not a general C++ parser.

    Literal names and helper symbols are observations, including new helpers.
    Dynamic names, multiline/unrecognized registrations remain unresolved.
    Caller supplies path/revision/scope; no claim that every option is found.
    """
    markers = tuple(registration_markers)
    if not markers or any(not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', m) for m in markers):
        raise ValueError('REGISTRATION_MARKER_INVALID')
    marker = re.compile(r'\b(?:' + '|'.join(map(re.escape, markers)) + r')\s*\(')
    records, unresolved = [], []
    block = False
    for number, line in enumerate(source.splitlines(), 1):
        # Only support straightforward leading block/line comments. A lexical
        # candidate is not parser registration proof, even with a literal name.
        line = line.strip()
        if block:
            if '*/' not in line:
                continue
            line = line.split('*/', 1)[1].strip()
            block = False
        if line.startswith('/*'):
            if '*/' not in line[2:]:
                block = True
                continue
            line = line[2:].split('*/', 1)[1].strip()
        call = marker.match(line)
        if not call:
            continue
        tail = line[call.end():].lstrip()
        found = _HELPER.match(tail)
        literal = _LITERAL.match(tail, found.end()) if found else None
        if not literal:
            unresolved.append(number)
            continue
        records.append({'line': number, 'literal': literal.group(1), 'helper': found.group(1)})
    return {'records': records, 'unresolved_lines': unresolved,
            'status': 'SOURCE_OBSERVATIONS_ONLY'}



def compare_option_sources(current, *, baseline=None, registration_markers=('add_option',)):
    """Compare an explicitly paired source scope, including unrecognized changes.

    An unchanged lexical projection must not hide a changed source. A digest
    difference is a review hint, not proof of a new option or changed semantics.
    This does not discover arbitrary source paths or parse new C++ syntax.
    """
    now = inspect_option_source(current, registration_markers=registration_markers)
    old = (None if baseline is None else
           inspect_option_source(baseline, registration_markers=registration_markers))
    digest = lambda text: hashlib.sha256(text.encode('utf-8')).hexdigest()
    inventory = lambda result: Counter((r['literal'], r['helper']) for r in result['records'])
    source_changed = None if baseline is None else digest(current) != digest(baseline)
    changes = []
    if old is not None:
        before, after = inventory(old), inventory(now)
        changes = [{'literal': key[0], 'helper': key[1], 'before': before[key], 'after': after[key]}
                   for key in sorted(before.keys() | after.keys()) if before[key] != after[key]]
    if not now['records'] or now['unresolved_lines'] or (old and old['unresolved_lines']):
        status = 'COVERAGE_REVIEW_REQUIRED'
    elif source_changed and not changes:
        status = 'SOURCE_CHANGED_WITHOUT_REGISTRATION_DELTA'
    elif source_changed:
        status = 'SOURCE_CHANGED_WITH_REGISTRATION_DELTA'
    else:
        status = 'SOURCE_OBSERVATIONS_ONLY'
    return {'status': status, 'source_changed': source_changed, 'current_sha256': digest(current),
            'baseline_sha256': None if baseline is None else digest(baseline),
            'registration_changes': changes, 'current': now, 'baseline': old}


def correlate(report, declarations):
    """Join literal evidence; prefix evidence remains a hint, not permission."""
    exact, prefixes = defaultdict(list), defaultdict(list)
    for row in declarations:
        literal = row['literal']
        (prefixes if literal.endswith('.') else exact)[literal].append(row)
    output = []
    for row in report['observations']:
        key = row['key']
        hits = exact.get(key, []) + exact.get(key + '+', [])
        hints = [record for prefix, rows in prefixes.items() if key.startswith(prefix) for record in rows]
        output.append(dict(row, literal_evidence=hits, prefix_evidence=hints))
    return output


def compare_source_inventory(current, *, baseline=None, complete_scope=False):
    """Compare caller-paired source path -> byte identity inventories.

    No extension, filename or language filter. Caller owns same-scope and
    identity-domain evidence. Missing entries in a partial inventory are not
    deletions. Never fetch or execute files; changed paths are review targets.
    """
    for inventory in (current, baseline):
        if inventory is None:
            continue
        for path, identity in inventory.items():
            if (not isinstance(path, str) or not path or not isinstance(identity, str)
                    or not identity):
                raise ValueError('SOURCE_INVENTORY_ENTRY_INVALID')
    before = {} if baseline is None else baseline
    changes = []
    for path in sorted(current.keys() | before.keys()):
        old, new = before.get(path), current.get(path)
        if baseline is None:
            change = 'OBSERVED'
        elif old is None:
            change = 'ADDED' if complete_scope else 'NEWLY_OBSERVED'
        elif new is None:
            change = 'REMOVED' if complete_scope else 'NOT_OBSERVED'
        elif old != new:
            change = 'MODIFIED'
        else:
            continue
        changes.append({'path': path, 'change': change, 'before': old, 'after': new})
    return {'status': 'PATH_OBSERVATIONS_ONLY', 'complete_scope': complete_scope,
            'changes': changes}


# Adapter for the generated SimC trait_data_t table, not a general C++ parser.
# The caller must establish the consumer's tree/class scope and enum values
# from the exact source. No feature key, content ID, or observed preset is
# used to infer group membership or gameplay legality.
_TRAIT_ARRAY = re.compile(
    r'static constexpr std::array<trait_data_t,\s*(\d+)>\s+'
    r'__trait_data_data\s*\{\s*\{\s*\n(.*?)\n\}\s*\};', re.S)
_TRAIT_ROW = re.compile(
    r'\s*\{\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),'
    r'\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(-?\d+),\s*(-?\d+),'
    r'\s*(-?\d+),\s*"((?:[^"\\]|\\.)*)",'
    r'\s*\{\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\s*\},'
    r'\s*\{\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\s*\},'
    r'\s*(\d+),\s*(\d+)\s*\},?\s*')


def project_trait_choice_groups(source, *, game_build, tree_index, class_id,
                                normal_type, choice_type):
    """Project optional UI groups from a source-established trait table scope.

    This is a structural observation, not a new runtime admission rule.
    Unknown/tiered/mixed nodes and spec/subtree-scoped data stay unresolved.
    Entry IDs are not serialized here: the actual consuming parser owns the
    token grammar and any rank meaning. Never infer exclusion from examples.
    """
    result = dict(status="TRAIT_STRUCTURE_UNRESOLVED", groups=[],
                  unresolved_nodes=[], parsed_rows=0, declared_rows=0,
                  source_sha256=hashlib.sha256(source.encode("utf8")).hexdigest())
    if (not re.fullmatch(r'\d+(?:\.\d+){3}', game_build)
            or any(type(v) is not int or v < 0 for v in
                   (tree_index, class_id, normal_type, choice_type))
            or normal_type == choice_type):
        raise ValueError("TRAIT_PROJECTION_SCOPE_INVALID")
    header = re.match(r'// Player trait definitions, wow build ([0-9.]+)\r?\n', source)
    match = _TRAIT_ARRAY.search(source)
    if not header or header.group(1) != game_build or not match:
        return dict(result, reason="TRAIT_TABLE_OR_BUILD_UNRESOLVED")
    result["declared_rows"] = int(match.group(1))
    nodes = defaultdict(list)
    ids = set()
    for line in match.group(2).splitlines():
        row = _TRAIT_ROW.fullmatch(line)
        if not row:
            return dict(result, reason="TRAIT_ROW_LAYOUT_UNRESOLVED")
        result["parsed_rows"] += 1
        if (int(row[1]), int(row[2])) != (tree_index, class_id):
            continue
        entry, node = int(row[3]), int(row[4])
        # The generic consumer scope cannot silently include spec or subtree
        # variants. Future adapters may explicitly model those scopes.
        if any(int(row[i]) for i in range(15, 24)):
            return dict(result, reason="TRAIT_SPEC_OR_SUBTREE_SCOPE_UNRESOLVED")
        if not entry or not node or entry in ids:
            return dict(result, reason="TRAIT_ENTRY_ID_UNRESOLVED")
        ids.add(entry)
        # Preserve names as source data; escaped C++ string syntax has not
        # been established for this adapter's display labels.
        if not row[14] or "\\" in row[14]:
            return dict(result, reason="TRAIT_LABEL_UNRESOLVED")
        nodes[node].append(dict(entry_id=entry, name=row[14],
                                max_ranks=int(row[5]), row=int(row[11]),
                                col=int(row[12]), selection_index=int(row[13]),
                                node_type=int(row[24])))
    if result["parsed_rows"] != result["declared_rows"]:
        return dict(result, reason="TRAIT_ROW_COUNT_MISMATCH")
    for node, entries in sorted(nodes.items()):
        kinds = {e["node_type"] for e in entries}
        order = {e["selection_index"] for e in entries}
        positions = {(e["row"], e["col"]) for e in entries}
        if kinds == {choice_type} and len(order) == len(entries) and len(positions) == 1:
            mode = "OPTIONAL_SINGLE"
        elif kinds == {normal_type} and len(entries) == 1:
            mode = "OPTIONAL_INDEPENDENT"
        else:
            result["unresolved_nodes"].append(node)
            continue
        result["groups"].append(dict(node_id=node, mode=mode,
            entries=sorted(entries, key=lambda e: e["selection_index"])))
    result["groups"].sort(key=lambda g: (g["entries"][0]["row"],
                                         g["entries"][0]["col"], g["node_id"]))
    result["status"] = ("TRAIT_GROUPS_PARTIAL" if result["unresolved_nodes"] else
                        "TRAIT_GROUPS_OBSERVED" if nodes else "NO_TRAITS_IN_SCOPE")
    return result
