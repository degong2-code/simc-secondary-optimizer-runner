#!/usr/bin/env python3
"""Developer-only exact closure timing; no runtime changes or Native."""
from __future__ import annotations
import ast
import collections
import functools
import inspect
import json
import pathlib
import platform
import statistics
import sys
import tempfile
import time
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v217_stage_execution_engine as engine
import v218_v098_profile_stage_adapter as profile

ORIGINAL=engine.module_dependency_fingerprint
SOURCE=inspect.getsource(ORIGINAL)
ENTRIES=[profile.__file__,ROOT/"runner/v113_local_web_api.py"]

def statement_walk(tree):
    # Import / ImportFrom are statements. Only these grammar containers
    # can have statements as descendants; expressions/patterns cannot.
    containers=(ast.mod,ast.stmt,ast.excepthandler,ast.match_case)
    pending=[tree]
    while pending:
        node=pending.pop()
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            yield node
            continue
        pending.extend(child for child in ast.iter_child_nodes(node)
                       if isinstance(child,containers))

def variant(*,memo=False,prune=False,measure=None):
    src=SOURCE
    def replace(a,b):
        nonlocal src
        if src.count(a)!=1:
            raise AssertionError("PROBE_SOURCE_ANCHOR_DRIFT")
        src=src.replace(a,b)
    if memo:
        replace("    def local_module(name):","    @functools.lru_cache(maxsize=None)\n    def local_module(name):")
    if prune:
        replace("for node in ast.walk(tree):","for node in statement_walk(tree):")
    if measure is not None:
        replace("raw=path.read_bytes()","raw=timed('source_read',path.read_bytes)")
        replace('ast.parse(raw.decode("utf8"),filename=str(path))',
                'timed("ast_parse",lambda:ast.parse(raw.decode("utf8"),filename=str(path)))')
        replace("visited[path]=digest(raw)","visited[path]=timed('source_sha',lambda:digest(raw))")
        replace("        imports=set()","        walk_start=time.perf_counter()\n        imports=set()")
        replace("        for name in sorted(imports):",
                "        measure['ast_walk_and_import_names']+=time.perf_counter()-walk_start\n        for name in sorted(imports):")
        replace("candidate=local_module(name)","candidate=timed('module_resolution',lambda:local_module(name))")
    def timed(key,fn):
        t=time.perf_counter()
        try:return fn()
        finally:
            measure[key]+=time.perf_counter()-t
            measure[key+"_calls"]+=1
    ns=dict(vars(engine),functools=functools,statement_walk=statement_walk,
            timed=timed,measure=measure,time=time)
    exec(compile(src,"<exact-source-derived-probe>","exec"),ns)
    return ns["module_dependency_fingerprint"]

def outcome(fn,paths):
    try:return ("ok",fn(paths))
    except Exception as exc:return ("error",type(exc).__name__,str(exc))

def fixture_checks(methods):
    count=0;symlink_skipped=False
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)
        def put(name,raw):
            path=p/name;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw.encode("utf8") if isinstance(raw,str) else raw)
        def check(paths):
            nonlocal count
            expected=outcome(ORIGINAL,paths)
            for name,fn in methods.items():
                assert outcome(fn,paths)==expected,(name,expected)
            count+=1
            return expected
        put("entry.py", """import alpha, missing
from runner import beta
from pkg import child
from pkg import *
if True:
    import nested
else:
    import absent
try:
    import gamma
except Exception:
    import handler
finally:
    import cleanup
class C:
    def f(self):
        match 1:
            case 1:
                import match_child
async def f():
    import async_child
from . import ignored_relative
""")
        for n in ("alpha","beta","nested","gamma","handler","cleanup",
                  "match_child","async_child","ignored_relative"):
            put(n+".py","value=1\n")
        put("pkg/__init__.py","import alpha\n")
        put("pkg/child.py","from alpha import value\n")
        put("runner.py","")
        ep=[p/"entry.py"]
        first=check(ep)
        assert first[0]=="ok" and "ignored_relative.py" not in first[1]["files"]
        put("alpha.py","value=2\n")
        assert check(ep)!=first
        put("missing.py","import alpha\n")
        assert "missing.py" in check(ep)[1]["files"]
        (p/"missing.py").unlink()
        check(ep)
        put("alpha.py","invalid !!!")
        assert check(ep)[0]=="error"
        put("alpha.py",b"\xff")
        assert check(ep)[0]=="error"
        put("alpha.py","value=2\n")
        check([]);check([p/"absent.py"])
        check([p/"entry.py",p/"pkg/child.py"])
        put("pkg.py","import gamma\n")
        assert "pkg.py" in check(ep)[1]["files"]
        try:
            (p/"alpha.py").unlink()
            (p/"alpha.py").symlink_to(p/"beta.py")
        except (OSError,NotImplementedError):
            symlink_skipped=True
        else:
            assert "alpha.py" not in check(ep)[1]["files"]
        # Bound remains unchanged, including actual failure type/message.
        with mock.patch.object(engine,"MAX_CODE_MODULES",2):
            reduced={name:variant(memo=m,prune=q) for name,(m,q) in
                     (("memo",(True,False)),("prune",(False,True)),("both",(True,True)))}
            expected=outcome(ORIGINAL,ep)
            assert expected[0]=="error"
            if "production" in methods:reduced["production"]=methods["production"]
            for fn in reduced.values():assert outcome(fn,ep)==expected
            count+=1
    return dict(fixture_cases=count,symlink_skipped=symlink_skipped)

def main():
    methods={"memo":variant(memo=True),"prune":variant(prune=True),
             "both":variant(memo=True,prune=True)}
    fixtures=fixture_checks(methods)
    reference=ORIGINAL(ENTRIES)
    all_methods={"original":ORIGINAL,**methods}
    times={k:[] for k in all_methods}
    # Interleave order to reduce warm filesystem bias; identical tree.
    names=list(all_methods)
    for i in range(5):
        for name in names[i%4:]+names[:i%4]:
            start=time.perf_counter()
            actual=all_methods[name](ENTRIES)
            times[name].append(time.perf_counter()-start)
            assert actual==reference,name
    measurements={}
    for label,memo,prune in (("original",False,False),("both",True,True)):
        detail=collections.defaultdict(float)
        fn=variant(memo=memo,prune=prune,measure=detail)
        start=time.perf_counter()
        actual=fn(ENTRIES)
        wall=time.perf_counter()-start
        assert actual==reference
        detail["wall"]=wall
        keys=("source_read","ast_parse","source_sha","ast_walk_and_import_names","module_resolution")
        detail["other"]=wall-sum(detail[k] for k in keys)
        measurements[label]=dict(detail)
    print("CODE_CLOSURE_DIAGNOSTIC "+json.dumps(dict(
        status="OFFLINE_EXACT_EQUIVALENCE_COMPLETE",platform=platform.system(),
        python=platform.python_version(),module_count=reference["module_count"],
        sha256=reference["sha256"],source_bytes=sum(
            (ROOT/"runner"/name).stat().st_size for name in reference["files"]),
        samples_s=times,median_s={k:statistics.median(v) for k,v in times.items()},
        instrumented=measurements,**fixtures,native_attempts=0,
        environment_builds=0,production_integration=False),sort_keys=True))

def production_main():
    # Measure actual integrated v218, not a source-derived stand-in.
    import v216_environment_build_coordinator as owner
    actual=profile._profile_module_dependency_fingerprint
    fixtures=fixture_checks({"production":actual})
    reference=ORIGINAL(ENTRIES)
    methods={"original":ORIGINAL,"production":actual}
    times={k:[] for k in methods}
    names=list(methods)
    for i in range(5):
        for name in names[i%2:]+names[:i%2]:
            t=time.perf_counter()
            result=methods[name](ENTRIES)
            times[name].append(time.perf_counter()-t)
            assert result==reference,name
    profile._code_contract.cache_clear()
    assert profile._code_contract()==reference
    # The most relevant installed A7/effect compiler closures never
    # depended on v218 in the previous tree if absent now: only v218
    # production bytes changed, with an extra standard-library import.
    scopes={}
    for name,entries in (
            ("a7",[owner.a7_source_contract.__file__,owner.source_gear_pool.__file__,
                    owner.product_gear_db.__file__,engine.__file__]),
            ("effect",[owner.bonus_effect_review.__file__,owner.product_gear_db.__file__,
                        owner.source_gear_pool.__file__,engine.__file__])):
        closure=ORIGINAL(entries)
        scopes[name]=dict(sha256=closure["sha256"],module_count=closure["module_count"],
            includes_profile_adapter=pathlib.Path(profile.__file__).name in closure["files"])
    print("CODE_CLOSURE_PRODUCTION_DIAGNOSTIC "+json.dumps(dict(
        status="PRODUCTION_EQUIVALENCE_COMPLETE",platform=platform.system(),
        python=platform.python_version(),module_count=reference["module_count"],
        sha256=reference["sha256"],samples_s=times,
        median_s={k:statistics.median(v) for k,v in times.items()},
        installed_code_scopes=scopes,**fixtures,native_attempts=0,
        environment_builds=0,production_integration=True),sort_keys=True))


if __name__=="__main__":
    if sys.argv[1:]==["--production"]:
        production_main()
    elif not sys.argv[1:]:
        main()
    else:
        raise SystemExit("UNKNOWN_PROBE_ARGUMENT")
