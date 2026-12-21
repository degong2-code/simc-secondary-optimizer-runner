"""Source-backed socket layout regression, no Native."""
import pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v271_user_socket_gem_layout as gems
import v113_local_web_api as web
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
    def test_default_html(self):
        html=(ROOT/"runner/webui/index.html").read_text()
        self.assertIn('id="season-target-socket-count" type="number" min="4" max="64" step="1" value="7"',html)
