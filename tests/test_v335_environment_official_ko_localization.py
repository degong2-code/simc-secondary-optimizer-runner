"""v335: genuine source-only ko_KR Environment Build pipeline, no Native."""
import json
import pathlib
import tempfile
import unittest
from unittest import mock

from runner import v335_environment_official_ko_localization as loc
from runner import v332_blizzard_ko_item_labels as v332
from runner import v167_product_season_gear_adapter as gear


def install(build="12.1.5.70783",id=280001):
    return {
        "game_build":build,"target_ilevel":334,
        "official_F_physical_source":{"physical_item_id":id},
        "official_O_physical_source":None,
        "published_verified_options":[]}


class EnvironmentKoTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.verify=mock.patch.object(
            loc.manifests,"verify_fresh_installed_environment",return_value=None)
        self.verify.start()
        self.addCleanup(self.verify.stop)

    def fake_get(self,url,*,headers=None):
        item_id=int(url.split("/data/wow/item/")[1].split("?")[0])
        self.assertTrue(headers["Authorization"].startswith("Bearer "))
        self.assertIn("locale=ko_KR",url)
        return {"id":item_id,"name":"공식 테스트 이름 "+str(item_id),
                "preview_item":{"level":{"value":219},"spells":[{"description":"사용 효과"}]}}

    def test_exact_linked_material_spell_and_literal_text_only(self):
        row={"name":"Reagent A","material_item_id":123,"bonus_id":45,"item_effect_id":67}
        family={"preferred_physical_item_id":123,"bonus_types":[23],
            "bonus_effect_ids":[67],"physical_family":[{"physical":{"item_id":123}}],
            "simc_rows":[{"name_enUS":"Reagent A","bonus_id":45,
                         "item_effect_id":67,"spell_id":89}]}
        source={"material_options":[family]}
        options={"reagent_a":row}
        self.assertEqual(loc._linked_material_spell_ids(source,options,{123}),{123:89})
        self.assertEqual(loc._linked_material_spell_ids(source,options,{124}),{})
        self.assertEqual(loc._linked_material_spell_ids(source,
                         {"reagent_a":{**row,"bonus_id":46}},{123}),{})
        self.assertEqual(loc._linked_material_spell_ids(
                         {"material_options":[family,family]},options,{123}),{})
        self.assertEqual(loc._literal_linked_spell_detail(89,{89:"$@spelldesc90",
                         90:"Gain $s1 Haste for $91d1."}),
                         "Gain [수치 미확인] Haste for [수치 미확인].")
        self.assertIsNone(loc._literal_linked_spell_detail(89,{89:"$?a90[Gain $s1][]"}))
        self.assertIsNone(loc._literal_linked_spell_detail(89,{89:"$@spelldesc90",90:"$@spelldesc89"}))
        self.assertEqual(loc._literal_linked_spell_detail(89,{89:"공격 시 효과 발동."}),"공격 시 효과 발동.")

    def test_linked_display_uses_original_registry_and_sealed_spelltext(self):
        import v848_embellishment_recipe_source as emb
        import v217_stage_execution_engine as stages
        import v275_pinned_simc_compiler_inputs as pinned
        import v211_enchant_source_effect_classification as classifier
        build="13.0.0.80001";revision="a"*40;digest="b"*64
        stage_root=self.root/"_fresh_season_sources"/("wago_"+build)
        stage_root.mkdir(parents=True)
        source_identity={"game_build":build,"simc_revision":revision}
        sid="embellishment-source-"+loc.sha(stages.canonical(
            source_identity).encode("utf8"))[:24]
        relative="source/"+sid+".json"
        family={"preferred_physical_item_id":123,"bonus_types":[23],
            "bonus_effect_ids":[67],"physical_family":[{"physical":{"item_id":123}}],
            "simc_rows":[{"name_enUS":"Reagent A","bonus_id":45,
                         "item_effect_id":67,"spell_id":89}]}
        source={"schema":emb.SCHEMA,"status":"RECIPE_OUTPUT_SOURCE_PROJECTED",
                **source_identity,"source_identity":source_identity,"material_options":[family]}
        source_raw=stages.canonical(source).encode("utf8")
        proof=stages.execute_stage(root=stage_root,stage_id=sid,
            stage_version="embellishment-recipe-source-v1",inputs=source_identity,
            outputs={"candidate":relative},
            execute=lambda:stages._atomic_write(stage_root/relative,source_raw))
        row={"name":"Reagent A","effect":"","material_item_id":123,
             "bonus_id":45,"item_effect_id":67,"item_ids":[456]}
        registry={"game_build":build,"simc_revision":revision,
            "source_catalog_manifest_sha256":"c"*64,
            "source_receipt_sha256":proof["receipt_sha256"],
            "source_candidate_sha256":loc.sha(source_raw),
            "options":{"reagent_a":row},"pending":{}}
        doc={"manifest_sha256":digest,"game_build":build,"simc_revision":revision,
             "source_catalog_manifest_sha256":"c"*64,"installed_embellishments":registry}
        raw=(f"// wow build {build}\n"+'  { 89, "$@spelldesc90" },\n'
             +'  { 90, "Gain $s1 Haste." },\n').encode("utf8")
        manifest={"schema":classifier.FRESH_SOURCE_SCHEMA,"game_build":build,
            "simc_revision":revision,"files":{"spelltext_data.inc":{
                "source_path":classifier.FRESH_FIXED_PATHS["spelltext_data.inc"],
                "size_bytes":len(raw),"sha256":loc.sha(raw),
                "git_blob_sha1":classifier.git_blob_sha(raw)}}}
        def write():
            for name,rel in pinned.OUTPUTS.items():
                data=(raw if name=="spelltext_data.inc" else
                      json.dumps(manifest).encode("utf8") if name=="manifest" else b"unused")
                stages._atomic_write(stage_root/rel,data)
        stages.execute_stage(root=stage_root,
            stage_id="fresh-pinned-v211-and-permanent-inputs",
            stage_version="v275-git-tree-reuse-v1",inputs={},
            outputs=pinned.OUTPUTS,execute=write)
        with mock.patch.object(loc.manifests,"read_json",return_value=(doc,None)):
            self.assertEqual(loc.linked_embellishment_display(self.root,build,digest,{123}),
                             {123:"Gain [수치 미확인] Haste."})
            self.assertEqual(loc.linked_embellishment_display(self.root,build,digest,{124}),{})
            self.assertEqual(loc.linked_embellishment_display(self.root,build,"d"*64,{123}),{})
            file=stage_root/pinned.OUTPUTS["spelltext_data.inc"]
            file.write_bytes(raw+b"tamper")
            self.assertEqual(loc.linked_embellishment_display(self.root,build,digest,{123}),{})
            file.write_bytes(raw)
            (stage_root/relative).write_bytes(source_raw+b"tamper")
            self.assertEqual(loc.linked_embellishment_display(self.root,build,digest,{123}),{})

    def test_incremental_reuses_prior_same_build_only_and_does_not_fetch_again(self):
        build="12.1.5.70783"
        base=install(build)
        with (mock.patch.dict("os.environ",{"BLIZZARD_ACCESS_TOKEN":"unit-token"}),
              mock.patch.object(loc.blizzard,"request_json",
                                side_effect=self.fake_get) as get):
            first=loc.build_from_verified_install(self.root,base,allow_network=True)
            self.assertEqual(first["status"],loc.STATUS_READY)
            self.assertEqual(first["new_official_name_records"],1)
            self.assertEqual(first["native_calls_now"],0)
            self.assertEqual(first["network_calls_now"],1)
            self.assertEqual(get.call_count,1)
            again=loc.build_from_verified_install(self.root,base,allow_network=True)
            self.assertEqual(again["new_official_name_records"],0)
            self.assertEqual(again["network_calls_now"],0)
            self.assertEqual(get.call_count,1)
            changed=dict(base)
            changed["published_verified_options"]=[
                {"item_id":280003,"ui_selectable":True}]
            partial=loc.build_from_verified_install(self.root,changed,
                                                   allow_network=True)
            self.assertEqual(partial["new_official_name_records"],1)
            self.assertEqual(get.call_count,2)
            self.assertEqual(partial["verified_names"],2)
            self.assertEqual(loc.read_names(self.root,build,{280001,280003}),{
                280001:"공식 테스트 이름 280001",
                280003:"공식 테스트 이름 280003"})
            not_reused=loc.read_names(self.root,"12.1.5.70999",{280001})
            self.assertEqual(not_reused,{})

    def test_v994_one_item_response_builds_persistent_preview_and_name(self):
        build="12.1.5.70783"
        roles={280001:["trinket"],280002:["special_effect_gear_candidate"]}
        legacy=v332.row_from_api(280001,{"id":280001,"name":"공식 테스트 이름 280001"})
        loc._store(self.root,build,[legacy],{280001},roles)
        def get(url,*,headers=None):
            doc=self.fake_get(url,headers=headers)
            doc["preview_item"]={"level":{"value":219},
                "spells":[{"description":"사용 효과"}]}
            return doc
        with (mock.patch.dict("os.environ",{"BLIZZARD_ACCESS_TOKEN":"unit-token"}),
              mock.patch.object(loc.blizzard,"request_json",side_effect=get) as read):
            first=loc._build_for_roles(self.root,build,roles)
            self.assertEqual(first["official_item_previews"],2)
            self.assertEqual(first["network_calls_now"],2)
            display=loc.read_display(self.root,build,set(roles))
            self.assertEqual(display[280001]["official_item_preview"]["lines"],["사용 효과"])
            self.assertEqual(display[280002]["official_item_preview"]["preview_ilevel"],219)
            second=loc._build_for_roles(self.root,build,roles)
            self.assertEqual(second["network_calls_now"],0)
            self.assertEqual(read.call_count,2)
            self.assertEqual(loc.read_display(self.root,"12.1.5.79999",set(roles)),{})

    def test_v994_preparation_menu_exact_display_roles(self):
        build="12.1.5.70961"
        def row(i,**extra):
            return {"physical_item_id":i,"status":"SOURCE_IDENTIFIED_PREPARATION_ONLY",
                    "user_selectable":False,**extra}
        menu={"schema":"v113_verified_installed_oil_loadouts_v1","game_build":build,
              "target_ilevel":334,"flask_preparation_source":{"items":[row(1)]},
              "gem_preparation_source":{"items":[row(2),row(9,status="PENDING")]},
              "oil_preparation_source":{"items":[row(3),row(10,user_selectable=True)]},
              "verified_flasks":[{"physical_item_id":4}],
              "verified_gem_installs":[{"special_gem_id":5}],
              "items":[{"selected_oil_item_ids_by_hand":{"main_hand":6}}]}
        roles=loc.preparation_display_roles(menu,build,334)
        self.assertEqual(roles,{1:["flask"],2:["special_gem"],3:["weapon_oil"],
                                4:["flask"],5:["special_gem"],6:["weapon_oil"]})
        with self.assertRaises(loc.LocalizationBlocked):
            loc.preparation_display_roles(menu,build,335)

    def test_gems_oils_and_user_published_only_not_raw_candidates(self):
        selected=install()
        selected["official_O_physical_source"]={
            "selected_oil_item_ids_by_hand":{"main_hand":280005,
                                             "off_hand":280006}}
        selected["published_verified_options"]=[
            {"item_id":280007,"ui_selectable":True},
            {"item_id":280008,"ui_selectable":False},
            {"item_id":280009,"ui_selectable":True}]
        layout={"ordinary_gem_ids":[280011,280012,280013,280014],
                "special_gem_id":None}
        roles=loc.verified_environment_items(selected,layout)
        self.assertEqual(roles[280001],["flask"])
        self.assertEqual(roles[280005],["weapon_oil"])
        self.assertEqual(roles[280014],["ordinary_gem"])
        self.assertEqual(roles[280009],["verified_enchant"])
        self.assertNotIn(280008,roles)
        result=loc.build_from_verified_install(
            self.root,selected,layout,allow_network=False)
        self.assertEqual(result["pending_names"],9)
        self.assertEqual(result["native_calls_now"],0)
        self.assertEqual(result["network_calls_now"],0)
        self.assertEqual(result["status"],loc.STATUS_PARTIAL)
        self.assertFalse(result["source_only_names_not_item_approval"] is False)

    def test_verified_enchant_scroll_ids_join_existing_name_worklist(self):
        doc=install()
        doc["published_verified_options"]=[{"enchant_id":99012,"ui_selectable":True}]
        roles=loc.verified_environment_items(doc,enchant_scroll_ids={99012:240014})
        self.assertEqual(roles[240014],["verified_enchant"])
        self.assertNotIn(99012,roles)

    def test_pinned_77_static_names_reused_without_network_or_new_approval(self):
        product=gear.public_options(gear.read())
        build=product["season_build"]
        source=install(build)
        source["official_F_physical_source"]=None
        with mock.patch.object(loc.blizzard,"request_json") as get:
            result=loc.build_from_verified_install(
                self.root,source,catalog=product,allow_network=False)
        ids={x["item_id"] for role in
            ("trinket","special_effect_gear_candidate")
            for x in product["choices"][role]}
        self.assertEqual(len(ids),77)
        self.assertEqual(result["verified_names"],77)
        self.assertGreaterEqual(result["selected_item_count"],77)
        self.assertIn(result["status"],(loc.STATUS_READY,loc.STATUS_PARTIAL))
        self.assertEqual(loc.read_names(self.root,build,{158367})[158367],
                         "메레크타의 송곳니")
        get.assert_not_called()

    def test_verified_catalog_name_projection_preserves_simc_item_ids(self):
        source=gear.read()
        official_names={158367:"메레크타의 송곳니"}
        choices=gear.public_options(source,official_names=official_names)
        row=next(x for x in choices["choices"]["trinket"]
                 if x["item_id"]==158367)
        self.assertEqual(row["name_ko"],"메레크타의 송곳니")
        self.assertEqual(row["item_id"],158367)
        with self.assertRaises(gear.GearBlocked):
            gear.public_options(source,official_names={999999:"임의명"})

    def test_installed_optional_physical_items_use_existing_cache_not_pending(self):
        build="12.1.5.70961"
        doc=install(build)
        doc["installed_optional_consumables"]={"categories":{
            "food":{"options":[{"item_id":280021}],
                    "quality_comparison_pending_item_ids":[280099]},
            "potion":{"options":[{"item_id":280022}]},
            "augmentation":{"options":[]}}}
        with (mock.patch.dict("os.environ",{"BLIZZARD_ACCESS_TOKEN":"fixture-token"}),
              mock.patch.object(loc.blizzard,"request_json",
                                side_effect=self.fake_get) as get):
            first=loc.build_from_verified_install(self.root,doc)
            self.assertEqual(first["selected_categories"],
                             {"flask":1,"food":1,"potion":1})
            self.assertEqual(first["network_calls_now"],3)
            self.assertEqual(set(loc.read_names(self.root,build,
                {280001,280021,280022,280099})),{280001,280021,280022})
            again=loc.build_from_verified_install(self.root,doc)
            self.assertEqual(again["network_calls_now"],0)
            self.assertEqual(get.call_count,3)
            self.assertEqual(first["native_calls_now"],0)

    def test_refreshed_admitted_gear_uses_same_name_store(self):
        build="12.1.5.70961"
        catalog={"status":"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
                 "source_scope":"VERIFIED_INSTALLED_V212_SOURCE_V213_CANDIDATES",
                 "season_build":build,"installed_manifest_sha256":"a"*64,
                 "choices":{"trinket":[{"item_id":299001}],
                            "special_effect_gear_candidate":[{"item_id":299002}]}}
        with (mock.patch.dict("os.environ",{"BLIZZARD_ACCESS_TOKEN":"test-token"}),
              mock.patch.object(loc.blizzard,"request_json",side_effect=self.fake_get) as get):
            first=loc.build_from_verified_install(self.root,install(build,299001))
            self.assertEqual(first["network_calls_now"],1)
            added=loc.build_for_verified_gear(self.root,build,catalog)
            self.assertEqual(added["network_calls_now"],2)
            self.assertEqual(added["verified_names"],2)
            self.assertEqual(added["official_item_previews"],2)
            again=loc.build_for_verified_gear(self.root,build,catalog)
            self.assertEqual(again["network_calls_now"],0)
            self.assertEqual(get.call_count,3)
            self.assertEqual(set(loc.read_names(self.root,build,{299001,299002})),
                             {299001,299002})
            with self.assertRaises(loc.LocalizationBlocked):
                loc.build_for_verified_gear(self.root,build,{**catalog,
                    "source_scope":"HISTORICAL_BROWSING_ONLY"})
            self.assertEqual(get.call_count,3)

    def test_same_response_description_and_legacy_name_backfill(self):
        build="12.1.5.70961"
        doc=install(build)
        doc["installed_optional_consumables"]={"categories":{
            "food":{"options":[{"item_id":280021}]},
            "potion":{"options":[{"item_id":280022}]},
            "augmentation":{"options":[]}}}
        doc["installed_embellishments"]={"options":{
            "test_effect":{"material_item_id":280023}}}
        roles=loc.verified_environment_items(doc)
        self.assertEqual(roles[280023],["embellishment_material"])
        legacy=v332.row_from_api(280021,{"id":280021,"name":"공식 테스트 이름 280021"})
        loc._store(self.root,build,[legacy],{280021},roles)
        self.assertEqual(loc.read_display(self.root,build,{280021}),{
            280021:{"official_name_ko":"공식 테스트 이름 280021"}})
        def get(url,headers=None):
            row=self.fake_get(url,headers=headers)
            row["preview_item"]={"spells":[{"description":"주능력치 +50"},
                                           {"description":"받는 피해 증가"}]}
            return row
        with (mock.patch.dict("os.environ",{"BLIZZARD_ACCESS_TOKEN":"fixture-token"}),
              mock.patch.object(loc.blizzard,"request_json",side_effect=get) as fetch):
            first=loc.build_from_verified_install(self.root,doc)
            self.assertEqual(first["new_official_name_records"],3)
            self.assertEqual(first["new_official_description_observations"],4)
            self.assertEqual(first["network_calls_now"],4)
            display=loc.read_display(self.root,build,{280021,280022,280023})
            self.assertEqual(display[280022]["official_effect_ko"],
                             "주능력치 +50 / 받는 피해 증가")
            self.assertEqual(display[280023]["official_effect_source"],
                             "PREVIEW_ITEM_SPELL_DESCRIPTIONS")
            self.assertEqual(loc.build_from_verified_install(self.root,doc)["network_calls_now"],0)
            self.assertEqual(fetch.call_count,4)
            self.assertEqual(loc.read_display(self.root,"12.2.0.99999",{280022}),{})
        self.assertEqual(loc.official_description({"preview_item":{"spells":[
            {"description":"x"*601}]}})["official_effect_ko"],"")
        self.assertEqual(loc.official_description({"description":"공식 제작 설명"}),
            {"official_effect_ko":"공식 제작 설명","official_effect_source":"ITEM_DESCRIPTION"})

    def test_v1009_incomplete_effect_recovery_preserves_original_and_no_default_repeat(self):
        build="12.1.5.70961"
        item=280001
        roles={item:["flask"]}
        def response(description):
            return {"id":item,"name":"공식 이름","description":description}
        def collect(description,**kw):
            with (mock.patch.dict("os.environ",{"BLIZZARD_ACCESS_TOKEN":"fixture-token"}),
                  mock.patch.object(loc.blizzard,"request_json",return_value=response(description)) as fetch):
                result=loc._build_for_roles(self.root,build,roles,**kw)
                return result,fetch.call_count
        first,n=collect("Increases haste.")
        self.assertEqual(n,1)
        self.assertEqual(first["effect_display_status_counts"]["KOREAN_UNCONFIRMED"],1)
        original=loc.read_display(self.root,build,{item})[item]
        self.assertEqual(original["official_effect_ko"],"Increases haste.")
        self.assertEqual(collect("가속 증가")[1],0)
        self.assertEqual(collect("$@spelldesc123",retry_incomplete_ids={item})[1],1)
        self.assertEqual(loc.read_display(self.root,build,{item})[item],original)
        improved,n=collect("가속 증가",retry_incomplete_ids={item})
        self.assertEqual(n,1)
        self.assertEqual(improved["effect_display_status_counts"]["KOREAN_TEXT_AVAILABLE"],1)
        self.assertEqual(loc.read_display(self.root,build,{item})[item]["official_effect_ko"],"가속 증가")
        self.assertEqual(collect("",retry_incomplete_ids={item})[1],0)
        for text,status in [("","EMPTY"),("가속 $@spelldesc123","UNRESOLVED_REFERENCE"),
                            ("+$k1 Primary Stat","UNRESOLVED_REFERENCE"),
                            ("최대 마나 $1258210s1% 증가","UNRESOLVED_REFERENCE"),
                            ("대장기술을 보유한 플레이어가 제작합니다. 경매장에서 거래할 수 있습니다.","BOILERPLATE_ONLY"),
                            ("경매장에서 거래할 수 있습니다.","BOILERPLATE_ONLY")]:
            self.assertEqual(loc.effect_display_status(loc.official_description({"description":text})),status)

    def test_same_build_name_conflict_does_not_overwrite_original(self):
        doc=install()
        build=doc["game_build"]
        row=v332.row_from_api(280001,{"id":280001,"name":"원래 이름"})
        loc._store(self.root,build,[row],{280001},{280001:["flask"]})
        with (mock.patch.dict("os.environ",{"BLIZZARD_ACCESS_TOKEN":"fixture-token"}),
              mock.patch.object(loc.blizzard,"request_json",
                return_value={"id":280001,"name":"다른 이름","description":"다른 설명"})):
            result=loc.build_from_verified_install(self.root,doc)
        self.assertEqual(loc.read_names(self.root,build,{280001}),{280001:"원래 이름"})
        self.assertEqual(result["errors"][0]["code"],"EXISTING_OFFICIAL_NAME_CONFLICT")

    def test_no_candidate_does_not_create_empty_cache(self):
        empty=install()
        empty["official_F_physical_source"]=None
        result=loc.build_from_verified_install(self.root,empty,
                                               allow_network=False)
        self.assertEqual(result["status"],"PENDING_VERIFIED_CHOICE_SOURCE")
        self.assertFalse(loc._path(self.root,empty["game_build"]).exists())

    def test_corrupted_cache_fails_closed_and_never_destroys_core_budget(self):
        b=install()
        loc.build_from_verified_install(self.root,b,allow_network=False)
        path=loc._path(self.root,b["game_build"])
        doc=json.loads(path.read_text(encoding="utf8"))
        doc["manifest_sha256"]="a"*64
        path.write_text(json.dumps(doc),encoding="utf8")
        self.assertEqual(loc.read_names(self.root,b["game_build"],{280001}),{})
        self.assertEqual(loc.cache_status(self.root,b["game_build"])["status"],
                         "OFFICIAL_KO_CACHE_INVALID")
        with self.assertRaises(loc.LocalizationBlocked):
            loc.build_from_verified_install(self.root,b,allow_network=False)

    def test_v698_exact_installed_catalog_drives_names_not_packaged_catalog(self):
        doc=install("12.1.5.70961")
        doc["manifest_sha256"]="a"*64
        catalog={"game_build":doc["game_build"],"manifest_sha256":"b"*64}
        raw=json.dumps(catalog).encode("utf8")
        doc["source_catalog_artifact_sha256"]=loc.sha(raw)
        doc["source_catalog_manifest_sha256"]="b"*64
        source=self.root/"v212_installed_fake.json"
        source.write_text(json.dumps(doc),"utf8")
        (self.root/"v213_candidate_catalog.json").write_bytes(raw)
        result={"environment_ready":True,"environment_installed":True,
                "source_compilation":{"verified_environment_install":{
                    "stage_output_path":str(source),"manifest_sha256":"a"*64}}}
        product={"status":"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
                 "season_build":doc["game_build"],
                 "choices":{"trinket":[{"item_id":299001}],
                     "special_effect_gear_candidate":[{"item_id":299002}],
                     "selectable_stat_craft":[]}}
        creds={"BLIZZARD_CLIENT_ID":"test-id","BLIZZARD_CLIENT_SECRET":"test-secret"}
        with (mock.patch.object(loc.gear,"public_installed_v213_candidates",
                                return_value=product) as projection,
              mock.patch.object(loc,"exact_product_catalog",
                                side_effect=AssertionError("NO_PACKAGED_SOURCE")),
              mock.patch.dict("os.environ",{},clear=True),
              mock.patch.object(loc.blizzard,"oauth_token",
                                return_value="test-token") as oauth,
              mock.patch.object(loc.blizzard,"request_json",
                                side_effect=self.fake_get) as get):
            first=loc.build_for_environment(self.root,doc["game_build"],result,
                              target_ilevel=334,credentials=creds)
            again=loc.build_for_environment(self.root,doc["game_build"],result,
                              target_ilevel=334,credentials=creds)
            self.assertEqual(first["selected_item_count"],3)
            self.assertEqual(first["verified_names"],3)
            self.assertEqual(first["network_calls_now"],4)
            self.assertEqual(again["network_calls_now"],0)
            self.assertEqual(again["native_calls_now"],0)
            oauth.assert_called_once_with(loc.blizzard.BLIZZARD_TOKEN_URL,
                                          "test-id","test-secret")
            self.assertEqual(get.call_count,3)
            projection.assert_called_with(catalog,installed_manifest_sha256="a"*64)
            # Wrong bytes must not supply visible gear IDs.
            (self.root/"v213_candidate_catalog.json").write_bytes(raw+b" ")
            drift=loc.build_for_environment(self.root,doc["game_build"],result,
                              target_ilevel=334,credentials=creds)
            self.assertEqual(drift["selected_item_count"],1)
            self.assertEqual(drift["network_calls_now"],0)
            self.assertEqual(projection.call_count,2)
        cache=loc._path(self.root,doc["game_build"]).read_text("utf8")
        self.assertNotIn("test-secret",cache)
        self.assertNotIn("test-token",cache)

    def test_sealed_v212_bridge_is_not_a_user_item_admission_endpoint(self):
        doc=install()
        doc["manifest_sha256"]="a"*64
        source=self.root/"v212_installed_fake.json"
        source.write_text(json.dumps(doc),encoding="utf8")
        result={"environment_ready":True,"environment_installed":True,
                "source_compilation":{
                    "verified_environment_install":{
                        "stage_output_path":str(source),
                        "manifest_sha256":"a"*64}}}
        with mock.patch.object(loc,"exact_product_catalog",return_value=None):
            found=loc.build_for_environment(
                self.root,doc["game_build"],result,target_ilevel=334)
        self.assertEqual(found["selected_item_count"],1)
        self.assertEqual(found["status"],loc.STATUS_PARTIAL)
        with self.assertRaises(loc.LocalizationBlocked):
            loc.build_for_environment(
                self.root,doc["game_build"],result,target_ilevel=335)


if __name__=="__main__":unittest.main()
