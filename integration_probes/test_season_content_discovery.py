import unittest
from season_content_discovery import addon_trait_systems, discover


class DiscoveryTests(unittest.TestCase):
    def test_registry_discovery_without_content_specific_names(self):
        registry = addon_trait_systems('''local TRAIT_SYSTEMS = {
  { name = 'future_tree', systemID = 81 }, -- new expansion
  { name = "another_tree", systemID = 82 },
}
''')
        report = discover({"profile": "mage=x\nfuture_tree=123:2/456:1\n"},
                          owned_keys={"mage"}, trait_systems=registry)
        candidates = {r["key"]: r for r in report["candidates"]}
        self.assertEqual(candidates["future_tree"]["system_id"], 81)
        self.assertEqual(candidates["future_tree"]["observations"][0]
                         ["observed_value"], "123:2/456:1")
        self.assertEqual(candidates["another_tree"]["observations"], [])

    def test_unknown_is_not_content_or_admission(self):
        r = discover({"p": "# hidden=1\nactions.foo+=/spell\n"
                           "threads=2\nfile_option=/private/path\n"},
                     owned_keys={"threads"}, excluded_prefixes=("actions.",))
        self.assertEqual(len(r["candidates"]), 1)
        row = r["candidates"][0]
        self.assertEqual(row["key"], "file_option")
        self.assertEqual(row["classification"], "UNCLASSIFIED")
        self.assertNotIn("observed_value", row["observations"][0])

    def test_repeated_and_append_not_collapsed(self):
        r = discover({"p": "future=1\nfuture+=2\nfuture=3\ninclude.simc\n"},
                     owned_keys=set(), trait_systems={"future": 81})
        rows = r["candidates"][0]["observations"]
        self.assertEqual([x["operator"] for x in rows], ["=", "+=", "="])
        self.assertEqual([x["observed_value"] for x in rows], ["1", "2", "3"])
        self.assertEqual(r["unparsed_lines"], {"p": 1})

    def test_ownership_wins_over_discovery(self):
        r = discover({"p": "known=1\n"}, owned_keys={"known"},
                     trait_systems={"known": 81})
        self.assertEqual(r["candidates"], [])

    def test_registry_drift_does_not_silently_admit_partial_data(self):
        for source in ("", "local TRAIT_SYSTEMS = {\n",
                       "local TRAIT_SYSTEMS = {\n { name = 'a', systemID = 1 },\n"
                       " { unknown = true },\n}",
                       "local TRAIT_SYSTEMS = {\n { name = 'a', systemID = 1 },\n"
                       " { name = 'b', systemID = 1 },\n}"):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    addon_trait_systems(source)

    def test_actual_observed_format_without_content_specific_engine(self):
        registry = addon_trait_systems("local TRAIT_SYSTEMS = {\n"
                     "  { name = 'omnium_talents', systemID = 48 }, -- 12.0.7 player power\n}\n")
        row = discover({"upstream": "omnium_talents=136822:1/136816:1/136817:1/136818:1/141201:1\n"},
                       owned_keys=set(), trait_systems=registry)["candidates"][0]
        self.assertEqual(row["classification"], "TRAIT_SYSTEM_CANDIDATE")
        self.assertEqual(row["system_id"], 48)

    def test_missing_registry_does_not_block_profile_discovery(self):
        row = discover({"p": "future=1\n"}, owned_keys=set())["candidates"][0]
        self.assertEqual(row["classification"], "UNCLASSIFIED")


if __name__ == "__main__":
    unittest.main()
