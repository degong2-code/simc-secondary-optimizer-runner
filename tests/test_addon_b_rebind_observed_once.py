"""Pure historical evidence remap contract, no network or Native."""
import copy,sys,pathlib,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runner"),str(ROOT/"addons"),str(ROOT/"integration_probes")]
from addon_b_rebind_observed_once import rebind,live_rows,OLD,NEW,OLD_BUILD,NEW_BUILD
from test_ssfindout_addon_b_web import evidence_fixture

def raw(build,record=b"  { 1 },"):
    return b"// Player trait definitions, wow build "+build.encode()+b"\nstatic constexpr std::array<trait_data_t, 1> __trait_data_data { {\n"+record+b"\n} };\n"

class Rebind(unittest.TestCase):
    def setUp(self):
        self.doc=evidence_fixture({"installed_season_game_build":OLD_BUILD,"revision":OLD})
    def test_mapping_only_source_and_hold_unchanged(self):
        before=copy.deepcopy(self.doc)
        result,proof=rebind(self.doc,raw(OLD_BUILD),raw(NEW_BUILD))
        self.assertEqual(self.doc,before)
        self.assertEqual(result["source"],before["source"])
        self.assertEqual(result["mapped_game_build"],NEW_BUILD)
        self.assertEqual(result["source_revision"],NEW)
        self.assertEqual(result["builds"][2]["hold"],"HELD")
        self.assertFalse(proof["observed_game_build_verified"])
    def test_changed_record_or_scope_rejected(self):
        with self.assertRaisesRegex(ValueError,"REBIND_LIVE_RECORDS_DIFFER"):
            rebind(self.doc,raw(OLD_BUILD),raw(NEW_BUILD,b"  { 2 },"))
        self.doc["source_revision"]="b"*40
        with self.assertRaisesRegex(ValueError,"REBIND_OLD_SCOPE"):
            rebind(self.doc,raw(OLD_BUILD),raw(NEW_BUILD))
    def test_truncated_live_table_rejected(self):
        with self.assertRaisesRegex(ValueError,"REBIND_ARRAY_LENGTH"):
            live_rows(raw(OLD_BUILD).replace(b"} };",b"broken"),OLD_BUILD)
if __name__=="__main__":unittest.main()
