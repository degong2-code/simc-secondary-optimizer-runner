import unittest
from season_trait_catalog import parse_generated, project_nodes, inspect_selection


def row(entry, node, row, col, *, tree=6, rank=1, kind=2, index=100):
    return (f'  {{ {tree}, 0, {entry}, {node}, {rank}, 0, 1, 2, 0, 0, '
            f'{row}, {col}, {index}, "Rune {entry}", {{ 0, 0, 0, 0 }}, '
            f'{{ 0, 0, 0, 0 }}, 0, {kind} }},')


def table(rows, build="1.2.3.4"):
    return (f'// Player trait definitions, wow build {build}\n'
            f'static constexpr std::array<trait_data_t, {len(rows)}> __trait_data_data {{ {{\n'
            + '\n'.join(rows) + '\n} };\n')


class TraitCatalogTests(unittest.TestCase):
    def setUp(self):
        self.source = table([row(11, 21, 4, 1), row(12, 21, 4, 1, index=200),
                             row(13, 22, 4, 2, kind=0), row(14, 23, 5, 1, rank=3),
                             row(15, 24, 6, 1), row(16, 25, 1, 1, tree=1)])
        self.parsed = parse_generated(self.source, expected_build="1.2.3.4", tree_index=6)
        self.catalog = project_nodes(self.parsed, node_ids=[21, 22, 23])

    def test_tree_category_is_not_system_scope(self):
        self.assertEqual(self.parsed["table_count"], 6)
        self.assertEqual(len(self.parsed["entries"]), 5)
        self.assertEqual([n["node_id"] for n in self.catalog["nodes"]], [21, 22, 23])
        self.assertEqual(self.catalog["status"], "STRUCTURAL_CANDIDATE_ONLY")

    def test_same_row_distinct_nodes_and_partial_selection(self):
        r = inspect_selection(self.catalog, "11:1/13:1/14:3")
        self.assertEqual([x["node_id"] for x in r["selection"]], [21, 22, 23])
        self.assertEqual(r["status"], "STRUCTURE_MATCH_ONLY")
        self.assertEqual(len(inspect_selection(self.catalog, "12:1")["selection"]), 1)

    def test_duplicate_node_rank_or_unknown(self):
        for value in ("11:1/12:1", "11:1/11:1", "14:4", "15:1", "16:1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                inspect_selection(self.catalog, value)

    def test_strict_input(self):
        for value in ("", "11:0", "11:01", "11:1\nthreads=2", "11:1/", "Rune:1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                inspect_selection(self.catalog, value)

    def test_scope_and_ambiguous_node(self):
        for ids in ([], [999], [True]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                project_nodes(self.parsed, node_ids=ids)
        for entries in ([row(11, 21, 1, 1), row(11, 21, 1, 1)],
                        [row(11, 21, 1, 1), row(12, 21, 1, 2)]):
            p = parse_generated(table(entries), expected_build="1.2.3.4", tree_index=6)
            with self.assertRaises(ValueError):
                project_nodes(p, node_ids=[21])

    def test_build_and_schema_drift(self):
        for source in (self.source.replace("1.2.3.4", "1.2.3.5"),
                       self.source.replace("trait_data_t, 6", "trait_data_t, 7"),
                       self.source.replace('"Rune 11"', 'bad_name'),
                       self.source.replace("__trait_data_data", "different")):
            with self.subTest(source=source), self.assertRaises(ValueError):
                parse_generated(source, expected_build="1.2.3.4", tree_index=6)

    def test_unresolved_node_type(self):
        p = parse_generated(table([row(11, 21, 1, 1, kind=3)]),
                            expected_build="1.2.3.4", tree_index=6)
        with self.assertRaises(ValueError):
            inspect_selection(project_nodes(p, node_ids=[21]), "11:1")


if __name__ == "__main__":
    unittest.main()
