"""Compare exact CPython releases, same host/input, no SimC or personal data.

Run from repository root. Candidate seed is trial-only, independently checked
against ORIGINAL ast.walk observations. Never relax the product eligibility.
"""
from __future__ import annotations
import argparse, ast, base64, contextlib, hashlib, inspect, json, os, pathlib
import statistics, subprocess, sys, tempfile, time, zlib
from unittest.mock import patch

ROOT=pathlib.Path(__file__).resolve().parents[1]
if not (ROOT/"runner").is_dir():
    ROOT=pathlib.Path.cwd()
sys.path[:0]=[str(ROOT),str(ROOT/"runner"),str(ROOT/"addons")]

def sha(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),default=str).encode()).hexdigest()

def measure_flask_recipe():
    # Reuse the PERF58 sealed synthetic 641203-row source fixture, current
    # production F/craft readers only. Fixture construction is not timed.
    import csv
    from urllib.parse import urlencode
    import joint_static_recipe_source as recipe
    import v216_environment_build_coordinator as env
    from tests.test_joint_static_recipe_source import fixture, BUILD
    se=env.stage_engine
    with tempfile.TemporaryDirectory() as d:
        base=pathlib.Path(d);paths,_,_=fixture(base)
        root=base/("wago_"+BUILD);root.mkdir()
        def seal(sid,version,inputs,files):
            outputs={k:rel for k,(rel,_) in files.items()}
            def execute():
                for _,(rel,raw) in files.items():
                    se._atomic_write(root/rel,raw)
            return se.execute_stage(root=root,stage_id=sid,stage_version=version,
                inputs=inputs,outputs=outputs,execute=execute)
        craft_raw=paths["CraftingData"].read_bytes()
        wago={"schema":"v161_wago_zero_seed_csv_snapshot_v1","build":BUILD,"locale":"enUS",
            "tables":{"CraftingData":{"sha256":se.digest(craft_raw),"bytes":len(craft_raw)}}}
        seal("fresh-wago-db2","v161-normal-collector-1",{},
             {"receipt":("wago/receipt.json",json.dumps(wago).encode()),
              "CraftingData":("wago/CraftingData.csv",craft_raw)})
        use_fields=["ID","SpellID","TriggerType","Charges","CoolDownMSec",
            "CategoryCoolDownMSec","SpellCategoryID","ChrSpecializationID","PlayerConditionID","LegacySlotIndex"]
        use_path=base/"use.csv"
        with use_path.open("w",newline="") as f:
            wr=csv.writer(f);wr.writerow(use_fields)
            wr.writerows((i+200,i+100,0,1,0,0,0,0,0,0) for i in [10,11])
        use_raw=use_path.read_bytes()
        seal("fresh-consumable-item-use-spell-source-other","v280-real-other-consumables-v2",{},
            {"item_effect":("source/v283_ItemEffect.csv",use_raw)})
        fields=["ID","SpellID","DifficultyID","EffectIndex","Effect","EffectAura",
            "EffectAuraPeriod","EffectMiscValue_0","EffectMiscValue_1","ImplicitTarget_0","ImplicitTarget_1",
            "EffectSpellClassMask_0","EffectSpellClassMask_1","EffectSpellClassMask_2","EffectSpellClassMask_3"]
        spell_path=base/"spell.csv"
        with spell_path.open("w",newline="") as f:
            wr=csv.writer(f);wr.writerow(fields)
            wr.writerows([(2,500,0,0,288,0,0,1,0,1,0,0,0,0,0),
              (310,110,0,0,6,189,0,0x700,0,1,0,0,0,0,0),
              (311,111,0,0,6,189,0,0xe0000,0,1,0,0,0,0,0)])
            wr.writerows((10000+i,10000+i,0,0,6,189,0,0,0,1,0,0,0,0,0) for i in range(640000))
            # Unrelated recipe effects: exercise finite capture, no selected identity changes.
            wr.writerows((1000000+i,1000000+i,0,0,288,0,0,10000+i,0,1,0,0,0,0,0) for i in range(1200))
        spell_raw=spell_path.read_bytes()
        source={"simc_relation_source":{"game_build":BUILD},"item_use_spell_join":{"item_effect_sha256":se.digest(use_raw)}}
        spell=seal("fresh-consumable-simc-spell-effect-source-other","v281-real-other-consumables-v2",{},
            {"spell_effect":("source/v284_SpellEffect.csv",spell_raw),
             "candidate":("source/v284_simc_consumable_relations.json",json.dumps(source).encode())})
        for family,tables in (("crafting",recipe.CRAFT_TABLES),("bonus",recipe.BONUS_TABLES)):
            for t in tables:
                url="https://wago.tools/db2/"+t+"/csv?"+urlencode({"build":BUILD,"locale":"enUS"})
                seal("season-"+family+"-raw-"+t,"same-build-raw-v1",
                    {"game_build":BUILD,"source_url":url},{"raw":("source/raw_"+t+".csv",paths[t].read_bytes())})
        sources={};items={}
        for iid in [10,11]:
            sources[iid]={"flask_use_source_scope":{"item_class":0,"item_subclass":3,"inventory_type":0,
                "expansion_id":99,"on_use_spell_ids":[iid+100]}}
            items[iid]=[{"item_effect_source":{"observed_effects":[{"item_effect_id":iid+200,"spell_id":iid+100,
              "trigger_type":0}],"missing_item_effect_ids":[],"item_effect_ids":[iid+200]},
              "spell_effect_source":{"observed_spell_effects":[{"effect":6,"difficulty_id":0}]}}]
        loaded=(source,items,spell["receipt_sha256"],"c"*64,set())
        relation={"source_stage":spell}
        with patch.object(recipe,"_FLASK_SCOPE_PROJECTIONS",recipe._ProjectionMemo()), \
             patch.object(recipe,"_RECIPE_PROJECTIONS",recipe._ProjectionMemo()):
            scope={}
            start=time.perf_counter()
            with recipe.shared_spell_effect_scan(scope):
                f=env._joint_flask_source_scope(root,relation,loaded,sources,10)
            midpoint=time.perf_counter()
            with recipe.shared_spell_effect_scan(scope):
                c=recipe.read_existing(root,BUILD,[777001])
            end=time.perf_counter()
        assert len(f["items"])==2 and c["items"][0]["options"][0]["bonus_id"]==1000
        def normalize(v):
            if isinstance(v,dict):return {k:normalize(x) for k,x in v.items()}
            if isinstance(v,list):return [normalize(x) for x in v]
            if isinstance(v,str):return v.replace(str(root),"<root>")
            return v
        return {"flask_src_seconds":midpoint-start,"recipe_src_seconds":end-midpoint,
                "flask_recipe_sha":sha(normalize([f,c])),"spell_source_bytes":len(spell_raw)}

def trial(order):
    import ssfindout_code_fingerprint as fast
    import v218_v098_profile_stage_adapter as profile
    import v216_environment_build_coordinator as owner
    import ssfindout_selected_item_projection as projection
    from tests.test_perf29_shared_code_fingerprint import fixture,read,entry_sets
    engine=owner.stage_engine
    runner=pathlib.Path(profile.__file__).resolve().parent
    raw=zlib.decompress(base64.b64decode(profile._PROFILE_IMPORT_INDEX,validate=True))
    assert hashlib.sha256(raw).hexdigest()==profile._PROFILE_IMPORT_INDEX_SHA256
    index=json.loads(raw)
    assert len(index)==184
    for rel,(digest,names) in index.items():
        src=(runner/rel).read_bytes()
        assert hashlib.sha256(src).hexdigest()==digest,rel
        actual=set()
        for node in ast.walk(ast.parse(src.decode("utf8"),filename=rel)):
            if isinstance(node,ast.Import):actual.update(a.name for a in node.names)
            elif isinstance(node,ast.ImportFrom) and not node.level and node.module:
                actual.add(node.module)
                actual.update(node.module+"."+a.name for a in node.names if a.name!="*")
        assert sorted(actual)==names,rel
    def checked_memo(root):
        memo=fast.reader_parsed_imports()
        # Same exact byte guards inside normal optimized dependency traversal.
        for rel,(digest,names) in index.items():memo.setdefault(root/rel,(digest,tuple(names)))
        return memo
    expected=engine.module_dependency_fingerprint([runner/"v218_v098_profile_stage_adapter.py",runner/"v113_local_web_api.py"])
    for paths in entry_sets():
        assert fast.module_dependency_fingerprint(paths,parsed_imports=checked_memo(runner))==engine.module_dependency_fingerprint(paths)
    physical_modules=[owner.tier_simc_bridge,owner.tier_simc_bridge.simc_tier,owner.simc_source,
        owner.simc_representative,owner.simc_representative.metadata,owner.simc_representative.chooser,
        owner.product_gear_db,engine,owner.season_budget_contract]
    paths=[pathlib.Path(x.__file__) for x in physical_modules]
    assert fast.module_dependency_fingerprint(paths,parsed_imports=checked_memo(runner))==engine.module_dependency_fingerprint(paths)
    output={"python":sys.version,"index_records":len(index),"production_eligible":bool(profile._profile_import_memo(runner)),
            "full_graphs_equal":True,"graph_sha":expected["sha256"],"phases":{}}
    # Isolate the cause of 3.12 vs 3.13 from all other operations.
    with patch.object(ast,"parse",wraps=ast.parse) as parses:
        source=inspect.getsource(owner.EnvironmentBuildBlocked)
        output["class_AST_calls"]=parses.call_count
    ts=[]
    for _ in range(3):
        start=time.perf_counter();observed=inspect.getsource(owner.EnvironmentBuildBlocked)
        ts.append(time.perf_counter()-start);assert observed==source
    output["class_source_sha"]=hashlib.sha256(source.encode()).hexdigest()
    output["class_inspect_seconds"]=statistics.median(ts)
    with tempfile.TemporaryDirectory() as tmp:
        root=pathlib.Path(tmp)
        fixture(root)
        expected_a7=read(root,old=True)
        data=root/"item_data.inc";data.write_bytes(b"synthetic item data\n"*600000)
        kw=dict(root=root,build="13.0.0.88888",request={"class":"mage","spec":"frost","target_ilevel":334},
                gear_bytes=b"gear",tier_bytes=b"tier",source_receipt_bytes=b"seed",item_data=data)
        contract=owner._one_spec_representative_stage_contract(**kw)
        def execute():
            path=root/contract["outputs"]["candidate"]
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b"{}")
        proof=engine.execute_stage(root=root,**contract,execute=execute)
        output["physical_contract_sha"]=sha(contract)
        output["a7_candidate_sha"]=sha(expected_a7["candidate"])
        for mode in order:
            # B tests ONLY the verified table with the candidate runtime. Same
            # product code and validation, no production eligibility change.
            ctx=patch.object(profile,"_profile_import_memo",side_effect=checked_memo) if mode=="B" else contextlib.nullcontext()
            with ctx:
                with fast.preparation_import_scope():
                    start=time.perf_counter()
                    profile._profile_import_memo(runner)
                    a7=read(root)
                    a7_time=time.perf_counter()-start
                    assert a7==expected_a7
                with fast.preparation_import_scope():
                    start=time.perf_counter()
                    actual=projection._physical_read_contract(**kw)
                    verified=engine.verify_stage(root=root,**actual)
                    physical_time=time.perf_counter()-start
                    assert actual==contract and verified["receipt_sha256"]==proof["receipt_sha256"]
                with fast.preparation_import_scope():
                    profile._code_contract.cache_clear()
                    start=time.perf_counter();actual=profile._code_contract()
                    profile_time=time.perf_counter()-start
                    assert actual==expected
                output["phases"][mode]={"a7_seconds":a7_time,"physical_seconds":physical_time,
                                       "profile_identity_seconds":profile_time}
    output.update(measure_flask_recipe())
    return output

def startup():
    start=time.perf_counter()
    import v293_local_longrun_session
    import ssfindout_addon_a_execution
    import v218_v098_profile_stage_adapter
    return {"core_import_seconds":time.perf_counter()-start}

def compare(paths):
    assert len(paths)==3,paths
    versions=["3.13.2","3.14.11","3.15.3"]
    rows=[];env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}
    def run(path,kind,order="AB"):
        start=time.perf_counter()
        p=subprocess.run([path,str(pathlib.Path(__file__).resolve()),"--"+kind,"--order",order],
            cwd=ROOT,env=env,text=True,capture_output=True,check=True,timeout=90)
        v=json.loads(p.stdout)
        return v,time.perf_counter()-start
    # Rotate execution order on the same Windows runner, fresh Python process.
    for repetition in range(3):
        for i in [(repetition+j)%3 for j in range(3)]:
            path=paths[i]
            boot,wall=run(path,"startup")
            case,_=run(path,"trial","AB" if repetition!=1 else "BA")
            assert case["python"].split()[0]==versions[i],case["python"]
            rows.append({"version":versions[i],"rep":repetition,"startup_wall":wall,**boot,**case})
            print("TRIAL",json.dumps(rows[-1],sort_keys=True),flush=True)
    for key in ("class_source_sha","graph_sha","physical_contract_sha","a7_candidate_sha","flask_recipe_sha"):
        assert len({v[key] for v in rows})==1,key
    summary={}
    for version in versions:
        subset=[x for x in rows if x["version"]==version]
        summary[version]={key:statistics.median(x[key] for x in subset) for key in
            ("startup_wall","core_import_seconds","class_inspect_seconds","flask_src_seconds","recipe_src_seconds")}
        for mode in "AB":
            summary[version][mode]={key:statistics.median(x["phases"][mode][key] for x in subset)
                for key in subset[0]["phases"][mode]}
    print("SUMMARY",json.dumps(summary,sort_keys=True),flush=True)
    pathlib.Path("perf66_runtime_benchmark.json").write_text(json.dumps({"same_host":True,"native_calls":0,
        "all_semantic_digests_equal":True,"trials":rows,"summary":summary},indent=2))
    return None

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--trial",action="store_true");p.add_argument("--startup",action="store_true")
    p.add_argument("--order",default="AB");p.add_argument("--compare",nargs=3)
    a=p.parse_args()
    if a.compare:compare(a.compare)
    elif a.trial:print(json.dumps(trial(a.order),sort_keys=True))
    elif a.startup:print(json.dumps(startup()))
    else:p.error("select a mode")
