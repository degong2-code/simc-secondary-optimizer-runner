import base64
import hashlib
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "runner"))
import season_source_inventory as inventory
import season_source_research as research
import v193_simc_local_updater as updater
from tests.test_season_source_inventory import Response

A, B = "a"*40, "b"*40
BUILD = "12.1.7.71319"


class ResearchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.manager = updater.SimCManager(pathlib.Path(temp.name)/"managed")
        self.blobs = {}

    def blob(self, text):
        raw = text.encode() if isinstance(text, str) else text
        sha = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        self.blobs[sha] = {"sha": sha, "encoding": "base64", "size": len(raw),
                           "content": base64.b64encode(raw).decode()}
        return "100644 blob " + sha

    def store(self, rev, entries):
        inventory._store(self.manager, {"schema": inventory.SCHEMA,
            "source_sha": rev, "game_build": BUILD, "scope": inventory.SCOPE,
            "identity_domain": inventory.DOMAIN, "entries": entries})

    def opener(self):
        return mock.Mock(side_effect=lambda req, timeout:
                         Response(req.full_url, self.blobs[req.full_url.rsplit("/",1)[-1]]))

    def run_research(self, **kwargs):
        return research.investigate(self.manager, revision=B, game_build=BUILD, **kwargs)

    def test_unknown_file_format_and_profile_join(self):
        old = self.blob('add_option( opt_bool("prior", a) );')
        new = self.blob('add_option( opt_unseen("future", b) );')
        unknown = self.blob('entirely_new_registration("new", struct);')
        profile = self.blob('future=2/4:3\nfuture[0]=red\n')
        self.store(A, {"engine": old, "profile": profile})
        self.store(B, {"engine": new, "new.unknown": unknown, "profile": profile})
        get = self.opener()
        got = self.run_research(baseline_revision=A, profile_paths=["profile"], opener=get)
        rows = {r["path"]: r for r in got["files"]}
        self.assertEqual(rows["engine"]["registrations"]["records"][0]["helper"], "opt_unseen")
        self.assertEqual(rows["new.unknown"]["status"], "COVERAGE_REVIEW_REQUIRED")
        observed = rows["profile"]["current_inputs"]["records"][0]
        self.assertEqual(observed["key"], "future")
        self.assertEqual(observed["literal_evidence"][0]["path"], "engine")
        self.assertEqual(observed["ownership"], "UNRESOLVED")
        self.assertEqual(rows["profile"]["unparsed_lines"]["records"], [2])
        self.assertEqual(get.call_count, 4)  # shared profile once
        self.assertFalse(got["module_admitted"])

    def test_projection_deduplicates_exact_multi_option_configurations(self):
        import season_module_inputs as modules
        engine = self.blob('add_option( opt_new("future.flags", a) );\nadd_option( opt_another("future_state", b) );')
        first = self.blob('mage=x\nfuture.flags=one,two=3\nfuture_state=2/9:7\n')
        second = self.blob('rogue=x\nfuture_state=2/9:7\nfuture.flags=one,two=3\n')
        different = self.blob('mage=x\nfuture.flags=one,two=4\nfuture_state=2/9:7\n')
        ambiguous = self.blob('mage=x\nfuture.flags=one\nfuture.flags+=two\nfuture_state=2/9:7\n')
        self.store(B, {"new.engine":engine,"p1":first,"p2":second,"p3":different,"p4":ambiguous})
        get=self.opener()
        got=self.run_research(paths=["new.engine"],profile_paths=["p4","p2","p1","p3"],
              module_option_groups=[["future_state","future.flags"]],actor_keys={"mage","rogue"},opener=get)
        draft=got["module_drafts"][0]
        self.assertEqual(len(draft["variants"]),2)
        self.assertEqual(sorted(len(v["witnesses"]) for v in draft["variants"]),[1,2])
        self.assertEqual(draft["observations"][-1]["status"],"PROFILE_REVIEW_REQUIRED")
        self.assertEqual(draft["observations"][-1]["ambiguous_keys"],["future.flags"])
        self.assertEqual(get.call_count,5)
        self.assertFalse(draft["module_admitted"])
        self.assertIsNone(draft["definition_draft"]["off_state"])
        self.assertIsNone(draft["definition_draft"]["static_CHMV_policy"])
        with self.assertRaises(modules.ModuleBlocked):
            modules._validate(draft["definition_draft"],draft["definition_draft"]["definition_id"])
        repeated=self.run_research(paths=["new.engine"],profile_paths=["p1","p2","p3","p4"],
              module_option_groups=[["future.flags","future_state"]],actor_keys={"mage","rogue"},opener=self.opener())
        self.assertEqual(repeated["module_drafts"],got["module_drafts"])

    def test_projection_unknown_shape_missing_evidence_and_actor_scope(self):
        engine=self.blob('unknown_registration("future", state);')
        multi=self.blob('mage=x\nrogue=y\nfuture=1\n')
        unknown=self.blob('mage=x\nfuture=1\nfuture[0]=red\n')
        self.store(B,{"engine":engine,"multi":multi,"unknown":unknown})
        got=self.run_research(paths=["engine"],profile_paths=["multi","unknown"],
            module_option_groups=[["future"],["future[0]"]],actor_keys={"mage","rogue"},opener=self.opener())
        plain,complex_shape=got["module_drafts"]
        self.assertEqual(len(plain["variants"]),1)
        self.assertIsNone(plain["definition_draft"])
        self.assertIn("EXACT_REGISTRATION_UNCORRELATED",plain["unresolved_reasons"])
        self.assertIn("INCOMPLETE_OR_UNPARSED_PROFILE_EVIDENCE",plain["unresolved_reasons"])
        self.assertTrue(plain["observations"][0]["ambiguous_actor_scope"])
        self.assertEqual(plain["observations"][1]["unparsed_line_count"],1)
        self.assertIn("ASSIGNMENT_ADAPTER_UNSUPPORTED",complex_shape["unresolved_reasons"])
        self.assertIsNone(complex_shape["definition_draft"])
        with self.assertRaises(ValueError):
            self.run_research(paths=["engine"],profile_paths=["unknown"],
                module_option_groups=[["future"],["Future"]],opener=self.opener())

    def test_blob_tamper_and_non_text_stay_unresolved(self):
        bad = self.blob("x")
        self.blobs[bad.split()[-1]]["content"] = base64.b64encode(b"y").decode()
        binary = self.blob(b"\0x")
        self.store(B, {"bad": bad, "binary": binary, "link": "120000 blob " + "c"*40})
        get = self.opener()
        got = self.run_research(paths=["bad","binary","link"], opener=get)
        self.assertEqual([r["current_status"] for r in got["files"]],
            ["SOURCE_BLOB_UNAVAILABLE","NON_TEXT_OR_UNKNOWN_ENCODING","NON_REGULAR_BLOB"])
        self.assertEqual(get.call_count, 2)

    def test_missing_inventory_and_no_baseline_not_assumed_complete(self):
        no_http = mock.Mock(side_effect=AssertionError("NO_HTTP"))
        self.assertEqual(self.run_research(opener=no_http)["status"], "CURRENT_INVENTORY_UNAVAILABLE")
        self.store(B, {"x": self.blob("x")})
        self.assertEqual(self.run_research(opener=no_http)["status"], "EXPLICIT_SCOPE_REQUIRED")
        self.assertEqual(self.run_research(baseline_revision=A, opener=no_http)["status"], "BASELINE_UNAVAILABLE")
        with self.assertRaises(ValueError):
            self.run_research(paths=["not-in-tree"], opener=no_http)

    def test_automatic_discovery_uses_actual_profile_names_and_registration_not_content_names(self):
        old=self.blob("mage=x\nspec=fire\n")
        core_source=self.blob('add_option( opt_string("future_option", future_state) );\nconsume(future_state);\n')
        other=self.blob('add_option( opt_bool("ordinary_runtime", flag) );')
        mage=self.blob("mage=x\nspec=fire\nfuture_option=17:3/19:1\nhead=id=123\nactions=x\n")
        rogue=self.blob("rogue=y\nspec=subtlety\nfuture_option=4/5\nnew_form+=abc\n")
        self.store(B,{"profiles/TIER1/TIER1_Mage_Fire.simc":old,
                      "profiles/TIER2/TIER2_Mage_Fire.simc":mage,
                      "profiles/TIER2/TIER2_Rogue_Subtlety.simc":rogue,
                      "engine/player/player.cpp":core_source,"engine/sim/sim.cpp":other})
        get=self.opener()
        got=research.discover(self.manager,revision=B,game_build=BUILD,
              supported_specs={("mage","fire"),("rogue","subtlety")},opener=get)
        self.assertEqual(got["status"],"OPTION_INPUT_CANDIDATES")
        self.assertEqual(got["plan"]["cohort_hint"],"TIER2")
        self.assertFalse(got["plan"]["cohort_confirmed_current"])
        self.assertFalse(got["module_admitted"])
        self.assertFalse(got["core_product_blocked"])
        rows={r["option_key"]:r for r in got["candidates"]}
        self.assertEqual(set(rows),{"future_option","new_form"})
        self.assertEqual(rows["future_option"]["status"],"CORRELATED_OPTION_CANDIDATE")
        self.assertEqual(rows["future_option"]["consumer_hints"][0]["reference_lines"],[2])
        self.assertEqual(rows["future_option"]["observed_values"],
                         [{"operator":"=","value":"17:3/19:1"},{"operator":"=","value":"4/5"}])
        self.assertEqual(rows["new_form"]["status"],"UNRESOLVED_OPTION_CANDIDATE")
        self.assertEqual(rows["new_form"]["forms"][0]["operator"],"+=")
        self.assertEqual(get.call_count,4)
        self.assertEqual(got["unique_blob_attempts"],4)

    def test_new_actor_input_model_is_registered_without_packaged_definition(self):
        import season_module_inputs as modules
        import season_module_registration as registration
        source=self.blob('void player_t::create_options()\n{\n'
                         '  add_option( opt_string( "future_sequence", seq ) );\n'
                         '  add_option( opt_int( "future_rank", rank, 0, 9 ) );\n'
                         '  add_option( opt_func( "ordinary_func", parse_custom ) );\n'
                         '  add_option( opt_string( "save", destination ) );\n'
                         '  add_option( opt_string( "alias", destination ) );\n'
                         '}\n')
        global_source=self.blob('void sim_t::create_options()\n{\n'
                                '  add_option( opt_string( "global_setting", value ) );\n}\n')
        profile=self.blob("mage=x\nspec=fire\nfuture_sequence=a:1/b:2\nfuture_rank=3\n"
                          "ordinary_func=red\nalias=x\nglobal_setting=abc\n")
        self.store(B,{"profiles/TIER2/TIER2_Mage_Fire.simc":profile,
                      "engine/player/player.cpp":source,"engine/sim/sim.cpp":global_source})
        got=research.discover(self.manager,revision=B,game_build=BUILD,
             supported_specs={("mage","fire")},opener=self.opener())
        rows={r["option_key"]:r for r in got["candidates"]}
        self.assertTrue(rows["future_sequence"]["local_input"]["available"])
        self.assertEqual(rows["future_sequence"]["local_input"]["separator"],"/")
        self.assertTrue(rows["future_rank"]["local_input"]["available"])
        for key in ("ordinary_func","alias","global_setting"):
            self.assertFalse(rows[key]["local_input"]["available"])
        root=self.manager.root/"local"
        fields=[{"key":"future_sequence","label":"Sequence","separator":"|"},
                {"key":"future_rank","label":"Rank","separator":""}]
        result=registration.register_local(got,revision=B,game_build=BUILD,label="Future input",fields=fields,root=root)
        doc=result["definition"]
        self.assertEqual(result["registration_status"],"REGISTERED")
        self.assertEqual(registration.register_local(got,revision=B,game_build=BUILD,
             label="Future input",fields=fields,root=root)["registration_status"],"ALREADY_REGISTERED")
        with mock.patch.object(modules,"LOCAL_ROOT",root):
            self.assertIn(doc["definition_id"],[d["definition_id"] for d in modules.catalog(BUILD,B)["modules"]])
            ref={k:doc[k] for k in ("definition_id","definition_sha256")}
            ref.update(variant_id="manual",manual_assignments={"future_sequence":"z:7|q:4","future_rank":"6"})
            sealed=modules.resolve_choices([ref])
            self.assertEqual(modules.verify_scope(sealed,BUILD,B),sealed)
            self.assertEqual(modules.apply_profile("mage=x\n",sealed),
                             "mage=x\nfuture_rank=6\nfuture_sequence=z:7|q:4\n")
            got_import=modules.import_choice("mage=x\nfuture_rank=7\n",definition_id=doc["definition_id"],
                  definition_sha256=doc["definition_sha256"],game_build=BUILD,revision=B,actor_keys={"mage"})
            self.assertEqual(got_import["choice"]["manual_assignments"],{"future_rank":"7"})
            other=registration.register_local(got,revision=B,game_build=BUILD,
                label="Edited model",fields=fields,root=root)["definition"]
            self.assertNotEqual(other["definition_id"],doc["definition_id"])
            self.assertEqual(modules.verify_scope(sealed,BUILD,B),sealed)
            self.assertEqual(modules.apply_profile("mage=x\n",[]),"mage=x\n")
            with self.assertRaises(modules.ModuleBlocked):
                modules.resolve_choices([ref,{**ref,"definition_id":other["definition_id"],
                                               "definition_sha256":other["definition_sha256"]}])
        for key in ("threads","global_setting","ordinary_func","alias","invented"):
            with self.assertRaises(modules.ModuleBlocked):
                registration.register_local(got,revision=B,game_build=BUILD,label="Invalid",
                    fields=[{"key":key,"label":key,"separator":""}],root=root)
        with self.assertRaises(modules.ModuleBlocked):
            registration.register_local(got,revision=A,game_build=BUILD,label="Wrong revision",fields=fields,root=root)

    def test_manual_source_scope_without_profile_examples(self):
        import season_module_inputs as modules
        import season_module_registration as registration
        path="engine/player/player.cpp"
        source=self.blob('void player_t::create_options()\n{\n'
                         '  add_option( opt_string( "unobserved_option", user_state ) );\n'
                         '  add_option( opt_string( "unobserved_other", other_state ) );\n}\n')
        self.store(B,{path:source})
        fields=[{"key":"unobserved_option","label":"Manual option","separator":";","source_path":path},
                {"key":"unobserved_other","label":"Other","separator":"","source_path":path}]
        get=self.opener()
        report,clean=research.resolve_manual_scopes(self.manager,revision=B,game_build=BUILD,
                 fields=fields,opener=get)
        self.assertEqual(get.call_count,1)
        self.assertEqual(report["candidates"][0]["local_input"]["examples"],[])
        result=registration.register_local(report,revision=B,game_build=BUILD,
                 label="Manual",fields=clean,root=self.manager.root/"models")
        doc=result["definition"]
        self.assertEqual(doc["input_model"]["fields"][0]["examples"],[])
        ref={k:doc[k] for k in ("definition_id","definition_sha256")}
        ref.update(variant_id="manual",manual_assignments={"unobserved_option":"b;7"})
        selected=modules.resolve_choices([ref],root=self.manager.root/"models")
        self.assertEqual(modules.apply_profile("mage=x\n",selected),"mage=x\nunobserved_option=b;7\n")
        again=self.opener()
        research.resolve_manual_scopes(self.manager,revision=B,game_build=BUILD,
                       fields=fields,report=report,opener=again)
        again.assert_not_called()
        for wrong in ("../../local.cpp","engine/missing.cpp"):
            with self.assertRaisesRegex(modules.ModuleBlocked,"SOURCE_PATH_NOT_IN_INVENTORY"):
                research.resolve_manual_scopes(self.manager,revision=B,game_build=BUILD,
                    fields=[{**fields[0],"source_path":wrong}],opener=self.opener())
        with self.assertRaisesRegex(modules.ModuleBlocked,"ACTOR_SCOPE_UNRESOLVED"):
            research.resolve_manual_scopes(self.manager,revision=B,game_build=BUILD,
                fields=[{**fields[0],"key":"invented"}],opener=self.opener())

    def test_source_only_auto_preparation_and_reuse(self):
        import season_module_inputs as modules
        import season_module_registration as registration
        source=self.blob('void player_t::create_options()\n{\n'
                         '  add_option( opt_string( "unseen_choice", state ) );\n}\n')
        profile=self.blob("mage=x\nspec=fire\nunseen_choice=red:2/blue:3\n")
        self.store(B,{"profiles/NEW/NEW_Mage_Fire.simc":profile,"engine/player/player.cpp":source})
        root=self.manager.root/"new-registry"
        get=self.opener()
        result=registration.prepare_source_inputs(self.manager,revision=B,game_build=BUILD,
            supported_specs={("mage","fire")},root=root,opener=get)
        self.assertEqual(result["status"],"OPTION_INPUT_CANDIDATES")
        self.assertEqual(get.call_count,2)
        self.assertFalse(result["reused"])
        self.assertEqual(len(result["models"]),1)
        doc=modules.catalog(BUILD,B,root=root)["modules"][0]
        self.assertEqual(doc["label"],"unseen_choice")
        self.assertEqual(doc["input_model"]["fields"][0]["examples"],["red:2/blue:3"])
        self.assertEqual(doc["input_model"]["fields"][0]["separator"],"/")
        never=mock.Mock(side_effect=AssertionError("NO_REPEAT_SOURCE_FETCH"))
        again=registration.prepare_source_inputs(self.manager,revision=B,game_build=BUILD,
            supported_specs={("mage","fire")},root=root,opener=never)
        self.assertTrue(again["reused"])
        never.assert_not_called()
        self.assertEqual(again["models"],result["models"])
        self.assertEqual(modules.apply_profile("mage=x\n",[]),"mage=x\n")

    def test_automatic_discovery_no_candidate_and_unknown_are_normal_distinct_results(self):
        profile=self.blob("mage=x\nspec=fire\nhead=id=7\n")
        source=self.blob('add_option( opt_string("spec", spec_str) );')
        spec={("mage","fire")}
        self.store(B,{"profiles/NEW/NEW_Mage_Fire.simc":profile,"engine/player/player.cpp":source})
        got=research.discover(self.manager,revision=B,game_build=BUILD,supported_specs=spec,opener=self.opener())
        self.assertEqual(got["status"],"NO_CANDIDATES_IN_EXAMINED_SCOPE")
        self.assertFalse(got["core_product_blocked"])
        self.assertFalse(got["module_admitted"])
        self.store(B,{"unrecognized.layout":profile})
        never=mock.Mock(side_effect=AssertionError("NO_FETCH_FOR_UNRESOLVED_LAYOUT"))
        unknown=research.discover(self.manager,revision=B,game_build=BUILD,supported_specs=spec,opener=never)
        self.assertEqual(unknown["status"],"SOURCE_DISCOVERY_UNRESOLVED")
        self.assertEqual(unknown["plan"]["status"],"PROFILE_LAYOUT_UNRESOLVED")
        self.assertFalse(unknown["core_product_blocked"])
        never.assert_not_called()

    def test_bounded_batches_and_unchanged_source_skip(self):
        ident = self.blob("new structure")
        self.store(A, {"same": ident, "deleted": ident})
        self.store(B, {"same": ident, **{str(i): ident for i in range(7)}})
        get = self.opener()
        first = self.run_research(baseline_revision=A, opener=get)
        self.assertEqual(first["next_offset"], 6)
        self.assertEqual(get.call_count, 1)
        second = self.run_research(baseline_revision=A, offset=6, opener=get)
        self.assertIsNone(second["next_offset"])
        self.assertEqual(second["files"][-1]["status"], "REMOVED_PATH_REVIEW")
        skip = self.run_research(baseline_revision=A, paths=["same"], opener=get)
        self.assertEqual(skip["files"][0]["status"], "UNCHANGED_IDENTITY")
        self.assertEqual(skip["unique_blob_attempts"], 0)



    def test_generated_trait_structure_groups_by_node_not_examples(self):
        import season_investigation_core as core

        def row(tree, cls, entry, node, order, name, kind, pos=1):
            return (f'  {{ {tree}, {cls}, {entry}, {node}, 1, 0, 1, 2, 0, 0, '
                    f'{pos}, 1, {order}, "{name}", {{ 0, 0, 0, 0 }}, '
                    f'{{ 0, 0, 0, 0 }}, 0, {kind} }},')

        def table(rows, count=None):
            return (f'// Player trait definitions, wow build {BUILD}\n'
                    f'static constexpr std::array<trait_data_t, {len(rows) if count is None else count}> '
                    '__trait_data_data { {\n' + '\n'.join(rows) + '\n} };\n')

        rows = [row(9, 0, 73, 4, 200, "Second", 8),
                row(9, 0, 21, 4, 100, "First", 8),
                row(9, 0, 91, 7, 100, "Independent", 3, 2),
                row(5, 0, 11, 4, 100, "Other tree", 8)]
        args = dict(game_build=BUILD, tree_index=9, class_id=0,
                    normal_type=3, choice_type=8)
        got = core.project_trait_choice_groups(table(rows), **args)
        self.assertEqual(got["status"], "TRAIT_GROUPS_OBSERVED")
        self.assertEqual(got["parsed_rows"], 4)
        self.assertEqual([g["mode"] for g in got["groups"]],
                         ["OPTIONAL_SINGLE", "OPTIONAL_INDEPENDENT"])
        self.assertEqual([e["entry_id"] for e in got["groups"][0]["entries"]], [21, 73])
        self.assertEqual(got["groups"][1]["entries"][0]["entry_id"], 91)
        # No inferred rank serialization, required groups, or cross-node rules.
        self.assertNotIn("rank", got["groups"][0]["entries"][0])
        partial = core.project_trait_choice_groups(
            table(rows + [row(9, 0, 62, 8, 100, "Unknown type", 77, 3)]), **args)
        self.assertEqual(partial["status"], "TRAIT_GROUPS_PARTIAL")
        self.assertEqual(partial["unresolved_nodes"], [8])
        self.assertEqual(partial["groups"], got["groups"])
        for bad in (table(rows, 5), table(rows + ["new unknown row"]),
                    table(rows + [rows[0]]), table(rows).replace(BUILD, "1.2.3.4"),
                    table(rows).replace("{ 0, 0, 0, 0 }", "{ 1, 0, 0, 0 }", 1)):
            failed = core.project_trait_choice_groups(bad, **args)
            self.assertEqual(failed["status"], "TRAIT_STRUCTURE_UNRESOLVED")
            self.assertEqual(failed["groups"], [])
        no_traits = core.project_trait_choice_groups(table(rows), **{**args, "tree_index": 19})
        self.assertEqual(no_traits["status"], "NO_TRAITS_IN_SCOPE")



    def test_source_consumer_to_group_model_without_feature_hints(self):
        import season_module_registration as registration
        import season_module_inputs as modules
        actor=self.blob('void player_t::create_options()\n{\n'
                         '  add_option( opt_string( "future_sequence", feature_str ) );\n}\n'
                         'void player_t::init()\n{\n  choice_api::consume( this, feature_str );\n}\n')
        consumer=self.blob('''void choice_api::consume( player_t* player, std::string_view input )
{
  if ( !player || input.empty() )
    return;
  for ( auto entry : util::string_split<std::string_view>( input, "/" ) )
  {
    auto split = util::string_split<std::string_view>( entry, ":" );
    auto _trait = split[ 0 ];
    // auto _rank = split.size() > 1 ? split[ 1 ] : "1"; ignored for now
    unsigned spell_id;
    if ( util::is_number( _trait ) )
      spell_id = trait_data_t::find( util::to_unsigned( _trait ), player->is_ptr() )->id_spell;
    else
      spell_id = trait_data_t::find( talent_tree::FUTURE, _trait, 0, SPEC_NONE, player->is_ptr(), true )->id_spell;
    if ( !spell_id )
      throw sc_invalid_player_argument( fmt::format( "Unknown trait '{}'.", _trait ) );
    special_effect_t _effect( player );
    _effect.spell_id = spell_id;
    unique_gear::initialize_special_effect( _effect, spell_id );
    player->special_effects.push_back( new special_effect_t( _effect ) );
  }
}
''')
        enums=self.blob('enum class talent_tree : unsigned { NONE=0, FUTURE=9 };\n'
                        'enum trait_node_type_e { NODE_NORMAL=3, NODE_CHOICE=8 };')
        header=self.blob('''struct trait_data_t {
unsigned tree_index; unsigned id_class; unsigned id_trait_node_entry; unsigned id_node;
unsigned max_ranks; unsigned req_points; unsigned id_trait_definition; unsigned id_spell;
unsigned id_replace_spell; unsigned id_override_spell;
short row; short col; short selection_index; const char* name;
std::array<unsigned, 4> id_spec; std::array<unsigned, 4> id_spec_starter;
unsigned id_sub_tree; unsigned node_type;
// static functions
};''')
        lookup=self.blob('#include "generated/trait_data.inc"\n'
                         '&trait_data_t::id_trait_node_entry\n'
                         'data( class_id, tree, ptr )\nutil::tokenize_fn( entry.name )\n')
        data=self.blob(f'// Player trait definitions, wow build {BUILD}\n'
                       'static constexpr std::array<trait_data_t, 3> __trait_data_data { {\n'
                       '  { 9, 0, 71, 5, 1, 0, 1, 2, 0, 0, 1, 1, 100, "First", { 0, 0, 0, 0 }, { 0, 0, 0, 0 }, 0, 8 },\n'
                       '  { 9, 0, 32, 5, 1, 0, 1, 2, 0, 0, 1, 1, 200, "Second", { 0, 0, 0, 0 }, { 0, 0, 0, 0 }, 0, 8 },\n'
                       '  { 9, 0, 93, 6, 1, 0, 1, 2, 0, 0, 2, 1, 100, "Independent", { 0, 0, 0, 0 }, { 0, 0, 0, 0 }, 0, 3 },\n'
                       '} };\n')
        profile=self.blob("mage=x\nspec=fire\nfuture_sequence=71:2/93:1\n")
        entries={"profiles/NEW/NEW_Mage_Fire.simc":profile,"engine/player/player.cpp":actor,
                 "engine/player/choice_api.cpp":consumer,"engine/sc_enums.hpp":enums,
                 "engine/dbc/trait_data.hpp":header,"engine/dbc/trait_data.cpp":lookup,
                 "engine/dbc/generated/trait_data.inc":data}
        self.store(B,entries)
        root=self.manager.root/"models"
        get=self.opener()
        got=registration.prepare_source_inputs(self.manager,revision=B,game_build=BUILD,
                  supported_specs={("mage","fire")},root=root,opener=get)
        self.assertEqual(got["structure_status"],{"future_sequence":{"status":"STRUCTURE_AVAILABLE"}})
        self.assertEqual(get.call_count,7)
        model=modules.catalog(BUILD,B,root=root)["modules"][0]
        field=model["input_model"]["fields"][0]
        self.assertEqual([g["mode"] for g in field["structure"]["groups"]],
                         ["OPTIONAL_SINGLE","OPTIONAL_INDEPENDENT"])
        self.assertEqual([c["token"] for c in field["structure"]["groups"][0]["choices"]],["71","32"])
        self.assertEqual([g["position"] for g in field["structure"]["groups"]],[{"row":1,"col":1},{"row":2,"col":1}])
        self.assertEqual([c["selection_index"] for c in field["structure"]["groups"][0]["choices"]],[100,200])
        self.assertEqual(field["examples"],["71:2/93:1"])
        ref=got["models"][0]
        value="93:1/71:2"
        sealed=modules.resolve_choices([{**ref,"variant_id":"manual","manual_assignments":{"future_sequence":value}}],root=root)
        self.assertEqual(modules.apply_profile("mage=x\n",sealed),"mage=x\nfuture_sequence="+value+"\n")
        never=mock.Mock(side_effect=AssertionError("NO_REPEAT_SOURCE_FETCH"))
        self.assertTrue(registration.prepare_source_inputs(self.manager,revision=B,game_build=BUILD,
                  supported_specs={("mage","fire")},root=root,opener=never)["reused"])
        never.assert_not_called()
        # Unknown syntax is optional fallback, not a rejected core environment.
        changed=self.blob(self.blobs[consumer.split()[-1]]["content"] and
            base64.b64decode(self.blobs[consumer.split()[-1]]["content"]).decode().replace('entry, ":"','entry, ","'))
        self.store(A,{**entries,"engine/player/choice_api.cpp":changed})
        other=registration.prepare_source_inputs(self.manager,revision=A,game_build=BUILD,
                  supported_specs={("mage","fire")},root=root,opener=self.opener())
        self.assertEqual(other["structure_status"]["future_sequence"]["status"],"CONSUMER_GRAMMAR_UNRESOLVED")
        self.assertNotIn("structure",modules.catalog(BUILD,A,root=root)["modules"][0]["input_model"]["fields"][0])



    def test_generic_scalar_presentation_and_exact_multi_option_serialization(self):
        import season_module_inputs as modules
        import season_module_registration as registration
        # Exact parser excerpts from pinned option.cpp 911c5688856a50478348d6257db63d0d7e32c727.
        # Test option names, actor registration and profile are synthetic.
        helper="template<typename T, typename Converter>\nstruct opt_numeric_t : public option_t\n{\n  opt_numeric_t( util::string_view name, T& addr ) :\n    option_t( name ),\n    _ref( addr )\n  { }\nprotected:\n  opts::parse_status do_parse( sim_t*, util::string_view n, util::string_view v ) const override\n  {\n    if ( n != name() )\n      return opts::parse_status::CONTINUE;\n\n    if ( v.empty() )\n      _ref = {};\n    else\n      _ref = Converter::convert( v );\n\n    return opts::parse_status::OK;\n  }\n\n  void do_format_to( fmt::format_context::iterator out ) const override\n  {\n    fmt::format_to( out, \"{}={}\\n\", name(), _ref );\n  }\nprivate:\n  T& _ref;\n};\n\n\n/**\n * Option template for converting numeric type (unsigned, int, double, etc.) with min/max check\n *\n * Throws std::invalid_argument if value is out of min/max bounds.\n * Empty input string is silently interpreted as 0, allowing for options with empty value.\n */\ntemplate<typename T, typename Converter>\nstruct opt_numeric_mm_t : public option_t\n{\n  opt_numeric_mm_t( util::string_view name, T& addr, T min, T max ) :\n    option_t( name ),\n    _ref( addr ),\n    _min( min ),\n    _max( max )\n  { }\n\nprotected:\n  opts::parse_status do_parse( sim_t*, util::string_view n, util::string_view v ) const override\n  {\n    if ( n != name() )\n      return opts::parse_status::CONTINUE;\n\n    T tmp;\n    if ( v.empty() )\n      tmp = {};\n    else\n      tmp = Converter::convert( v );\n\n    // Range checking\n    if ( tmp < _min || tmp > _max ) {\n      throw std::invalid_argument( fmt::format(\n        \"Option '{}' with value '{}' not within valid boundaries [{}..{}]\", n, v, _min, _max ) );\n    }\n    _ref = tmp;\n    return opts::parse_status::OK;\n  }\n\n  void do_format_to( fmt::format_context::iterator out ) const override\n  {\n    fmt::format_to( out, \"{}={}\\n\", name(), _ref );\n  }\nprivate:\n  T& _ref;\n  T _min, _max;\n};\n\nstruct opt_bool_t : public option_t\n{\n  opt_bool_t( util::string_view name, bool& addr ) :\n    option_t( name ),\n    _ref( addr )\n  { }\nprotected:\n  opts::parse_status do_parse( sim_t*, util::string_view n, util::string_view v ) const override\n  {\n    if ( n != name() )\n      return opts::parse_status::CONTINUE;\n\n    if ( v != \"0\" && v != \"1\" )\n    {\n      throw std::invalid_argument( fmt::format( \"Acceptable values for '{}' are '1' or '0'\", n ) );\n    }\n\n    _ref = util::to_int( v ) != 0;\n    return opts::parse_status::OK;\n  }\n\n  void do_format_to( fmt::format_context::iterator out ) const override\n  {\n    fmt::format_to( out, \"{}={:d}\\n\", name(), _ref );\n  }\nprivate:\n  bool& _ref;\n};\n\nstruct opt_bool_int_t : public option_t\n{\n  opt_bool_int_t( util::string_view name, int& addr ) :\n    option_t( name ),\n    _ref( addr )\n  { }\nprotected:\n  opts::parse_status do_parse( sim_t*, util::string_view n, util::string_view v ) const override\n  {\n    if ( n != name() )\n      return opts::parse_status::CONTINUE;\n\n    if ( v != \"0\" && v != \"1\" )\n    {\n      throw std::invalid_argument( fmt::format( \"Acceptable values for '{}' are '1' or '0'\", n ) );\n    }\n\n    _ref = util::to_int( v );\n    return opts::parse_status::OK;\n  }\n  \n  void do_format_to( fmt::format_context::iterator out ) const override\n  {\n    fmt::format_to( out, \"{}={}\\n\", name(), _ref );\n  }\nprivate:\n  int& _ref;\n};\n\nstruct opts_sim_func_t : public option_t\nstd::unique_ptr<option_t> opt_bool( std::string_view n, int& v )\n{ return std::unique_ptr<option_t>( new opt_bool_int_t( n, v ) ); }\n\nstd::unique_ptr<option_t> opt_bool( std::string_view n, bool& v )\n{ return std::unique_ptr<option_t>( new opt_bool_t( n, v ) ); }\n\nstd::unique_ptr<option_t> opt_uint64( std::string_view n, uint64_t& v )\n{ return std::unique_ptr<option_t>( new opt_numeric_t<uint64_t, converter_uint64_t>( n, v ) ); }\n\nstd::unique_ptr<option_t> opt_int( std::string_view n, int& v )\n{ return std::unique_ptr<option_t>( new opt_numeric_t<int, converter_int_t>( n, v ) ); }\n\nstd::unique_ptr<option_t> opt_int( std::string_view n, int& v, int min, int max )\n{ return std::unique_ptr<option_t>( new opt_numeric_mm_t<int, converter_int_t>( n, v, min, max ) ); }\n\nstd::unique_ptr<option_t> opt_uint( std::string_view n, unsigned& v )\n{ return std::unique_ptr<option_t>( new opt_numeric_t<unsigned, converter_uint_t>( n, v ) ); }\n\nstd::unique_ptr<option_t> opt_uint( std::string_view n, unsigned& v, unsigned min, unsigned max )\n{ return std::unique_ptr<option_t>( new opt_numeric_mm_t<unsigned, converter_uint_t>( n, v, min, max ) ); }\n\nstd::unique_ptr<option_t> opt_float( std::string_view n, double& v )\n{ return std::unique_ptr<option_t>( new opt_numeric_t<double, converter_double_t>( n, v ) ); }\n\nstd::unique_ptr<option_t> opt_float( std::string_view n, double& v, double min, double max )\n{ return std::unique_ptr<option_t>( new opt_numeric_mm_t<double, converter_double_t>( n, v, min, max ) ); }\n"
        actor=self.blob('void player_t::create_options()\n{\n'
            '  add_option( opt_bool( "future_toggle", flag ) );\n'
            '  add_option( opt_int( "future_rank", rank, 0, 9 ) );\n'
            '  add_option( opt_uint( "future_count", count ) );\n'
            '  add_option( opt_float( "future_fraction", ratio ) );\n'
            '  add_option( opt_int( "future_unknown", other, FIRST, LAST ) );\n'
            '}\n')
        profile=self.blob("mage=x\nspec=fire\nfuture_toggle=0\nfuture_rank=3\nfuture_count=0\nfuture_fraction=0.25\nfuture_unknown=4\n")
        entries={"profiles/NEW/NEW_Mage_Fire.simc":profile,"engine/player/player.cpp":actor,
                 "engine/sim/option.cpp":self.blob(helper)}
        self.store(B,entries)
        get=self.opener()
        report=research.discover(self.manager,revision=B,game_build=BUILD,
                 supported_specs={("mage","fire")},opener=get,include_structure=True)
        self.assertEqual(get.call_count,3)
        rows={r["option_key"]:r for r in report["candidates"]}
        kinds={"future_toggle":"boolean","future_rank":"integer","future_count":"unsigned","future_fraction":"decimal"}
        for key,kind in kinds.items():
            self.assertEqual(rows[key]["local_input"]["presentation"]["value_type"],kind)
        self.assertEqual(rows["future_rank"]["local_input"]["presentation"]["bounds"],{"min":"0","max":"9"})
        self.assertNotIn("presentation",rows["future_unknown"]["local_input"])
        self.assertEqual(rows["future_unknown"]["structure_status"],"SCALAR_BOUNDS_UNRESOLVED")
        root=self.manager.root/"mixed"
        result=registration.register_local(report,revision=B,game_build=BUILD,label="Mixed input",
             fields=[{"key":key,"label":key,"separator":""} for key in kinds],root=root)
        doc=result["definition"]
        self.assertEqual([f["presentation"]["value_type"] for f in doc["input_model"]["fields"]],list(kinds.values()))
        values={"future_toggle":"0","future_rank":"+003","future_count":"0","future_fraction":"2.5e-1"}
        ref={k:doc[k] for k in ("definition_id","definition_sha256")}
        ref.update(variant_id="manual",manual_assignments=values)
        sealed=modules.resolve_choices([ref],root=root)
        self.assertEqual(modules.verify_scope(sealed,BUILD,B,root=root),sealed)
        self.assertEqual(modules.apply_profile("mage=x\n",sealed),
            "mage=x\nfuture_count=0\nfuture_fraction=2.5e-1\nfuture_rank=+003\nfuture_toggle=0\n")
        self.assertEqual(modules.apply_profile("mage=x\n",[]),"mage=x\n")
        bad=helper.replace('if ( v != "0" && v != "1" )','if ( v != "yes" && v != "no" )')
        self.store(A,{**entries,"engine/sim/option.cpp":self.blob(bad)})
        changed=research.discover(self.manager,revision=A,game_build=BUILD,
                 supported_specs={("mage","fire")},opener=self.opener(),include_structure=True)
        toggle=next(r for r in changed["candidates"] if r["option_key"]=="future_toggle")
        self.assertTrue(toggle["local_input"]["available"])
        self.assertNotIn("presentation",toggle["local_input"])
        self.assertEqual(toggle["structure_status"],"SCALAR_HELPER_GRAMMAR_UNRESOLVED")


    def test_callback_finite_choices_observation_does_not_admit_option(self):
        import season_module_inputs as modules
        import season_module_registration as registration
        # Exact finite callback excerpt, pinned player.cpp dc9604b6d3849d011ebc2e18deed08b8cecb3691
        # and exact registration line, isolated from the rest of actor implementation.
        actual="bool parse_timeofday( sim_t* sim, std::string_view, std::string_view override_str )\n{\n  player_t* p = sim->active_player;\n\n  if ( util::str_compare_ci( override_str, \"night\" ) || util::str_compare_ci( override_str, \"nighttime\" ) )\n  {\n    p->timeofday = player_t::NIGHT_TIME;\n  }\n  else if ( util::str_compare_ci( override_str, \"day\" ) || util::str_compare_ci( override_str, \"daytime\" ) )\n  {\n    p->timeofday = player_t::DAY_TIME;\n  }\n  else\n  {\n    sim->error( \"{} timeofday string '{}' not valid.\", sim->active_player->name(), override_str );\n    return false;\n  }\n\n  return true;\n}\n"
        actor=actual+'\nvoid player_t::create_options()\n{\n  add_option( opt_func( "timeofday", parse_timeofday ) );\n}\n'
        profile=self.blob("mage=x\nspec=fire\ntimeofday=nighttime\n")
        entries={"profiles/NEW/NEW_Mage_Fire.simc":profile,"engine/player/player.cpp":self.blob(actor)}
        self.store(B,entries)
        get=self.opener()
        report=research.discover(self.manager,revision=B,game_build=BUILD,
             supported_specs={("mage","fire")},opener=get)
        self.assertEqual(get.call_count,2)
        row=report["candidates"][0]
        observed=row["callback_observation"]
        self.assertEqual(observed["status"],"FINITE_ACTOR_ENUM_OBSERVED")
        self.assertEqual(observed["target_member"],"timeofday")
        self.assertEqual([(c["token"],c["aliases"],c["assigned_symbol"]) for c in observed["input_model"]["choices"]],
                         [("night",["nighttime"],"NIGHT_TIME"),("day",["daytime"],"DAY_TIME")])
        self.assertEqual(observed["ownership"],"UNRESOLVED")
        self.assertFalse(observed["admitted"])
        self.assertFalse(row["local_input"]["available"])
        root=self.manager.root/"models"
        prep=registration.prepare_source_inputs(self.manager,revision=B,game_build=BUILD,
            supported_specs={("mage","fire")},root=root,opener=self.opener())
        self.assertEqual(prep["models"],[])
        self.assertEqual(prep["unresolved_options"],["timeofday"])
        self.assertEqual(prep["callback_observations"]["timeofday"],observed)
        with self.assertRaises(modules.ModuleBlocked):
            registration.register_local(report,revision=B,game_build=BUILD,label="Not admitted",
                fields=[{"key":"timeofday","label":"time","separator":""}],root=root)
        never=mock.Mock(side_effect=AssertionError("NO_REPEAT_SOURCE_FETCH"))
        self.assertTrue(registration.prepare_source_inputs(self.manager,revision=B,game_build=BUILD,
            supported_specs={("mage","fire")},root=root,opener=never)["reused"])
        never.assert_not_called()
        # Unrelated names: same grammar, no content-specific recognition.
        synthetic=actor.replace("timeofday","future_setting").replace("NIGHT_TIME","SECOND").replace("DAY_TIME","FIRST").replace('"night"','"blue"').replace('"nighttime"','"azure"').replace('"day"','"red"').replace('"daytime"','"scarlet"')
        hit=next(r for r in research.core.inspect_option_source(synthetic)["records"] if r["literal"]=="future_setting")
        got=research._callback_observation(synthetic,hit)
        self.assertEqual(got["status"],"FINITE_ACTOR_ENUM_OBSERVED")
        self.assertEqual([c["token"] for c in got["input_model"]["choices"]],["blue","red"])
        for bad in (
            synthetic.replace("util::str_compare_ci","util::str_prefix_ci",1),
            synthetic.replace("p->future_setting = player_t::SECOND;", "p->future_setting = player_t::SECOND; mutate_other_state();"),
            synthetic.replace("p->future_setting = player_t::FIRST;", "p->other_state = player_t::FIRST;"),
            synthetic.replace('"scarlet"','"BLUE"'),
            synthetic.replace("return false;","return true;"),
            synthetic.replace("player_t::create_options","sim_t::create_options"),
        ):
            other=research._callback_observation(bad,hit)
            self.assertNotIn("input_model",other)
            self.assertFalse(other["admitted"])
        # A registered callback without an accessible direct body remains unresolved.
        self.assertEqual(research._callback_observation(
            synthetic.replace("bool parse_future_setting(", "bool elsewhere("),hit)["status"],"CALLBACK_FUNCTION_UNRESOLVED")

if __name__ == "__main__":
    unittest.main()
