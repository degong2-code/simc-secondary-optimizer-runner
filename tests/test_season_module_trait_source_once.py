"""Focused pure relationship observation regressions; no HTTP or Native."""
import unittest
import hashlib
import pathlib
import tempfile
from integration_probes import season_module_trait_source_once as probe


def fixture():
    tables = {name: [] for name in probe.COLUMNS}
    def add(name, **row):
        tables[name].append({k: str(v) for k,v in row.items()})
    for i,tree,kind in ((10,700,2),(11,700,0),(12,700,0),(90,800,2)):
        add("TraitNode", ID=i, TraitTreeID=tree, Type=kind, PosX=0, PosY=1, Flags=0)
    for i,n,e in ((1,10,101),(2,10,102),(3,11,103),(4,12,104),(5,90,105)):
        add("TraitNodeXTraitNodeEntry", ID=i, TraitNodeID=n, TraitNodeEntryID=e, Index=0)
        add("TraitNodeEntry", ID=e, TraitDefinitionID=e+1000, MaxRanks=1, NodeEntryType=0)
        add("TraitDefinition", ID=e+1000, SpellID=e+2000)
    for i in (700,800):
        add("TraitTree", ID=i, TraitSystemID=4, PlayerConditionID=0)
    add("TraitEdge", ID=1, LeftTraitNodeID=10, RightTraitNodeID=11, Type=3)
    add("TraitEdge", ID=2, LeftTraitNodeID=11, RightTraitNodeID=90, Type=99)
    add("TraitNodeGroup", ID=50, TraitTreeID=700, Flags=1)
    add("TraitNodeGroupXTraitNode", ID=1, TraitNodeGroupID=50, TraitNodeID=12)
    add("TraitCond", ID=70, TraitTreeID=700, CondType=2, TraitCurrencyID=8, SpentAmountRequired=2)
    add("TraitNodeEntryXTraitCond", ID=1, TraitNodeEntryID=103, TraitCondID=70)
    add("TraitNodeGroupXTraitCond", ID=1, TraitNodeGroupID=50, TraitCondID=71)
    add("TraitTreeXTraitCurrency", ID=1, TraitTreeID=700, TraitCurrencyID=8)
    add("TraitNodeXTraitCost", ID=1, TraitNodeID=10, TraitCostID=80)
    add("TraitCost", ID=80, TraitCurrencyID=9, Amount=1)
    for i in (8,9):
        add("TraitCurrency", ID=i, Type=2, SourcedMax=10)
    add("TraitCurrencySource", ID=1, TraitCurrencyID=9, Amount=1)
    return tables


class TestTraitSourceObservation(unittest.TestCase):
    def test_anchor_joins_keep_distinct_nodes_and_unresolved_conditions(self):
        tables = fixture()
        attempts = []
        def read(name):
            self.assertNotIn(name, attempts)
            attempts.append(name)
            return iter(tables[name])
        result = probe.collect_graph(read, {101,103})
        self.assertEqual(result["tree_ids"], [700])
        self.assertEqual(result["anchor_node_ids"], [10,11])
        self.assertEqual(result["row_counts"]["TraitNode"], 3)
        self.assertEqual(result["row_counts"]["TraitNodeEntry"], 4)
        self.assertEqual(result["row_counts"]["TraitEdge"], 2)
        self.assertEqual(result["rows"]["TraitEdge"][1]["Type"], "99")
        self.assertEqual(result["unresolved_reference_ids"]["TraitCond"], [71])
        self.assertEqual(probe.ids(result["rows"]["TraitCurrency"]), {8,9})
        self.assertFalse(result["gameplay_legality_verified"])
        self.assertFalse(result["module_admitted"])

    def test_missing_anchor_stops_before_other_tables(self):
        attempts = []
        def read(name):
            attempts.append(name)
            return iter([])
        with self.assertRaisesRegex(ValueError, "ANCHOR_LINK_MISSING"):
            probe.collect_graph(read, {900})
        self.assertEqual(attempts, ["TraitNodeXTraitNodeEntry"])

    def test_exact_header_and_duplicate_id(self):
        raw=b"ID,TraitTreeID,Type,PosX,PosY,Flags\n1,2,0,5,6,0\n1,2,0,5,6,0\n"
        self.assertTrue(probe.header_ok(raw, "TraitNode"))
        with self.assertRaisesRegex(ValueError, "DUPLICATE_ID"):
            list(probe.parse(raw, "TraitNode"))
        self.assertFalse(probe.header_ok(b"ID,ID,Type\n", "TraitNode"))

    def test_actual_wago_header_alias_and_prior_response_reuse(self):
        table = "TraitNodeXTraitNodeEntry"
        raw = b"ID,TraitNodeID,TraitNodeEntryID,_Index\n1,2,3,0\n"
        self.assertTrue(probe.header_ok(raw, table))
        self.assertFalse(probe.header_ok(b"ID,TraitNodeID,TraitNodeEntryID,Index,_Index\n", table))
        self.assertEqual(list(probe.parse(raw, table))[0]["_Index"], "0")
        build = "1.2.3.4"
        url = "https://wago.tools/db2/example"
        prior = {"game_build":build,"unverified_response":{"table":table,
                 "source_url":url,"content_type":"text/csv","bytes":len(raw),
                 "sha256":hashlib.sha256(raw).hexdigest()}}
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            (root/"unverified").mkdir()
            path=root/"unverified"/(table+".response")
            path.write_bytes(raw)
            self.assertEqual(probe.reuse_prior_response(root,prior,table,build,url),raw)
            with self.assertRaisesRegex(ValueError,"SCOPE_MISMATCH"):
                probe.reuse_prior_response(root,prior,table,"1.2.3.5",url)
            path.write_bytes(raw+b" ")
            with self.assertRaisesRegex(ValueError,"HASH_MISMATCH"):
                probe.reuse_prior_response(root,prior,table,build,url)

    def test_observed_grammar_not_general_option_permission(self):
        doc={"variants":[{"assignments":{"arbitrary_trait_option":"101:1/103:2"}},
                         {"assignments":{"arbitrary_trait_option":"102:1/101:1"}}]}
        self.assertEqual(probe.anchors_from_variants(doc,"arbitrary_trait_option"), {101,102,103})
        doc["variants"][0]["assignments"]["arbitrary_trait_option"]="101:1/unknown"
        with self.assertRaisesRegex(ValueError,"UNSUPPORTED_OBSERVED_GRAMMAR"):
            probe.anchors_from_variants(doc,"arbitrary_trait_option")


if __name__ == "__main__":
    unittest.main()
