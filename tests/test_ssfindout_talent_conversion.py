"""Bounded local converter cache and identity tests; fake init only here."""
import pathlib, sqlite3, sys, tempfile, unittest
from contextlib import closing
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import ssfindout_talent_conversion as a

BUILD="12.1.7.71401"
REV="a"*40
def raw_source():
    rows=[]
    for tree,entry,node,hero,kind in ((1,1,1,0,0),(2,2,2,0,0),(3,3,3,39,0),(4,4,4,39,3),
                                      (2,5,5,0,0),(3,6,6,41,0),(4,7,4,41,3)):
        rows.append('  { '+', '.join(map(str,(tree,8,entry,node,1,0,entry,0 if tree==4 else 100+entry,0,0,1,1,0)))+
                    ', "test", { 63, 0, 0, 0 }, { 0, 0, 0, 0 }, '+str(hero)+', '+str(kind)+' },')
    return ("// Player trait definitions, wow build "+BUILD+"\n"+
            "static constexpr std::array<trait_data_t, 7> __trait_data_data { {\n"+
            "\n".join(rows)+"\n} };\n").encode()
PAIRS=[[1,1],[2,1],[3,1],[4,1]]
ALT=[[1,1],[3,1],[4,1],[5,1]]
def fake_init(exe,out,p,index,receipt,*,code=None,actor=None):
    receipt["profile_init_attempts"]+=1
    code=code or ("ABC" if 2 in p["observed"] else "DEF")
    return code,dict(talents=code,effective_pairs=sorted(p["observed"].items()),
                     hero=p["hero"],native_hash_regenerated=receipt["profile_init_attempts"]%2==0)

class Cache(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)
        self.exe=self.root/"simc.exe";self.exe.write_bytes(b"test")
        self.raw=raw_source()
        self.kw=dict(executable=self.exe,revision=REV,game_build=BUILD,
                     binary_sha256=a.file_sha(self.exe),trait_raw=self.raw,
                     trait_git_blob=a.git_blob(self.raw),cache_path=self.root/"cache.sqlite3")
    def make(self,**changes):
        return a.Converter(**{**self.kw,**changes})
    def test_persistent_exact_cache_and_identity(self):
        with patch.object(a.Converter,"_smoke"),patch.object(a,"run_init",side_effect=fake_init) as init:
            c=self.make()
            x=c.convert("mage","fire",PAIRS)
            self.assertEqual(c.counters["profile_init_attempts"],2)
            y=self.make().convert("mage","fire",PAIRS[::-1]+[[5,0]])
            self.assertEqual(x,y)
            self.assertEqual(init.call_count,2)
            z=c.convert("mage","fire",ALT)
            self.assertNotEqual(x["key"],z["key"])
            self.assertEqual(init.call_count,4)
            self.assertEqual(len(c.indexes),1)
            d=self.make(revision="b"*40)
            self.assertNotEqual(d.convert("mage","fire",PAIRS)["key"],x["key"])
            self.assertEqual(init.call_count,6)
    def test_failed_replay_never_commits(self):
        with patch.object(a.Converter,"_smoke"),patch.object(a,"run_init") as init:
            c=self.make()
            init.side_effect=[("ABC",dict(effective_pairs=PAIRS,hero=39)),ValueError("SIMC_FAILURE")]
            with self.assertRaisesRegex(ValueError,"SIMC_FAILURE"):c.convert("mage","fire",PAIRS)
            with closing(sqlite3.connect(c.cache)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM conversions").fetchone()[0],0)
            init.side_effect=fake_init
            self.assertEqual(c.convert("mage","fire",PAIRS)["status"],"PASS")
    def test_source_binary_and_spec_reject(self):
        with self.assertRaisesRegex(ValueError,"TRAIT_SOURCE_SHA_MISMATCH"):self.make(trait_raw=self.raw+b"x")
        with self.assertRaisesRegex(ValueError,"TRAIT_SOURCE_BUILD_MISMATCH"):self.make(game_build="12.1.7.99999")
        with self.assertRaisesRegex(ValueError,"SIMC_BINARY_CHANGED"):self.make(binary_sha256="f"*64)
        c=self.make()
        with self.assertRaisesRegex(ValueError,"DPS_SPEC_UNSUPPORTED"):c.convert("evoker","augmentation",PAIRS)
        with self.assertRaisesRegex(ValueError,"OBSERVED_PAIR_INVALID"):c.convert("mage","fire",PAIRS+[[1,0]])
        self.exe.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"SIMC_BINARY_CHANGED"):c.convert("mage","fire",PAIRS)
    def test_corrupt_cache_not_silent_hit(self):
        with patch.object(a.Converter,"_smoke"),patch.object(a,"run_init",side_effect=fake_init):
            c=self.make();c.convert("mage","fire",PAIRS)
        with closing(sqlite3.connect(c.cache)) as db:
            db.execute("UPDATE conversions SET result='{}'")
            db.commit()
        with self.assertRaisesRegex(ValueError,"CONVERSION_CACHE_CORRUPT"):c.convert("mage","fire",PAIRS)
    def test_original_cli_error_retained(self):
        folder=self.root/"failed"
        folder.mkdir()
        (folder/"stderr.log").write_bytes(b"Actual SimC error")
        err=a.InitError("SIMC_PROFILE_INIT_EXIT_1",folder)
        self.assertEqual(err.output["stderr.log"],b"Actual SimC error")
        self.assertIn("Actual SimC error",str(err))
        self.assertFalse(err.truncated["stderr.log"])
    def test_dps26_mapping(self):
        # Existing product owns the supported spec registry.
        import v106_user_session_controller as v106
        self.assertEqual(set(a.ACTORS),set(v106.SUPPORTED))
if __name__=="__main__":unittest.main()
