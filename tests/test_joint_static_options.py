"""Focused joint owner preparation; synthetic season-neutral static records."""
import unittest
from unittest import mock
import pathlib
import v098_target_user_scenario_bootstrap as bootstrap
import v216_environment_build_coordinator as environment
import joint_static_recipe_source as recipe
import v046_static_item_cache as cache
import joint_static_options as options
import joint_static_method_policy as planner

S=cache.STATS
def vec(*x):return dict(zip(S,x))
def fixture():
    root="craft,id=90001,ilevel=501,bonus_id=12/777,crafted_stats=32/36"
    other="craft,id=90001,ilevel=501,bonus_id=13/777,crafted_stats=36/49"
    pending="craft,id=90001,ilevel=501,bonus_id=14/777,crafted_stats=32/40"
    source={"item_id":90001,"status":"SOURCE_RELATION_ONLY","options":[
        {"bonus_id":12,"pair":[32,36]},{"bonus_id":13,"pair":[36,49]},{"bonus_id":14,"pair":[32,40]}]}
    c=cache.empty_cache("source_build_99_1_2_34567")
    for token,rating in ((root,vec(37,37,0,0)),(other,vec(0,37,37,0))):
        _,opts=cache.parse_encoded(token)
        ident=options._variant_key(c["season"],"wrists",opts)
        static={"secondary":rating,"primary_other":{"intellect":100},"weapon_if_native":{}}
        c["variants"][cache.digest(ident)]={"identity":ident,"static":static,
            "static_digest":cache.digest(static),"source_kind":"NATIVE_JSON2_RESOLVED_VARIANT",
            "observed_slot":"wrists","metadata":{"native_json_sha256":"b"*64},
            "eligible_for_gear_sum_only_in_exact_same_variant":True}
    return root,other,pending,source,cache.check_cache(c)

class JointOptions(unittest.TestCase):
    def test_intent(self):
        self.assertIsNone(options.checked_intent(None,[]))
        self.assertEqual(options.checked_intent({"flask":"auto","crafted":{"wrists":"locked"}},["wrists"]),
                         {"flask":"auto","crafted":{"wrists":"locked"}})
        for raw in ({"flask":"disabled","crafted":{}},{"flask":"auto","crafted":{}},
                    {"flask":True,"crafted":{"wrists":"auto"}}):
            with self.assertRaises(ValueError):options.checked_intent(raw,["wrists"])
    def craft(self,mode="auto"):
        root,other,pending,source,c=fixture()
        r=options.project_craft(slot="wrists",selected_line=root,source_item=source,
            checked_cache=c,owner_total=74,source_sha="a"*64,mode=mode)
        return r,root,other,pending
    def test_exact_variant_and_locked(self):
        r,root,other,pending=self.craft()
        self.assertEqual({o.token for o in r["options"]},{root,other})
        self.assertEqual(r["pending"],[{"pair":[32,40],"bonus_id":14,"token":pending,
                                      "reason":"EXACT_STATIC_VARIANT_PENDING"}])
        locked,*_=self.craft("locked")
        self.assertEqual([o.token for o in locked["options"]],[root])
    def test_wrong_scope_and_nonstat(self):
        root,other,_,source,c=fixture()
        def project(line=root,total=74):
            return options.project_craft(slot="wrists",selected_line=line,source_item=source,
                checked_cache=c,owner_total=total,source_sha="a"*64,mode="auto")
        for line,total in ((root.replace("501","502"),74),(root+",enchant_id=99",74),(root,75)):
            with self.assertRaises(ValueError):project(line,total)
        _,opts=cache.parse_encoded(other)
        row=c["variants"][cache.digest(options._variant_key(c["season"],"wrists",opts))]
        row["static"]["primary_other"]["intellect"]+=1
        row["static_digest"]=cache.digest(row["static"])
        self.assertIn("NON_SECONDARY_STATIC_CHANGED",[p["reason"] for p in project()["pending"]])
        row["source_kind"]="USER_REQUESTED_MANUAL_CORRECTION"
        self.assertIn("EXACT_STATIC_VARIANT_PENDING",[p["reason"] for p in project()["pending"]])
    def test_bare_owner_and_source_derived_geometry(self):
        root,other,pending,source,c=fixture()
        line=root+",gem_id=99,enchant_id=88"
        # Remove the unrelated bonus only in this separate synthetic fixture;
        # exact root and alternative static cache identity follows v432.
        root2=root.replace("/777","");other2=other.replace("/777","")
        line2=root2+",gem_id=99,enchant_id=88"
        for token in (root2,other2):
            orig=token.replace("bonus_id=12,","bonus_id=12/777,").replace("bonus_id=13,","bonus_id=13/777,")
            _,old=cache.parse_encoded(orig);_,new=cache.parse_encoded(token)
            r=dict(c["variants"][cache.digest(options._variant_key(c["season"],"wrists",old))])
            r["identity"]=options._variant_key(c["season"],"wrists",new)
            c["variants"][cache.digest(r["identity"])]=r
        geo={"geometry_sha256":"f"*64,"item":{"item_id":90001,
            "stat_allocations_from_simc_source":[{"modifier":24,"allocation":3500,"socket_factor":"0.0"},
            {"modifier":25,"allocation":3500,"socket_factor":"0"}]}}
        def project(line,g):
            return options.project_craft(slot="wrists",selected_line=line,source_item=source,
                checked_cache=c,owner_total=74,source_sha="a"*64,mode="auto",
                bare_static=True,geometry_source=g)
        before=cache.digest(c)
        r=project(line2,geo)
        self.assertEqual(len(r["options"]),3)
        derived=next(o for o in r["options"] if o.rating==(37,0,0,37))
        self.assertIn("gem_id=99,enchant_id=88",derived.token)
        self.assertEqual(r["origins"][derived.token],"SOURCE_DERIVED_EQUAL_ALLOCATION")
        self.assertEqual(cache.digest(c),before)
        self.assertEqual(len(project(line,geo)["options"]),2) # unknown bonus: no derivation
        geo["item"]["stat_allocations_from_simc_source"][1]["allocation"]=3499
        self.assertEqual(len(project(line2,geo)["options"]),2)

    def test_selected_owner_preparation_binds_real_profile_and_existing_cache(self):
        root,other,pending,source,c=fixture()
        root=root+",gem_id=99";other=other+",gem_id=99"
        zero=vec(0,0,0,0);L=vec(10,0,0,0);O=vec(0,50,0,0);E=vec(0,0,10,0)
        k="1"*64;alt="2"*64;build="99.1.2.34567"
        def doc(key,token,rating,identity):
            return {"manifest_sha256":key,"game_build":build,"target_ilevel":501,
                "official_F":90,"official_F_physical_source":{"physical_item_id":12 if key==k else 13,
                 "simc_input_token":token,"static_CHMV_vector":rating,"crafting_quality":2,"F_rating":90,
                 "original_F_source_sha256":identity,"v278_native_pair_receipt_sha256":["a"*64,"b"*64],
                 "source_verification":"EXACT_NATIVE","source_authentication_created_here":False,
                 "other_flask_effects_unverified_here":True},
                 "trusted_budget_component_source_identities":{"F":{"source_sha256":identity,
                 "source_verification":"EXACT_NATIVE"}}}
        ds={k:doc(k,"flask_a",vec(0,0,0,90),"c"*64),
            alt:doc(alt,"flask_b",vec(0,90,0,0),"d"*64)}
        def installed(*args,**kw):return ds[kw["expected_installed_manifest_sha256"]],{}
        _,raw_opts=cache.parse_encoded(root)
        profile="flask=flask_a\nwrists="+root+"\n"
        profile_sha=cache.digest(profile.encode())
        changed={"slot":"wrists","selected_id":90001,"selected_static":{
            "rating":vec(37,37,0,0),"static_digest":cache.digest(
                next(v["static"] for v in c["variants"].values() if v["identity"]["options"]["bonus_id"]=="12/777"))}}
        cfg={"equipment":{"crafted":[{"slot":"wrists","item_id":90001,"ilevel":501,
             "options":{k:v for k,v in raw_opts.items() if k not in ("id","ilevel","source")}}]},
             "constraints":{"minimum_rating":zero,"min_fraction":zero}}
        proof={"base_B":1000,"final_T":1050,"fixed_O":O,"fixed_E":E,"fixed_L_in_G_once":L,
            "J":80,"F":90,"static_cache_season":c["season"],"game_build":build,"target_ilevel":501,
            "installed_v212_manifest_sha256":k,"selected_budget_identity_sha256":"7"*64,
            "changed_physical_slots":[changed]}
        verified={**{n:proof[n] for n in ("base_B","final_T","fixed_O","fixed_E",
                 "selected_budget_identity_sha256","installed_v212_manifest_sha256")},
             "status":"B8_V096_SOURCE_ONLY_PROFILE_AND_STATIC_BOUNDS_VALIDATED",
             "source_profile_sha256":profile_sha,"flask_F":vec(0,0,0,90),"upper_B":vec(600,550,600,600)}
        selected={"status":"B8_SELECTED_V096_COMPLETE_PROFILE_BUDGET_NOT_ADMITTED",
             "budget_preflight":proof,"v096_selected_source_only_preflight":verified,
             "source_profile_sha256":profile_sha,"profile_simc":profile,"scenario_source_only":cfg,
             "final_source_identity_sha256":"8"*64}
        def old_prepare(**kw):
            kw["_selected_cache_consumer"](pathlib.Path("static.json"),"9"*64,c)
            return selected
        before=cache.digest(c)
        with mock.patch.object(bootstrap,"_selected_season_profile_budget_preflight",side_effect=old_prepare) as old, \
             mock.patch.object(environment,"find_verified_installed_season_environment",side_effect=installed) as lookup, \
             mock.patch.object(environment,"read_selected_crafted_stat_sources",return_value={
                  "items":[source],"source_projection_sha256":"a"*64}) as recipes, \
             mock.patch.object(recipe,"read_selected_geometry",side_effect=ValueError("GEOMETRY_PENDING")) as geo:
            out=bootstrap.prepare_joint_selected_profile_source_only(
                intent={"flask":"auto","crafted":{"wrists":"auto"}},
                sessions_root=pathlib.Path("test"),stage_root=pathlib.Path("wago_"+build),
                flask_manifest_shas=[k,alt],allowed_tokens=[{"flask":"flask_a","wrists":root},
                    {"flask":"flask_b","wrists":other}])
        old.assert_called_once();self.assertEqual(lookup.call_count,2)
        recipes.assert_called_once();geo.assert_called_once()
        self.assertEqual(out["geometry_pending"],"GEOMETRY_PENDING")
        self.assertFalse(out["runtime_native_authorized"])
        self.assertEqual(out["domain"].total,1000)
        self.assertFalse(out["domain"].feasible((600,0,400,0)))
        self.assertEqual(cache.digest(c),before)
        self.assertEqual(out["source_profile"],profile)
        # Real selected wrapper, no caller-provided tuple or extra install.
        cohort={"schema":"joint_single_environment_F_sources_v1",
            "rows":[{"token":"flask_a","rating":vec(0,0,0,90),"evidence_sha256":"c"*64},
                    {"token":"flask_b","rating":vec(0,90,0,0),"evidence_sha256":"d"*64}],
            "pending":[],"new_native_calls":0,"compatible_group_inferred":False}
        scopes=[]
        def f_owner(**kw):
            scopes.append(recipe._SPELL_EFFECT_SHARE.get())
            return cohort
        def recipe_owner(**kw):
            self.assertIs(scopes[-1],recipe._SPELL_EFFECT_SHARE.get())
            return {"items":[source],"source_projection_sha256":"a"*64}
        with mock.patch.object(bootstrap,"_selected_season_profile_budget_preflight",side_effect=old_prepare), \
             mock.patch.object(environment,"prepare_joint_flask_cohort",side_effect=f_owner) as fowner, \
             mock.patch.object(environment,"read_selected_crafted_stat_sources",side_effect=recipe_owner), \
             mock.patch.object(recipe,"read_selected_geometry",side_effect=ValueError("GEOMETRY_PENDING")):
            auto_args=dict(intent={"flask":"auto","crafted":{"wrists":"auto"}},
                sessions_root=pathlib.Path("test"),stage_root=pathlib.Path("wago_"+build),
                joint_environment_result={"fixture":True})
            auto=bootstrap.prepare_joint_selected_profile_source_only(**auto_args)
            fowner.assert_called_once()
            self.assertEqual(fowner.call_args.kwargs["manifest_sha"],k)
            self.assertEqual(fowner.call_args.kwargs["max_new_native_calls"],0)
            replay=bootstrap.prepare_joint_selected_profile_source_only(**auto_args)
            self.assertEqual(auto["domain"].identity,replay["domain"].identity)
            self.assertIsNotNone(scopes[0]);self.assertIsNot(scopes[0],scopes[1])
            self.assertIsNone(recipe._SPELL_EFFECT_SHARE.get())
            marks=[]
            traced=options.prepare_from_selected(selected=selected,checked_cache=c,
                _prepare_timing=marks.append,**auto_args)
            self.assertEqual(marks,[
                "JOINT_F_SOURCE_BEGIN","JOINT_F_SOURCE_END",
                "JOINT_RECIPE_SOURCE_BEGIN","JOINT_RECIPE_SOURCE_END",
                "JOINT_GEOMETRY_SOURCE_BEGIN","JOINT_GEOMETRY_SOURCE_END",
                "JOINT_DOMAIN_BUILD_BEGIN","JOINT_DOMAIN_BUILD_END"])
            self.assertEqual(traced["domain"].identity,auto["domain"].identity)
            self.assertEqual({k:v for k,v in traced.items() if k!="domain"},
                             {k:v for k,v in auto.items() if k!="domain"})
            with self.assertRaisesRegex(ValueError,"JOINT_SOURCE_OWNED_SINGLE_F_ENVIRONMENT"):
                bootstrap.prepare_joint_selected_profile_source_only(
                    **auto_args,flask_manifest_shas=[k,alt])
        comp=auto["source_owned_compatibility"]
        self.assertEqual(comp["status"],"PARTIAL_SOURCE_OWNED_OPTIONS")
        self.assertFalse(comp["auto_flask_scope_resolved"])
        self.assertEqual(comp["allowed_tokens"],sorted(
            [{"flask":"flask_a","wrists":root},{"flask":"flask_a","wrists":other}],
            key=lambda row:row["wrists"]))
        self.assertIn({"owner":"flask","token":"flask_b",
            "reason":"F_USE_EFFECT_COMPATIBILITY_PENDING"},comp["pending"])
        self.assertFalse(auto["runtime_native_authorized"])
        self.assertEqual(cache.digest(c),before)
        self.assertEqual(auto["domain"].allocate((500,50,100,350))["options"][0]["token"],
                         "flask_a")

    def test_source_owned_composition_zero_two_and_mixed(self):
        flask=self.flasks("locked")
        def compose(crafts,modes):
            return options._compose_selected_options(flask=flask,crafts=crafts,
                intent={"flask":"locked","crafted":modes},fsource={})

        zero=compose([],{})
        self.assertEqual(zero["allowed_tokens"],[{"flask":"flask_a"}])
        auto=options._compose_selected_options(flask=self.flasks(),crafts=[],
            intent={"flask":"auto","crafted":{}},fsource={
                "schema":"joint_single_environment_F_sources_v1",
                "compatible_tokens":["flask_a","flask_b"],
                "compatibility_source":{"status":"JOINT_F_DIRECT_SOURCE_SCOPE_PROJECTED"},
                "pending":[]})
        self.assertTrue(auto["auto_flask_scope_resolved"])
        self.assertEqual(auto["allowed_tokens"],[{"flask":"flask_a"},{"flask":"flask_b"}])
        self.assertEqual(zero["status"],"SOURCE_OWNED_OPTIONS_PREPARED")
        left,root,other,_=self.craft()
        # Independent second selected slot, different physical ID.
        r2,o2,p2,src,c=fixture()
        src={**src,"item_id":90002}
        for token in (r2,o2):
            _,opts=cache.parse_encoded(token)
            old=c["variants"][cache.digest(options._variant_key(c["season"],"wrists",opts))]
            _,opts2=cache.parse_encoded(token.replace("90001","90002"))
            ident=options._variant_key(c["season"],"finger1",opts2)
            c["variants"][cache.digest(ident)]={**old,"identity":ident,"observed_slot":"finger1"}
        def right(mode):
            return options.project_craft(slot="finger1",selected_line=r2.replace("90001","90002"),
                source_item=src,checked_cache=c,owner_total=74,source_sha="f"*64,mode=mode)
        both=compose([left,right("auto")],{"wrists":"auto","finger1":"auto"})
        self.assertEqual(len(both["allowed_tokens"]),4)
        self.assertEqual(both,compose([right("auto"),left],{"finger1":"auto","wrists":"auto"}))
        mixed=compose([left,right("locked")],{"wrists":"auto","finger1":"locked"})
        self.assertEqual(len(mixed["allowed_tokens"]),2)
        self.assertTrue(all(row["finger1"]==r2.replace("90001","90002")
                            for row in mixed["allowed_tokens"]))
        with self.assertRaisesRegex(ValueError,"JOINT_LOCKED_CRAFT_COMPOSITION_DRIFT"):
            compose([left],{"wrists":"locked"})

    def flasks(self,mode="auto"):
        return options.project_flasks(rows=[
            {"token":"flask_a","rating":vec(0,0,0,90),"evidence_sha256":"c"*64},
            {"token":"flask_b","rating":vec(0,90,0,0),"evidence_sha256":"d"*64},
            {"token":"different_total","rating":vec(0,0,0,99),"evidence_sha256":"e"*64}],
            selected_token="flask_a",owner_total=90,mode=mode)
    def test_joint_candidate_actual_profile_and_union_request(self):
        # Real v091/v090/v092 input path; synthetic F/P source owners.
        import tempfile
        import v091_weapon_oil_external_adapter as oil
        import v093_inclusive_adaptive_scheduler_bridge as adaptive
        import v291_durable_multiscale_native_runner as runner
        import joint_static_runtime as runtime
        import joint_static_domain as domain
        from test_v091_weapon_oil_external_adapter import fury,BIN,REV
        from v082_fury_plate_dual_twohand_native import DECLARED_F
        with tempfile.TemporaryDirectory() as folder:
            profile,cfg,fill=fury(folder)
            profile="\n".join(l for l in profile.splitlines()
                 if not l.startswith(("report_details=","collect_action_sequence=")))+"\n"
            profile+="report_details=0\ncollect_action_sequence=0\n"
            cfg["source"]["profile_sha256"]=cache.digest(profile.encode())
            cfg["combat"]["report_options"]={"report_details":False,"collect_action_sequence":False}
            cfg["runtime"]["max_native_calls"]=64
            binary=pathlib.Path(folder)/"fake-simc.exe";binary.write_bytes(b"synthetic fixture")
            b=oil.prepare(profile,cfg,fill,cache.empty_cache(),"dual_two_hand",
                ["main_hand","off_hand"])
            ctx=adaptive.prepare(b,cache.digest(binary.read_bytes()),"a"*40,56,320)
            p=b["oil"]["profile"];bound=ctx["identity"]
            fl=cfg["consumables"]["flask"]
            fs=options.project_flasks(rows=[
                {"token":fl,"rating":DECLARED_F,"evidence_sha256":"a"*64},
                {"token":"flask_synthetic_crit","rating":vec(165,0,0,0),"evidence_sha256":"b"*64}],
                selected_token=fl,owner_total=165,mode="auto")
            crafts=[]
            for slot in ("wrists","off_hand"):
                token=next(l.partition("=")[2] for l in p.splitlines() if l.startswith(slot+"="))
                other=token.replace("crafted_stats=49/36","crafted_stats=49/32")
                self.assertNotEqual(token,other)
                variants=(domain.Option(slot,token,(0,37,37,0),"c"*64),
                          domain.Option(slot,other,(37,0,37,0),"d"*64))
                crafts.append({"owner":slot,"options":variants,"owner_total":74,
                    "selected_token":token,"pending":[],"origins":{x.token:"EXACT_NATIVE_VARIANT" for x in variants}})
            intent={"flask":"auto","crafted":{q["owner"]:"auto" for q in crafts}}
            comp=options._compose_selected_options(flask=fs,crafts=crafts,intent=intent,
                fsource={"schema":"joint_single_environment_F_sources_v1",
                   "compatible_tokens":[fl,"flask_synthetic_crit"],
                   "compatibility_source":{"status":"JOINT_F_DIRECT_SOURCE_SCOPE_PROJECTED"},"pending":[]})
            total,lo,hi=runtime.bounds.bounds(b["prepared"]["scenario"],b["prepared"]["static_budget"])
            zero=vec(0,0,0,0);O=bound["oil_vector"]
            d=options.prepare_domain(total_T=bound["approved_final_T"],oil=options.vector(O),
                lower=lo,upper=hi,fixed={"L":(0,0,0,0),"E":(0,0,0,0)},
                flask=fs,crafts=crafts,allowed=comp["allowed_tokens"],scope={"fixture":True})
            j={"status":"JOINT_SELECTED_DOMAIN_PREPARED_NOT_ADMITTED","runtime_native_authorized":False,
                "source_profile":p,"domain":d,"flask":fs,"crafted":crafts,"fixed_crafts":{},
                "intent":intent,"source_owned_compatibility":comp,
                "selected_source_binding":{"source_profile_sha256":bound["source_profile_sha256"],
                   "final_source_identity_sha256":"e"*64,"installed_v212_manifest_sha256":"f"*64,
                   "scenario_digest":bound["scenario_digest"],"base_B":total,"final_T":d.total_T,
                   "J":138,"F":165,"fixed_L":zero,"fixed_E":zero,"fixed_O":O,"selected_F":DECLARED_F}}
            joint=runtime.bind_for_proposals(ctx,j)
            # A cap can remove source-proven options from the feasible union;
            # resolution is determined by the proven source tuples, not
            # by the number of remaining feasible tuples.
            with mock.patch.object(d,"_choices",d._choices[:1]):
                self.assertIs(runtime.checked_execution_domain(joint),d)
            import v293_local_longrun_session as local
            rebound=local.rebind_scout_iterations(joint,48)
            self.assertIs(rebound["joint_proposal"]["domain"],d)
            self.assertNotEqual(rebound["joint_proposal"]["identity_sha256"],
                                joint["joint_proposal"]["identity_sha256"])
            self.assertEqual(rebound["identity"]["scout_iterations"],48)
            target=vec(1500,0,900,950)
            # Match the product's canonical output root on Windows as well.
            out=pathlib.Path(folder).resolve()
            def proposal(phase,it):
                return runner._request(joint,DECLARED_F,out,
                    {"index":0,"phase":phase,"target":target,"iterations":it})[0]
            scout=proposal("scout",56);confirm=proposal("precision",320)
            self.assertEqual(scout["joint_allocation"],confirm["joint_allocation"])
            self.assertNotEqual(scout["case_key"],confirm["case_key"])
            self.assertIn("flask=flask_synthetic_crit\n",scout["input"])
            self.assertEqual(sum("crafted_stats=49/32" in l for l in scout["input"].splitlines()),2)
            self.assertEqual(scout["raw_gear_override"],{k:scout["target"][k]-
                scout["static_flask_F_vector"][k] for k in S})
            self.assertEqual(scout["raw_gear_override"]["haste_rating"],32)
            self.assertEqual(scout["input_sha256"],cache.digest(scout["input"].encode()))
            with self.assertRaisesRegex(ValueError,"BASE_TARGET_BELOW_FIXED_COMPONENT_FLOOR"):
                adaptive.request(ctx,target,DECLARED_F,out/"legacy.json")
            actual={"sim":{"players":[{"flask":"flask_synthetic_crit","gear":{
                r["owner"]:{"encoded_item":r["token"],"ilevel":334}
                for r in scout["joint_allocation"]["options"] if r["owner"]!="flask"}}]}}
            self.assertEqual(runtime.accept_options(scout,actual)["allocation_sha256"],
                             scout["joint_allocation"]["allocation_sha256"])
            actual["sim"]["players"][0]["flask"]=fl
            with self.assertRaisesRegex(ValueError,"JOINT_NATIVE_FLASK_DRIFT"):
                runtime.accept_options(scout,actual)
            with self.assertRaisesRegex(ValueError,"JOINT_GROUP_EXECUTION_NOT_ADMITTED"):
                runner.run(joint,DECLARED_F,out/"nonexistent.exe",out/"no-write",max_native_calls=64)
            self.assertFalse((out/"no-write").exists())

            # Exercise actual v291 writer + Cubic64 + complete wave replay
            # using synthetic JSON2 from the executed batch (not Native).
            import joint_static_group as groups
            import json
            result_dir=out/"joint-results";cancel=out/"CANCEL"
            kwargs={"max_native_calls":64,"research_profileset_group_size":64,
                "research_cubic24":True,"research_parallel_workers":8,
                "joint_execution":True,"cancel_file":cancel}
            counter=[0];seen_tokens=set()
            def fake_process(args,**kw):
                path=pathlib.Path(args[1]);lines=path.read_text("utf8").splitlines()
                parent={}
                children={}
                for line in lines:
                    if line.startswith('profileset."candidate_'):
                        key,setting=line.split('"+=',1)
                        idx=int(key.rsplit("_",1)[1])
                        k,_,v=setting.partition("=");children.setdefault(idx,{})[k]=v
                    else:
                        k,sep,v=line.partition("=")
                        if sep:parent[k]=v
                n=len(children)+1;iterations=int(parent["iterations"]);means=[]
                for i in range(n):means.append(200000+100*counter[0]+i)
                for i in range(n):
                    opts=parent|children.get(i,{})
                    threads=8 if i==0 else 1
                    actor={"flask":opts["flask"],"temporary_enchant":opts["temporary_enchant"],
                           "gear":{slot:{"encoded_item":opts[slot],"ilevel":334}
                                   for slot in ("wrists","off_hand")},
                           "collected_data":{"buffed_stats":{"stats":{k:int(opts["gear_"+k]) for k in S}},
                               "dps":{"count":iterations-1,"mean":means[i],"mean_std_dev":500}}}
                    seen_tokens.add((opts["flask"],opts["wrists"],opts["off_hand"]))
                    sim={"options":{"seed":1000+counter[0]*64+i,"iterations":iterations+threads-1,
                          "threads":threads,"target_error":0,"deterministic":0},"players":[actor]}
                    if i==0:sim["profilesets"]={"results":[{"name":"candidate_%03d"%k,
                         "mean":means[k],"mean_stddev":500,"iterations":iterations} for k in range(1,n)]}
                    pathlib.Path(opts["json2"]).write_text(json.dumps({"report_version":"2.0.0",
                         "git_revision":"a"*40,"sim":sim}),encoding="utf8")
                counter[0]+=1
                if counter[0]==1:cancel.touch()
                return mock.Mock(returncode=0)
            with mock.patch.object(groups,"available_cpu_count",return_value=16), \
                 mock.patch.object(groups.subprocess,"run",side_effect=fake_process) as process:
                first=runner.run(joint,DECLARED_F,binary,result_dir,**kwargs)
                self.assertEqual(first["status"],"PAUSED_USER_CANCEL")
                self.assertEqual(first["completed_cases"],24)
                self.assertEqual(process.call_count,1)
                cancel.unlink()
                replay=runner.run(joint,DECLARED_F,binary,result_dir,cache_only=True,**kwargs)
                self.assertEqual(replay["completed_cases"],24)
                self.assertEqual(process.call_count,1)
                done=runner.run(joint,DECLARED_F,binary,result_dir,**kwargs)
                self.assertEqual(done["completed_cases"],64)
                self.assertEqual(process.call_count,4)
                self.assertEqual(done["joint_group_execution"]["requested_iterations"],5696)
                self.assertEqual(done["joint_group_execution"]["counted_samples"],5632)
                self.assertIn("native_options",done["summary"]["observed_best_joint"])
                self.assertGreater(len(seen_tokens),1)
                replay=runner.run(joint,DECLARED_F,binary,result_dir,cache_only=True,**kwargs)
                self.assertEqual(replay["completed_cases"],64)
                self.assertEqual(process.call_count,4)
                # Read-only export path uses saved batch and actual winning
                # child's assignments, not the installed anchor flask.
                import lab152_saved_group_result as export
                rows=runner._load_journal(result_dir/"V291_JOURNAL.jsonl")
                win=next(row for row in rows if row["case_key"]==
                    done["summary"]["observed_best_joint"]["case_key"])
                ident={"simc_binary_sha256":bound["binary_sha256"],"simc_revision":bound["revision"]}
                saved={"native_budget":64,"research_parallel_workers":8,"joint_execution":True}
                snapshot={str(path):path.read_bytes() for path in result_dir.rglob("*") if path.is_file()}
                for row in (rows[0],rows[1],win):
                    native,profile,evidence=export.resolve(result_dir,rows,row,ident,saved,done)
                    self.assertEqual(native["joint_native_options"],row["joint_native_options"])
                    self.assertEqual(cache.digest(profile),evidence["ordinary_input_sha256"])
                    for opt in row["joint_allocation"]["options"]:
                        self.assertIn(opt["owner"]+"="+opt["token"],profile.decode().splitlines())
                self.assertEqual(snapshot,{str(path):path.read_bytes() for path in result_dir.rglob("*") if path.is_file()})
                self.assertEqual(process.call_count,4)
                # Alter original executed bytes: no retry and no new launch.
                batch=result_dir/"groups"/"group_00000"/"attempt_000001"/"input.simc"
                batch.write_bytes(batch.read_bytes()+b"# tamper\n")
                with self.assertRaisesRegex(ValueError,"EXECUTED_INPUT_DRIFT"):
                    runner.run(joint,DECLARED_F,binary,result_dir,cache_only=True,**kwargs)
                self.assertEqual(process.call_count,4)

    def test_plain_installed_joint_v096_v293_preparation_and_worker(self):
        self._plain_installed_joint_v096_v293_preparation_and_worker(False)

    def test_perf42b_fresh_worker_admission_cancel_drift_and_resume(self):
        self._plain_installed_joint_v096_v293_preparation_and_worker(True)

    def _plain_installed_joint_v096_v293_preparation_and_worker(self,defer_worker):
        # Actual ordinary installed admission, typed cap-only stage, config,
        # N56 rebind and cache-only worker. Synthetic v217/F source, no SimC.
        import tempfile
        import json
        import hashlib
        import v096_unified_product_entry as entry
        import v293_local_longrun_session as local
        import v106_user_session_controller as sessions
        import v061_scenario_contract as scenario
        import v212_environment_manifest as installed
        import v216_environment_build_coordinator as env
        import joint_static_runtime as runtime
        import joint_static_group as groups
        from test_p3_ho_fresh_v212_user_bridge import FreshInstalledV096Bridge
        from test_v091_weapon_oil_external_adapter import frost
        with tempfile.TemporaryDirectory() as folder:
            root=pathlib.Path(folder).resolve()
            ip,doc,_,F,_,selection,attested=FreshInstalledV096Bridge().make_case(root)
            revision="a"*40
            payload={k:v for k,v in doc.items() if k!="manifest_sha256"}
            payload["simc_revision"]=revision
            doc={**payload,"manifest_sha256":installed.sha(installed.canonical(payload).encode())}
            ip.unlink()
            ip=ip.with_name("v212_installed_"+doc["manifest_sha256"][:20]+".json")
            ip.write_bytes((installed.canonical(doc)+"\n").encode())
            selection.update(installed_environment_path=str(ip),installed_manifest_sha256=doc["manifest_sha256"])
            attested["installed_manifest_sha256"]=doc["manifest_sha256"]
            profile,cfg,fill=frost(root)
            crafted=cfg["equipment"]["crafted"]
            slots={r["slot"] for r in crafted}
            for row in crafted:
                clean={**row,"options":{k:v for k,v in row["options"].items() if k!="crafted_stats"}}
                fill.append(clean)
            cfg["equipment"]["crafted"]=[]
            token=doc["official_F_physical_source"]["simc_input_token"]
            lines=[]
            for line in profile.splitlines():
                key,sep,val=line.partition("=")
                if key=="flask":line="flask="+token
                if key in slots:
                    line=key+"="+",".join(x for x in val.split(",") if not x.startswith("crafted_stats="))
                if key not in ("report_details","collect_action_sequence"):lines.append(line)
            profile="\n".join(lines+["report_details=0","collect_action_sequence=0"])+"\n"
            cfg["source"]["profile_sha256"]=cache.digest(profile.encode())
            cfg["target"]={"mode":"manual_total","ilevel":334,"manual_total":3150,
                           "manual_total_scope":scenario.MANUAL_TOTAL_SCOPE}
            cfg["consumables"]["flask"]=token
            cfg["combat"]["report_options"]={"report_details":False,"collect_action_sequence":False}
            cfg["runtime"]["max_native_calls"]=6
            binary=root/"fake.exe";binary.write_bytes(b"synthetic")
            user={entry.JOINT_FIELD:{"flask":"auto","crafted":{}},
                  "combat":{"research_profileset_group_size":64,"research_cubic24":True,
                            "report_options":cfg["combat"]["report_options"]}}
            identity={"schema":sessions.SCHEMA,"user":user,"simc_revision":revision,
                "simc_binary_sha256":cache.digest(binary.read_bytes()),"static_cache_sha256":None,
                "fresh_v212_installed_manifest_sha256":doc["manifest_sha256"]}
            key=sessions.sha(sessions.canonical(identity).encode())[:20]
            session=root/key;generated=session/"generated";generated.mkdir(parents=True)
            def write(path,value):path.write_bytes((json.dumps(value,sort_keys=True,separators=(",",":"),
                ensure_ascii=False)+"\n").encode())
            write(session/"user.json",user);write(session/"V106_SESSION_IDENTITY.json",identity)
            (generated/"profile.simc").write_bytes(profile.encode())
            write(generated/"scenario.json",cfg);write(generated/"fillers.json",fill)
            manifest={"schema":entry.SCHEMA,"profile_simc":"profile.simc","scenario_json":"scenario.json",
                "fillers_json":"fillers.json","static_cache_json":None,"native_binary":str(binary),
                "native_revision":revision,"weapon_layout":"one_hand_frill","oil_hands":[],"flask_F":F,
                "seed_targets_B":[],"scouts":1,"material_scouts":1,"native_limit":6,"step":100,
                "output_dir":"simc_results","cancel_file":"CANCEL",entry.FRESH_SEASON_FIELD:selection,
                entry.JOINT_FIELD:user[entry.JOINT_FIELD]}
            write(generated/"manifest.json",manifest)
            cohort={"schema":"joint_single_environment_F_sources_v1","rows":[
                {"token":token,"rating":F,"evidence_sha256":"b"*64},
                {"token":"flask_synthetic_crit","rating":vec(sum(F.values()),0,0,0),"evidence_sha256":"c"*64}],
                "compatible_tokens":[token,"flask_synthetic_crit"],
                "compatibility_source":{"status":"JOINT_F_DIRECT_SOURCE_SCOPE_PROJECTED"},"pending":[]}
            with mock.patch.object(env,"find_verified_installed_season_environment",return_value=attested), \
                 mock.patch.object(env,"prepare_joint_flask_cohort",return_value=cohort) as fowner, \
                 mock.patch.object(groups.subprocess,"run",side_effect=AssertionError("NO_NATIVE")) as process:
                ready=entry.source(generated/"manifest.json")
                self.assertEqual(ready["seeds"],[])
                self.assertEqual(ready["plan"]["base_B"],3150)
                self.assertEqual(fowner.call_count,1)
                with self.assertRaisesRegex(entry.EntryBlocked,"JOINT_REQUIRES_V293_CUBIC64"):
                    entry.run_manifest(generated/"manifest.json",cache_only=True)
                fowner.reset_mock()
                if defer_worker:
                    # No parent V096/cohort/domain replay. The input fork and
                    # immutable typed config exist, NOT an admitted context.
                    staged=local.establish(session,64,_defer_fresh_joint_worker=True)
                    self.assertEqual(staged,{"status":"V293_FRESH_INPUTS_STAGED_WORKER_ADMISSION_PENDING"})
                    self.assertEqual(fowner.call_count,0)
                    self.assertTrue(local.config(session)["establish_in_worker"])
                    seal=local.config_path(session).read_bytes()
                    stage=local.stage_path(session,64)
                    local.state(session,"QUEUED")
                    status=local.read_status(session,active=True)
                    self.assertTrue(status["enabled"])
                    self.assertEqual(status["progress"]["worker"]["status"],"QUEUED")
                    self.assertFalse(status["result_ready"])
                    # A source drift or failed preflight cannot enter durable.run.
                    original=(stage/"profile.simc").read_bytes()
                    (stage/"profile.simc").write_bytes(original+b"# drift\n")
                    with mock.patch.object(local.durable,"run") as run:
                        self.assertEqual(local.run_worker(session,64,4,continuous=True),3)
                        run.assert_not_called()
                    self.assertEqual(fowner.call_count,0)
                    self.assertEqual(local.config_path(session).read_bytes(),seal)
                    (stage/"profile.simc").write_bytes(original)
                    with mock.patch.object(local.durable,"cubic_preflight",side_effect=ValueError("TEST_PREFLIGHT")):
                        with mock.patch.object(local.durable,"run") as run:
                            self.assertEqual(local.run_worker(session,64,4,continuous=True),3)
                            run.assert_not_called()
                    self.assertEqual(fowner.call_count,1)
                    self.assertEqual(local.config_path(session).read_bytes(),seal)
                    # Explicit next worker invocation: real v096 and v291,
                    # pre-existing cancel marker must stop before any Native.
                    fowner.reset_mock()
                    (stage/"CANCEL").touch()
                    self.assertEqual(local.run_worker(session,64,4,continuous=True),0)
                    report=local.durable.read_json(stage/"simc_results"/"V291_RESULT.json")
                    self.assertEqual(report["status"],"PAUSED_USER_CANCEL")
                    self.assertEqual(report["completed_cases"],0)
                    self.assertEqual(fowner.call_count,1)
                    process.assert_not_called()
                    # Resume/cache replay keeps immutable configuration and
                    # full independent source admission.
                    (stage/"CANCEL").unlink()
                    self.assertEqual(local.run_worker(session,64,0,cache_only=True),0)
                    self.assertEqual(local.config_path(session).read_bytes(),seal)
                    report=local.durable.read_json(stage/"simc_results"/"V291_RESULT.json")
                else:
                    staged=local.establish(session,64)
                    self.assertEqual(fowner.call_count,1)
                    self.assertEqual(staged["context"]["identity"]["scout_iterations"],56)
                    self.assertEqual(staged["context"]["bundle"]["prepared"]["scenario"]["scenario"]["runtime"]["max_native_calls"],64)
                    self.assertTrue(local.config(session)["joint_execution"])
                    self.assertNotIn("establish_in_worker",local.config(session))
                    self.assertEqual(runtime.checked_execution_domain(staged["context"]).total,3150)
                    self.assertEqual(local.run_worker(session,64,0,cache_only=True),0)
                    report=local.durable.read_json(staged["paths"]["output_dir"]/"V291_RESULT.json")
                self.assertEqual(report["status"],"PAUSED_CACHE_ONLY")
                self.assertEqual(report["completed_cases"],0)
                self.assertEqual(report["joint_group_execution"]["workers"],1)
                self.assertEqual(fowner.call_count,2)
                process.assert_not_called()
                manifest[entry.JOINT_FIELD]={"flask":"locked","crafted":{}}
                write(generated/"manifest.json",manifest)
                with self.assertRaisesRegex(entry.EntryBlocked,"JOINT_SESSION_INTENT_IDENTITY_DRIFT"):
                    entry.source(generated/"manifest.json")

    def test_joint_domain_cubic_schedule(self):
        craft,root,other,_=self.craft();flask=self.flasks()
        self.assertEqual(len(flask["options"]),2)
        self.assertEqual(flask["pending"][0]["reason"],"UNEQUAL_F_TOTAL")
        self.assertEqual(len(self.flasks("locked")["options"]),1)
        args={"total_T":1050,"oil":(0,50,0,0),"lower":(0,0,0,0),
              "upper":(600,600,600,600),"fixed":{"L":(10,0,0,0),"E":(0,0,10,0)},
              "flask":flask,"crafts":[craft],"allowed":[{"flask":"flask_a","wrists":root},
                   {"flask":"flask_b","wrists":other}],"scope":{"build":"99.1.2.34567"}}
        domain=options.prepare_domain(**args)
        self.assertEqual(domain.total,1000)
        self.assertFalse(domain.feasible((600,0,400,0)))
        rows=[];targets=set()
        for n in (24,16,16,8):
            plans=planner.plans(rows,method="cubic24",total=1000,lower=domain.lower,
                upper=domain.upper,scout_iterations=56,confirmation_iterations=320,domain=domain)
            self.assertEqual(len(plans),n)
            for p in plans:
                target=tuple(p["target"][s] for s in S)
                self.assertTrue(domain.feasible(target))
                witness=domain.allocate(target)
                self.assertEqual(witness,domain.allocate(target))
                self.assertEqual(sum(witness["final"]),1050)
                self.assertEqual(sum(witness["residual"]),1000-20-90-74)
                if p["phase"]!="precision":targets.add(target)
                rows.append({**p,"base_target":p["target"],"dps_mean":100000+target[1]*2,
                             "dps_sem":500,"dps_samples":p["iterations"]-1})
        self.assertEqual(len(targets),56)
        self.assertEqual(sum(p["iterations"] for p in rows),5696)
        self.assertNotEqual(domain.identity,options.prepare_domain(**{**args,
            "allowed":[*args["allowed"],{"flask":"flask_a","wrists":other}]}).identity)
        with self.assertRaisesRegex(ValueError,"JOINT_UNVERIFIED_TUPLE"):
            options.prepare_domain(**{**args,"allowed":[{"flask":"flask_a","wrists":"missing"}]})
if __name__=="__main__":unittest.main()
