"""Bounded research projection contract; no HTTP or Native."""
import pathlib
import sys
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runner"),str(ROOT/"integration_probes")]
import addon_b_talent_sample_analysis as a
import addon_b_wcl_shape_once as shape

def row(name,code,ids,*,spec="Fire"):
    return {"class":"Mage","spec":spec,"report":{"code":code,"fightID":1},
        "name":name,"server":{"id":1},"talents":[
            {"talentID":t,"points":p} for t,p in ids]}

class ResearchSample(unittest.TestCase):
    def test_exact_group_dedup_conflicts_rejections_and_no_names(self):
        x=row("PRIVATE_NAME_1","PRIVATE_REPORT_1",[(20,2),(10,1)])
        y=row("PRIVATE_NAME_2","PRIVATE_REPORT_2",[(10,1),(20,2)])
        conflict=row("PRIVATE_NAME_3","PRIVATE_REPORT_3",[(10,1)])
        z=row("PRIVATE_NAME_3","PRIVATE_REPORT_3",[(10,2)])
        invalid=row("PRIVATE_NAME_4","PRIVATE_REPORT_4",[(10,1),(10,1)])
        unrelated=row("PRIVATE_NAME_5","PRIVATE_REPORT_5",[(10,1)],spec="Frost")
        doc=a.summarize({"rankings":[x,x,y,conflict,z,invalid,unrelated],
                         "count":100,"page":1,"hasMorePages":True},
            traits=[{"entry":10,"node":1,"definition":100,"spell":1000,
                     "class":8,"tree":1,"max_rank":1},
                    {"entry":20,"node":2,"definition":200,"spell":2000,
                     "class":8,"tree":2,"max_rank":2}])
        self.assertEqual(doc["valid_unique_rank_observations"],2)
        self.assertEqual(doc["conflicting_proxy_identities"],1)
        self.assertEqual(doc["exact_raw_build_count"],1)
        self.assertEqual(doc["exact_raw_builds"][0]["count"],2)
        self.assertEqual(doc["exact_raw_builds"][0]["percent_of_valid_sample"],100)
        self.assertEqual(doc["rejected_rows"],{"TALENT_ID_REPEATED":1,"CLASS_SPEC_MISMATCH":1})
        self.assertEqual(doc["simc_namespace_observation"]["namespaces"]["entry"]["unique"],2)
        self.assertEqual(doc["simc_namespace_observation"]["namespaces"]["spell"]["unmatched"],2)
        self.assertFalse(doc["population_usage_estimated"])
        self.assertNotIn("PRIVATE_",str(doc))
    def test_pinned_trait_field_positions_and_shape_redaction(self):
        raw=("// Player trait definitions, wow build "+a.BUILD+"\n"
            "static constexpr std::array<trait_data_t, 1> __trait_data_data { {\n"
            '  { 2, 8, 111, 222, 2, 0, 333, 444, 0, 0, 1, 2, 100, "Test",'
            " { 0, 0, 0, 0 }, { 0, 0, 0, 0 }, 0, 0 },\n} };\n").encode()
        self.assertEqual(a.parse_traits(raw),[{"tree":2,"class":8,"entry":111,
            "node":222,"max_rank":2,"definition":333,"spell":444}])
        self.assertNotIn("PRIVATE_",str(shape.shape({"PRIVATE_KEY":"PRIVATE_VALUE"})))
if __name__=="__main__":unittest.main()
