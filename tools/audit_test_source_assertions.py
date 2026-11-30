"""Inventory tests that may assert source text instead of behavior.

Diagnostic only: a candidate is NOT automatically a defect. Review API,
security, packaging, schema, fixture and rendered-text contracts separately.
Never remove an assertion simply because this scan flags it.
"""
from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
METHODS = {"assertIn", "assertNotIn", "assertRegex", "assertNotRegex",
           "assertEqual", "assertNotEqual", "assertTrue", "assertFalse",
           "assertLess", "assertGreater", "assertLessEqual", "assertGreaterEqual"}
SOURCE_NAMES = {"js", "html", "css", "raw", "source", "code", "script",
                "ui", "api_source", "source_text", "app_js", "page", "workflow"}
SOURCE_SUFFIX = re.compile(r"\.(?:py|js|ts|css|html|ya?ml|bat|ps1|sh)(?:['\"/]|$)", re.I)
JS_ASSERT = re.compile(r"\bassert(?:\.[A-Za-z]+)?\s*\(.*\b(?:raw|source|js|html|css|code|script)\s*\.\s*(?:includes|indexOf|match|startsWith|endsWith|split|slice)\s*\(")

def names(node):
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}

def string_literal(node):
    return any(isinstance(n, ast.Constant) and isinstance(n.value, str)
               for n in ast.walk(node))

def scan(path):
    text = path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    if path.suffix != ".py":
        return [(i, "embedded-js") for i, line in enumerate(lines, 1)
                if JS_ASSERT.search(line)]
    tree = ast.parse(text, filename=str(path))
    found = set()
    for fn in (n for n in ast.walk(tree)
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))):
        tracked = set()
        assignments = []
        for item in ast.walk(fn):
            if not isinstance(item, (ast.Assign, ast.AnnAssign)) or item.value is None:
                continue
            value = item.value
            targets = item.targets if isinstance(item, ast.Assign) else [item.target]
            dest = set().union(*(names(t) for t in targets))
            # Slice pre-split lines rather than ast.get_source_segment, which
            # repeatedly splits the whole large test module for every assignment.
            source = "\n".join(lines[value.lineno-1:value.end_lineno])
            origin = ((SOURCE_SUFFIX.search(source) and
                       ("read_text" in source or ".get(" in source))
                      or ("read_text(" in source and dest & SOURCE_NAMES)
                      or "inspect.getsource(" in source)
            assignments.append((dest, names(value), bool(origin)))
        # Iterate only until simple aliases reach a fixed point.
        while True:
            before = len(tracked)
            for dest, dependencies, origin in assignments:
                if origin or dependencies & tracked:
                    tracked.update(dest)
            if len(tracked) == before:
                break
        for n in ast.walk(fn):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in METHODS:
                if (names(n) & (tracked | SOURCE_NAMES)) and string_literal(n):
                    found.add((n.lineno, "source-assert" if names(n) & tracked else "review-name"))
            elif isinstance(n, ast.Assert) and (names(n.test) & (tracked | SOURCE_NAMES)) and string_literal(n.test):
                found.add((n.lineno, "python-assert"))
    # Includes embedded Node harness assertions; extraction boundaries are
    # candidates for robust harness migration, not silently counted as errors.
    found.update((i, "embedded-js") for i, line in enumerate(lines, 1)
                 if JS_ASSERT.search(line))
    return sorted(found)

def main():
    paths = sorted(p for root in ("tests", "integration_probes")
                   for p in (ROOT/root).rglob("*")
                   if p.is_file() and p.suffix in (".py",".js",".ts"))
    counts = Counter()
    errors = []
    for path in paths:
        try:
            rows = scan(path)
        except (OSError, UnicodeError, SyntaxError) as exc:
            errors.append((str(path.relative_to(ROOT)),type(exc).__name__))
            continue
        if rows:
            counts.update(kind for _,kind in rows)
            refs = ",".join(f"{line}:{kind}" for line,kind in rows)
            print(f"TEST_SOURCE_REVIEW {path.relative_to(ROOT).as_posix()} {len(rows)} {refs}")
    for path,kind in errors:
        print(f"TEST_SOURCE_SCAN_ERROR {path} {kind}")
    print(f"TEST_SOURCE_SCAN_SUMMARY files={len(paths)} read={len(paths)-len(errors)} "
          f"errors={len(errors)} candidates={sum(counts.values())} types={dict(counts)}")
    # No count-based gate; this is an inventory, not a quality score.

if __name__ == "__main__":
    main()
