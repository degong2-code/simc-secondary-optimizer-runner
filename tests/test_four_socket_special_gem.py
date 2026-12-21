"""Source-backed socket layout regression, no Native."""
import pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v271_user_socket_gem_layout as gems
import v113_local_web_api as web
import v216_environment_build_coordinator as coordinator
from unittest.mock import patch
def need(condition,code):
    if not condition: raise ValueError(code)
class SocketLayout(unittest.TestCase):
    def test_physical_layout_and_J(self):
        by_stat={s:{"item_id":100+i,"raw_nominal_points":20+i}
                 for i,s in enumerate(gems.ORDINARY_FOUR_STATS)}
        for total,special,expected in [(4,None,[100,101,102,103]),(4,999,[100,101,102]),(5,999,[100,101,102,103]),(7,999,[100,101,102,103,100,101]),(7,None,[100,101,102,103,100,101,102])]:
            ordinary=gems.ordinary_four_stat_default(observed_by_stat=by_stat,socket_total=total,special_gem_id=special,need=need)
            self.assertEqual(ordinary,expected)
            slots={"neck":3,"finger1":min(total-3,3)}
            if total>6: slots["finger2"]=total-6
            ids=set(ordinary)|({special} if special is not None else set())
            plan=gems.intrinsic_source_plan(intrinsic_socket_counts=slots,special_gem_id=special,
                ordinary_gem_ids=ordinary,source_observed_gem_item_ids=sorted(ids),need=need)
            rows={s:{"options":{}} for s in slots}
            staged,layout=gems.arrange(rows,plan,need)
            values=[int(x) for r in staged.values() for x in r["options"]["gem_id"].split("/")]
            self.assertEqual(len(values),total)
            self.assertEqual(values.count(special),int(special is not None))
            ratings={str(r["item_id"]):r["raw_nominal_points"] for r in by_stat.values() if r["item_id"] in ordinary}
            j=gems.reconcile_observed_J(layout,ratings,need)
            self.assertEqual(j["J_candidate_unadmitted"],sum(ratings[str(i)] for i in expected))
            snapshot={"source_compilation":{"physical_gem_layout_unadmitted":layout},"verified_socket_profile_spec":"mage/fire"}
            self.assertTrue(web._verified_snapshot_gem_layout_matches(snapshot,special_gem_id=special,socket_total=total,representative_spec="mage/fire"))
            self.assertFalse(web._verified_snapshot_gem_layout_matches(snapshot,special_gem_id=special,socket_total=total+1,representative_spec="mage/fire"))
        with self.assertRaises(ValueError):
            gems.ordinary_four_stat_default(observed_by_stat=by_stat,socket_total=3,special_gem_id=999,need=need)
    def test_three_gem_nominal_quality_owner(self):
        build="12.0.0.12345"
        rev="abc1234"
        by_stat={s:{"item_id":100+i,"rating":20+i}
                 for i,s in enumerate(gems.ORDINARY_FOUR_STATS)}
        stored={"game_build":build,"source_sha256":"a"*64,"by_stat":by_stat,
                "observed_quality_rank_by_id":{str(100+i):2 for i in range(4)}}
        preflight={"game_build":build,"simc_revision":rev,"source_catalog_manifest_sha256":"b"*64}
        layout={"socket_total":4,"special_gem_id":999,"ordinary_gem_ids":[100,101,102]}
        ids=[100,101,102,999]
        link={"same_build_gem_item_join_only":True,"special_gem_item_id":999,
              "selected_item_ids":ids,"v221_stage_receipt_sha256":"c"*64,
              "selected_simc_gem_quality_source_unadmitted":{
                  "quality_source_authenticated":True,"game_build":build,"simc_revision":rev,
                  "v230_stage_receipt_sha256":"d"*64,"selected_item_ids":ids,
                  "selected_item_quality_unadmitted":[{"item_id":i,"crafting_quality":2} for i in ids]},
              "gem_policy_A_source_and_quality_unadmitted":{
                  "schema":"v216_selected_gem_quality_policy_A_preview_v1","game_build":build,
                  "simc_revision":rev,"quality_source_groups_unadmitted":[]}}
        j={"rating_origin":"SEASON_NOMINAL_PER_ITEM_TOTAL_SOURCE",
           "nominal_source_sha256":"a"*64,"nominal_source_game_build":build,
           "J_candidate_unadmitted":63,"physical_gem_item_ids":[100,101,102],
           "status":"PHYSICAL_GEM_J_ARITHMETIC_UNADMITTED",
           "J_accounting_policy":"SUM_SELECTED_ORDINARY_GEM_RATINGS","special_gem_count_in_J":0,
           "source_v221_stage_receipt_sha256":"c"*64}
        with patch.object(gems,"load_packaged_season_nominal_source",return_value=stored):
            numeric=coordinator._fresh_source_owner_packaged_nominal_J(preflight=preflight,layout=layout,link=link,j=j)
        self.assertEqual(numeric["rating"],63)
        self.assertEqual(numeric["observed_quality_rank_by_id"],{"100":2,"101":2,"102":2})
        quality=coordinator._fresh_source_owner_observed_J_F_quality(
            preflight={**preflight,"selected_v221_gem_item_relation_unadmitted":link},
            compilation={},owner_numeric={"J":numeric})
        self.assertTrue(quality["J"]["selected_nominal_quality_matches_v230"])

    def test_default_html(self):
        html=(ROOT/"runner/webui/index.html").read_text()
        self.assertIn('id="season-target-socket-count" type="number" min="4" max="64" step="1" value="7"',html)
