"""v187: selected items + current-season 4 of 5 tier slot reconciliation.

Offline-only real season DB and fake selected item overlays. Not SimC Native,
not an independent proc/catalyst eligibility certification.
"""
from __future__ import annotations
import copy,pathlib,sys,tempfile,unittest
from unittest import mock
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v101_common_representative_equipment as common
import v139_pure_target_profile_composer as pure
import v169_source_first_representative_stage as season
import v106_user_session_controller as sessions

class CurrentSeasonTierReconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map=season.load_tier()["classes"]["mage"]["pieces"]
    def setup_rows(self):
        user=sessions.user_scenario(sessions.standard_controls(("mage","frost")))
        scope=season.season_scope()
        _,_,rows,groups,*_=pure.v098_inputs(
            user["character"],user["trinkets"],target_ilevel=334,
            combat=user["combat"],season_override=scope)
        return user,rows,groups
    def apply(self,user,rows,groups):
        return common.apply_user_equipment(
            ("mage","frost"),rows,groups,user,334,
            lambda v,code:self.fail(code) if not v else None,
            tier_override=self.map,
            fifth_override=("chest",self.map["chest"],159257),
            flexible_current_tier=True)
    def assert_four(self,rows,groups):
        tier={slot for slot in common.TIER_FIVE if groups.get(slot)=="tier"}
        self.assertEqual(len(tier),4)
        self.assertTrue(all(rows[s]["item_id"]==self.map[s] for s in tier))
        self.assertEqual(len(set(x["item_id"] for x in rows.values())),
                         len(rows))

    def test_actual_overlay_replans_J_before_exact_delta_and_profile(self):
        # Real packaged representative and v101 overlay. Only source/Native
        # boundary values below are synthetic; no claim of new game evidence.
        import v098_target_user_scenario_bootstrap as boot
        import v271_user_socket_gem_layout as gems
        import v212_environment_manifest as installed
        import v432_selected_4pc_budget_bridge as bridge
        import v096_unified_product_entry as entry
        import v055_simc_item_selection as items
        from tests.test_v432_selected_4pc_budget_bridge import B8BudgetPreflight,vec
        user,rows,groups=self.setup_rows()
        user["oil_hands"]=[]
        need=lambda ok,why:self.fail(why) if not ok else None
        plan={"socket_counts":{s:1 for s in
                    ("head","chest","neck","finger1","wrists")},
              "special_slot":"head","special_gem_id":991,
              "ordinary_gem_ids":[992,993,994,995],
              "source_observed_gem_item_ids":[991,992,993,994,995],
              "source_socket_bonus_by_slot":{s:{"item_id":rows[s]["item_id"],
                    "bonus_id":900,"added_socket_count":1}
                    for s in ("head","chest","wrists")}}
        baseline,_=gems.arrange(rows,plan,need)
        rows=copy.deepcopy(baseline)
        user["embellishments"]=[{"slot":"head","item_id":239652,"ilevel":331,
            "options":{"crafted_stats":"32/36","embellishment":"arcanoweave_lining"}}]
        restored,catalyst=self.apply(user,rows,groups)
        self.assertEqual(restored,["chest"])
        self.assert_four(rows,groups)
        self.assertEqual(rows["head"]["ilevel"],331)
        owners={s:baseline[s]["item_id"] for s in plan["socket_counts"]}
        tokens={s:r["options"].get("gem_id","") for s,r in baseline.items()
                if not s.startswith("trinket")}
        scope={**plan,"target_ilevel":334,"socket_total":5,
               "physical_item_ids_by_slot":owners}
        fx=B8BudgetPreflight()
        fx.setUp()
        fx.doc["official_J_physical_socket_source"]=scope
        meta={r["item_id"]:{"intrinsic_socket_count_from_simc_source":
                    int(s in ("neck","finger1","finger2","waist","feet"))}
              for s,r in rows.items() if not s.startswith("trinket")}
        with mock.patch.object(installed,"read_json",return_value=(fx.doc,None)), \
             mock.patch.object(installed,"verify_fresh_installed_environment",
                               return_value=True):
            source=mock.Mock(return_value=(meta,{}))
            final,layout,witness=boot._replan_selected_J_socket_layout(
                rows=rows,baseline=baseline,plan=plan,owners=owners,
                gem_tokens=tokens,user=user,installed_path="synthetic",
                source_consumer=source)
            source.assert_called_once_with(rows,scope)
            # Unaffected wrist retains exact verified bonus; no extra
            # static cache variant simply to use an available intrinsic slot.
            self.assertEqual(final["wrists"],baseline["wrists"])
            self.assertEqual(final["head"]["ilevel"],331)
            self.assertEqual(final["head"]["options"]["embellishment"],"arcanoweave_lining")
            self.assertEqual(layout["ordinary_gem_ids"],plan["ordinary_gem_ids"])
            self.assertEqual(sum(layout["socket_counts"].values()),5)
            self.assertNotIn("head",layout["socket_counts"])
            self.assertNotIn("chest",layout["socket_counts"])
            self.assertEqual(witness["J"],92)
            changed=[s for s in baseline if not s.startswith("trinket") and
                bridge._bare(baseline[s],fx.cache["season"])!=
                bridge._bare(final[s],fx.cache["season"])]
            self.assertEqual(set(changed),{"head","chest"})
            for slot in changed:
                fx.add(baseline[slot],vec(crit_rating=100))
                fx.add(final[slot],vec(haste_rating=110))
            args=dict(baseline_rows=baseline,final_rows=final,final_groups=groups,
                user=user,class_tier_five=self.map,baseline_slot_ids={
                    s:r["item_id"] for s,r in baseline.items() if not s.startswith("trinket")},
                installed_document=fx.doc,original_v191_link=fx.link,
                native_cache=fx.cache,expected_cache_season=fx.cache["season"])
            proof=bridge.reconcile(**args)
            self.assertEqual(proof["missing_exact_native_variants"],[])
            self.assertEqual(proof["J"],92)
            self.assertEqual(proof["base_B"],3127)
            self.assertEqual(proof["fixed_L_in_G_once"],vec())
            user["target"]["final_T"]=3200
            self.assertEqual(bridge.reconcile(**args)["final_T"],3200)
            profile="\n".join(items.equipment_line(s,r["item_id"],r["ilevel"],r["options"])
                               for s,r in final.items())
            entry._assert_installed_J_socket_profile(doc=fx.doc,profile=profile,
                                                    final_layout=witness)
            with self.assertRaises(entry.EntryBlocked):
                entry._assert_installed_J_socket_profile(doc=fx.doc,profile=profile)
            unchanged=mock.Mock(side_effect=AssertionError("UNNEEDED_SOURCE_SCAN"))
            same,same_plan,none=boot._replan_selected_J_socket_layout(
                rows=baseline,baseline=baseline,plan=plan,owners=owners,
                gem_tokens=tokens,user=user,installed_path="synthetic",
                source_consumer=unchanged)
            self.assertIs(same,baseline)
            self.assertIs(same_plan,plan)
            self.assertIsNone(none)
            unchanged.assert_not_called()

    def test_new_build_source_injection_accepts_only_its_own_selected_id(self):
        import v167_product_season_gear_adapter as product_gear
        gear=copy.deepcopy(product_gear.read())
        tier=copy.deepcopy(season.load_tier())
        # Synthetic alternative build, not a claim of fresh game evidence.
        gear["season_build"]="12.1.5.79999"
        tier["retail_build"]="12.1.5.79999"
        row=next(x for x in gear["items"] if x["item_id"]==239652)
        row["item_id"]=939652
        user,rows,groups=self.setup_rows()
        user["embellishments"]=[{
            "slot":"head","item_id":939652,
            "options":{"crafted_stats":"32/36",
                       "embellishment":"arcanoweave_lining"}}]
        require=lambda valid,why:self.fail(why) if not valid else None
        # Legacy packaged IDs must not accept the new source item.
        with self.assertRaisesRegex(AssertionError,
                      "CURRENT_SEASON_SELECTED_ITEM_NOT_IN_APPROVED_ROLE"):
            common.apply_user_equipment(
                ("mage","frost"),copy.deepcopy(rows),dict(groups),
                user,334,require,tier_override=self.map,
                fifth_override=("chest",self.map["chest"],159257),
                flexible_current_tier=True)
        with mock.patch.object(product_gear,"read",
                               side_effect=AssertionError("LEGACY_GEAR_READ")), \
             mock.patch.object(season,"load_tier",
                               side_effect=AssertionError("LEGACY_TIER_READ")):
            restored,origin=common.apply_user_equipment(
                ("mage","frost"),rows,groups,user,334,require,
                tier_override=tier["classes"]["mage"]["pieces"],
                fifth_override=("chest",self.map["chest"],159257),
                flexible_current_tier=True,season_source_gear=gear,
                season_source_tier=tier)
        self.assertEqual(restored,["chest"])
        self.assertEqual(origin,[])
        self.assertEqual(rows["head"]["item_id"],939652)
        self.assert_four(rows,groups)

    def test_refresh_special_validation_only_does_not_change_original_four_tier(self):
        import v167_product_season_gear_adapter as product_gear
        gear=product_gear.read()
        tier=season.load_tier()
        snapshot=copy.deepcopy(gear)
        u,rows,groups=self.setup_rows()
        original=copy.deepcopy(rows)
        new_id=999991
        extra={"item_id":new_id,"category":"special_effect_gear_candidate",
               "inventory_type":11,"class_id":4,"subclass_id":0,
               "allowed_class_mask":None}
        u["special_items"]=[{"slot":"finger1","item_id":new_id,"options":{}}]
        require=lambda valid,why:self.fail(why) if not valid else None
        args=dict(tier_override=self.map,
            fifth_override=("chest",self.map["chest"],159257),
            flexible_current_tier=True,season_source_gear=gear,
            season_source_tier=tier)
        with self.assertRaisesRegex(AssertionError,"CURRENT_SEASON_SELECTED_ITEM_NOT_IN_APPROVED_ROLE"):
            common.apply_user_equipment(("mage","frost"),copy.deepcopy(rows),
                dict(groups),u,334,require,**args)
        with self.assertRaisesRegex(AssertionError,"CURRENT_SEASON_SELECTED_ITEM_WRONG_PHYSICAL_SLOT"):
            common.apply_user_equipment(("mage","frost"),copy.deepcopy(rows),
                dict(groups),u,334,require,**args,
                selected_refresh_rows=[{**extra,"inventory_type":2}])
        common.apply_user_equipment(("mage","frost"),rows,groups,u,334,require,
                                    **args,selected_refresh_rows=[extra])
        self.assertEqual(rows["finger1"]["item_id"],new_id)
        self.assertEqual(gear,snapshot)
        self.assertEqual({s:r for s,r in rows.items() if s!="finger1"},
                         {s:r for s,r in original.items() if s!="finger1"})
        self.assert_four(rows,groups)

    def test_exact_effect_option_applies_from_base_or_refresh_and_preserves_four_tier(self):
        import v167_product_season_gear_adapter as product_gear
        base=product_gear.read()
        tier=season.load_tier()
        # Synthetic fixture: an unused ID and a typed source option, not
        # evidence of any actual new effect, budget or item.
        row={"item_id":999991,"name":"Synthetic option ring",
             "category":"special_effect_gear_candidate","inventory_type":11,
             "class_id":4,"subclass_id":0,"allowed_class_mask":-1,
             "stat_modifier_codes":[32],"item_set_id":0,"slot_hint":None,
             "source_kinds":["raid_journal"],
             "season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION",
             "required_options":{"bonus_id":"987654"}}
        merged=product_gear.merge_effect_option_rows(base,[row])
        args=dict(tier_override=self.map,
            fifth_override=("chest",self.map["chest"],159257),
            flexible_current_tier=True,season_source_tier=tier)
        require=lambda valid,why:self.fail(why) if not valid else None
        for source,refresh in ((merged,None),(base,[row])):
            user,rows,groups=self.setup_rows()
            user["special_items"]=[{"slot":"finger1","item_id":row["item_id"],"options":{}}]
            common.apply_user_equipment(("mage","frost"),rows,groups,user,334,require,
                season_source_gear=source,selected_refresh_rows=refresh,**args)
            self.assertEqual(rows["finger1"]["options"]["bonus_id"],"987654")
            self.assert_four(rows,groups)
            user,rows,groups=self.setup_rows()
            user["special_items"]=[{"slot":"finger1","item_id":row["item_id"],
                                    "options":{"bonus_id":"987655"}}]
            with self.assertRaisesRegex(AssertionError,"SELECTED_EFFECT_BONUS_OPTION_CONFLICT"):
                common.apply_user_equipment(("mage","frost"),rows,groups,user,334,require,
                    season_source_gear=source,selected_refresh_rows=refresh,**args)

    def test_direct_special_bonus_extension_is_sealed_and_replayed_by_same_id(self):
        import v167_product_season_gear_adapter as product_gear
        import v098_target_user_scenario_bootstrap as boot
        import v216_environment_build_coordinator as owner
        base=product_gear.read()
        tier=season.load_tier()
        iid=999991
        origin={"source":"mplus_journal",
                "display_season_id":base["db2_display_season_id"],
                "season_evidence":"DB2_DISPLAY_SEASON_MATCH",
                "journal_encounter_id":123,"journal_instance_id":456}
        row={"item_id":iid,"name":"Synthetic direct effect ring",
             "category":"special_effect_gear_candidate","inventory_type":11,
             "class_id":4,"subclass_id":0,"allowed_class_mask":-1,
             "stat_modifier_codes":[32],"item_set_id":0,"slot_hint":None,
             "source_kinds":["mplus_journal"],"source_evidence":[origin]}
        base["items"].append(row)
        base["item_count"]+=1
        base["role_counts"]["special_effect_gear_candidate"]+=1
        original=copy.deepcopy(base)
        physical={"item_id":iid,"inventory_type":11,"item_set_id":0,
                  "category":"special_effect_gear_candidate",
                  "direct_item_effect_record":True,"season_selection":"CURRENT_CANDIDATE",
                  "user_selectable_candidate":True,"expansion_id":base["expansion_id"]}
        effect={"bonus_id":987654,"item_effect_ids":[98765]}
        review={"items":[{"item_id":iid,"bonus_effects":[effect]}],
                "context_free_effect_bonus_candidates":[{
                    "item_id":iid,"bonus_ids":[987654],
                    "source_basis":"DIRECT_ROOT_CONTEXT_FREE_EFFECT_ONLY_LISTS",
                    "bonus_effects":[{**effect,"roots":[{"root_tree_id":1,"node_ids":[2]}]}],
                    "variant_source_conditions_resolved":True}]}
        pending=[]
        enriched=product_gear.effect_option_rows(
            base,review,[],pending=pending,direct_source_items=[physical])
        self.assertEqual(pending,[])
        self.assertEqual(enriched,[{**row,
            "season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION",
            "required_options":{"bonus_id":"987654"}}])
        merged=product_gear.merge_effect_option_rows(base,enriched)
        self.assertEqual(base,original)
        self.assertEqual(merged["item_count"],base["item_count"])
        self.assertEqual(merged["role_counts"],base["role_counts"])
        with self.assertRaisesRegex(ValueError,"EFFECT_OPTION_OVERLAY_ROLE_CONFLICT"):
            product_gear.merge_effect_option_rows(base,[{**enriched[0],"name":"changed"}])
        pending=[]
        self.assertEqual(product_gear.effect_option_rows(
            base,{**review,"context_free_effect_bonus_candidates":[]},[],
            pending=pending,direct_source_items=[physical]),[])
        self.assertEqual(pending,[{"item_id":iid,"reason":"DIRECT_EFFECT_OPTION_NOT_SINGLE_EXACT_LIST"}])
        u,rows,groups=self.setup_rows()
        u["special_items"]=[{"slot":"finger1","item_id":iid,"options":{}}]
        with mock.patch.object(owner,"read_sealed_selectable_gear_generation",
                    return_value={"candidate":merged,"source_generation_sha256":"a"*64}) as load:
            # Old no-refresh receipt must not acquire a new same-ID option.
            self.assertEqual(boot._selected_refresh_special_source(
                user=u,gear=base,stage_root="fixture",allow_existing_effect_refresh=False),([],None))
            load.assert_not_called()
            selected,binding=boot._selected_refresh_special_source(
                user=u,gear=base,stage_root="fixture")
            self.assertEqual(selected,enriched)
            replay=boot._selected_refresh_special_source(
                user=u,gear=base,stage_root="fixture",pinned=binding,
                allow_existing_effect_refresh=False)
            self.assertEqual(replay,(selected,binding))
            self.assertEqual(load.call_args.kwargs["generation_sha256"],"a"*64)
        require=lambda valid,why:self.fail(why) if not valid else None
        import v271_user_socket_gem_layout as gems
        import v212_environment_manifest as installed
        import v096_unified_product_entry as entry
        import v432_selected_4pc_budget_bridge as bridge
        import v055_simc_item_selection as items
        from tests.test_v432_selected_4pc_budget_bridge import B8BudgetPreflight
        counts={s:1 for s in ("finger1","neck","head","wrists")}
        ordinary=[311100,311101,311102,311103]
        plan={"socket_counts":counts,"special_slot":None,"special_gem_id":None,
              "ordinary_gem_ids":ordinary,"source_observed_gem_item_ids":ordinary,
              "source_socket_bonus_by_slot":{"finger1":{
                    "item_id":rows["finger1"]["item_id"],"bonus_id":900,"added_socket_count":1}}}
        baseline,_=gems.arrange(rows,plan,require)
        rows=copy.deepcopy(baseline)
        common.apply_user_equipment(("mage","frost"),rows,groups,u,334,require,
            tier_override=self.map,fifth_override=("chest",self.map["chest"],159257),
            flexible_current_tier=True,season_source_gear=base,season_source_tier=tier,
            selected_refresh_rows=selected)
        self.assertEqual(rows["finger1"]["options"]["bonus_id"],"987654")
        self.assertEqual(base,original)
        self.assert_four(rows,groups)
        effects=boot._selected_context_free_effect_socket_proofs(
            user=u,rows=rows,gear=base,refresh_rows=selected)
        self.assertEqual(effects,{"finger1":{"item_id":iid,"ilevel":334,"bonus_id":987654}})
        # The same user token without a source-owned effect is not proof.
        self.assertEqual(boot._selected_context_free_effect_socket_proofs(
            user=u,rows=rows,gear=base,refresh_rows=[]),{})
        owners={s:baseline[s]["item_id"] for s in counts}
        scope={**plan,"target_ilevel":334,"socket_total":4,
               "physical_item_ids_by_slot":owners}
        fx=B8BudgetPreflight();fx.setUp()
        fx.doc["official_J_physical_socket_source"]=scope
        tokens={s:r["options"].get("gem_id","") for s,r in baseline.items()
                if not s.startswith("trinket")}
        meta={r["item_id"]:{"intrinsic_socket_count_from_simc_source":
                    int(s in ("neck","head","wrists"))}
              for s,r in rows.items() if not s.startswith("trinket")}
        socket={"bonus_id":12345,"source_bonus_ids":[12345],"bonus_types":[6],
                "socket_rows":[{"source_bonus_id":12345,"Type":"6","Value_0":"1"}]}
        mixed={**socket,"bonus_types":[6,26]}
        scaling={**socket,"bonus_types":[6,14]}
        nested={**socket,"source_bonus_ids":[12345,12346]}
        duplicate={**socket,"bonus_id":987654,"source_bonus_ids":[987654],
                   "socket_rows":[{"source_bonus_id":987654,"Type":"6","Value_0":"1"}]}
        args=dict(rows=rows,baseline=baseline,plan=plan,owners=owners,
                  gem_tokens=tokens,user=u,installed_path="synthetic")
        def profile(equipment):
            return "\n".join(items.equipment_line(s,r["item_id"],r["ilevel"],
                            r["options"],resolve_name=True) for s,r in equipment.items())
        with mock.patch.object(installed,"read_json",return_value=(fx.doc,None)), \
             mock.patch.object(installed,"verify_fresh_installed_environment",return_value=True):
            # Legacy, scaling, nested and duplicate options cannot acquire
            # new socket capacity. Both source owners are needed.
            for proof,candidate in ((None,socket),(effects,scaling),
                                    (effects,nested),(effects,duplicate)):
                with self.assertRaisesRegex(boot.UserScenarioBlocked,
                                            "FINAL_SOCKET_EXACT_SOURCE_CAPACITY_PENDING"):
                    boot._replan_selected_J_socket_layout(**args,
                        source_consumer=lambda r,s:(meta,{iid:[candidate]}),
                        effect_bonus_by_slot=proof)
            pure_final,pure_layout,_=boot._replan_selected_J_socket_layout(**args,
                source_consumer=lambda r,s:(meta,{iid:[socket]}),effect_bonus_by_slot=effects)
            self.assertEqual(pure_layout["socket_counts"],counts)
            self.assertEqual(pure_final["finger1"]["options"]["bonus_id"],"12345/987654")
            recovery=mock.Mock(return_value={iid:[mixed]})
            final,layout,witness=boot._replan_selected_J_socket_layout(**args,
                source_consumer=lambda r,s:(meta,{}),
                source_recovery_consumer=recovery,effect_bonus_by_slot=effects)
            recovery.assert_called_once_with(rows,scope)
            self.assertEqual(layout["socket_counts"],counts)
            self.assertEqual(layout["ordinary_gem_ids"],ordinary)
            self.assertEqual(witness["J"],92)
            self.assertEqual(witness["source_effect_bonus_by_slot"],effects)
            self.assertEqual(witness["effect_socket_composition_version"],1)
            self.assertEqual(final["finger1"]["options"]["bonus_id"],"12345/987654")
            self.assertEqual(rows["finger1"]["options"]["bonus_id"],"987654")
            self.assertEqual(bridge._bare(final["finger1"],fx.cache["season"])["options"]["bonus_id"],
                             "12345/987654")
            # SimC's resolved non-scaling order is numeric, not option-owner order.
            # Synthetic JSON2 checks exact static variant identity, not an actual Native result.
            import json
            import v046_static_item_cache as cache
            doc={"report_version":"2.0.0","git_revision":"a"*12,
                 "sim":{"players":[{"gear":{"finger1":{
                     "encoded_item":"synthetic_ring,id="+str(iid)+
                         ",ilevel=334,source=local,bonus_id=12345/987654",
                     "ilevel":334,"crit_rating":100}}}]}}
            record=cache.native_records(json.dumps(doc).encode("utf8"),
                                         season=fx.cache["season"])[0]
            self.assertEqual(record["identity"],bridge._bare(final["finger1"],fx.cache["season"]))
            self.assertNotEqual(bridge._bare(final["finger1"],fx.cache["season"]),
                                bridge._bare(rows["finger1"],fx.cache["season"]))
            gems.apply_source_socket_bonuses(final,layout,require,verify_only=True,
                                             effect_bonus_by_slot=effects)
            entry._assert_installed_J_socket_profile(doc=fx.doc,profile=profile(final),
                                                    final_layout=witness)
            for wrong in ("987654","12345","987654/12345","12345/987654/12345"):
                bad=profile(final).replace("bonus_id=12345/987654","bonus_id="+wrong)
                with self.assertRaisesRegex(entry.EntryBlocked,"FRESH_J_SOCKET_FINAL_BONUS_DRIFT"):
                    entry._assert_installed_J_socket_profile(doc=fx.doc,profile=bad,
                                                            final_layout=witness)
            # Effect-only intrinsic capacity also survives the final v096 verifier.
            intrinsic={**meta,iid:{"intrinsic_socket_count_from_simc_source":1}}
            final,layout,witness=boot._replan_selected_J_socket_layout(**args,
                source_consumer=lambda r,s:(intrinsic,{}),effect_bonus_by_slot=effects)
            self.assertEqual(layout.get("source_socket_bonus_by_slot",{}),{})
            self.assertEqual(final["finger1"]["options"]["bonus_id"],"987654")
            entry._assert_installed_J_socket_profile(doc=fx.doc,profile=profile(final),
                                                    final_layout=witness)
        self.assert_four(rows,groups)

    def test_historical_exact_a7_and_effect_pin_rechecks_original_compact_bytes(self):
        import hashlib,json
        import v216_environment_build_coordinator as owner
        import v217_stage_execution_engine as stages
        import v167_product_season_gear_adapter as product
        import v405_a7_selected_source_contract as a7
        from tests.test_v405_a7_selected_source_contract import case,BUILD
        source,base=case()
        # A previously plain item promoted by the older effect-only compiler.
        original=next(r for r in base["items"] if r["item_id"]==103)
        effect={**original,"category":"special_effect_gear_candidate",
                "season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION",
                "required_options":{"bonus_id":"987654"}}
        expected=product.merge_effect_option_rows(base,[effect])
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            def seal(sid,version,inputs,docs):
                outputs={k:rel for k,(rel,_) in docs.items()}
                def write():
                    for rel,doc in docs.values():
                        p=root/rel;p.parent.mkdir(parents=True,exist_ok=True)
                        p.write_text(owner.canonical(doc)+"\n",encoding="utf8")
                return stages.execute_stage(root=root,stage_id=sid,stage_version=version,
                    inputs=inputs,outputs=outputs,execute=write)
            parent_path="source/v163_unapproved_candidates_token_provenance.json"
            parent=seal("fresh-v163-token-provenance","fixture",{"game_build":BUILD},
                        {"candidate":(parent_path,source)})
            source={**source,"parent_v163_sha256":hashlib.sha256(
                (root/parent_path).read_bytes()).hexdigest()}
            sid="season-gear-catalog-"+("a"*24)
            rel="source/"+sid+"/"
            gear=seal(sid,"derived-gear-catalog-v1",{"game_build":BUILD},
                {"candidate":(rel+"v167_candidates.json",base),
                 "expanded_source":(rel+"v163_selectable_extension.json",source),
                 "delve":(rel+"v162_delve.json",{"status":"SUPPLEMENTARY_SOURCE_PENDING"})})
            audit_inputs={"game_build":BUILD,
                "v163_sha256":hashlib.sha256((root/(rel+"v163_selectable_extension.json")).read_bytes()).hexdigest(),
                "v167_sha256":hashlib.sha256((root/(rel+"v167_candidates.json")).read_bytes()).hexdigest(),
                "v254_receipt_sha256":gear["receipt_sha256"],"code_sha256":"1"*64}
            aid=owner._derived_source_generation("season-gear-provenance",audit_inputs)
            audit_doc=a7.assess(source=source,catalog=base,expected_game_build=BUILD,
                source_report_sha256=audit_inputs["v163_sha256"],
                candidate_sha256=audit_inputs["v167_sha256"])
            audit=seal(aid,"v405-source-choice-proof-v1",audit_inputs,
                       {"a7_provenance":("source/"+aid+".json",audit_doc)})
            inputs={"game_build":BUILD,"gear_receipt_sha256":gear["receipt_sha256"],
                    "code_sha256":"2"*64}
            eid=owner._derived_source_generation("season-bonus-effect-review",inputs)
            effect_doc={"schema":owner.bonus_effect_review.SCHEMA,"game_build":BUILD,
                        "source_identity":inputs,"selected_effect_option_rows":[effect]}
            review=seal(eid,"bonus-effect-source-only-v1",inputs,
                        {"review":("source/"+eid+".json",effect_doc)})
            pin=owner.digest(owner.canonical({"gear":gear["receipt_sha256"],
                "effect_review":review["receipt_sha256"]}).encode("utf8"))
            def read(pin=None):
                return owner.read_sealed_selectable_gear_generation(stage_root=root,
                    build=BUILD,generation_sha256=pin)
            def snapshot():
                return {str(p.relative_to(root)):p.read_bytes()
                        for p in root.rglob("*") if p.is_file()}
            before=snapshot()
            # Exercise the real compact reader, receipt verifier and actual
            # transitive code fingerprint. Timing is diagnostic, never a gate.
            import time
            review_path=(root/("source/"+eid+".json")).resolve()
            reads=[]
            open_original=pathlib.Path.open
            def observed_open(path,*args,**kwargs):
                if path.name==review_path.name and path.resolve()==review_path:
                    reads.append(args[0] if args else kwargs.get("mode","r"))
                return open_original(path,*args,**kwargs)
            with mock.patch.object(pathlib.Path,"open",observed_open):
                self.assertIsNone(owner._read_sealed_effect_option_overlay(
                    root,BUILD,gear,base,generation_sha256="f"*64))
                self.assertEqual(reads,[])
                self.assertEqual(owner._read_sealed_effect_option_overlay(
                    root,BUILD,gear,base,generation_sha256=pin),(expected,pin))
                self.assertEqual(reads,["rb"])
            # A different compiler is not current admission authority.
            self.assertIsNone(read())
            reads.clear()
            code_seconds=[];code_original=owner._effect_review_code_sha
            def timed_code(*, _fingerprint=None):
                # Forward the real PERF29 reader-local fingerprint provider.
                # Never replace it with a no-argument legacy spy: TypeError
                # would be caught by the optional-source reader as a gap.
                self.assertTrue(callable(_fingerprint))
                start=time.perf_counter()
                value=code_original(_fingerprint=_fingerprint)
                code_seconds.append(time.perf_counter()-start)
                return value
            with (mock.patch.object(pathlib.Path,"open",observed_open),
                  mock.patch.object(owner,"_effect_review_code_sha",side_effect=timed_code)):
                self.assertIsNone(read("f"*64))
            self.assertEqual(len(code_seconds),1)
            self.assertEqual(reads,["rb"])  # only default fallback, not wrong pin
            print("A7_EFFECT_REPLAY_DIAGNOSTIC",
                json.dumps({"fixture_review_bytes":review_path.stat().st_size,
                    "wrong_pin_review_reads":0,"matching_pin_review_reads":1,
                    "top_level_wrong_pin_default_fallback_reads":len(reads),
                    "effect_code_closure_calls":len(code_seconds),
                    "effect_code_closure_seconds":code_seconds[0]},sort_keys=True))
            old=read(gear["receipt_sha256"])
            self.assertEqual(old["candidate"],base)
            self.assertTrue(old["a7_historical_compact_semantics_rechecked"])
            self.assertFalse(old["a7_historical_input_fingerprint_rederived"])
            self.assertEqual(old["a7_source_receipt_sha256"],audit["receipt_sha256"])
            restored=read(pin)
            self.assertEqual(restored["candidate"],expected)
            self.assertEqual(restored["source_generation_sha256"],pin)
            self.assertEqual((restored["network_calls"],restored["native_calls"]),(0,0))
            self.assertEqual(snapshot(),before)
            # Corruption and replacement are rejected, not repaired in place.
            for path in ("source/"+aid+".json","source/"+eid+".json",
                         rel+"v163_selectable_extension.json",rel+"v167_candidates.json"):
                p=root/path;raw=p.read_bytes();p.write_bytes(raw+b" ")
                self.assertIsNone(read(pin),path)
                p.write_bytes(raw)
            # A newly sealed but semantically wrong A7 report cannot authorize
            # historical replay even though its output digest verifies.
            (root/("source/"+aid+".json")).unlink()
            (root/".stage_receipts"/(aid+".json")).unlink()
            seal(aid,"v405-source-choice-proof-v1",audit_inputs,
                 {"a7_provenance":("source/"+aid+".json",
                    {**audit_doc,"public_candidate_count":999})})
            self.assertIsNone(read(pin))
            # Current default effect rows still require the exact current
            # compiler and original receipt/input/output contract.
            current_inputs={**inputs,"code_sha256":owner._effect_review_code_sha()}
            current_id=owner._derived_source_generation(
                "season-bonus-effect-review",current_inputs)
            current=seal(current_id,"bonus-effect-source-only-v1",current_inputs,
                {"review":("source/"+current_id+".json",
                    {**effect_doc,"source_identity":current_inputs})})
            current_pin=owner.digest(owner.canonical({"gear":gear["receipt_sha256"],
                "effect_review":current["receipt_sha256"]}).encode("utf8"))
            self.assertEqual(owner._read_sealed_effect_option_overlay(
                root,BUILD,gear,base),(expected,current_pin))
            current_file=root/("source/"+current_id+".json")
            current_file.write_bytes(current_file.read_bytes()+b" ")
            self.assertIsNone(owner._read_sealed_effect_option_overlay(
                root,BUILD,gear,base))

    def test_fixed_special_primary_consistency_in_base_and_refresh(self):
        import v167_product_season_gear_adapter as product_gear
        base=product_gear.read()
        tier=season.load_tier()
        require=lambda valid,why:self.fail(why) if not valid else None
        args=dict(tier_override=self.map,
            fifth_override=("chest",self.map["chest"],159257),
            flexible_current_tier=True,season_source_tier=tier)
        # Synthetic cloak: compare existing public eligibility to profile
        # assembly, not a claim about a live item.
        for codes,allowed in (([3],False),([4],False),([5],True),
                              ([71],True),([73],True),([32],True),([],True)):
            row={"item_id":999991,"name":"Synthetic fixed cloak",
                 "category":"special_effect_gear_candidate","inventory_type":16,
                 "class_id":4,"subclass_id":1,"allowed_class_mask":-1,
                 "stat_modifier_codes":codes,"item_set_id":0,"slot_hint":"back",
                 "source_kinds":["raid_journal"],
                 "season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION",
                 "required_options":{"bonus_id":"987654"}}
            merged=product_gear.merge_effect_option_rows(base,[row])
            public=product_gear.public_options(merged)["choices"]["special_effect_gear_candidate"]
            item=next(x for x in public if x["item_id"]==row["item_id"])
            self.assertEqual("mage/frost" in item["compatible_dps_specs"],allowed)
            for source,refresh in ((merged,None),(base,[row])):
                with self.subTest(codes=codes,refresh=refresh is not None):
                    user,rows,groups=self.setup_rows()
                    user["special_items"]=[{"slot":"back","item_id":row["item_id"],"options":{}}]
                    before=copy.deepcopy(rows)
                    if not allowed:
                        with self.assertRaisesRegex(AssertionError,
                                "CURRENT_SEASON_SPECIAL_ITEM_WRONG_PRIMARY:back"):
                            common.apply_user_equipment(("mage","frost"),rows,groups,
                                user,334,require,season_source_gear=source,
                                selected_refresh_rows=refresh,**args)
                        self.assertEqual(rows,before)
                    else:
                        common.apply_user_equipment(("mage","frost"),rows,groups,
                            user,334,require,season_source_gear=source,
                            selected_refresh_rows=refresh,**args)
                        self.assertEqual(rows["back"]["item_id"],row["item_id"])
                        self.assertEqual(rows["back"]["options"]["bonus_id"],"987654")
                        self.assert_four(rows,groups)

    def test_inherent_fixed_craft_combined_cap_and_exact_profile_input(self):
        import v167_product_season_gear_adapter as product_gear
        base=product_gear.read();tier=season.load_tier()
        require=lambda valid,why:self.fail(why) if not valid else None
        proof={"basis":"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL",
               "limit_category_id":9876,"equipment_quantity":2}
        special={"item_id":999991,"name":"Synthetic inherent crafted ring",
                 "category":"special_effect_gear_candidate","inventory_type":11,
                 "class_id":4,"subclass_id":0,"allowed_class_mask":-1,
                 "stat_modifier_codes":[32],"item_set_id":0,"slot_hint":None,
                 "source_kinds":["crafted_fixed_gear"],
                 "source_evidence":[{"source":"crafted_fixed_gear"}],
                 "inherent_crafted_input":proof}
        second={**special,"item_id":999992}
        def inputs():
            u,rows,groups=self.setup_rows()
            u["special_items"]=[{"slot":"finger1","item_id":999991,"options":{}}]
            u["embellishments"]=[{"slot":"head","item_id":239652,
                "options":{"crafted_stats":"32/36","embellishment":"arcanoweave_lining"}}]
            return u,rows,groups
        def apply(u,rows,groups,extra):
            return common.apply_user_equipment(("mage","frost"),rows,groups,u,334,
                require,tier_override=self.map,
                fifth_override=("chest",self.map["chest"],159257),
                flexible_current_tier=True,season_source_gear=base,season_source_tier=tier,
                selected_refresh_rows=extra)
        u,rows,groups=inputs()
        apply(u,rows,groups,[special])
        self.assertEqual(rows["finger1"]["item_id"],999991)
        self.assertEqual(rows["finger1"]["ilevel"],334)
        self.assertNotIn("embellishment",rows["finger1"]["options"])
        self.assertNotIn("bonus_id",rows["finger1"]["options"])
        scaled={**special,"inherent_crafted_input":{**proof,"required_bonus_id":"98765"}}
        for options in ({},{"bonus_id":"98765"}):
            u2,r2,g2=inputs();u2["special_items"][0]["options"]=options
            apply(u2,r2,g2,[scaled])
            self.assertEqual(r2["finger1"]["options"]["bonus_id"],"98765")
            self.assertNotIn("embellishment",r2["finger1"]["options"])
        u2,r2,g2=inputs();u2["special_items"][0]["options"]={"bonus_id":"123"}
        with self.assertRaisesRegex(AssertionError,"INHERENT_CRAFTED_INPUT_OPTION_CONFLICT"):
            apply(u2,r2,g2,[scaled])
        self.assertEqual(groups["finger1"],"special")
        self.assert_four(rows,groups)
        u,rows,groups=inputs();u["special_items"].append(
            {"slot":"finger2","item_id":999992,"options":{}})
        before=copy.deepcopy(rows)
        with self.assertRaisesRegex(AssertionError,"COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED"):
            apply(u,rows,groups,[special,second])
        self.assertEqual(rows,before)
        u,rows,groups=inputs()
        u["special_items"][0]["options"]={"bonus_id":"123"}
        with self.assertRaisesRegex(AssertionError,"INHERENT_CRAFTED_INPUT_OPTION_CONFLICT"):
            apply(u,rows,groups,[special])
        u,rows,groups=inputs()
        unproven=dict(special);unproven.pop("inherent_crafted_input")
        with self.assertRaisesRegex(AssertionError,"INHERENT_CRAFTED_INPUT_SOURCE_PENDING"):
            apply(u,rows,groups,[unproven])

    def test_variable_inherent_craft_free_G_exact_input_and_combined_limit(self):
        import v167_product_season_gear_adapter as product_gear
        base=product_gear.read();tier=season.load_tier()
        require=lambda valid,why:self.fail(why) if not valid else None
        raw=next(r for r in base["items"] if r["item_id"]==239652)
        variable={**raw,"source_kinds":["selectable_stat_craft"],
                  "source_evidence":[{"source":"selectable_stat_craft"}],
                  "inherent_crafted_input":{"basis":"SEALED_VARIABLE_DIRECT_EFFECT_TARGET_ILEVEL",
                  "limit_category_id":9876,"equipment_quantity":2,"required_bonus_id":"12214"}}
        fixed={"item_id":999991,"name":"Synthetic inherent crafted ring",
               "category":"special_effect_gear_candidate","inventory_type":11,
               "class_id":4,"subclass_id":0,"allowed_class_mask":-1,
               "stat_modifier_codes":[32],"item_set_id":0,"slot_hint":None,
               "source_kinds":["crafted_fixed_gear"],
               "source_evidence":[{"source":"crafted_fixed_gear"}],
               "inherent_crafted_input":{"basis":"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL",
                    "limit_category_id":9876,"equipment_quantity":2}}
        def inputs():
            u,rows,groups=self.setup_rows()
            u["special_items"]=[{"slot":"finger1","item_id":999991,"options":{}}]
            u["embellishments"]=[{"slot":"head","item_id":239652,
                                  "options":{"crafted_stats":"32/36"}}]
            return u,rows,groups
        def apply(u,rows,groups,extra):
            return common.apply_user_equipment(("mage","frost"),rows,groups,u,334,
                require,tier_override=self.map,
                fifth_override=("chest",self.map["chest"],159257),
                flexible_current_tier=True,season_source_gear=base,season_source_tier=tier,
                selected_refresh_rows=extra)
        u,rows,groups=inputs()
        apply(u,rows,groups,[fixed,variable])
        self.assertEqual(groups["head"],"crafted")
        self.assertEqual(groups["finger1"],"special")
        u2,r2,g2=inputs()
        u2["embellishments"][0]["options"]["embellishment"]="arcanoweave_lining"
        before=copy.deepcopy(r2)
        with self.assertRaisesRegex(AssertionError,"INHERENT_VARIABLE_CRAFTED_ADDED_EFFECT_CONFLICT"):
            apply(u2,r2,g2,[fixed,variable])
        self.assertEqual(r2,before)
        self.assertEqual(rows["head"]["options"]["crafted_stats"],"32/36")
        self.assertEqual(rows["head"]["options"]["bonus_id"],"12214")
        self.assertNotIn("embellishment",rows["head"]["options"])
        self.assert_four(rows,groups)
        u,rows,groups=inputs()
        with self.assertRaisesRegex(AssertionError,"INHERENT_VARIABLE_CRAFTED_INPUT_SOURCE_PENDING"):
            apply(u,rows,groups,[fixed])
        u,rows,groups=inputs()
        u["embellishments"][0]["options"]["bonus_id"]="123"
        with self.assertRaisesRegex(AssertionError,"INHERENT_VARIABLE_CRAFTED_INPUT_OPTION_CONFLICT"):
            apply(u,rows,groups,[fixed,variable])
        u,rows,groups=inputs()
        u["embellishments"].append({"slot":"wrists","item_id":999999,
                                    "options":{"embellishment":"arcanoweave_lining"}})
        before=copy.deepcopy(rows)
        with self.assertRaisesRegex(AssertionError,"COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED"):
            apply(u,rows,groups,[fixed,variable])
        self.assertEqual(rows,before)

    def test_crafted_combat_set_pair_keeps_four_tier_and_combined_limit(self):
        import v167_product_season_gear_adapter as product_gear
        gear=product_gear.read();tier=season.load_tier()
        proof={"basis":"SEALED_FIXED_DIRECT_EFFECT_TARGET_ILEVEL",
               "limit_category_id":512,"equipment_quantity":2,"required_bonus_id":"12214"}
        extras=[{"item_id":999990+i,"name":"Synthetic set member",
                 "category":"special_effect_gear_candidate","inventory_type":inventory,
                 "class_id":4,"subclass_id":1,"allowed_class_mask":-1,
                 "stat_modifier_codes":[5,32,36],"item_set_id":777,
                 "source_kinds":["crafted_fixed_gear"],
                 "source_evidence":[{"source":"crafted_fixed_gear"}],
                 "inherent_crafted_input":proof}
                for i,inventory in enumerate((9,5,10))]
        def apply(slots):
            u,rows,groups=self.setup_rows()
            u["special_items"]=[{"slot":slot,"item_id":999990+i,"options":{}}
                                for i,slot in slots]
            common.apply_user_equipment(("mage","frost"),rows,groups,u,334,
                lambda valid,why:self.fail(why) if not valid else None,
                tier_override=self.map,fifth_override=("chest",self.map["chest"],159257),
                flexible_current_tier=True,season_source_gear=gear,season_source_tier=tier,
                selected_refresh_rows=[extras[i] for i,slot in slots])
            return rows,groups
        for other in ((1,"chest"),(2,"hands")):
            rows,groups=apply([(0,"wrists"),other])
            self.assert_four(rows,groups)
            self.assertEqual(rows["wrists"]["options"]["bonus_id"],"12214")
            self.assertEqual(rows[other[1]]["options"]["bonus_id"],"12214")
            self.assertEqual(groups["wrists"],"special")
        with self.assertRaisesRegex(AssertionError,"COMBINED_EMBELLISHMENT_LIMIT_EXCEEDED"):
            apply([(0,"wrists"),(1,"chest"),(2,"hands")])
        with self.assertRaisesRegex(AssertionError,"FOUR_TIER|TIER"):
            apply([(1,"chest"),(2,"hands")])

    def test_new_build_source_pair_and_build_mismatch_fail_closed(self):
        import v167_product_season_gear_adapter as product_gear
        gear=copy.deepcopy(product_gear.read())
        tier=copy.deepcopy(season.load_tier())
        gear["season_build"]="12.1.5.79999"
        user,rows,groups=self.setup_rows()
        user["embellishments"]=[{
            "slot":"head","item_id":239652,
            "options":{"crafted_stats":"32/36",
                       "embellishment":"arcanoweave_lining"}}]
        require=lambda valid,why:self.fail(why) if not valid else None
        opts={"tier_override":self.map,
              "fifth_override":("chest",self.map["chest"],159257),
              "flexible_current_tier":True,"season_source_gear":gear}
        with self.assertRaisesRegex(AssertionError,
                          "CURRENT_SEASON_SELECTED_SOURCE_PAIR_REQUIRED"):
            common.apply_user_equipment(
                ("mage","frost"),rows,groups,user,334,require,**opts)
        opts["season_source_tier"]=tier
        with self.assertRaisesRegex(AssertionError,
                     "CURRENT_SEASON_SELECTED_SOURCE_BUILD_OR_TIER_DRIFT"):
            common.apply_user_equipment(
                ("mage","frost"),rows,groups,user,334,require,**opts)

    def test_new_build_source_catalyst_overflow_avoids_packaged_read(self):
        import v167_product_season_gear_adapter as product_gear
        gear=copy.deepcopy(product_gear.read())
        tier=copy.deepcopy(season.load_tier())
        gear["season_build"]="12.1.5.79999"
        tier["retail_build"]="12.1.5.79999"
        user,rows,groups=self.setup_rows()
        user["special_items"]=[{
            "slot":"chest","item_id":self.map["chest"],
            "options":{"redirected_base_stats":"159257"}}]
        require=lambda valid,why:self.fail(why) if not valid else None
        with mock.patch.object(product_gear,"read",
                               side_effect=AssertionError("LEGACY_GEAR_READ")), \
             mock.patch.object(season,"load_tier",
                               side_effect=AssertionError("LEGACY_TIER_READ")):
            restored,origin=common.apply_user_equipment(
                ("mage","frost"),rows,groups,user,334,require,
                tier_override=tier["classes"]["mage"]["pieces"],
                fifth_override=("chest",self.map["chest"],159257),
                flexible_current_tier=True,season_source_gear=gear,
                season_source_tier=tier)
        self.assertEqual(restored,[])
        self.assertEqual(origin[0]["slot"],"chest")
        self.assert_four(rows,groups)

    def test_alternate_fifth_catalyst_reuses_one_validated_source_pair(self):
        import v167_product_season_gear_adapter as product_gear
        gear=product_gear.read()
        tier=season.load_tier()
        user,rows,groups=self.setup_rows()
        # Starting with ordinary legs, exact class chest tier.
        leg=season.available_plain(gear,slot="legs",family="cloth",
            class_mask=tier["classes"]["mage"]["allowed_class_mask"],
            primary="intellect")[0]
        rows["legs"]["item_id"]=leg
        rows["chest"]["item_id"]=self.map["chest"]
        del groups["legs"];groups["chest"]="tier"
        user["special_items"]=[{"slot":"legs","item_id":self.map["legs"],
            "options":{"redirected_base_stats":str(leg)}}]
        require=lambda valid,why:self.fail(why) if not valid else None
        with mock.patch.object(common,"_selected_current_season_sources",
                wraps=common._selected_current_season_sources) as sources:
            restored,origin=common.apply_user_equipment(
                ("mage","frost"),rows,groups,user,334,require,
                tier_override=self.map,fifth_override=("legs",self.map["legs"],leg),
                flexible_current_tier=True,season_source_gear=gear,
                season_source_tier=tier)
            self.assertEqual(sources.call_count,1)
        self.assertEqual(restored,[])
        self.assertEqual(origin,[{"slot":"legs","tier_item_id":self.map["legs"],
                                  "source_item_id":leg}])
        self.assertEqual(groups["legs"],"tier")
        self.assertNotIn("hands",groups)
        self.assert_four(rows,groups)
        equipment,fillers=common.physical_gear_groups(rows,groups,origin)
        self.assertEqual(equipment["catalyst_special_tier_slots"],["legs"])
        self.assertEqual(len(equipment["tier"]),4)
        self.assertEqual(len([r for r in fillers if r["slot"]=="hands"]),1)

    def test_unselected_baseline_four_and_both_crafted_non_tier(self):
        u,rows,groups=self.setup_rows()
        u["embellishments"]=[
            {"slot":"back","item_id":239656,
             "options":{"crafted_stats":"32/36","embellishment":"arcanoweave_lining"}},
            {"slot":"feet","item_id":239654,
             "options":{"crafted_stats":"32/36","embellishment":"arcanoweave_lining"}}]
        # These two user-visible slots are outside five tier positions.
        self.apply(u,rows,groups)
        self.assert_four(rows,groups)
        self.assertEqual(set(s for s in common.TIER_FIVE if groups.get(s)=="tier"),
                         {"head","shoulders","hands","legs"})

    def test_one_crafted_head_restores_exact_fifth_chest(self):
        u,rows,groups=self.setup_rows()
        diamond=rows["head"]["options"].get("gem_id")
        u["embellishments"]=[{"slot":"head","item_id":239652,
          "options":{"crafted_stats":"32/36","embellishment":"arcanoweave_lining"}}]
        restored,catalyst=self.apply(u,rows,groups)
        self.assertEqual(restored,["chest"])
        self.assertEqual(catalyst,[])
        self.assertEqual(groups["head"],"crafted")
        self.assertEqual(groups["chest"],"tier")
        self.assertEqual(rows["head"]["item_id"],239652)
        self.assertEqual(rows["head"]["options"]["gem_id"],diamond)
        self.assert_four(rows,groups)

    def test_v991_automatic_catalyst_uses_only_needed_exact_source_and_keeps_effect(self):
        import v167_product_season_gear_adapter as product_gear
        from v991_selected_catalyst_source import reviewed_observations
        base=copy.deepcopy(product_gear.read())
        tier=copy.deepcopy(season.load_tier())
        base["season_build"]=tier["retail_build"]="12.1.5.70961"
        # Use real reviewed upstream redirect witness, but synthetic
        # current source overlay in this offline test; not real PC admission.
        original=next(r for r in base["items"] if r["item_id"]==271874)
        row={**original,"category":"special_effect_gear_candidate",
            "season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION",
            "required_options":{"bonus_id":"13846"},
            "source_evidence":[{"source":"raid_journal",
                "season_evidence":"SYNTHETIC_CURRENT_SEASON_TEST",
                "display_season_id":base["db2_display_season_id"],
                "journal_encounter_id":1,"journal_instance_id":1,
                "expansion_id":base["expansion_id"]}]}
        base=product_gear.merge_effect_option_rows(base,[row])
        # The packaged historical tier IDs are the same class/slot in this
        # fixture; the actual installed caller must supply its own.
        self.assertTrue(any(x[:4]==("mage","head",271874,self.map["head"])
                            and 13846 in x[4] for x in reviewed_observations("12.1.5.70961")))
        require=lambda valid,why:self.fail(why) if not valid else None
        for with_conflict in (False,True):
            u,rows,groups=self.setup_rows()
            u["special_items"]=[{"slot":"head","item_id":271874,"options":{}}]
            if with_conflict:
                u["embellishments"]=[{"slot":"shoulders","item_id":239650,
                    "options":{"crafted_stats":"32/36","embellishment":"arcanoweave_lining"}}]
            before=copy.deepcopy(u)
            original_gems=rows["head"]["options"].get("gem_id")
            restored,catalyst=common.apply_user_equipment(("mage","frost"),rows,groups,u,334,require,
                tier_override=self.map,fifth_override=("chest",self.map["chest"],159257),
                flexible_current_tier=True,season_source_gear=base,season_source_tier=tier)
            self.assert_four(rows,groups)
            self.assertEqual(u,before)
            self.assertEqual(rows["head"]["options"]["bonus_id"],"13846")
            self.assertEqual(rows["head"]["options"].get("gem_id"),original_gems)
            if with_conflict:
                self.assertEqual(rows["head"]["item_id"],self.map["head"])
                self.assertEqual(rows["head"]["options"]["redirected_base_stats"],"271874")
                self.assertEqual(catalyst,[{"slot":"head","tier_item_id":self.map["head"],
                                            "source_item_id":271874}])
                equipment,_=common.physical_gear_groups(rows,groups,catalyst)
                self.assertEqual(equipment["catalyst_special_tier_slots"],["head"])
                self.assertEqual(equipment["special"],[])
                self.assertEqual(groups["shoulders"],"crafted")
            else:
                self.assertEqual(rows["head"]["item_id"],271874)
                self.assertEqual(catalyst,[])

    def test_v991_source_parser_and_effect_mismatch_stay_unconverted(self):
        import v991_selected_catalyst_source as catalyst
        line="head=,id=271564,bonus_id=13846/13848,redirected_base_stats=271874,ilevel=344"
        parsed=catalyst.parse_generator_observations(line)
        self.assertEqual(parsed,[{"line":1,"slot":"head","origin_id":271874,
            "tier_id":271564,"bonus_ids":[13846,13848],"explicit_ilevel":344}])
        self.assertEqual(catalyst.parse_generator_observations(line+",id=5"),[])
        tier=copy.deepcopy(season.load_tier());tier["retail_build"]="12.1.5.70961"
        source={"item_id":271874,"category":"special_effect_gear_candidate",
            "season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION","class_id":4,
            "item_set_id":0,"source_kinds":["raid_journal"],
            "source_evidence":[{"source":"raid_journal"}],"required_options":{"bonus_id":"13846"}}
        physical={"item_id":271874,"options":{"bonus_id":"13846"}}
        args=dict(key=("mage","frost"),slot="head",source=source,physical=physical,
            tier=tier,build="12.1.5.70961",armor_classes=common.CLASS_ARMOR)
        self.assertEqual(catalyst.eligible_effect_bonus(**args),"13846")
        self.assertIsNone(catalyst.eligible_effect_bonus(**{**args,"slot":"chest"}))
        self.assertIsNone(catalyst.eligible_effect_bonus(**{**args,
            "physical":{**physical,"options":{"bonus_id":"13847"}}}))
        self.assertIsNone(catalyst.eligible_effect_bonus(**{**args,
            "source":{**source,"source_kinds":["crafted_fixed_gear"]}}))
        self.assertIsNone(catalyst.eligible_effect_bonus(**{**args,
            "tier":{**tier,"retail_build":"12.1.5.79999"},"build":"12.1.5.79999"}))
        self.assertIsNone(catalyst.eligible_effect_bonus(**{**args,
            "observations":(("warrior","head",271874,271456,frozenset({13846})),)}))

    def test_v992_new_build_generator_tag_and_sealed_source_reuse(self):
        import io,json
        import v991_selected_catalyst_source as cat
        import v229_simc_only_source_seed as seed
        build="12.1.5.79999"; revision="a"*40; tag="FUT7"
        tier=copy.deepcopy(season.load_tier());tier["retail_build"]=build
        rows=[]
        for index,(cls,entry) in enumerate(tier["classes"].items(),1):
            ids=", ".join(map(str,entry["pieces"].values()))+", 0"
            for bonus in (2,4):
                rows.append(f'  {{ "Test {index}", "test_{index}", "{tag}", 1, {index}, {bonus}, {index}, -1, -1, 100, {{ {ids} }} }},')
        header=(f"// Set bonus data, wow build {build}\n"
                f"static constexpr std::array<item_set_bonus_t, {len(rows)}> __set_bonus_data {{ {{\n"
                +"\n".join(rows)+"\n} };\n").encode()
        self.assertEqual(cat.active_generator_tag(tier,build,header),tag)
        wrong=copy.deepcopy(tier);wrong["classes"]["mage"]["pieces"]["head"]+=999999
        with self.assertRaisesRegex(ValueError,"TAG_NOT_UNIQUE"):
            cat.active_generator_tag(wrong,build,header)
        roots=[revision,"b"*40,"c"*40,"d"*40]
        blobs={}; listing=[]
        for cls,stem in cat.CLASS_FILES.items():
            name=f"{tag}_Generate_{stem}.simc"
            raw=(f'head=,id={tier["classes"][cls]["pieces"]["head"]},bonus_id=1234,redirected_base_stats=999999,ilevel=334\n').encode()
            blob=seed.git_blob(raw);blobs[name]=raw
            listing.append({"path":name,"type":"blob","sha":blob,"size":len(raw)})
        trees={roots[0]:[{"path":"profiles","type":"tree","sha":roots[1]}],
               roots[1]:[{"path":"generators","type":"tree","sha":roots[2]}],
               roots[2]:[{"path":tag,"type":"tree","sha":roots[3]}],
               roots[3]:listing}
        calls=[]
        class Response(io.BytesIO):
            status=200
        def transport(req,timeout):
            url=req.full_url;calls.append(url)
            if url.startswith(seed.BASE):
                return Response(json.dumps({"tree":trees[url[len(seed.BASE):]],
                                            "truncated":False}).encode())
            return Response(blobs[url.rsplit("/",1)[1]])
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);source=root/"seed";source.mkdir()
            (source/"item_set_bonus.inc").write_bytes(header)
            (source/seed.RECEIPT).write_text(json.dumps({
                "schema":seed.SCHEMA,"simc_revision":revision,
                "simc_generated_build":build,"provenance_tree_blob_authenticated":True,
                "source_files":{"item_set_bonus.inc":{"bytes":len(header),
                    "sha256":seed.digest(header),"git_blob_sha1":seed.git_blob(header)}}}),encoding="utf8")
            args=dict(root=root,tier=tier,build=build,revision=revision,
                      seed_directory=source,transport=transport)
            first=cat.collect_for_build(**args)
            self.assertEqual(first["status"],"EXECUTED_AND_SEALED",first)
            self.assertEqual(first["network_calls"],17)
            self.assertEqual(first["native_calls"],0)
            read_args={k:args[k] for k in ("root","tier","build","revision")}
            observations=cat.installed_observations(**read_args)
            self.assertEqual(len(observations),13)
            self.assertIn(("mage","head",999999,tier["classes"]["mage"]["pieces"]["head"],
                           frozenset({1234})),observations)
            second=cat.collect_for_build(**args)
            self.assertEqual(second["status"],"REUSED_VERIFIED")
            self.assertEqual(second["network_calls"],0)
            self.assertEqual(len(calls),17)
            self.assertEqual(cat.installed_observations(**{**read_args,"revision":"e"*40}),())
            path=next((root/"source").glob("v992_catalyst_observations_*.json"))
            path.write_text("{}",encoding="utf8")
            self.assertEqual(cat.installed_observations(**read_args),())
        # No observed cantrips is a legitimate empty result; malformed
        # zero-row metadata must not be treated as a recoverable seal.
        empty={"schema":cat.SCHEMA,"game_build":build,
               "source_scope":cat.SCOPE,"source_repository":"simulationcraft/simc",
               "source_commit":revision,"season_tag":tag,
               "build_header_source":{"path":"engine/dbc/generated/item_set_bonus.inc",
                                      "git_blob_sha":"a"*40},
               "sources":[{"character_class":cls,
                            "path":f"profiles/generators/{tag}/{tag}_Generate_{stem}.simc",
                            "git_blob_sha":"b"*40,"observations":[]}
                           for cls,stem in cat.CLASS_FILES.items()]}
        self.assertEqual(cat._document_observations(empty,build,revision),())
        self.assertIsNone(cat._document_observations({**empty,"season_tag":"?"},build,revision))
        self.assertIsNone(cat._document_observations({**empty,"build_header_source":{}},build,revision))

    def test_v992_selected_shortfall_consumes_dynamic_source_only_if_needed(self):
        import v167_product_season_gear_adapter as product_gear
        base=copy.deepcopy(product_gear.read())
        tier=copy.deepcopy(season.load_tier())
        base["season_build"]=tier["retail_build"]="12.1.5.79999"
        original=next(r for r in base["items"] if r["item_id"]==271874)
        row={**original,"category":"special_effect_gear_candidate",
            "season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION",
            "required_options":{"bonus_id":"13846"},
            "source_evidence":[{"source":"raid_journal",
                "season_evidence":"SYNTHETIC_CURRENT_SEASON_TEST",
                "display_season_id":base["db2_display_season_id"],
                "journal_encounter_id":1,"journal_instance_id":1,
                "expansion_id":base["expansion_id"]}]}
        base=product_gear.merge_effect_option_rows(base,[row])
        require=lambda valid,why:self.fail(why) if not valid else None
        for conflict in (False,True):
            u,rows,groups=self.setup_rows()
            u["special_items"]=[{"slot":"head","item_id":271874,"options":{}}]
            if conflict:
                u["embellishments"]=[{"slot":"shoulders","item_id":239650,
                    "options":{"crafted_stats":"32/36","embellishment":"arcanoweave_lining"}}]
            loader=mock.Mock(return_value=(("mage","head",271874,self.map["head"],
                                            frozenset({13846})),))
            _,origins=common.apply_user_equipment(
                ("mage","frost"),rows,groups,u,334,require,tier_override=self.map,
                fifth_override=("chest",self.map["chest"],159257),
                flexible_current_tier=True,season_source_gear=base,season_source_tier=tier,
                catalyst_observation_loader=loader)
            self.assert_four(rows,groups)
            self.assertEqual(loader.call_count,int(conflict))
            self.assertEqual(len(origins),int(conflict))
            self.assertEqual(rows["head"]["options"]["bonus_id"],"13846")
            if conflict:
                self.assertEqual(rows["head"]["options"]["redirected_base_stats"],"271874")
        # A selected noncrafted special with an absent source is unresolved,
        # not a proven in-game impossibility. Keep the ordinary crafted
        # impossibility test below independent of this case.
        u,rows,groups=self.setup_rows()
        u["special_items"]=[{"slot":"head","item_id":271874,"options":{}}]
        u["embellishments"]=[{"slot":"shoulders","item_id":239650,
            "options":{"crafted_stats":"32/36","embellishment":"arcanoweave_lining"}}]
        before=copy.deepcopy(u)
        loader=mock.Mock(return_value=())
        with self.assertRaisesRegex(AssertionError,"FOUR_TIER_CONVERSION_EVIDENCE_PENDING"):
            common.apply_user_equipment(
                ("mage","frost"),rows,groups,u,334,require,tier_override=self.map,
                fifth_override=("chest",self.map["chest"],159257),
                flexible_current_tier=True,season_source_gear=base,season_source_tier=tier,
                catalyst_observation_loader=loader)
        self.assertEqual(u,before)
        self.assertEqual(loader.call_count,1)

    def test_v993_explicit_special_redirect_shares_effect_preservation_rule(self):
        import v167_product_season_gear_adapter as product_gear
        base=copy.deepcopy(product_gear.read())
        tier=copy.deepcopy(season.load_tier())
        base["season_build"]=tier["retail_build"]="12.1.5.79999"
        original=next(r for r in base["items"] if r["item_id"]==271874)
        row={**original,"category":"special_effect_gear_candidate",
             "season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION",
             "required_options":{"bonus_id":"13846"},
             "source_evidence":[{"source":"raid_journal",
                "season_evidence":"SYNTHETIC_CURRENT_SEASON_TEST",
                "display_season_id":base["db2_display_season_id"],
                "journal_encounter_id":1,"journal_instance_id":1,
                "expansion_id":base["expansion_id"]}]}
        base=product_gear.merge_effect_option_rows(base,[row])
        direct=copy.deepcopy(base)
        d=next(r for r in direct["items"] if r["item_id"]==271874)
        d.pop("required_options")
        d.pop("season_list_basis")
        require=lambda valid,why:self.fail(why) if not valid else None
        witness=(("mage","head",271874,self.map["head"],frozenset({13846})),)
        for gear,observations,extra,expected,calls in (
            (base,witness,{},None,1),
            (base,(),{},"FOUR_TIER_CONVERSION_EVIDENCE_PENDING",1),
            (base,witness,{"bonus_id":"13847"},"SELECTED_EFFECT_BONUS_OPTION_CONFLICT",0),
            (direct,witness,{},"FOUR_TIER_CONVERSION_EVIDENCE_PENDING",0),
            (direct,witness,{"bonus_id":"13846"},"FOUR_TIER_CONVERSION_EVIDENCE_PENDING",0)):
            with self.subTest(expected=expected,extra=extra,kind=gear is direct):
                u,rows,groups=self.setup_rows()
                u["special_items"]=[{"slot":"head","item_id":self.map["head"],
                    "ilevel":344,"options":{"redirected_base_stats":"271874",**extra}}]
                before=copy.deepcopy(u)
                original_gems=rows["head"]["options"].get("gem_id")
                loader=mock.Mock(return_value=observations)
                def apply():
                    return common.apply_user_equipment(
                        ("mage","frost"),rows,groups,u,334,require,tier_override=self.map,
                        fifth_override=("chest",self.map["chest"],159257),
                        flexible_current_tier=True,season_source_gear=gear,
                        season_source_tier=tier,catalyst_observation_loader=loader)
                if expected:
                    with self.assertRaisesRegex(AssertionError,expected):apply()
                else:
                    _,origins=apply()
                    self.assert_four(rows,groups)
                    self.assertEqual(rows["head"]["options"]["bonus_id"],"13846")
                    self.assertEqual(rows["head"]["options"].get("gem_id"),original_gems)
                    self.assertEqual(rows["head"]["ilevel"],344)
                    self.assertEqual(origins,[{"slot":"head","tier_item_id":self.map["head"],
                                               "source_item_id":271874}])
                self.assertEqual(u,before)
                self.assertEqual(loader.call_count,calls)
        # Unconverted direct-effect equipment remains selectable; no
        # independent effect certification or source fetch is introduced.
        u,rows,groups=self.setup_rows()
        u["special_items"]=[{"slot":"head","item_id":271874,"options":{}}]
        loader=mock.Mock(side_effect=AssertionError("UNNECESSARY_SOURCE_READ"))
        _,origins=common.apply_user_equipment(
            ("mage","frost"),rows,groups,u,334,require,tier_override=self.map,
            fifth_override=("chest",self.map["chest"],159257),
            flexible_current_tier=True,season_source_gear=direct,
            season_source_tier=tier,catalyst_observation_loader=loader)
        self.assert_four(rows,groups)
        self.assertEqual(rows["head"]["item_id"],271874)
        self.assertEqual(origins,[])
        loader.assert_not_called()

    def test_v993_packaged_source_not_reused_after_same_build_tier_map_change(self):
        import v991_selected_catalyst_source as cat
        build="12.1.5.70961"
        tier=copy.deepcopy(season.load_tier());tier["retail_build"]=build
        with tempfile.TemporaryDirectory() as tmp:
            args=dict(root=pathlib.Path(tmp),tier=tier,build=build,revision="a"*40,
                      seed_directory=None)
            result=cat.collect_for_build(**args)
            self.assertEqual(result["status"],"PACKAGED_SAME_BUILD_OBSERVATIONS_REUSED")
            # Same-build does not guarantee same active set. Do not let
            # stale packaged observations suppress fresh collection.
            changed=copy.deepcopy(tier)
            changed["classes"]["mage"]["pieces"]["head"]+=999999
            with mock.patch.object(cat,"_seed_set_source",
                    side_effect=ValueError("NEW_SOURCE_REQUIRED")) as fetch:
                result=cat.collect_for_build(**{**args,"tier":changed})
            self.assertEqual(result["status"],"OPTIONAL_CATALYST_SOURCE_PENDING")
            self.assertIn("NEW_SOURCE_REQUIRED",result["reason"])
            fetch.assert_called_once()

    def test_two_crafted_inside_five_are_explicitly_impossible(self):
        for slots in (("head","shoulders"),("head","chest"),
                      ("hands","legs")):
            with self.subTest(slots=slots):
                u,rows,groups=self.setup_rows()
                source={"head":239652,"shoulders":239650,"chest":239655,
                        "hands":239653,"legs":239651}
                u["embellishments"]=[{"slot":slot,"item_id":source[slot],
                    "options":{"crafted_stats":"32/36",
                               "embellishment":"arcanoweave_lining"}}
                                  for slot in slots]
                with self.assertRaisesRegex(AssertionError,
                        "FOUR_TIER_IMPOSSIBLE_USER_OCCUPIES_TOO_MANY_SLOTS"):
                    self.apply(u,rows,groups)

    def test_selected_catalyst_fifth_demotes_one_internal_tier(self):
        u,rows,groups=self.setup_rows()
        u["special_items"]=[{"slot":"chest","item_id":self.map["chest"],
                             "options":{"redirected_base_stats":"159257"}}]
        restored,catalyst=self.apply(u,rows,groups)
        self.assertEqual(restored,[])
        self.assertEqual(groups["chest"],"tier")
        self.assertEqual(rows["chest"]["item_id"],self.map["chest"])
        self.assertEqual(catalyst,[{"slot":"chest",
                  "tier_item_id":self.map["chest"],"source_item_id":159257}])
        self.assertNotIn("legs",groups)
        self.assertIn("legs",rows)
        self.assertNotEqual(rows["legs"]["item_id"],self.map["legs"])
        self.assert_four(rows,groups)
        equipment,fillers=common.physical_gear_groups(rows,groups,catalyst)
        self.assertEqual(len(equipment["tier"]),4)
        self.assertEqual(equipment["catalyst_special_tier_slots"],["chest"])
        self.assertEqual(len([x for x in fillers if x["slot"]=="legs"]),1)

    def test_catalyst_redirect_requires_exact_current_source_slot_family_and_primary(self):
        import v167_product_season_gear_adapter as product_gear
        source=product_gear.read()
        self.assertEqual(source["season_build"],season.load_tier()["retail_build"])
        u,rows,groups=self.setup_rows()
        u["special_items"]=[{"slot":"head","item_id":self.map["head"],
            "options":{"redirected_base_stats":"271874"}}]
        restored,catalyst=self.apply(u,rows,groups)
        self.assertEqual(catalyst,[{"slot":"head","tier_item_id":self.map["head"],
                                    "source_item_id":271874}])
        # 271876 is a current-season mail chest, not a cloth head.
        for origin,reason in (
            ("999999","CURRENT_SEASON_CATALYST_SOURCE_NOT_IN_APPROVED_ROLE:head"),
            ("271876","CURRENT_SEASON_CATALYST_SOURCE_WRONG_PHYSICAL_SLOT:head"),
            ("271875","CURRENT_SEASON_CATALYST_SOURCE_WRONG_ARMOR_FAMILY:head"),
        ):
            with self.subTest(origin=origin):
                u,rows,groups=self.setup_rows()
                u["special_items"]=[{"slot":"head","item_id":self.map["head"],
                    "options":{"redirected_base_stats":origin}}]
                with self.assertRaisesRegex(AssertionError,reason):
                    self.apply(u,rows,groups)

    def test_actual_v098_product_catalyst_profile_binds_current_source_and_blocks_missing_L(self):
        import v098_target_user_scenario_bootstrap as bootstrap
        import v090_reference_total_native_candidate as reference
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            fake=root/"simc-not-executed"
            fake.write_bytes(b"NO_SIMC_EXECUTION")
            user,_,_=self.setup_rows()
            user["special_items"]=[{"slot":"head","item_id":self.map["head"],
                "options":{"redirected_base_stats":"271874"}}]
            result=bootstrap.build(user,root/"probe",fake,"7bc10711b5",
                current_season_product=True,static_special_probe_only=True)
            self.assertEqual(result["schema"],
                             "v208_exact_current_special_static_source_v1")
            self.assertEqual(result["native_calls"],0)
            self.assertTrue(result["no_optimization_or_budget_produced"])
            self.assertEqual(len(result["special_rows"]),1)
            self.assertEqual(result["special_rows"][0]["item_id"],self.map["head"])
            self.assertEqual(
                result["special_rows"][0]["options"]["redirected_base_stats"],
                "271874")
            self.assertEqual(len(result["source_profile_sha256"]),64)
            head=next(x for x in result["profile"].splitlines()
                      if x.startswith("head="))
            self.assertIn("id="+str(self.map["head"]),head)
            self.assertIn("redirected_base_stats=271874",head)
            # Full budget/profile execution remains blocked until this exact
            # redirected tier variant has an original Native JSON2 static L.
            with self.assertRaisesRegex(
                    reference.ReferenceNativeBlocked,
                    "SPECIAL_L_REQUIRES_EXACT_NATIVE_STATIC_VARIANT"):
                bootstrap.build(user,root/"blocked",fake,"7bc10711b5",
                                current_season_product=True)
    def test_catalyst_source_identity_generalizes_across_all_26_dps_specs(self):
        import v143_specialization_contracts as contracts
        import v167_product_season_gear_adapter as product_gear
        db=product_gear.read()
        tier_source=season.load_tier()
        self.assertEqual(len(contracts.CONTRACTS),26)
        inv={"head":(1,),"shoulders":(3,),"chest":(5,20),
             "hands":(10,),"legs":(7,)}
        for key,contract in sorted(contracts.CONTRACTS.items()):
            cls,sp=key.split("/")
            with self.subTest(spec=key):
                user=sessions.user_scenario(sessions.standard_controls((cls,sp)))
                scope=season.season_scope()
                _,_,rows,groups,form,F,tier_map,fifth=pure.v098_inputs(
                    user["character"],user["trinkets"],target_ilevel=334,
                    combat=user["combat"],season_override=scope)
                slot=next(s for s in common.TIER_FIVE if groups.get(s)=="tier")
                mask=tier_source["classes"][cls]["allowed_class_mask"]
                family=product_gear.ARMOR_SUBCLASS[contract["family"]]
                primary=season.PRIMARY_STAT_CODES[contract["primary"]]
                candidates=sorted((x for x in db["items"]
                    if x["category"]=="plain_representative_candidate"
                    and x["class_id"]==4 and x["subclass_id"]==family
                    and x["inventory_type"] in inv[slot]
                    and "raid_journal" in x.get("source_kinds",[])
                    and any(code in primary for code in
                            x.get("stat_modifier_codes",[]))
                    and (x.get("allowed_class_mask") is None or
                         (type(x.get("allowed_class_mask")) is int and
                          (x["allowed_class_mask"]&mask)==mask))),
                    key=lambda x:x["item_id"])
                self.assertTrue(candidates,"NO_SAME_BUILD_ORIGIN:"+key+":"+slot)
                origin=candidates[0]["item_id"]
                user["special_items"]=[{"slot":slot,"item_id":tier_map[slot],
                    "options":{"redirected_base_stats":str(origin)}}]
                def require(ok,reason):
                    if not ok:raise AssertionError(reason)
                restored,catalyst=common.apply_user_equipment(
                    (cls,sp),rows,groups,user,334,require,
                    tier_override=tier_map,fifth_override=fifth,
                    flexible_current_tier=True,season_source_gear=db,
                    season_source_tier=tier_source)
                self.assertEqual(catalyst,[{"slot":slot,
                    "tier_item_id":tier_map[slot],"source_item_id":origin}])
                self.assertEqual(sum(groups.get(s)=="tier"
                                     for s in common.TIER_FIVE),4)
                equipment,_=common.physical_gear_groups(rows,groups,catalyst)
                self.assertEqual(len(equipment["tier"]),4)
                self.assertEqual(equipment["catalyst_special_tier_slots"],[slot])

    def test_duplicate_catalyst_and_special_slot_is_rejected(self):
        u,rows,groups=self.setup_rows()
        catalyst={"slot":"head","item_id":self.map["head"],
                  "options":{"redirected_base_stats":"271874"}}
        u["special_items"]=[copy.deepcopy(catalyst),copy.deepcopy(catalyst)]
        with self.assertRaisesRegex(AssertionError,
                                    "SELECTED_SLOT_INVALID_OR_DUPLICATE"):
            self.apply(u,rows,groups)

    def test_catalyst_head_and_crafted_chest_still_four(self):
        u,rows,groups=self.setup_rows()
        u["special_items"]=[{"slot":"head","item_id":self.map["head"],
                             "options":{"redirected_base_stats":"159236"}}]
        u["embellishments"]=[{"slot":"chest","item_id":239655,
          "options":{"crafted_stats":"32/36","embellishment":"arcanoweave_lining"}}]
        restored,catalyst=self.apply(u,rows,groups)
        self.assertEqual(restored,[])
        self.assertEqual(catalyst[0]["slot"],"head")
        self.assertEqual(groups["chest"],"crafted")
        self.assert_four(rows,groups)

    def test_wrong_class_tier_catalyst_id_rejected(self):
        u,rows,groups=self.setup_rows()
        u["special_items"]=[{"slot":"head","item_id":271555,
                             "options":{"redirected_base_stats":"159236"}}]
        with self.assertRaisesRegex(AssertionError,
                             "CURRENT_SEASON_SELECTED_ITEM_NOT_IN_APPROVED_ROLE:head"):
            self.apply(u,rows,groups)

    def test_all_26_specs_crafted_head_reassigns_fifth_tier_without_native(self):
        import v143_specialization_contracts as contracts
        import v167_product_season_gear_adapter as catalog
        items=catalog.read()["items"]
        source=season.season_scope()
        sets=season.load_tier()["classes"]
        self.assertEqual(len(contracts.CONTRACTS),26)
        for key,contract in sorted(contracts.CONTRACTS.items()):
            with self.subTest(spec=key):
                cls,sp=key.split("/")
                control=sessions.standard_controls((cls,sp))
                user=sessions.user_scenario(control)
                _,_,rows,groups,form,F,tier_map,fifth=pure.v098_inputs(
                    user["character"],user["trinkets"],
                    target_ilevel=334,combat=user["combat"],
                    season_override=source)
                family=catalog.ARMOR_SUBCLASS[contract["family"]]
                head_craft=sorted(x["item_id"] for x in items
                   if x["category"]=="selectable_stat_craft"
                   and x["class_id"]==4 and x["subclass_id"]==family
                   and x["inventory_type"]==1)
                self.assertTrue(head_craft)
                chosen=head_craft[0]
                user["embellishments"]=[{"slot":"head","item_id":chosen,
                     "options":{"crafted_stats":"32/36",
                                "embellishment":"arcanoweave_lining"}}]
                def require(ok,code):
                    if not ok:raise AssertionError(code)
                restored,catalyst=common.apply_user_equipment(
                    (cls,sp),rows,groups,user,334,require,
                    tier_override=tier_map,fifth_override=fifth,
                    flexible_current_tier=True)
                self.assertEqual(restored,["chest"])
                self.assertEqual(catalyst,[])
                self.assertEqual(groups["head"],"crafted")
                self.assertEqual(rows["head"]["item_id"],chosen)
                actual_tiers={slot for slot in common.TIER_FIVE
                              if groups.get(slot)=="tier"}
                self.assertEqual(actual_tiers,
                                 {"shoulders","chest","hands","legs"})
                self.assertEqual(tier_map,sets[cls]["pieces"])
                self.assertEqual(len({v["item_id"] for v in rows.values()}),
                                 len(rows))
                equipment,fillers=common.physical_gear_groups(
                    rows,groups,catalyst)
                self.assertEqual(len(equipment["tier"]),4)
                self.assertEqual(len(equipment["crafted"]),1)

    def test_actual_v098_product_head_craft_rebuilds_four_tier_zero_native(self):
        import v098_target_user_scenario_bootstrap as bootstrap
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            fake=root/"simc-not-executed"
            fake.write_bytes(b"NO_SIMC_EXECUTION")
            u,_,_=self.setup_rows()
            u["embellishments"]=[{"slot":"head","item_id":239652,
                "options":{"crafted_stats":"32/36",
                           "embellishment":"arcanoweave_lining"}}]
            result=bootstrap.build(u,root/"valid",fake,"7bc10711b5",
                                   current_season_product=True)
            self.assertEqual(result["native_calls"],0)
            self.assertEqual(result["restored_tier_slots"],["chest"])
            self.assertEqual(set(result["effective_four_tier_slots"]),
                             {"shoulders","chest","hands","legs"})
            scenario=__import__("json").loads(
                     (root/"valid"/"scenario.json").read_text("utf8"))
            self.assertEqual(len(scenario["equipment"]["tier"]),4)
            self.assertEqual(len(scenario["equipment"]["crafted"]),1)
            profile=(root/"valid"/"profile.simc").read_text("utf8")
            self.assertIn("head=,id=239652",profile)
            self.assertIn("chest=,id="+str(self.map["chest"]),profile)

    def test_actual_v098_product_two_tier_crafts_block_before_simc(self):
        import v098_target_user_scenario_bootstrap as bootstrap
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            fake=root/"simc-not-executed"
            fake.write_bytes(b"NO_SIMC_EXECUTION")
            u,_,_=self.setup_rows()
            u["embellishments"]=[
                {"slot":"head","item_id":239652,
                 "options":{"crafted_stats":"32/36",
                            "embellishment":"arcanoweave_lining"}},
                {"slot":"shoulders","item_id":239650,
                 "options":{"crafted_stats":"32/36",
                            "embellishment":"arcanoweave_lining"}}]
            with self.assertRaisesRegex(
                ValueError,"FOUR_TIER_IMPOSSIBLE_USER_OCCUPIES_TOO_MANY_SLOTS"):
                bootstrap.build(u,root/"invalid",fake,"7bc10711b5",
                                current_season_product=True)
            self.assertFalse((root/"invalid"/"manifest.json").exists())

    def test_only_real_season_special_role_can_overlay_tier(self):
        u,rows,groups=self.setup_rows()
        # 159236 is plain cloth head, NOT user-selectable special effect.
        u["special_items"]=[{"slot":"head","item_id":159236,"options":{}}]
        with self.assertRaisesRegex(AssertionError,
                  "CURRENT_SEASON_SELECTED_ITEM_NOT_IN_APPROVED_ROLE:head"):
            self.apply(u,rows,groups)

    def test_special_item_wrong_slot_and_wrong_primary_rejected(self):
        u,rows,groups=self.setup_rows()
        # Current-season special cloak 159288 must not be slotted as head.
        u["special_items"]=[{"slot":"head","item_id":159288,"options":{}}]
        with self.assertRaisesRegex(AssertionError,
                  "CURRENT_SEASON_SELECTED_ITEM_WRONG_PHYSICAL_SLOT:head"):
            self.apply(u,rows,groups)
        u,rows,groups=self.setup_rows()
        # Agility dagger 271093 is not a mage intellect weapon.
        u["special_items"]=[{"slot":"main_hand","item_id":271093,"options":{}}]
        with self.assertRaisesRegex(AssertionError,
                  "CURRENT_SEASON_SPECIAL_WEAPON_WRONG_PRIMARY:main_hand"):
            self.apply(u,rows,groups)

    def test_source_weapon_subclass_matches_public_and_overlay(self):
        import v167_product_season_gear_adapter as product_gear
        base=product_gear.read()
        tier=season.load_tier()
        require=lambda valid,why:self.fail(why) if not valid else None
        # Same inventory and primary, different subclass. Synthetic IDs
        # isolate physical rules; no live item or effect certification.
        for key,inv,cases in (
                ("rogue/assassination",13,((13,False),(15,True))),
                ("hunter/beast_mastery",26,((19,False),(18,True))),
                ("hunter/marksmanship",26,((19,False),(3,True)))):
            cls,sp=key.split("/")
            tier_map=tier["classes"][cls]["pieces"]
            for sub,allowed in cases:
                row={"item_id":999991,"name":"Synthetic fixed weapon",
                     "category":"special_effect_gear_candidate",
                     "inventory_type":inv,"class_id":2,"subclass_id":sub,
                     "allowed_class_mask":-1,"stat_modifier_codes":[3],
                     "item_set_id":0,"slot_hint":None,
                     "source_kinds":["raid_journal"],
                     "season_list_basis":"SEALED_CONTEXT_FREE_EFFECT_OPTION",
                     "required_options":{"bonus_id":"987654"}}
                self.assertEqual(key in product_gear.equipment_primary_armor_compatibility(
                    row)["compatible_dps_specs"],allowed)
                craft={**row,"category":"selectable_stat_craft"}
                self.assertEqual(key in product_gear.equipment_primary_armor_compatibility(
                    craft)["compatible_dps_specs"],allowed)
                merged=product_gear.merge_effect_option_rows(base,[row])
                hands=("main_hand","off_hand") if cls=="rogue" else ("main_hand",)
                for source,refresh in ((merged,None),(base,[row])):
                    for hand in hands:
                        with self.subTest(spec=key,sub=sub,hand=hand,refresh=refresh is not None):
                            user=sessions.user_scenario(sessions.standard_controls((cls,sp)))
                            _,_,rows,groups,_,_,_,fifth=pure.v098_inputs(
                                user["character"],user["trinkets"],target_ilevel=334,
                                combat=user["combat"],season_override=season.season_scope())
                            user["special_items"]=[{"slot":hand,"item_id":row["item_id"],"options":{}}]
                            args=dict(tier_override=tier_map,fifth_override=fifth,
                                flexible_current_tier=True,season_source_tier=tier,
                                season_source_gear=source,selected_refresh_rows=refresh)
                            if not allowed:
                                with self.assertRaisesRegex(AssertionError,
                                        "CURRENT_SEASON_SELECTED_WEAPON_WRONG_SUBCLASS:"+hand):
                                    common.apply_user_equipment((cls,sp),rows,groups,user,334,require,**args)
                            else:
                                common.apply_user_equipment((cls,sp),rows,groups,user,334,require,**args)
                                self.assertEqual(rows[hand]["item_id"],row["item_id"])
                                self.assertEqual(sum(groups.get(s)=="tier" for s in common.TIER_FIVE),4)

    def test_v188_armor_lining_rejected_on_real_ring_neck_and_weapon_crafts(self):
        # SimC's embellishment parser is intentionally permissive; our
        # product must respect optional-reagent recipe slot restrictions.
        for slot,item_id in (("finger1",240947),("neck",240948),
                             ("main_hand",237838)):
            with self.subTest(slot=slot):
                u,rows,groups=self.setup_rows()
                u["embellishments"]=[{"slot":slot,"item_id":item_id,
                    "options":{"crafted_stats":"32/36",
                               "embellishment":"arcanoweave_lining"}}]
                with self.assertRaisesRegex(AssertionError,
                      "CURRENT_SEASON_EMBELLISHMENT_WRONG_EQUIPMENT_CATEGORY:"+slot):
                    self.apply(u,rows,groups)

    def test_selected_crafted_wrong_family_and_slot_rejected(self):
        u,rows,groups=self.setup_rows()
        u["embellishments"]=[{"slot":"head","item_id":237832,
           "options":{"crafted_stats":"32/36",
                      "embellishment":"arcanoweave_lining"}}]
        # 237832 is plate head; mage requires cloth.
        with self.assertRaisesRegex(AssertionError,
                  "CURRENT_SEASON_SELECTED_ITEM_WRONG_ARMOR_FAMILY:head"):
            self.apply(u,rows,groups)
        u,rows,groups=self.setup_rows()
        u["embellishments"]=[{"slot":"legs","item_id":239652,
           "options":{"crafted_stats":"32/36",
                      "embellishment":"arcanoweave_lining"}}]
        with self.assertRaisesRegex(AssertionError,
                  "CURRENT_SEASON_SELECTED_ITEM_WRONG_PHYSICAL_SLOT:legs"):
            self.apply(u,rows,groups)

if __name__=="__main__":unittest.main()
