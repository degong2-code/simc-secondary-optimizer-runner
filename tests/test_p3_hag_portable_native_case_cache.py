"""P3-HAG portable Native: offline synthetic receipt and archive tests."""
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runner"),str(ROOT/"tests")]
import v292_portable_native_case_cache as reuse
from test_p3_hx_durable_longrun_offline import V291LongRun,F,fake_native,fake_ingest,fake_ingest_bytes


class PortableReuse(unittest.TestCase):
    def test_native_cli_portable_mode_is_separately_opt_in(self):
        code=(ROOT/"runner/v291_durable_multiscale_native_runner.py").read_text()
        for phrase in ("--portable-archive", "--portable-archive-sha256",
                       "portable.import_verified_archive(",
                       "PORTABLE_IMPORT_SEPARATE_FROM_NEW_NATIVE_OR_PARTIAL_RECOVERY"):
            self.assertIn(phrase,code)
        compile(code,"v291_durable_multiscale_native_runner.py","exec")

    def fixture(self, folder):
        context,binary,original=V291LongRun().fixture(folder,cap=12)
        with mock.patch.object(reuse.runner.engine,"execute_one",
                               side_effect=fake_native), \
             mock.patch.object(reuse.runner.oil,"ingest_native_bytes",
                               side_effect=fake_ingest_bytes):
            result=reuse.runner.run(context,F,binary,original,
                max_native_calls=12,max_new_native_this_invocation=4)
            self.assertEqual(result["completed_cases"],4)
        # v065 real receipts include this mandatory JSON2 content SHA.
        # The tiny synthetic fake intentionally omits it until this fixture
        # enriches its receipt to the production cache-verification shape.
        for i in range(4):
            case=reuse.runner.case_folder(original,i)
            rec_path=case/"native_receipt.json"
            receipt=json.loads(rec_path.read_text())
            receipt["native_json_sha256"]=hashlib.sha256(
                (case/"result.json").read_bytes()).hexdigest()
            rec_path.write_text(json.dumps(receipt),encoding="utf8")
        path=pathlib.Path(folder)/"native-cases.zip"
        with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as z:
            for name in ("V291_SESSION.json","V291_JOURNAL.jsonl"):
                z.write(original/name,name)
            for i in range(4):
                for name in ("input.simc","result.json",
                             "native_receipt.json"):
                    rel="cases/case_%05d/%s"%(i,name)
                    z.write(reuse.runner.case_folder(original,i)/name,rel)
        return context,binary,original,path,hashlib.sha256(
            path.read_bytes()).hexdigest()

    @staticmethod
    def old_verify(req,calibration,receipt,raw):
        assert req["case_key"]==receipt["case_key"]
        assert hashlib.sha256(raw).hexdigest()==receipt["native_json_sha256"]
        return {"case_key":req["case_key"]}

    @staticmethod
    def new_ingest(req,doc,calibration,raw):
        assert doc["case_key"]==req["case_key"]
        return {"case_key":req["case_key"],
                "native_json_sha256":hashlib.sha256(raw).hexdigest()}

    def patched(self):
        return (
            mock.patch.object(reuse.runner.engine,"execute_one",
                              side_effect=fake_native),
            mock.patch.object(reuse.runner.oil,"ingest_native",
                              side_effect=fake_ingest),
            mock.patch.object(reuse.runner.engine.evaluator,
                              "verify_disk_cache",side_effect=self.old_verify),
            mock.patch.object(reuse.runner.engine.evaluator,
                              "ingest_native",side_effect=self.new_ingest),
            mock.patch.object(reuse.runner.oil,"ingest_native_bytes",
                              side_effect=fake_ingest_bytes)
        )

    def test_import_four_and_replay_zero_native_with_rebased_sha(self):
        with tempfile.TemporaryDirectory() as folder:
            context,binary,original,archive,sha=self.fixture(folder)
            dest=pathlib.Path(folder)/"second-job-native"
            patches=self.patched()
            with patches[0],patches[1],patches[2],patches[3],patches[4]:
                report=reuse.import_verified_archive(
                    context,F,binary,dest,archive,sha,max_native_calls=12)
                self.assertEqual(report["completed_cases"],4)
                self.assertEqual(report["new_native_this_invocation"],0)
                self.assertEqual(report["native_attempts_cumulative"],4)
                old=reuse.runner._load_journal(original/"V291_JOURNAL.jsonl")
                new=reuse.runner._load_journal(dest/"V291_JOURNAL.jsonl")
                self.assertEqual([x["case_key"] for x in old],
                                 [x["case_key"] for x in new])
                self.assertNotEqual(old[0]["input_sha256"],
                                    new[0]["input_sha256"])
                self.assertTrue(all(x["source"]=="PORTABLE_REVALIDATED_NATIVE"
                                    for x in new))
                self.assertEqual(reuse.runner.read_json(
                    dest/"V292_IMPORT.json")["new_native_executions"],0)
                replay=reuse.runner.run(context,F,binary,dest,
                    max_native_calls=12,max_new_native_this_invocation=0,
                    cache_only=True)
                self.assertEqual(replay["new_native_this_invocation"],0)
                with self.assertRaisesRegex(
                        reuse.runner.LongRunBlocked,
                        "PORTABLE_IMPORT_DESTINATION_MUST_BE_NEW"):
                    reuse.import_verified_archive(
                        context,F,binary,dest,archive,sha,max_native_calls=12)

    def test_v1077_local_product_reuses_exact_prefix_and_continues(self):
        with tempfile.TemporaryDirectory() as folder:
            context,binary,original,archive,sha=self.fixture(folder)
            root=pathlib.Path(folder)
            def output(letter):
                return root/(letter*20)/"generated"/"v291_longrun_12"/"simc_results"
            origin=output("a")
            origin.parent.mkdir(parents=True)
            original.rename(origin)
            # Source input contains its original absolute JSON2 destination;
            # portability verifies original bytes independently of relocation.
            dest=output("b")
            dest.parent.mkdir(parents=True)
            original_files={str(p.relative_to(origin)):p.read_bytes()
                            for p in origin.rglob("*") if p.is_file()}
            patches=self.patched()
            with patches[0] as execute,patches[1],patches[2],patches[3],patches[4]:
                report=reuse.runner.run(context,F,binary,dest,max_native_calls=12,
                    max_new_native_this_invocation=0,local_reuse_root=root,
                    case_timing_trace=True)
                lookup=report["experimental_local_cache_lookup"]
                self.assertEqual(lookup["outcome"],"IMPORTED")
                self.assertEqual(lookup["verified_imported_cases"],4)
                self.assertGreaterEqual(lookup["elapsed_seconds"],0)
                self.assertEqual(report["completed_cases"],4)
                self.assertEqual(report["new_native_this_invocation"],0)
                self.assertEqual(report["verified_cache_cases_this_invocation"],4)
                marker=reuse.runner.read_json(dest/"V292_IMPORT.json")
                self.assertEqual(marker["original_session_id"],"a"*20)
                self.assertEqual(marker["imported_native_cases"],4)
                old=reuse.runner._load_journal(origin/"V291_JOURNAL.jsonl")
                new=reuse.runner._load_journal(dest/"V291_JOURNAL.jsonl")
                self.assertEqual([x["case_key"] for x in old],[x["case_key"] for x in new])
                self.assertEqual([x["simc_seed"] for x in old],[x["simc_seed"] for x in new])
                self.assertNotEqual(old[0]["input_sha256"],new[0]["input_sha256"])
                for i in range(4):
                    self.assertEqual((reuse.runner.case_folder(origin,i)/"result.json").read_bytes(),
                        (reuse.runner.case_folder(dest,i)/"result.json").read_bytes())
                result=reuse.runner.run(context,F,binary,dest,max_native_calls=12,
                    max_new_native_this_invocation=1,local_reuse_root=root)
                self.assertNotIn("experimental_local_cache_lookup",result)
                self.assertEqual(result["completed_cases"],5)
                self.assertEqual(result["new_native_this_invocation"],1)
                self.assertEqual(result["verified_cache_cases_this_invocation"],4)
                self.assertEqual(sum(not c.kwargs.get("cache_only",False)
                                     for c in execute.call_args_list),1)
            self.assertEqual(original_files,{str(p.relative_to(origin)):p.read_bytes()
                            for p in origin.rglob("*") if p.is_file()})

    def test_v1077_changed_provenance_reuses_real_validated_case_bytes_and_seed(self):
        # Only the SimC process is replaced. v065, v064, v091, v292 and
        # v291 execute their actual input/JSON2/seed verification paths.
        from test_v063_numeric_injection import fake_doc
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,_=V291LongRun().fixture(folder,cap=12)
            root=pathlib.Path(folder)
            def rebind(letter):
                bundle=dict(ctx["bundle"],admitted_season_environment_identity={
                    "environment_build_receipt_sha256":letter*64,
                    "environment_manifest_sha256":letter*64,
                    "source_catalog_artifact_sha256":"c"*64,
                    "source_input_sha256":letter*64})
                identity=ctx["identity"]
                return reuse.runner.adaptive.prepare(bundle,identity["binary_sha256"],
                    identity["revision"],identity["scout_iterations"],
                    identity["confirm_iterations"])
            origin_ctx,current_ctx=rebind("a"),rebind("b")
            self.assertNotEqual(origin_ctx["identity"],current_ctx["identity"])
            def output(letter):
                dest=root/(letter*20)/"generated"/"v291_longrun_12"/"simc_results"
                dest.parent.mkdir(parents=True,exist_ok=True)
                return dest
            origin,dest=output("a"),output("b")
            calls=[]
            def native(cmd,**kwargs):
                profile=pathlib.Path(cmd[1]).read_text("utf8")
                doc=fake_doc(profile,revision=ctx["identity"]["revision"])
                doc["sim"]["options"]={"seed":1000+len(calls)}
                doc["sim"]["players"][0]["temporary_enchant"]=ctx["identity"]["oil_temporary_enchant"]
                result=pathlib.Path(next(l.split("=",1)[1] for l in
                    profile.splitlines() if l.startswith("json2=")))
                result.write_bytes(json.dumps(doc,sort_keys=True).encode())
                calls.append(profile)
                return SimpleNamespace(returncode=0,stdout=b"",stderr=b"")
            with mock.patch.object(reuse.runner.engine.subprocess,"run",side_effect=native):
                first=reuse.runner.run(origin_ctx,F,binary,origin,max_native_calls=12,
                    max_new_native_this_invocation=4)
                self.assertEqual(first["new_native_this_invocation"],4)
                second=reuse.runner.run(current_ctx,F,binary,dest,max_native_calls=12,
                    max_new_native_this_invocation=1,local_reuse_root=root)
                self.assertEqual((second["completed_cases"],second["new_native_this_invocation"],
                    second["verified_cache_cases_this_invocation"]),(5,1,4))
                self.assertEqual(len(calls),5)
                old=reuse.runner._load_journal(origin/"V291_JOURNAL.jsonl")
                new=reuse.runner._load_journal(dest/"V291_JOURNAL.jsonl")
                self.assertEqual([r["simc_seed"] for r in new],[1000,1001,1002,1003,1004])
                self.assertEqual([r["native_sha256"] for r in old],
                                 [r["native_sha256"] for r in new[:4]])
                self.assertEqual([r["case_key"] for r in old],[r["case_key"] for r in new[:4]])
                self.assertNotEqual(reuse.runner.read_json(origin/"V291_SESSION.json"),
                                    reuse.runner.read_json(dest/"V291_SESSION.json"))
                # Same existing session still cannot use a different seal.
                with self.assertRaisesRegex(reuse.runner.LongRunBlocked,"SEALED_SESSION_IDENTITY_DRIFT"):
                    reuse.runner.run(origin_ctx,F,binary,dest,max_native_calls=12,
                        max_new_native_this_invocation=0,local_reuse_root=root)

    def test_v1077_optional_origin_corruption_and_changed_context_do_not_block_new_run(self):
        with tempfile.TemporaryDirectory() as folder:
            context,binary,original,archive,sha=self.fixture(folder)
            root=pathlib.Path(folder)
            origin=root/("a"*20)/"generated"/"v291_longrun_12"/"simc_results"
            origin.parent.mkdir(parents=True)
            original.rename(origin)
            case=reuse.runner.case_folder(origin,3)/"result.json"
            raw=case.read_bytes()
            case.write_bytes(raw+b" ")
            dest=root/("b"*20)/"generated"/"v291_longrun_12"/"simc_results"
            dest.parent.mkdir(parents=True)
            # Production validators raise ValueError on identity/byte drift.
            def verify(req,calibration,receipt,raw):
                if hashlib.sha256(raw).hexdigest()!=receipt["native_json_sha256"]:
                    raise ValueError("CACHE_NATIVE_BYTES_DIGEST_MISMATCH")
                return self.old_verify(req,calibration,receipt,raw)
            patches=self.patched()
            with patches[0],patches[1],patches[3],patches[4],mock.patch.object(
                    reuse.runner.engine.evaluator,"verify_disk_cache",side_effect=verify):
                report=reuse.runner.run(context,F,binary,dest,max_native_calls=12,
                    max_new_native_this_invocation=1,local_reuse_root=root,
                    case_timing_trace=True)
                lookup=report["experimental_local_cache_lookup"]
                self.assertEqual(lookup["outcome"],"NO_IMPORT")
                self.assertEqual(lookup["verified_imported_cases"],0)
                self.assertGreaterEqual(lookup["elapsed_seconds"],0)
                self.assertEqual(report["completed_cases"],1)
                self.assertEqual(report["new_native_this_invocation"],1)
                self.assertFalse((dest/"V292_IMPORT.json").exists())
                self.assertFalse(any(dest.parent.glob(".v292-local-*")))
                resumed=reuse.runner.run(context,F,binary,dest,max_native_calls=12,
                    max_new_native_this_invocation=0,local_reuse_root=root,
                    case_timing_trace=True)
                self.assertNotIn("experimental_local_cache_lookup",resumed)
            self.assertEqual(case.read_bytes(),raw+b" ")
            # Different admitted context must not open the old case bytes.
            case.write_bytes(raw)
            seal,bounds=reuse._current_seal(context,F,binary,12)
            changed=dict(seal,context=dict(seal["context"],source_profile_sha256="1"*64))
            third=root/("c"*20)/"generated"/"v291_longrun_12"/"simc_results"
            third.parent.mkdir(parents=True)
            with mock.patch.object(reuse,"_verify_case",
                    side_effect=AssertionError("NO_UNRELATED_CASE_READ")):
                self.assertFalse(reuse.reuse_local_verified_prefix(context,F,third,root,
                    seal=changed,bounds=bounds))
                self.assertFalse(third.exists())
                stop=third.parent/"CANCEL"
                stop.write_text("x")
                self.assertFalse(reuse.reuse_local_verified_prefix(context,F,third,root,
                    seal=seal,bounds=bounds,cancel_file=stop))
                self.assertFalse(third.exists())

    def test_tampered_digest_and_different_profile_fail_before_writing(self):
        with tempfile.TemporaryDirectory() as folder:
            context,binary,original,archive,sha=self.fixture(folder)
            dest=pathlib.Path(folder)/"must-not-exist"
            with self.assertRaisesRegex(reuse.runner.LongRunBlocked,
                                        "PORTABLE_ORIGINAL_ARCHIVE_SHA_MISMATCH"):
                reuse.import_verified_archive(
                    context,F,binary,dest,archive,"0"*64,max_native_calls=12)
            self.assertFalse(dest.exists())
            changed=dict(context)
            changed["identity"]={
                **context["identity"],"source_profile_sha256":"1"*64}
            with self.assertRaises(reuse.runner.LongRunBlocked):
                reuse.import_verified_archive(
                    changed,F,binary,dest,archive,sha,max_native_calls=12)
            self.assertFalse(dest.exists())

    def test_archive_extra_members_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            context,binary,original,archive,sha=self.fixture(folder)
            changed=pathlib.Path(folder)/"foreign.zip"
            with zipfile.ZipFile(archive) as a, zipfile.ZipFile(changed,"w") as b:
                for item in a.infolist():
                    b.writestr(item,a.read(item.filename))
                b.writestr("../escape","bad")
            digest=hashlib.sha256(changed.read_bytes()).hexdigest()
            with self.assertRaisesRegex(reuse.runner.LongRunBlocked,
                                        "PORTABLE_FOREIGN_OR_MISSING_ARCHIVE_MEMBERS"):
                reuse.import_verified_archive(
                    context,F,binary,pathlib.Path(folder)/"no",
                    changed,digest,max_native_calls=12)


if __name__=="__main__":
    unittest.main()
