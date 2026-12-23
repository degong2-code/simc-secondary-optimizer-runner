"""v232 SimC-only 13-slot provisional representative; no existing season DB."""
from __future__ import annotations

import copy
import json
import pathlib
import tempfile
import unittest

from runner import v229_simc_only_source_seed as seed
from runner import v230_simc_item_metadata as item_parser
from runner import v231_simc_tier_item_join as tier_join
from runner import v232_simc_only_ordinary_representative as builder
from tests.test_v229_simc_only_source_seed import BUILD,OLD,REVISION
from tests.test_v231_simc_tier_item_join import raw_fixture


def item_row(iid,inv,cls,sub,primary=4,quality=4,base=335,mask="0x2",
             sockets=(0,0,0)):
    count=1 if primary else 0
    ptr="&__item_stats_data[0]" if primary else "0"
    fields=[f'"rep_{iid}"',str(iid),"0","0","0",str(base),
            "80","0","0",str(quality),str(inv),str(cls),str(sub),
            "0","0.0","0.0","0.0",ptr,str(count),
            mask,"0x0","{ "+", ".join(map(str,sockets))+" }",
            "0","0","0","0","0","0"]
    assert len(fields)==28
    return "  { "+", ".join(fields)+" },\n"


def make_fixture(*,omit=None,wrong_weapon=False,quality_error=False,
                 warrior=False,alternate_fifth=False):
    src=raw_fixture(set_class=1 if warrior else 2)
    extra=[
        item_row(9020,5,4,4),  # source-only plain chest
        item_row(9021,6,4,4),  # belt
        item_row(9022,8,4,4),  # boots
        item_row(9023,2,4,0,primary=0), # necklace
        item_row(9024,16,4,0,primary=0),# cloak
        item_row(9025,11,4,0,primary=0),# second ring
        item_row(9026,5,4,2),  # wrong leather, must not select
        item_row(9027,8,4,4,quality=2), # wrong quality
        item_row(9028,9,4,4,base=700),# remote base ilevel
        item_row(9029,8,4,4,mask="0x4"), # wrong class
    ]
    if alternate_fifth:
        extra.append(item_row(9032,7,4,4))  # ordinary legs, not tier
    if warrior:
        extra.append(item_row(9031,17,2,8))  # Titan's Grip second 2H
    if omit is not None:
        extra=[r for r in extra if f"rep_{omit}" not in r]
    raw=src["item_data.inc"].decode("utf8")
    if wrong_weapon:
        raw=raw.replace('"simc_item_9010", 9010,', '"simc_item_9010", 9010,')
        raw=raw.replace('"simc_item_9010", 9010, 0, 0, 0, 335, 80, 0, 0, 4, 17, 2, 8, 0, 0.0, 0.0, 0.0, &__item_stats_data[0], 1, 0x2',
                        '"simc_item_9010", 9010, 0, 0, 0, 335, 80, 0, 0, 4, 17, 2, 18, 0, 0.0, 0.0, 0.0, &__item_stats_data[0], 1, 0x2')
    if quality_error:
        raw=raw.replace('"simc_item_9001", 9001, 0, 0, 0, 335, 80, 0, 0, 4,',
                        '"simc_item_9001", 9001, 0, 0, 0, 335, 80, 0, 0, 3,')
    raw=raw.replace("dbc_item_data_t, 8>",f"dbc_item_data_t, {8+len(extra)}>")
    raw=raw.replace("} };\nstatic const std::array<util::span",
                    "".join(extra)+"} };\nstatic const std::array<util::span")
    if warrior:
        # Warrior class bit 0 (paladin class bit 1) for all selected gear.
        raw=raw.replace("0x2", "0x1")
    src["item_data.inc"]=raw.encode()
    return src


def make_frost_fixture():
    files=make_fixture()
    files["item_set_bonus.inc"]=raw_fixture(set_class=6)["item_set_bonus.inc"]
    raw=files["item_data.inc"].decode().replace("0x2,","0x20,")
    # Two valid 1H, one existing valid 2H sword, and an invalid DK staff.
    extra=(item_row(9033,13,2,7,mask="0x20")+
           item_row(9034,13,2,0,mask="0x20")+
           item_row(9035,17,2,10,mask="0x20"))
    raw=raw.replace("dbc_item_data_t, 18>","dbc_item_data_t, 21>").replace(
        "} };\nstatic const std::array<util::span",
        extra+"} };\nstatic const std::array<util::span")
    files["item_data.inc"]=raw.encode()
    return files


class SourceOnlyRepresentativeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder=pathlib.Path(self.temp.name)
        self.seed_files(make_fixture())

    def seed_files(self,files,cls="paladin",spec="retribution"):
        for filename,raw in files.items():
            (self.folder/filename).write_bytes(raw)
        receipt=seed.inventory(
            files,simc_revision=REVISION,expected_build=BUILD,
            previous_game_build=OLD,
            expected_git_blob={k:seed.git_blob(v) for k,v in files.items()})
        (self.folder/seed.RECEIPT).write_text(
            json.dumps(receipt),encoding="utf8")
        self.tier=tier_join.select(
            seed_directory=self.folder,cls=cls,
            spec=spec,set_option="season_token_test")

    def plan(self,target=335):
        return builder.find_candidate(
            seed_directory=self.folder,tier_candidate=self.tier,
            target_ilevel=target)

    def test_one_spec_exact_physical_source_13_slots(self):
        row=self.plan()
        ids=row["selected_G_slot_ids"]
        self.assertEqual(len(ids),13)
        self.assertEqual(ids["chest"],9020)
        self.assertEqual(ids["wrists"],9011)
        self.assertEqual(ids["waist"],9021)
        self.assertEqual(ids["feet"],9022)
        self.assertEqual(ids["neck"],9023)
        self.assertEqual(ids["back"],9024)
        self.assertEqual({ids["finger1"],ids["finger2"]},{9012,9025})
        self.assertEqual(ids["main_hand"],9010)
        self.assertEqual(ids["head"],9001)
        self.assertEqual(ids["shoulders"],9002)
        self.assertEqual(ids["hands"],9003)
        self.assertEqual(ids["legs"],9004)
        self.assertEqual(row["character"]["weapon_form"],"single_two_hand")
        self.assertTrue(row["item_effects_absence_not_proven"])
        self.assertFalse(row["generic_G_physical_conditions_verified"])
        self.assertFalse(row["generic_G_current_season_membership_required"])
        self.assertFalse(row["tier_set_current_season_authenticated"])
        self.assertIsNone(row["G"])
        self.assertIsNone(row["B"])
        self.assertIsNone(row["T"])
        self.assertFalse(row["environment_ready"])
        self.assertEqual(row["native_calls"],0)
        self.assertEqual(row["cache_mutations"],0)

    def test_frost_alternate_form_replays_and_serializes_the_exact_topology(self):
        from runner import v233_source_only_G_probe_profile as probe
        files=make_frost_fixture()
        self.seed_files(files,cls="deathknight",spec="frost")
        def plan(form=None):
            return builder.find_candidate(seed_directory=self.folder,
                tier_candidate=self.tier,target_ilevel=335,weapon_form=form)
        dual=plan()
        self.assertEqual(dual,plan("dual_one_hand"))
        self.assertEqual(dual["selected_weapons"],{"main_hand":9033,"off_hand":9034})
        two=plan("single_two_hand")
        self.assertEqual(two["selected_weapons"],{"main_hand":9010})
        self.assertEqual(len(two["selected_G_slot_ids"]),13)
        self.assertEqual(len(dual["selected_G_slot_ids"]),14)
        self.assertEqual({k:v for k,v in two["selected_G_slot_ids"].items()
                          if k!="main_hand"},
                         {k:v for k,v in dual["selected_G_slot_ids"].items()
                          if k not in ("main_hand","off_hand")})
        self.assertNotEqual(dual["receipt_sha256"],two["receipt_sha256"])
        self.assertIsNone(two["G"])
        self.assertFalse(two["environment_ready"])
        self.assertEqual(two["native_calls"],0)
        text,proof=probe.build(source_directory=self.folder,
            tier_candidate=self.tier,representative_candidate=two,race="human")
        self.assertIn("main_hand=simc_source_9010,id=9010",text)
        self.assertNotIn("off_hand=",text)
        self.assertEqual(proof["selected_G_slot_ids"],two["selected_G_slot_ids"])
        with self.assertRaisesRegex(ValueError,"DPS_SPEC_REQUIRED"):
            plan("ranged")
        # Even if an attacker re-hashes a cross-form candidate, the replay
        # must reproduce the exact selected physical slots, not accept it.
        forged=copy.deepcopy(two)
        forged["character"]["weapon_form"]="dual_one_hand"
        forged["receipt_sha256"]=seed.digest(seed.canonical(
            {k:v for k,v in forged.items() if k!="receipt_sha256"}).encode())
        with self.assertRaisesRegex(ValueError,"REPLAY_DRIFT"):
            probe.build(source_directory=self.folder,tier_candidate=self.tier,
                        representative_candidate=forged,race="human")

    def test_alternate_form_contract_preserves_defaults_and_validates_subclasses(self):
        chooser=builder.chooser
        contracts=chooser.contracts
        self.assertTrue(contracts.validate_contracts())
        self.assertEqual(len(contracts.CONTRACTS),26)
        for key,base in contracts.CONTRACTS.items():
            cls,spec=key.split("/")
            forms=contracts.weapon_forms_for_spec(cls,spec)
            self.assertEqual(forms[0],base["weapon_form"])
            self.assertIs(contracts.resolve_weapon_contract(cls,spec),base)
            self.assertIs(contracts.resolve_weapon_contract(cls,spec,forms[0]),base)
            for form in forms[1:]:
                self.assertEqual(contracts.resolve_weapon_contract(cls,spec,form),
                                 {**base,"weapon_form":form})
                self.assertEqual(base["weapon_form"],forms[0])
        def weapon(i,inv,sub,primary):
            return {"item_id":i,"category":"plain_representative_candidate",
                    "inventory_type":inv,"class_id":2,"subclass_id":sub,
                    "stat_modifier_codes":[primary],"allowed_class_mask":1}
        # Different forms/primary stats share the original chooser; a staff
        # is not a valid Frost DK 2H, nor a sword a mage 2H.
        db={"items":[weapon(1,17,10,4),weapon(2,17,8,4),
                     weapon(3,13,7,3),weapon(4,13,13,3),
                     weapon(5,17,10,5),weapon(6,17,8,5)]}
        self.assertEqual(chooser.shape_weapons(db,"single_two_hand",1,
            spec_key="deathknight/frost"),{"main_hand":2})
        self.assertEqual(chooser.shape_weapons(db,"dual_one_hand",1,
            spec_key="monk/windwalker"),{"main_hand":4,"off_hand":3})
        for spec in ("mage/frost","shaman/elemental","warlock/demonology",
                     "druid/balance","evoker/devastation","priest/shadow"):
            self.assertEqual(chooser.shape_weapons(db,"single_two_hand",1,
                spec_key=spec),{"main_hand":5})
        for spec,form in (("rogue/assassination","single_two_hand"),
                          ("warrior/fury","dual_one_hand"),
                          ("deathknight/unholy","dual_one_hand")):
            with self.assertRaisesRegex(ValueError,"WEAPON_SPEC_CONTRACT_MISMATCH"):
                chooser.shape_weapons(db,form,1,spec_key=spec)

    def test_alternate_fifth_flows_to_G_and_user_profile(self):
        from runner import v233_source_only_G_probe_profile as probe
        import sys
        from unittest.mock import patch
        runner=str(pathlib.Path(__file__).resolve().parents[1]/"runner")
        if runner not in sys.path:sys.path.insert(0,runner)
        import v098_target_user_scenario_bootstrap as bootstrap
        import v139_pure_target_profile_composer as pure
        # Both the original chest and an extra alternative: original IDs
        # and candidate count remain unchanged relative to the old pool.
        baseline=self.plan()
        self.seed_files(make_fixture(alternate_fifth=True))
        with patch.object(builder.metadata,"parse_exact",
                          wraps=builder.metadata.parse_exact) as parse:
            normal=self.plan()
            self.assertEqual(parse.call_count,1)
        self.assertEqual(normal["selected_G_slot_ids"],baseline["selected_G_slot_ids"])
        self.assertEqual(normal["physical_gear_candidates_seen"],
                         baseline["physical_gear_candidates_seen"])
        # No compatible chest: keep four exact class tier IDs using legs as
        # the ordinary slot. No additional source pass or Native.
        self.seed_files(make_fixture(omit=9020,alternate_fifth=True))
        with patch.object(builder.metadata,"parse_exact",
                          wraps=builder.metadata.parse_exact) as parse:
            candidate=self.plan()
            self.assertEqual(parse.call_count,1)
        ids=candidate["selected_G_slot_ids"]
        self.assertEqual(ids["chest"],9005)
        self.assertEqual(ids["legs"],9032)
        self.assertEqual(len(ids),13)
        self.assertEqual(set(ids.values()) & set(self.tier["tier_piece_ids"].values()),
                         {9001,9002,9003,9005})
        self.assertEqual(candidate["native_calls"],0)
        text,proof=probe.build(source_directory=self.folder,
            tier_candidate=self.tier,representative_candidate=candidate,race="human")
        self.assertEqual(proof["selected_G_slot_ids"],ids)
        self.assertIn("chest=simc_source_9005,id=9005",text)
        self.assertIn("legs=simc_source_9032,id=9032",text)
        settings=copy.deepcopy(pure.catalog());settings["target_ilevel"]=335
        scope=bootstrap._verified_one_spec_G_profile_scope(
            source_bundle={"gear":{"season_build":BUILD},
                "tier":{"retail_build":BUILD,"classes":{"paladin":{
                    "pieces":self.tier["tier_piece_ids"]}}},
                "settings":settings},candidate=candidate,
            selected_key=("paladin","retribution"),target_ilevel=335,
            source_revision=REVISION)
        spec=scope["specializations"]["paladin/retribution"]
        self.assertEqual(set(spec["four_tier_slots"]),{"head","shoulders","chest","hands"})
        self.assertEqual(spec["ordinary"],candidate["selected_ordinary"])
        broken=copy.deepcopy(candidate)
        broken["selected_ordinary"]["chest"]=9020
        broken["receipt_sha256"]=seed.digest(seed.canonical(
            {k:v for k,v in broken.items() if k!="receipt_sha256"}).encode())
        with self.assertRaisesRegex(ValueError,"FRESH_V232_USER_PHYSICAL_G_SLOT_DRIFT"):
            bootstrap._verified_one_spec_G_profile_scope(
                source_bundle={"gear":{"season_build":BUILD},
                    "tier":{"retail_build":BUILD,"classes":{"paladin":{
                        "pieces":self.tier["tier_piece_ids"]}}},"settings":settings},
                candidate=broken,selected_key=("paladin","retribution"),
                target_ilevel=335,source_revision=REVISION)

    def test_missing_neck_reports_which_existing_source_filter_lost_it(self):
        from runner import v167_product_season_gear_adapter as provider
        season_rows=[{
            "item_id":iid,"name":f"season_{iid}",
            "category":"plain_representative_candidate",
            "inventory_type":inv,"class_id":kind,"subclass_id":sub,
            "allowed_class_mask":2,"source_kinds":["raid_journal"],
            "item_set_id":0}
            for iid,inv,kind,sub in (
                (9020,5,4,4),(9021,6,4,4),(9022,8,4,4),
                (9011,9,4,4),(9024,16,4,0),(9012,11,4,0),(9025,11,4,0),
                (9010,17,2,8))]
        season={"schema":provider.SCHEMA,
            "status":"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
            "no_old_catalog_seed":True,"season_build":BUILD,
            "item_count":len(season_rows),
            "role_counts":{"plain_representative_candidate":len(season_rows)},
            "items":season_rows,
            "not_certified":{"tier_four_set":True,"simc_item_effects":True},
            "new_native_calls":0,"new_api_calls":0}
        with self.assertRaises(builder.SourceRepresentativeBlocked) as caught:
            builder.find_candidate(
                seed_directory=self.folder,tier_candidate=self.tier,
                target_ilevel=335,season_gear_db=season)
        reason,detail=str(caught.exception).split(":neck|",1)
        self.assertEqual(reason,"V232_COMMON_SLOT_WITHOUT_SIMC_CANDIDATE")
        cov=json.loads(detail)
        self.assertEqual(cov["db2_plain_neck_count"],0)
        self.assertEqual(cov["simc_exact_id_seen"],0)
        self.assertEqual(cov["simc_plain_neck_accepted"],0)

        season["items"].append({
            "item_id":9023,"name":"season_9023",
            "category":"plain_representative_candidate",
            "inventory_type":2,"class_id":4,"subclass_id":0,
            "allowed_class_mask":2,"source_kinds":["raid_journal"],
            "item_set_id":0})
        season["item_count"]+=1
        season["role_counts"]["plain_representative_candidate"]+=1
        with_mask_error=make_fixture()
        with_mask_error["item_data.inc"]=with_mask_error[
            "item_data.inc"].replace(
                b'"rep_9023", 9023, 0, 0, 0, 335, 80, 0, 0, 4, 2, 4, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0x2',
                b'"rep_9023", 9023, 0, 0, 0, 335, 80, 0, 0, 4, 2, 4, 0, 0, 0.0, 0.0, 0.0, 0, 0, 0x4')
        self.assertNotEqual(with_mask_error["item_data.inc"],make_fixture()["item_data.inc"])
        self.seed_files(with_mask_error)
        with self.assertRaises(builder.SourceRepresentativeBlocked) as rejected:
            builder.find_candidate(
                seed_directory=self.folder,tier_candidate=self.tier,
                target_ilevel=335,season_gear_db=season)
        cov=json.loads(str(rejected.exception).split(":neck|",1)[1])
        self.assertEqual(cov["db2_plain_neck_count"],1)
        self.assertEqual(cov["simc_exact_id_seen"],1)
        self.assertEqual(cov["simc_class_mask_rejected"],1)
        self.assertEqual(cov["simc_plain_neck_accepted"],0)

    def test_two_ring_ids_from_same_build_internal_g_only_then_missing_diagnostic(self):
        from runner import v167_product_season_gear_adapter as provider
        allowed={
            9020:(5,4,4),9011:(9,4,4),9021:(6,4,4),9022:(8,4,4),
            9023:(2,4,0),9024:(16,4,0),9012:(11,4,0),9010:(17,2,8)}
        rows=[{
            "item_id":iid,"name":f"season_{iid}",
            "category":"plain_representative_candidate",
            "inventory_type":inv,"class_id":kind,"subclass_id":sub,
            "allowed_class_mask":2,"source_kinds":["raid_journal"],
            "item_set_id":0}
            for iid,(inv,kind,sub) in sorted(allowed.items())]
        season={
            "schema":provider.SCHEMA,
            "status":"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
            "no_old_catalog_seed":True,"season_build":BUILD,
            "item_count":len(rows),
            "role_counts":{"plain_representative_candidate":len(rows)},
            "items":rows,"expansion_id":11,
            "not_certified":{"tier_four_set":True,"simc_item_effects":True},
            "new_native_calls":0,"new_api_calls":0}
        with self.assertRaises(builder.SourceRepresentativeBlocked) as missing:
            builder.find_candidate(
                seed_directory=self.folder,tier_candidate=self.tier,
                target_ilevel=335,season_gear_db=season)
        reason,counts=str(missing.exception).split(":finger2|",1)
        self.assertEqual(reason,"V232_COMMON_SLOT_WITHOUT_SIMC_CANDIDATE")
        coverage=json.loads(counts)
        self.assertEqual(coverage["db2_plain_ring_count"],1)
        self.assertEqual(coverage["selected_ring_count"],1)
        self.assertEqual(coverage["simc_exact_id_seen"],1)
        self.assertEqual(coverage["simc_plain_ring_accepted"],1)
        season["internal_source_only_plain_ring_candidates"]=[{
            "item_id":9025,"name":"generic_ring_9025",
            "category":"plain_representative_candidate",
            "inventory_type":11,"class_id":4,"subclass_id":0,
            "allowed_class_mask":2,"item_set_id":0,
            "source_kinds":["raid_journal"],
            "source_evidence":[{"source":"raid_journal"}],
            "source_expansion_id":11,"internal_generic_G_only":True,
            "season_membership_verified":False,"ui_selectable":False}]
        season["internal_source_only_plain_ring_count"]=1
        chosen=builder.find_candidate(
            seed_directory=self.folder,tier_candidate=self.tier,
            target_ilevel=335,season_gear_db=season)
        self.assertEqual(chosen["selected_G_slot_ids"]["finger1"],9012)
        self.assertEqual(chosen["selected_G_slot_ids"]["finger2"],9025)
        self.assertFalse(chosen["environment_ready"])
        self.assertIsNone(chosen["G"])

    def test_warrior_fury_titans_grip_requires_two_real_distinct_2h_items(self):
        self.seed_files(make_fixture(warrior=True),
                        cls="warrior",spec="fury")
        result=self.plan()
        self.assertEqual(result["character"]["weapon_form"],"dual_two_hand")
        self.assertEqual(len(result["selected_G_slot_ids"]),14)
        self.assertEqual(
            {result["selected_G_slot_ids"]["main_hand"],
             result["selected_G_slot_ids"]["off_hand"]},
            {9010,9031})
        self.assertIsNone(result["G"])
        self.assertFalse(result["environment_ready"])

    def test_opt_in_wago_db2_season_candidates_override_unscaled_level_heuristic(self):
        from runner import v167_product_season_gear_adapter as provider
        from runner import v233_source_only_G_probe_profile as compiler
        allowed={
            9020:(5,4,4), 9028:(9,4,4), 9021:(6,4,4),
            9022:(8,4,4), 9023:(2,4,0),9024:(16,4,0),
            9012:(11,4,0),9025:(11,4,0),9010:(17,2,8)}
        rows=[{
            "item_id":iid,"name":f"season_{iid}",
            "category":"plain_representative_candidate",
            "inventory_type":inv,"class_id":kind,"subclass_id":sub,
            "allowed_class_mask":2,
            "source_kinds":["raid_journal"],"item_set_id":0}
            for iid,(inv,kind,sub) in sorted(allowed.items())]
        season={
            "schema":provider.SCHEMA,
            "status":"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
            "no_old_catalog_seed":True,
            "season_build":BUILD,
            "item_count":len(rows),
            "role_counts":{"plain_representative_candidate":len(rows)},
            "items":rows,
            "not_certified":{"tier_four_set":True,"simc_item_effects":True},
            "new_native_calls":0,"new_api_calls":0}
        baseline=self.plan()
        self.assertEqual(baseline["selected_G_slot_ids"]["wrists"],9011)
        preferred=builder.find_candidate(
            seed_directory=self.folder,tier_candidate=self.tier,
            target_ilevel=335,season_gear_db=season)
        self.assertEqual(preferred["selected_G_slot_ids"]["wrists"],9028)
        self.assertEqual(preferred["selected_G_slot_ids"]["main_hand"],9010)
        self.assertEqual(preferred["season_candidate_provider"],
                         "EXPLICIT_SAME_BUILD_WAGO_DB2_V167_CANDIDATES")
        self.assertEqual(preferred["selected_gear_season_source_kinds"]["wrists"],
                         ["raid_journal"])
        self.assertIsNone(preferred["G"])
        self.assertTrue(preferred["generic_G_physical_conditions_verified"])
        self.assertTrue(preferred["generic_G_plain_item_effect_relation_checked"])
        self.assertFalse(preferred["generic_G_current_season_membership_required"])
        # Equivalent exact same-build neck from original v165 plain source,
        # not season-obtainability/UI: only the internal G roster may see it.
        separate=copy.deepcopy(season)
        neck=next(x for x in separate["items"] if x["item_id"]==9023)
        separate["items"]=[x for x in separate["items"]
                           if x["item_id"]!=9023]
        separate["item_count"]=len(separate["items"])
        separate["role_counts"]={
            "plain_representative_candidate":len(separate["items"])}
        separate["expansion_id"]=11
        separate["internal_source_only_plain_neck_candidates"]=[{
            **neck,"source_evidence":[{"source":"raid_journal"}],
            "source_expansion_id":11,
            "internal_generic_G_only":True,
            "ui_selectable":False,"season_membership_verified":False}]
        separate["internal_source_only_plain_neck_count"]=1
        internal=builder.find_candidate(
            seed_directory=self.folder,tier_candidate=self.tier,
            target_ilevel=335,season_gear_db=separate)
        self.assertEqual(internal["selected_G_slot_ids"]["neck"],9023)
        self.assertFalse(internal[
            "selected_ordinary_source_provenance"]["neck"][
                "season_membership_authenticated"])
        self.assertFalse(internal["environment_ready"])
        self.assertIsNone(internal["G"])

        self.assertFalse(preferred["environment_ready"])
        self.assertTrue(preferred["same_season_membership_not_proven"])
        text,receipt=compiler.build(
            source_directory=self.folder,tier_candidate=self.tier,
            representative_candidate=preferred,race="human",
            level=90,season_gear_db=season)
        self.assertIn("wrists=simc_source_9028,id=9028",text)
        self.assertEqual(receipt["native_calls"],0)
        self.assertTrue(receipt["generic_G_physical_conditions_verified"])
        self.assertFalse(receipt["generic_G_current_season_membership_required"])
        with self.assertRaisesRegex(compiler.ProbeBlocked,
                                    "REPLAY_DRIFT"):
            compiler.build(
                source_directory=self.folder,tier_candidate=self.tier,
                representative_candidate=preferred,race="human",level=90)
        # Source classification already excludes ItemXItemEffect-linked
        # special equipment from the ordinary G pool, regardless of season.
        effects=json.loads(json.dumps(season))
        chest=next(x for x in effects["items"] if x["item_id"]==9020)
        chest["category"]="special_effect_gear_candidate"
        effects["role_counts"]={"plain_representative_candidate":len(rows)-1,
                                "special_effect_gear_candidate":1}
        with self.assertRaisesRegex(builder.SourceRepresentativeBlocked,
                                    "V232_ORDINARY_SLOT_WITHOUT_SIMC_CANDIDATE:chest"):
            builder.find_candidate(
                seed_directory=self.folder,tier_candidate=self.tier,
                target_ilevel=335,season_gear_db=effects)
        wrong=dict(season,season_build="12.0.0.11111")
        with self.assertRaisesRegex(
                builder.SourceRepresentativeBlocked,
                "BUILD_OR_PROVENANCE_MISMATCH"):
            builder.find_candidate(
                seed_directory=self.folder,tier_candidate=self.tier,
                target_ilevel=335,season_gear_db=wrong)

    def test_selected_sources_prefer_explicit_db2_season_and_keep_unknowns_pending(self):
        from runner import v167_product_season_gear_adapter as provider
        eligible = {
            9020:(5,4,4),9021:(6,4,4),9022:(8,4,4),
            9023:(2,4,0),9024:(16,4,0),9012:(11,4,0),
            9025:(11,4,0),9010:(17,2,8),
            9011:(9,4,4),9028:(9,4,4)}
        rows=[]
        for iid,(inv,cls,sub) in sorted(eligible.items()):
            if iid==9028:
                evidence=[{"source":"mplus_journal",
                    "season_evidence":"DB2_DISPLAY_SEASON_MATCH",
                    "display_season_id":37,
                    "world_state_expression_id":0,
                    "journal_encounter_id":14,"journal_instance_id":2}]
            elif iid==9011:
                evidence=[{"source":"localbots_delve_pool"}]
            elif iid==9022:
                evidence=[{"source":"mplus_journal",
                    "season_evidence":"UNKNOWN_WORLD_STATE_EXPRESSION",
                    "display_season_id":37,
                    "world_state_expression_id":55,
                    "journal_encounter_id":14,"journal_instance_id":2}]
            else:
                evidence=[{"source":"raid_journal",
                    "season_evidence":"UNKNOWN_UNSCOPED_JOURNAL",
                    "display_season_id":0,
                    "world_state_expression_id":0,
                    "journal_encounter_id":7,"journal_instance_id":1}]
            rows.append({"item_id":iid,"name":f"season_{iid}",
                "category":"plain_representative_candidate",
                "inventory_type":inv,"class_id":cls,"subclass_id":sub,
                "allowed_class_mask":2,"item_set_id":0,
                "source_kinds":[evidence[0]["source"]],
                "source_evidence":evidence})
        season={"schema":provider.SCHEMA,
            "status":"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
            "no_old_catalog_seed":True,"season_build":BUILD,
            "db2_display_season_id":37,
            "item_count":len(rows),
            "role_counts":{"plain_representative_candidate":len(rows)},
            "items":rows,
            "not_certified":{"tier_four_set":True,"simc_item_effects":True},
            "new_native_calls":0,"new_api_calls":0}
        picked=builder.find_candidate(
            seed_directory=self.folder,tier_candidate=self.tier,
            target_ilevel=334,season_gear_db=season)
        self.assertEqual(picked["selected_G_slot_ids"]["wrists"],9028)
        self.assertEqual(picked["selected_non_tier_explicit_db2_match_count"],1)
        self.assertEqual(picked["selected_ordinary_source_provenance"][
            "wrists"]["status"],
            "DB2_DISPLAY_SEASON_EXPLICIT_WSE_ZERO_CANDIDATE")
        self.assertIn("feet",picked[
            "selected_non_tier_season_condition_pending_slots"])
        self.assertEqual(picked["selected_ordinary_source_provenance"][
            "feet"]["status"],"WORLD_STATE_EXPRESSION_PENDING")
        self.assertEqual(picked["selected_ordinary_source_provenance"][
            "chest"]["status"],"RAID_JOURNAL_SEASON_UNSCOPED_OR_UNKNOWN")
        self.assertFalse(picked["selected_ordinary_source_provenance"][
            "wrists"]["season_membership_authenticated"])
        self.assertTrue(picked["tier_active_season_membership_not_authenticated"])
        self.assertTrue(picked["selected_G_source_candidate_not_approved"])
        # Unscoped raid, Localbots and WSE!=0 do not invalidate the
        # ordinary physical G budget if the category/primary is correct.
        self.assertTrue(picked["generic_G_physical_conditions_verified"])
        self.assertFalse(picked["generic_G_current_season_membership_required"])
        self.assertIsNone(picked["G"])
        self.assertFalse(picked["environment_ready"])

    def test_conditional_mplus_worldstate_physical_fallback_no_G(self):
        from runner import v167_product_season_gear_adapter as provider
        from runner import v233_source_only_G_probe_profile as compiler
        eligible={
            9020:(5,4,4),9021:(6,4,4),9011:(9,4,4),
            9023:(2,4,0),9024:(16,4,0),
            9012:(11,4,0),9025:(11,4,0),
            9010:(17,2,8)}
        rows=[{"item_id":iid,"name":f"season_{iid}",
               "category":"plain_representative_candidate",
               "inventory_type":inv,"class_id":cls,"subclass_id":sub,
               "allowed_class_mask":2,"source_kinds":["raid_journal"],
               "item_set_id":0}
              for iid,(inv,cls,sub) in sorted(eligible.items())]
        conditional={"item_id":9022,"name":"pending_foot",
               "category":"plain_representative_candidate",
               "inventory_type":8,"class_id":4,"subclass_id":4,
               "allowed_class_mask":2,"item_set_id":0,
               "provisional_mplus_world_state_only":True,
               "season_membership_verified":False,"ui_selectable":False,
               "source_kinds":["mplus_journal"],
               "source_evidence":[{
                   "source":"mplus_journal",
                   "season_evidence":"UNKNOWN_WORLD_STATE_EXPRESSION",
                   "display_season_id":37,"world_state_expression_id":441,
                   "journal_encounter_id":30,"journal_instance_id":20}]}
        db={"schema":provider.SCHEMA,
            "status":"CURRENT_SEASON_CANDIDATE_SELECTION_ONLY",
            "no_old_catalog_seed":True,"season_build":BUILD,
            "db2_display_season_id":37,"item_count":len(rows),
            "role_counts":{"plain_representative_candidate":len(rows)},
            "items":rows,
            "internal_conditional_mplus_plain_candidates":[conditional],
            "internal_conditional_mplus_plain_count":1,
            "not_certified":{"tier_four_set":True,"simc_item_effects":True},
            "new_native_calls":0,"new_api_calls":0}
        picked=builder.find_candidate(
            seed_directory=self.folder,tier_candidate=self.tier,
            target_ilevel=334,season_gear_db=db)
        self.assertEqual(picked["selected_G_slot_ids"]["feet"],9022)
        self.assertIn("feet",picked[
            "selected_non_tier_season_condition_pending_slots"])
        detail=picked["selected_ordinary_source_provenance"]["feet"]
        self.assertEqual(detail["world_state_expression_ids"],[441])
        self.assertTrue(detail["same_display_season_worldstate_pending"])
        self.assertFalse(detail["G_source_approved"])
        self.assertTrue(picked["generic_G_physical_conditions_verified"])
        self.assertIsNone(picked["G"])
        self.assertFalse(picked["environment_ready"])
        text,receipt=compiler.build(
            source_directory=self.folder,tier_candidate=self.tier,
            representative_candidate=picked,race="human",
            level=90,season_gear_db=db)
        self.assertIn("feet=simc_source_9022,id=9022",text)
        self.assertEqual(receipt["native_calls"],0)

    def test_selected_plain_armor_wrong_primary_blocks_g_not_season(self):
        # Same slot, class, quality and base ilvl are insufficient when a
        # plate chest has NO valid main-stat row for this specialization.
        files=make_fixture()
        raw=files["item_data.inc"]
        before=b'"rep_9020", 9020, 0, 0, 0, 335, 80, 0, 0, 4, 5, 4, 4, 0, 0.0, 0.0, 0.0, &__item_stats_data[0], 1, 0x2'
        after=b'"rep_9020", 9020, 0, 0, 0, 335, 80, 0, 0, 4, 5, 4, 4, 0, 0.0, 0.0, 0.0, 0, 0, 0x2'
        self.assertIn(before,raw)
        files["item_data.inc"]=raw.replace(before,after,1)
        self.seed_files(files)
        with self.assertRaisesRegex(builder.SourceRepresentativeBlocked,
                                    "ORDINARY_PRIMARY_STAT_NOT_COMPATIBLE:chest"):
            self.plan()

    def test_different_target_ilevel_does_not_infer_scaling(self):
        first=self.plan(target=335)
        next=self.plan(target=336)
        self.assertEqual(first["selected_G_slot_ids"],next[
            "selected_G_slot_ids"])
        self.assertNotEqual(first["receipt_sha256"],next["receipt_sha256"])
        self.assertIsNone(next["G"])
        self.assertTrue(next["source_item_level_window"][
            "not_an_ilevel_scaling_rule"])

    def test_selected_intrinsic_sockets_reuse_one_pinned_simc_pass(self):
        src=make_fixture()
        before=item_row(9020,5,4,4).encode()
        after=item_row(9020,5,4,4,sockets=(1,0,4)).encode()
        self.assertIn(before,src["item_data.inc"])
        src["item_data.inc"]=src["item_data.inc"].replace(before,after,1)
        self.seed_files(src)
        picked=self.plan()
        self.assertEqual(picked[
            "selected_intrinsic_socket_colors_by_slot_source_only"]["chest"],
            [1,0,4])
        self.assertEqual(picked[
            "selected_intrinsic_socket_count_by_slot_source_only"]["chest"],2)
        self.assertEqual(picked[
            "selected_intrinsic_socket_total_source_only"],2)
        self.assertTrue(picked[
            "added_socket_bonus_and_game_permission_not_proven"])
        self.assertFalse(picked["environment_ready"])
        self.assertIsNone(picked["J"])

    def test_p3_gw_jewelry_g_identity_not_distorted_by_sockets(self):
        raw=make_fixture()
        for iid,inv in ((9023,2),(9025,11)):
            previous=item_row(iid,inv,4,0,primary=0).encode("utf8")
            replacement=item_row(
                iid,inv,4,0,primary=0,sockets=(1,0,0)).encode("utf8")
            self.assertIn(previous,raw["item_data.inc"])
            raw["item_data.inc"]=raw["item_data.inc"].replace(
                previous,replacement,1)
        self.seed_files(raw)
        plan=self.plan()
        self.assertEqual(plan["selected_common"]["neck"],9023)
        # v271 declares gem slots independently; source rank/ID choose G.
        self.assertEqual(plan["selected_common"]["finger1"],9012)
        self.assertEqual(plan["selected_common"]["finger2"],9025)
        self.assertEqual(plan[
            "selected_common_socket_source_coverage"]["finger1"][
            "selected_intrinsic_count"],0)
        self.assertEqual(plan[
            "selected_common_socket_source_coverage"]["finger2"][
            "selected_intrinsic_count"],1)
        self.assertEqual(plan[
            "selected_common_socket_source_coverage"]["neck"][
            "selected_intrinsic_count"],1)
        self.assertEqual(plan["selected_intrinsic_socket_total_source_only"],2)
        self.assertFalse(plan["environment_ready"])
        self.assertIsNone(plan["G"])

    def test_single_full_pass_reuses_v230_source_reader(self):
        data=(self.folder/"item_data.inc").read_bytes()
        result=item_parser.parse_exact(
            data,build=BUILD,
            candidate_filter=lambda fields:fields[1] in ("9001","9020"),
            candidate_limit=3)
        self.assertEqual({r["item_id"] for r in result["items"]},
                         {9001,9020})
        self.assertEqual(result["selection_mode"],"SOURCE_CANDIDATE_UNAPPROVED")
        with self.assertRaisesRegex(item_parser.ItemMetadataBlocked,
                                    "SOURCE_CANDIDATE_LIMIT_REACHED"):
            item_parser.parse_exact(
                data,build=BUILD,
                candidate_filter=lambda fields:fields[1] in ("9001","9020"),
                candidate_limit=1)

    def test_missing_required_ordinary_fails_not_filled_from_old_db(self):
        self.seed_files(make_fixture(omit=9021))
        with self.assertRaisesRegex(
                builder.SourceRepresentativeBlocked,
                "ORDINARY_SLOT_WITHOUT_SIMC_CANDIDATE:waist"):
            self.plan()

    def test_wrong_weapon_primary_or_subclass_blocks(self):
        self.seed_files(make_fixture(wrong_weapon=True))
        with self.assertRaisesRegex(
                builder.SourceRepresentativeBlocked,
                "WEAPON_FORM_SOURCE_CANDIDATE_MISSING"):
            self.plan()

    def test_mismatched_tier_ilevel_or_quality_fail_closed(self):
        edited=copy.deepcopy(self.tier)
        edited["tier_unscaled_ilevel_by_slot"]["head"]=444
        edited["receipt_sha256"]=seed.digest(seed.canonical(
            {k:v for k,v in edited.items() if k!="receipt_sha256"}
            ).encode())
        with self.assertRaisesRegex(
                builder.SourceRepresentativeBlocked,
                "TIER_PHYSICAL_SOURCE_ROW_CHANGED"):
            builder.find_candidate(seed_directory=self.folder,
                tier_candidate=edited,target_ilevel=335)
        self.seed_files(make_fixture(quality_error=True))
        with self.assertRaisesRegex(
                builder.SourceRepresentativeBlocked,
                "TIER_LEVEL_OR_QUALITY_NOT_SOURCE_BOUND"):
            self.plan()

    def test_corrupted_raw_simc_bytes_rejected_not_cache_fallback(self):
        file=self.folder/"item_data.inc"
        file.write_bytes(file.read_bytes()+b"\n")
        with self.assertRaisesRegex(
                builder.SourceRepresentativeBlocked,
                "ITEM_DATA_SOURCE_BYTES_DRIFT"):
            self.plan()

    def test_no_trinkets_special_gear_or_legacy_storage(self):
        row=self.plan()
        self.assertTrue(set(row["selected_G_slot_ids"]).isdisjoint(
            {"trinket1","trinket2"}))
        self.assertFalse((self.folder/"data").exists())
        self.assertFalse((self.folder/"integration_probes").exists())
        self.assertEqual(row,self.plan())

    def test_target_validity_and_receipt_tamper(self):
        with self.assertRaisesRegex(
                builder.SourceRepresentativeBlocked,
                "TARGET_LEVEL_OR_SEARCH_WINDOW_INVALID"):
            self.plan(target=0)
        invalid=copy.deepcopy(self.tier)
        invalid["set_id"]=555555
        with self.assertRaisesRegex(
                builder.SourceRepresentativeBlocked,
                "UNPROMOTED_V231_SOURCE_TIER_REQUIRED"):
            builder.find_candidate(seed_directory=self.folder,
                tier_candidate=invalid,target_ilevel=335)

    def test_cli_writes_one_source_candidate_without_native(self):
        tier_file=self.folder/"tier_candidate.json"
        tier_file.write_text(json.dumps(self.tier),encoding="utf8")
        out=self.folder/"one_spec.json"
        self.assertEqual(builder.main([
            "--seed-dir",str(self.folder),"--tier-candidate",str(tier_file),
            "--target-ilevel","335","--out",str(out)]),0)
        record=json.loads(out.read_text(encoding="utf8"))
        self.assertEqual(record["native_calls"],0)
        self.assertEqual(record["selected_G_slot_ids"],self.plan()[
            "selected_G_slot_ids"])


if __name__=="__main__":
    unittest.main()
