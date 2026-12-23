"""Synthetic exact v213 reader discovery, no runtime integration or Native."""
import hashlib, inspect, json, pathlib, statistics, tempfile, time
import v098_target_user_scenario_bootstrap as profile
import v216_environment_build_coordinator as env
import v213_source_to_catalog as cat
from v241_fresh_source_stage_adapter import generation_paths
sha=lambda b:hashlib.sha256(b).hexdigest()
def encode(d): return (json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
def seal(d):
    d.pop("manifest_sha256",None)
    d["manifest_sha256"]=sha(cat.canonical(d).encode("utf8"))
    return d
def fixture(root,n):
    build="99.0.0.12345"; rev="a"*40
    gear={"season_build":build,"synthetic":[{"item_id":i+1,"name":"synthetic representative", "inventory_type":1} for i in range(n)]}
    tier={"retail_build":build,"synthetic":True}
    gp=root/"gear.json"; tp=root/"tier.json"
    gp.write_bytes(encode(gear)); tp.write_bytes(encode(tier))
    catalog={"gear":{"count":n,"slot_groups":{"head":[{"item_id":i+1,"slot_resolution_status":"SOURCE_INVENTORY_TYPE_RESOLVED","name":"synthetic representative","extra":list(range(8))} for i in range(n)]},"unresolved_count":0,"unresolved":[]},
        "enchants":{"items":[{"enchant_id":1,"token":"synthetic","inventory_type_mask":1,"ui_selectable":False,"slot_resolution_status":"SOURCE_MASK_RESOLVED"}],"count":1},
        "embellishments":{"registered_effects":[]},"temporary_enchants":{"source_rows":0,"highest_rank_candidates":[]},
        "gem_properties":{"source_count":1000,"source_records":[{"gem_property_id":i,"enchant_id":i,"color_mask":1,"minimum_ilevel":0} for i in range(1000)]}}
    d=seal({"schema":cat.SCHEMA,"status":"SOURCE_TO_CATALOG_JOINED_NOT_USER_PUBLISHED","native_calls":0,"network_calls":0,
        "automatic_ui_promotion":False,"selection_state_mutated":False,"simc_effect_reimplemented":False,
        "game_build":build,"simc_revision":rev,"source_provenance":{"v191":{"sha256_by_input":{"budget":None,"gear":sha(gp.read_bytes()),"tier":sha(tp.read_bytes())}}},
        "catalog":catalog,"v196_enchant_source":{"rows":[{"enchant_id":1,"token":"synthetic","inventory_type_mask":1,"approved":False}]},
        "source_join_audit":cat._source_join_audit(catalog)})
    path=root/generation_paths(False)["v213"][1];path.parent.mkdir();path.write_bytes(encode(d))
    install={"source_catalog_artifact_sha256":sha(path.read_bytes()),"source_catalog_manifest_sha256":d["manifest_sha256"],"game_build":build,"simc_revision":rev}
    return path,{"gear":gear,"tier":tier},{"catalog":path,"gear":gp,"tier":tp},rev,install,d
# exact original method except independent raw-digest memo; no mutable document cache
def bind(fn,replacements,extra):
    src=inspect.getsource(fn)
    for a,b in replacements:
        assert src.count(a)==1,a
        src=src.replace(a,b)
    scope={**fn.__globals__,**extra}
    exec(src,scope);return scope[fn.__name__]
def prototype():
    memo=set();counts={"miss":0,"hit":0}
    def validate(raw,d,digest=None):
        # same immutable buffer used to parse; caller may reuse its independently computed SHA
        key=(digest if digest is not None else sha(raw),len(raw))
        if key in memo: counts["hit"]+=1; return True
        counts["miss"]+=1
        cat.verify_catalog(d)
        if len(memo)>=8:memo.clear()
        memo.add(key);return True
    p=bind(profile._v191_raw_gear_tier_link,[("original_catalog.verify_catalog(catalog)","validate(raw['catalog'], catalog)")],{"validate":validate})
    e=bind(env._read_exact_installed_source_catalog,[("catalog,raw_sha=environment_manifest.read_json(path)","raw=path.read_bytes() if 0 < path.stat().st_size <= 25000000 else b''\n            if not raw:continue\n            raw_sha=environment_manifest.sha(raw)"),("source_to_catalog.verify_catalog(catalog)","catalog=json.loads(raw.decode('utf8'))\n            validate(raw,catalog,raw_sha)")],{"validate":validate})
    return p,e,counts
def main():
    trials=[]
    with tempfile.TemporaryDirectory() as tmp:
        for n in (500,5000,20000):
            root=pathlib.Path(tmp)/str(n);root.mkdir()
            path,bundle,originals,rev,installed,d=fixture(root,n)
            expected=(profile._v191_raw_gear_tier_link(bundle,originals,rev),env._read_exact_installed_source_catalog(root,installed))
            for mode in "ABBAAB":
                if mode=="A":p,e,c=profile._v191_raw_gear_tier_link,env._read_exact_installed_source_catalog,None
                else:p,e,c=prototype()
                t=time.perf_counter()
                # three representative reuse pairs within one process (not measured call count)
                for _ in range(3):
                    assert (p(bundle,originals,rev),e(root,installed))==expected
                trials.append({"rows":n,"bytes":path.stat().st_size,"mode":mode,"seconds":time.perf_counter()-t,"counts":c})
            p,e,c=prototype()
            assert e(root,installed)==expected[1]
            old=path.read_bytes()
            invalid=json.loads(old);invalid["catalog"]["gear"]["count"]+=1
            seal(invalid);path.write_bytes(encode(invalid))
            new_install={**installed,"source_catalog_artifact_sha256":sha(path.read_bytes()),"source_catalog_manifest_sha256":invalid["manifest_sha256"]}
            assert e(root,installed) is None
            assert e(root,new_install) is None # changed raw+inner re-sealed malformed still rejected
            try:p(bundle,originals,rev);raise AssertionError("profile accepted invalid source")
            except profile.UserScenarioBlocked:pass
            path.write_bytes(old);assert e(root,installed)==expected[1]
            # fresh parse prevents mutations leaking from a returned catalog
            new,_=e(root,installed);new["catalog"]["gear"]["count"]=-1
            assert e(root,installed)==expected[1]
    print(json.dumps({"trials":trials,"medians":{str(n):{m:statistics.median(x["seconds"] for x in trials if x["rows"]==n and x["mode"]==m) for m in "AB"} for n in (500,5000,20000)},"all_equal":True,"tampered_resealed_invalid_rejected":True,"native_calls":0},indent=2))
if __name__=="__main__":main()
