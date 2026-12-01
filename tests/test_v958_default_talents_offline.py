"""Revision-default talent acquisition, caching and actual API plan input.
Synthetic upstream HTTP boundaries only; no SimC Native or live network.
"""
import base64
import io
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v958_simc_default_talents as talents
import v113_local_web_api as api
import v106_user_session_controller as sessions

A="a"*40
B="b"*40
TREE="c"*40
OLD="A"*32
NEW="B"*32

class Response(io.BytesIO):
    status=200

class Fixture:
    def __init__(self):
        self.calls=[]
        self.files={}
        self.profile("MID1","warlock","destruction",OLD)
        self.profile("MID2","warlock","destruction",NEW)
        self.add("generators/MID2/MID2_Generate_Druid.simc",
          '# druid="MID2_Druid_Balance"\n# spec=balance\n# talents='+NEW+
          '\n# save=MID2_Druid_Balance.simc\n')
        for family in ("MID1","MID2"):
            self.add(family+"_Raid.simc","default_actions=1\n")
    def add(self,path,text):
        raw=text.encode("utf8")
        self.files[path]=raw
    def profile(self,family,cls,spec,code):
        p,_=talents.names(family,(cls,spec))
        self.add(p,cls+'="example"\nspec='+spec+'\ntalents='+code+
                 '\nrace=other\ntrinket1=never_import\n')
    def __call__(self,request,timeout):
        url=request.full_url
        self.calls.append(url)
        if url.endswith("/commits/"+A[:8]):
            doc={"sha":A}
        elif url.endswith("/git/trees/"+A) or url.endswith("/git/trees/"+B):
            doc={"tree":[{"path":"profiles","type":"tree","sha":TREE}],"truncated":False}
        elif url.endswith("/git/trees/"+TREE+"?recursive=1"):
            doc={"tree":[{"path":path,"type":"blob","sha":talents.source.git_blob(raw),
                         "size":len(raw)} for path,raw in self.files.items()],"truncated":False}
        else:
            matches=[raw for raw in self.files.values()
                     if url.endswith("/git/blobs/"+talents.source.git_blob(raw))]
            if not matches:raise AssertionError("UNEXPECTED_HTTP "+url)
            raw=matches[0]
            doc={"sha":talents.source.git_blob(raw),"size":len(raw),
                 "encoding":"base64","content":base64.b64encode(raw).decode("ascii")}
        return Response(json.dumps(doc).encode())

class DefaultTalentsOffline(unittest.TestCase):
    def test_same_revision_restart_short_hint_and_new_revision(self):
        f=Fixture()
        with tempfile.TemporaryDirectory() as td:
            c=talents.DefaultTalentCache(td,transport=f)
            self.assertEqual(c.resolve(A[:8],("warlock","destruction")),NEW)
            self.assertEqual(len(f.calls),4) # commit + two tree + one blob
            c=talents.DefaultTalentCache(td,transport=f)
            self.assertEqual(c.resolve(A,("warlock","destruction")),NEW)
            self.assertEqual(c.resolve(A[:8],("warlock","destruction")),NEW)
            self.assertEqual(len(f.calls),4)
            self.assertEqual(c.resolve(A,("druid","balance")),NEW)
            self.assertEqual(len(f.calls),5) # shared index, one new blob
            doc=json.loads((pathlib.Path(td)/(A+".json")).read_text("utf8"))
            self.assertEqual(doc["entries"]["druid/balance"]["source_kind"],
                             "COMMENTED_GENERATOR_EXAMPLE")
            f.profile("MID2","warlock","destruction",OLD)
            self.assertEqual(c.resolve(B,("warlock","destruction")),OLD)
            self.assertEqual(len(f.calls),8)
            self.assertEqual(c.resolve(A,("warlock","destruction")),NEW)
            self.assertEqual(len(f.calls),8)

    def test_full_cache_does_not_guess_unresolved_short_hint(self):
        f=Fixture()
        with tempfile.TemporaryDirectory() as td:
            c=talents.DefaultTalentCache(td,transport=f)
            self.assertEqual(c.resolve(A,("warlock","destruction")),NEW)
            self.assertEqual(len(f.calls),3)
            self.assertEqual(c.resolve(A[:8],("warlock","destruction")),NEW)
            self.assertEqual(len(f.calls),4)
            self.assertEqual(c.resolve(A[:8],("warlock","destruction")),NEW)
            self.assertEqual(len(f.calls),4)

    def test_missing_or_mismatched_source_never_uses_old_code(self):
        f=Fixture()
        with tempfile.TemporaryDirectory() as td:
            c=talents.DefaultTalentCache(td,transport=f)
            c.resolve(A,("warlock","destruction"))
            del f.files["MID2/MID2_Warlock_Destruction.simc"]
            with self.assertRaises(talents.TalentSourceUnavailable):
                c.resolve(B,("warlock","destruction"))
            self.assertEqual(c.resolve(A,("warlock","destruction")),NEW)
        for text in ('mage="x"\nspec=destruction\ntalents='+NEW,
                     'warlock="x"\nspec=destruction\ntalents='+NEW+'\ntalents='+OLD):
            with self.assertRaises(talents.TalentSourceUnavailable):
                talents.extract(text.encode(),("warlock","destruction"))

    def test_all_supported_specs_have_distinct_canonical_paths(self):
        keys=sessions.SUPPORTED
        self.assertEqual(len(keys),26)
        names=[talents.names("NEXT1",key)[0] for key in keys]
        self.assertEqual(len(set(names)),26)
        self.assertIn("NEXT1/NEXT1_Hunter_Beast_Mastery.simc",names)

    def test_effective_input_binds_revision_and_preserves_explicit_and_legacy(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            binary=root/"simc.exe";binary.write_bytes(b"fixture not executable")
            jobs=api.LocalJobs(root/"runs")
            f=Fixture()
            jobs.default_talents=talents.DefaultTalentCache(root/"talents",transport=f)
            controls=sessions.standard_controls(("warlock","destruction"))
            controls["talents"]=""
            controls["race"]="dwarf"
            p=api.UserRequest(controls=controls,binary=str(binary),revision=A,
                current_season_product=True,installed_manifest_sha256="f"*64,
                installed_season_game_build="12.1.5.70961")
            user,effective=jobs._effective_user(p)
            self.assertEqual(user["character"]["talents"],NEW)
            self.assertEqual(user["character"]["race"],"dwarf")
            self.assertEqual(user["trinkets"][0]["item_id"],controls["trinket_ids"][0])
            self.assertEqual(effective.controls["talents"],NEW)
            self.assertEqual(p.controls["talents"],"")
            n=len(f.calls)
            user,_=jobs._effective_user(effective)
            self.assertEqual(user["character"]["talents"],NEW)
            self.assertEqual(len(f.calls),n)
            custom=p.model_copy(update={"revision":B,"controls":{**controls,"talents":OLD}})
            self.assertEqual(jobs._effective_user(custom)[0]["character"]["talents"],OLD)
            legacy=p.model_copy(update={"current_season_product":False,
                "installed_manifest_sha256":None})
            self.assertEqual(jobs._effective_user(legacy)[0]["character"]["talents"],
                             sessions.source_defaults(("warlock","destruction"))["talents"])
            self.assertEqual(len(f.calls),n)

    def test_prepare_passes_resolved_code_to_plan_without_second_resolution(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            exe=root/"simc.exe";exe.write_bytes(b"fixture")
            jobs=api.LocalJobs(root/"runs")
            controls=sessions.standard_controls(("warlock","destruction"))
            controls.update(talents="",race="dwarf")
            p=api.UserRequest(controls=controls,binary=str(exe),revision=A,
                current_season_product=True,installed_manifest_sha256="f"*64,
                installed_season_game_build="12.1.5.70961")
            with mock.patch.object(jobs.default_talents,"resolve",return_value=NEW) as resolve, mock.patch.object(jobs,"plan",return_value={"session_id":"a"*20}) as plan, mock.patch.object(jobs,"folder",return_value=root):
                jobs.prepare_with_internal_special_L(p)
                self.assertEqual(plan.call_args.args[0].controls["talents"],NEW)
                resolve.assert_called_once_with(A,("warlock","destruction"))

    def test_unavailable_default_stops_before_plan_and_native(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            exe=root/"simc.exe";exe.write_bytes(b"fixture")
            jobs=api.LocalJobs(root/"runs")
            controls=sessions.standard_controls(("warlock","destruction"))
            controls.update(talents="",race="dwarf")
            p=api.UserRequest(controls=controls,binary=str(exe),revision=B,
                current_season_product=True,installed_manifest_sha256="f"*64,
                installed_season_game_build="12.1.5.70961")
            with mock.patch.object(jobs.default_talents,"resolve",side_effect=talents.TalentSourceUnavailable("missing")), mock.patch.object(jobs,"plan") as plan, mock.patch.object(api.exact_L,"hydrate") as hydrate:
                with self.assertRaises(api.HTTPException) as error:
                    jobs.prepare_with_internal_special_L(p)
                self.assertEqual(error.exception.detail["code"],"V958_DEFAULT_TALENTS_SOURCE_UNAVAILABLE")
                plan.assert_not_called()
                hydrate.assert_not_called()

if __name__=="__main__":unittest.main()
