"""v291 long-run control and source binding, offline only.

Native and oil acceptance are synthetic fakes; they are not SimC evidence.
"""
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"runner"),str(ROOT/"tests")]
import v291_durable_multiscale_native_runner as runner
from test_v094_durable_inclusive_adaptive_runner import V094Durable

F={"crit_rating":0,"haste_rating":165,"mastery_rating":0,"versatility_rating":0}


def fake_native(req,calibration,binary,folder,progress,*,
                cache_only=False,cancel_file=None,
                recover_verified_partial=False):
    folder=pathlib.Path(folder)
    source=folder/"input.simc"
    native=folder/"result.json"
    receipt=folder/"native_receipt.json"
    if receipt.exists():
        assert source.read_bytes()==req["input"].encode()
        doc=json.loads(native.read_bytes())
        assert doc["case_key"]==req["case_key"]
        return {"case_key":req["case_key"],
                "native_json_sha256":hashlib.sha256(native.read_bytes()).hexdigest(),
                "source":"CACHED_VERIFIED_NATIVE"}
    if cache_only:
        raise ValueError("CACHE_ONLY_REFUSES_NEW_NATIVE")
    if progress["native_attempts"]:
        raise ValueError("PARTIAL_NATIVE_MUST_NOT_RETRY")
    folder.mkdir(parents=True,exist_ok=True)
    source.write_bytes(req["input"].encode())
    target=req["v092_base_target"]
    dps=185000.0-0.0009*sum((v-800)**2 for v in target.values())
    raw=json.dumps({"case_key":req["case_key"],"dps":dps},sort_keys=True).encode()
    native.write_bytes(raw)
    receipt.write_text(json.dumps({"case_key":req["case_key"]}))
    runner.atomic(folder.parent/"V065_PROGRESS.json",
                  {"native_attempts":1,"status":"RUNNING_NATIVE"})
    return {"case_key":req["case_key"],
            "native_json_sha256":hashlib.sha256(raw).hexdigest(),
            "source":"NEW_NATIVE"}


def fake_ingest(req,doc,raw):
    assert doc["case_key"]==req["case_key"]
    return {"case_key":req["case_key"],"native_json_sha256":hashlib.sha256(raw).hexdigest(),
            "dps_mean":doc["dps"],"dps_sem":300.0,
            "dps_samples":req["iterations"],
            "simc_seed":12345,"status":"PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT"}


def fake_ingest_bytes(req,raw):
    """Test-only adapter at the current v291 byte acceptance boundary."""
    doc=json.loads(raw)
    return fake_ingest(req,doc,raw),doc


class ActualV291Acceptance(unittest.TestCase):
    def test_v1066_actual_v291_byte_acceptance_preserves_receipt_and_seed(self):
        from test_v091_weapon_oil_external_adapter import frost, mage, BIN, REV, FROST_TARGET
        import v091_weapon_oil_external_adapter as tested
        import v046_static_item_cache as cache
        import copy
        durable=runner
        from test_v063_numeric_injection import fake_doc
        with tempfile.TemporaryDirectory() as d:
            p,c,f=frost(d)
            folder=pathlib.Path(d)
            z=tested.prepare(p,c,f,cache.empty_cache(),"one_hand_frill",["main_hand"])
            req=tested.propose(z,FROST_TARGET,mage.F_DECLARED,BIN,REV,35,
                               folder/"result.json")
            doc=fake_doc(req["input"])
            doc["sim"]["players"][0]["temporary_enchant"]=req["v091_expected_temporary_enchant"]
            doc["sim"]["options"]={"seed":123456}
            raw=json.dumps(doc,sort_keys=True).encode()
            path=folder/"result.json"
            path.write_bytes(raw)
            receipt,_=tested.port.ingest_native_bytes(req,raw,{"native_revision":REV})
            receipt["simc_seed"]=123456
            expected=tested.ingest_native(req,doc,raw)
            expected["simc_seed"]=123456
            with mock.patch.object(tested.port.json,"loads",wraps=json.loads) as loads:
                actual=durable._accept_execution_result(req,folder,receipt,"FIXTURE_DRIFT")
                self.assertEqual(loads.call_count,1)
            self.assertEqual(actual,expected)
            self.assertEqual(path.read_bytes(),raw)
            with self.assertRaisesRegex(durable.LongRunBlocked,"SIMC_SEED_NATIVE_JSON_RECEIPT_DRIFT"):
                durable._accept_execution_result(req,folder,{**receipt,"simc_seed":987},"FIXTURE_DRIFT")
            with self.assertRaisesRegex(durable.LongRunBlocked,"FIXTURE_DRIFT"):
                durable._accept_execution_result(req,folder,{**receipt,"native_json_sha256":"0"*64},"FIXTURE_DRIFT")
            bad=copy.deepcopy(doc)
            bad["sim"]["players"][0]["temporary_enchant"]="disabled"
            path.write_bytes(json.dumps(bad).encode())
            with self.assertRaisesRegex(tested.OilInputBlocked,"NATIVE_OIL_SETTING_DIFFERENT_FROM_USER_CHOICE"):
                durable._accept_execution_result(req,folder,receipt,"FIXTURE_DRIFT")


class V291LongRun(unittest.TestCase):
    def fixture(self,folder,cap=6):
        from test_v091_weapon_oil_external_adapter import fury, REV
        import v091_weapon_oil_external_adapter as adapter
        import v093_inclusive_adaptive_scheduler_bridge as adaptive
        import v046_static_item_cache as static_cache
        p,c,f=fury(folder)
        c["runtime"]["max_native_calls"]=cap
        prepared=adapter.prepare(
            p,c,f,static_cache.empty_cache(),
            "dual_two_hand",["main_hand","off_hand"])
        binary=pathlib.Path(folder)/"dummy-simc"
        binary.write_bytes(b"synthetic test-only executable SHA")
        ctx=adaptive.prepare(
            prepared,hashlib.sha256(binary.read_bytes()).hexdigest(),REV,35,80)
        return ctx,binary,pathlib.Path(folder)/"longrun"

    def test_streamed_binary_identity_rejects_drift_before_native_or_import(self):
        import v292_portable_native_case_cache as portable
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder)
            original_read=pathlib.Path.read_bytes
            def reject_full_binary_read(path):
                if path == binary:
                    raise AssertionError("whole executable read")
                return original_read(path)
            with mock.patch.object(pathlib.Path,"read_bytes",reject_full_binary_read), \
                 mock.patch.object(runner.engine,"execute_one",side_effect=fake_native) as execute, \
                 mock.patch.object(runner.oil,"ingest_native_bytes",side_effect=fake_ingest_bytes):
                seal,_=portable._current_seal(ctx,F,binary,6)
                self.assertEqual(seal["context"],ctx["identity"])
                first=runner.run(ctx,F,binary,out,max_native_calls=6,
                                 max_new_native_this_invocation=1)
                self.assertEqual(first["completed_cases"],1)
                replay=runner.run(ctx,F,binary,out,max_native_calls=6,
                                  max_new_native_this_invocation=0)
                self.assertEqual(replay["new_native_this_invocation"],0)
                # Replay intentionally re-verifies the existing native receipt.
                calls_before_drift=execute.call_count
                binary.write_bytes(b"changed synthetic test executable")
                with self.assertRaisesRegex(runner.LongRunBlocked,"SIMC_BINARY_SHA_CHANGED"):
                    runner.run(ctx,F,binary,out,max_native_calls=6)
                with self.assertRaisesRegex(runner.LongRunBlocked,"PORTABLE_BINARY_BYTES_CHANGED"):
                    portable._current_seal(ctx,F,binary,6)
                self.assertEqual(execute.call_count,calls_before_drift)

    def test_three_native_resume_exact_replay_zero_new_and_cancel(self):
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder)
            with mock.patch.object(runner.engine,"execute_one",side_effect=fake_native), \
                 mock.patch.object(runner.oil,"ingest_native_bytes",side_effect=fake_ingest_bytes):
                first=runner.run(ctx,F,binary,out,max_native_calls=6,
                    max_new_native_this_invocation=3)
                self.assertEqual(first["completed_cases"],3)
                self.assertEqual(first["native_attempts_cumulative"],3)
                self.assertEqual(first["status"],"PAUSED_INVOCATION_NATIVE_BUDGET")
                self.assertEqual(first["new_native_this_invocation"],3)
                replay=runner.run(ctx,F,binary,out,max_native_calls=6,
                    max_new_native_this_invocation=0)
                self.assertEqual(replay["new_native_this_invocation"],0)
                self.assertEqual(replay["completed_cases"],3)
                stop=pathlib.Path(folder)/"CANCEL"
                stop.write_text("x")
                canceled=runner.run(ctx,F,binary,out,max_native_calls=6,cancel_file=stop)
                self.assertEqual(canceled["status"],"PAUSED_USER_CANCEL")
                stop.unlink()
                done=runner.run(ctx,F,binary,out,max_native_calls=6)
                self.assertEqual(done["status"],"BUDGET_EXHAUSTED")
                self.assertEqual(done["completed_cases"],6)
                self.assertEqual(done["native_attempts_cumulative"],6)
                again=runner.run(ctx,F,binary,out,max_native_calls=6)
                self.assertEqual(again["new_native_this_invocation"],0)
                self.assertEqual(again["completed_cases"],6)

    def test_primary_native_failure_survives_corrupt_attempt_recount(self):
        # A real malformed marker on disk, after a synthetic executor failure.
        # Keep the previous checkpoint and exact pending case; never invent
        # a count or automatically repeat the unsuccessful invocation.
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder)
            calls=[]
            def fail_after_first(req,calibration,binary,case,progress,**kwargs):
                calls.append(req["case_key"])
                if len(calls)==1:
                    return fake_native(req,calibration,binary,case,progress,**kwargs)
                case.mkdir(parents=True,exist_ok=True)
                (case.parent/"V065_PROGRESS.json").write_bytes(b'{"native_attempts":')
                raise runner.engine.PipelineBlocked("SIMC_NATIVE_EXIT_7_SEE_UNMODIFIED_STDERR")
            log=io.StringIO()
            with mock.patch.object(runner.engine,"execute_one",side_effect=fail_after_first), \
                 mock.patch.object(runner.oil,"ingest_native_bytes",side_effect=fake_ingest_bytes), \
                 contextlib.redirect_stderr(log):
                with self.assertRaisesRegex(runner.engine.PipelineBlocked,
                    "SIMC_NATIVE_EXIT_7_SEE_UNMODIFIED_STDERR"):
                    runner.run(ctx,F,binary,out,max_native_calls=6)
                self.assertEqual(len(calls),2)
                progress=runner.read_json(out/"V291_PROGRESS.json")
                self.assertEqual(progress["status"],"CHECKPOINTED")
                self.assertEqual(progress["completed_cases"],1)
                self.assertEqual(progress["native_attempts_cumulative"],1)
                self.assertEqual(runner.read_json(out/"V291_PENDING.json")["index"],1)
                self.assertEqual(len(runner._load_journal(out/"V291_JOURNAL.jsonl")),1)
                self.assertIn("V291_FAILURE_PROGRESS_WRITE_BLOCKED: JSONDecodeError",log.getvalue())
                self.assertEqual((runner.case_folder(out,1).parent/"V065_PROGRESS.json").read_bytes(),
                                 b'{"native_attempts":')
                # Normal resume still fails closed before any new attempt.
                # Revalidation calls the original cache-only executor.
            with mock.patch.object(runner.engine,"execute_one",side_effect=fake_native) as executor, \
                 mock.patch.object(runner.oil,"ingest_native_bytes",side_effect=fake_ingest_bytes):
                with self.assertRaises(json.JSONDecodeError):
                    runner.run(ctx,F,binary,out,max_native_calls=6)
                self.assertEqual(executor.call_count,1)
                self.assertTrue(executor.call_args.kwargs["cache_only"])
    def test_primary_native_failure_survives_failure_checkpoint_io(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder)
            original=runner.atomic
            def atomic(path,doc):
                if path.name=="V291_PROGRESS.json" and doc.get("status")=="PARTIAL_OR_BLOCKED":
                    raise OSError("synthetic disk write failure")
                return original(path,doc)
            log=io.StringIO()
            with mock.patch.object(runner,"atomic",side_effect=atomic), \
                 mock.patch.object(runner.engine,"execute_one",
                    side_effect=runner.engine.PipelineBlocked("SIMC_NATIVE_EXIT_7_SEE_UNMODIFIED_STDERR")) as executor, \
                 contextlib.redirect_stderr(log):
                with self.assertRaisesRegex(runner.engine.PipelineBlocked,"SIMC_NATIVE_EXIT_7"):
                    runner.run(ctx,F,binary,out,max_native_calls=6)
                self.assertEqual(executor.call_count,1)
                self.assertIn("V291_FAILURE_PROGRESS_WRITE_BLOCKED: OSError",log.getvalue())
                self.assertTrue((out/"V291_PENDING.json").is_file())
                self.assertFalse((out/"V291_RESULT.json").exists())

    def test_experimental_percent_grid_opt_in_seal_and_resume(self):
        # Pure fake executor only; NO real SimC or new DPS evidence.
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder,cap=12)
            with mock.patch.object(runner.engine,"execute_one",
                                   side_effect=fake_native), \
                 mock.patch.object(runner.oil,"ingest_native_bytes",
                                   side_effect=fake_ingest_bytes):
                first=runner.run(ctx,F,binary,out,max_native_calls=12,
                    percentage_grid_points=11,max_new_native_this_invocation=4)
                self.assertEqual(first["completed_cases"],4)
                self.assertEqual(first["policy"],runner.percent_grid.SCHEMA)
                seal=runner.read_json(out/"V291_SESSION.json")
                self.assertEqual(seal["experimental_percent_grid"]["resolution"],11)
                self.assertTrue((out/"V298_NATIVE_TIMINGS.json").is_file())
                second=runner.run(ctx,F,binary,out,max_native_calls=12,
                    percentage_grid_points=11,max_new_native_this_invocation=0)
                self.assertEqual(second["new_native_this_invocation"],0)
                self.assertEqual(second["completed_cases"],4)
                with self.assertRaisesRegex(
                        runner.LongRunBlocked,"SEALED_SESSION_IDENTITY_DRIFT"):
                    runner.run(ctx,F,binary,out,max_native_calls=12,
                               percentage_grid_points=None,
                               max_new_native_this_invocation=0)
                with self.assertRaisesRegex(
                        runner.LongRunBlocked,"SEALED_SESSION_IDENTITY_DRIFT"):
                    runner.run(ctx,F,binary,out,max_native_calls=12,
                               percentage_grid_points=9,
                               max_new_native_this_invocation=0)
        # "auto" uses only actual NEW_NATIVE scouting durations; this
        # synthetic fake tests the plumbing, not real throughput thresholds.
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder,cap=12)
            with mock.patch.object(runner.engine,"execute_one",
                                   side_effect=fake_native), \
                 mock.patch.object(runner.oil,"ingest_native_bytes",
                                   side_effect=fake_ingest_bytes):
                first=runner.run(ctx,F,binary,out,max_native_calls=12,
                                 percentage_grid_points="auto",
                                 max_elapsed_seconds=300,
                                 max_new_native_this_invocation=5)
                self.assertEqual(first["completed_cases"],5)
                self.assertEqual(first["policy"],runner.percent_grid.SCHEMA)
                again=runner.run(ctx,F,binary,out,max_native_calls=12,
                                 percentage_grid_points="auto",
                                 max_elapsed_seconds=300,
                                 max_new_native_this_invocation=0)
                self.assertEqual(again["new_native_this_invocation"],0)

    def test_multiregion_opt_in_separate_seal_and_auto_22_ready(self):
        # Synthetic Native fakes only; no real DPS claim.
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder,cap=12)
            with mock.patch.object(runner.engine,"execute_one",
                                   side_effect=fake_native), \
                 mock.patch.object(runner.oil,"ingest_native_bytes",
                                   side_effect=fake_ingest_bytes):
                first=runner.run(
                    ctx,F,binary,out,max_native_calls=12,
                    percentage_grid_points=22,multiregion_percent_grid=True,
                    max_new_native_this_invocation=4)
                self.assertEqual(first["policy"],runner.multiregion_grid.SCHEMA)
                self.assertEqual(first["completed_cases"],4)
                seal=runner.read_json(out/"V291_SESSION.json")
                self.assertIn("experimental_multiregion",seal)
                self.assertEqual(seal["experimental_percent_grid"]["resolution"],22)
                resumed=runner.run(
                    ctx,F,binary,out,max_native_calls=12,
                    percentage_grid_points=22,multiregion_percent_grid=True,
                    max_new_native_this_invocation=0,cache_only=True)
                self.assertEqual(resumed["completed_cases"],4)
                self.assertEqual(resumed["new_native_this_invocation"],0)
                with self.assertRaisesRegex(
                        runner.LongRunBlocked,"SEALED_SESSION_IDENTITY_DRIFT"):
                    runner.run(
                        ctx,F,binary,out,max_native_calls=12,
                        percentage_grid_points=22,multiregion_percent_grid=False,
                        max_new_native_this_invocation=0)
                with self.assertRaisesRegex(
                        runner.LongRunBlocked,"MULTIREGION_REQUIRES_PERCENT_GRID_OPT_IN"):
                    runner.run(
                        ctx,F,binary,out,max_native_calls=12,
                        percentage_grid_points=None,multiregion_percent_grid=True,
                        max_new_native_this_invocation=0)

    def test_nested_11_21_grid_session_identity_and_exact_resume(self):
        # Fake Native. Historical v298/v299/v300 seals stay separately valid.
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder,cap=12)
            with mock.patch.object(runner.engine,"execute_one",
                                   side_effect=fake_native), \
                 mock.patch.object(runner.oil,"ingest_native_bytes",
                                   side_effect=fake_ingest_bytes):
                first=runner.run(
                    ctx,F,binary,out,max_native_calls=12,
                    percentage_grid_points=21,multiregion_percent_grid=True,
                    nested_percent_grid=True,max_new_native_this_invocation=4)
                self.assertEqual(first["policy"],runner.nested_regions.SCHEMA)
                self.assertEqual(first["completed_cases"],4)
                seal=runner.read_json(out/"V291_SESSION.json")
                self.assertEqual(seal["experimental_percent_grid"]["resolution"],21)
                self.assertIn("nested_grid",seal["experimental_multiregion"])
                resumed=runner.run(
                    ctx,F,binary,out,max_native_calls=12,
                    percentage_grid_points=21,multiregion_percent_grid=True,
                    nested_percent_grid=True,max_new_native_this_invocation=0,
                    cache_only=True)
                self.assertEqual(resumed["new_native_this_invocation"],0)
                with self.assertRaisesRegex(
                        runner.LongRunBlocked,"SEALED_SESSION_IDENTITY_DRIFT"):
                    runner.run(ctx,F,binary,out,max_native_calls=12,
                               percentage_grid_points=21,
                               multiregion_percent_grid=True,
                               nested_percent_grid=False,
                               max_new_native_this_invocation=0)
                with self.assertRaisesRegex(
                        runner.LongRunBlocked,"NESTED_GRID_LEVEL_6_11_21_41_ONLY"):
                    runner.run(ctx,F,binary,out,max_native_calls=12,
                               percentage_grid_points=22,
                               multiregion_percent_grid=True,
                               nested_percent_grid=True,
                               max_new_native_this_invocation=0)

    def test_above_six_native_cases_with_typed_runtime_and_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder,cap=12)
            with mock.patch.object(runner.engine,"execute_one",side_effect=fake_native), \
                 mock.patch.object(runner.oil,"ingest_native_bytes",side_effect=fake_ingest_bytes):
                result=runner.run(
                    ctx,F,binary,out,max_native_calls=12,
                    max_new_native_this_invocation=9)
                self.assertEqual(result["completed_cases"],9)
                self.assertEqual(result["native_attempts_cumulative"],9)
                self.assertEqual(result["status"],
                                 "PAUSED_INVOCATION_NATIVE_BUDGET")
                replay=runner.run(ctx,F,binary,out,
                                  max_native_calls=12,cache_only=True)
                self.assertEqual(replay["new_native_this_invocation"],0)
                self.assertEqual(replay["completed_cases"],9)
                self.assertEqual(replay["native_attempts_cumulative"],9)

    def test_short_typed_twelve_reaches_confirmed_pair_and_replays(self):
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder,cap=12)
            with mock.patch.object(runner.engine,"execute_one",side_effect=fake_native), \
                 mock.patch.object(runner.oil,"ingest_native_bytes",side_effect=fake_ingest_bytes):
                first=runner.run(ctx,F,binary,out,max_native_calls=12,
                                 max_new_native_this_invocation=4)
                self.assertEqual(first["completed_cases"],4)
                second=runner.run(ctx,F,binary,out,max_native_calls=12,
                                  max_new_native_this_invocation=6)
                self.assertEqual(second["completed_cases"],10)
                rows=runner._load_journal(out/"V291_JOURNAL.jsonl")
                self.assertEqual([r["phase"] for r in rows[:8]],["scout"]*8)
                self.assertEqual([r["phase"] for r in rows[8:10]],
                                 ["precision"]*2)
                self.assertTrue(all(r["iterations"]==80 for r in rows[8:10]))
                pair=second["confirmed_selected_pair_95"]
                self.assertEqual(pair["comparison_scope"],
                                 "SELECTED_CONFIRMED_PAIR_ONLY")
                self.assertFalse(pair["distinct_simc_seeds_observed"])
                self.assertFalse(pair["pairwise_direction_supported"])
                replay=runner.run(ctx,F,binary,out,max_native_calls=12,
                                  max_new_native_this_invocation=0,
                                  cache_only=True)
                self.assertEqual(replay["new_native_this_invocation"],0)
                self.assertEqual(replay["confirmed_selected_pair_95"],pair)

    def test_exact_simc_seed_source_must_match_native_receipt(self):
        actual={"sim":{"options":{"seed":987654321}}}
        self.assertEqual(runner._source_seed(
            actual,{"simc_seed":987654321}),987654321)
        self.assertEqual(runner._source_seed(
            actual,{}),987654321)
        self.assertIsNone(runner._source_seed({},{}))
        with self.assertRaisesRegex(runner.LongRunBlocked,
                                    "SIMC_SEED_NATIVE_JSON_RECEIPT_DRIFT"):
            runner._source_seed(actual,{"simc_seed":123})
        with self.assertRaisesRegex(runner.LongRunBlocked,
                                    "SIMC_SEED_NATIVE_JSON_RECEIPT_DRIFT"):
            runner._source_seed({},{"simc_seed":987654321})

    def test_null_seed_legacy_journal_replays_only_after_exact_native_check(self):
        def seeded_native(req,calibration,binary,folder,progress,**kw):
            receipt=fake_native(req,calibration,binary,folder,progress,**kw)
            path=pathlib.Path(folder)/"result.json"
            doc=json.loads(path.read_bytes())
            if receipt["source"]=="NEW_NATIVE":
                doc["sim"]={"options":{"seed":int(req["case_key"][:12],16)}}
                raw=json.dumps(doc,sort_keys=True).encode()
                path.write_bytes(raw)
                receipt["native_json_sha256"]=hashlib.sha256(raw).hexdigest()
            receipt["simc_seed"]=doc["sim"]["options"]["seed"]
            return receipt
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder,cap=12)
            with mock.patch.object(runner.engine,"execute_one",
                                   side_effect=seeded_native), \
                 mock.patch.object(runner.oil,"ingest_native_bytes",
                                   side_effect=fake_ingest_bytes):
                first=runner.run(ctx,F,binary,out,max_native_calls=12,
                                 max_new_native_this_invocation=10)
                self.assertEqual(first["completed_cases"],10)
                self.assertTrue(first["confirmed_selected_pair_95"][
                    "distinct_simc_seeds_observed"])
                journal=out/"V291_JOURNAL.jsonl"
                # Simulate the earlier real v291 null-seed journal, retaining
                # every other exact Native target/iteration/SHA/source byte.
                old=[json.loads(x) for x in journal.read_text().splitlines()]
                for row in old:
                    row["simc_seed"]=None
                old_bytes=("".join(json.dumps(x,sort_keys=True,
                    separators=(",",":"),allow_nan=False)+"\n"
                    for x in old)).encode("utf8")
                journal.write_bytes(old_bytes)
                replay=runner.run(ctx,F,binary,out,max_native_calls=12,
                                  max_new_native_this_invocation=0,
                                  cache_only=True)
                self.assertEqual(replay["new_native_this_invocation"],0)
                self.assertTrue(replay["confirmed_selected_pair_95"][
                    "distinct_simc_seeds_observed"])
                self.assertEqual(journal.read_bytes(),old_bytes)
                # Metadata compatibility does not allow any other drift.
                old[0]["dps_mean"]=1.0
                journal.write_bytes(("".join(json.dumps(x,sort_keys=True,
                    separators=(",",":"),allow_nan=False)+"\n"
                    for x in old)).encode("utf8"))
                with self.assertRaisesRegex(runner.LongRunBlocked,
                                            "RECORDED_NATIVE_CASE_BYTES_OR_SUMMARY_DRIFT"):
                    runner.run(ctx,F,binary,out,max_native_calls=12,
                               cache_only=True)

    def test_selected_pair_95_checks_real_distinct_seeds(self):
        def make(target,dps,sem,seed,case):
            return {"phase":"precision","target":target,"iterations":320,
                    "dps_mean":dps,"dps_sem":sem,"simc_seed":seed,
                    "case_key":case}
        a=make({"crit_rating":1,"haste_rating":1552,
                "mastery_rating":1553,"versatility_rating":1},
               186000.,120.,11,"one")
        b=make({"crit_rating":736,"haste_rating":900,
                "mastery_rating":736,"versatility_rating":735},
               182000.,160.,22,"two")
        pair=runner.confirmed_selected_pair_95([a,b],320)
        self.assertTrue(pair["pairwise_direction_supported"])
        self.assertTrue(pair["multiplicity_and_winner_bias_not_corrected"])
        self.assertFalse(pair["global_optimum_proven"])

    def test_fail_closed_on_tampered_real_case_and_session(self):
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder)
            with mock.patch.object(runner.engine,"execute_one",side_effect=fake_native), \
                 mock.patch.object(runner.oil,"ingest_native_bytes",side_effect=fake_ingest_bytes):
                runner.run(ctx,F,binary,out,max_native_calls=6,
                           max_new_native_this_invocation=2)
                with self.assertRaisesRegex(runner.LongRunBlocked,
                                             "SEALED_SESSION_IDENTITY_DRIFT"):
                    runner.run(ctx,F,binary,out,max_native_calls=5)
                path=runner.case_folder(out,0)/"result.json"
                doc=json.loads(path.read_text())
                doc["dps"]=1.0
                path.write_text(json.dumps(doc))
                with self.assertRaisesRegex(runner.LongRunBlocked,
                                             "RECORDED_NATIVE_CASE_BYTES_OR_SUMMARY_DRIFT"):
                    runner.run(ctx,F,binary,out,max_native_calls=6)

    def test_extended_source_budget_stages_separate_exact_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root=pathlib.Path(folder)
            base=root/"original"
            base.mkdir()
            (base/"profile.simc").write_text("shaman=test\\n",encoding="utf8")
            (base/"fillers.json").write_text("[]",encoding="utf8")
            raw={"runtime":{"max_native_calls":6,"scout_iterations":35,
                            "confirm_iterations":320}}
            (base/"scenario.json").write_text(json.dumps(raw),encoding="utf8")
            (base/"manifest.json").write_text("{}",encoding="utf8")
            binary=root/"simc_fake";binary.write_bytes(b"test")
            paths={key:base/name for key,name in (
                ("profile_simc","profile.simc"),
                ("scenario_json","scenario.json"),
                ("fillers_json","fillers.json"))}
            paths.update({"native_binary":binary,"static_cache_json":None})
            plan={"base_B":3107,"fixed_O":{"crit_rating":0,"haste_rating":0,
                 "mastery_rating":0,"versatility_rating":0},
                 "final_T":3107,"source_profile_sha256":"a"*64,
                 "budget_source":"test_fixture","binary_sha256":"b"*64,
                 "scenario_digest":"1"*64}
            original={"paths":paths,"plan":plan,
                      "manifest":{"native_limit":6,"schema":"test"}}
            def admitted(path):
                candidate=json.loads(path.read_text())
                data=json.loads(path.with_name("scenario.json").read_text())
                self.assertEqual(candidate["native_binary"],str(binary))
                self.assertEqual(data["runtime"]["max_native_calls"],2000)
                return {"paths":{**paths,"output_dir":path.parent/"simc_results"},
                        "plan":{**plan,"scenario_digest":"2"*64},
                        "context":{"bundle":{"prepared":{"scenario":{
                            "scenario":{"runtime":data["runtime"]}}}}}}
            ready,path=runner.stage_extended_manifest(
                original,base/"manifest.json",2000,source_loader=admitted)
            self.assertTrue(path.is_file())
            self.assertEqual(ready["plan"]["scenario_digest"],"2"*64)
            self.assertEqual((base/"scenario.json").read_text(),json.dumps(raw))
            runner.stage_extended_manifest(
                original,base/"manifest.json",2000,source_loader=admitted)
            with self.assertRaisesRegex(runner.LongRunBlocked,
                                         "LONGRUN_STAGED_SESSION_SOURCE_DRIFT"):
                (path.parent/"profile.simc").write_text("tampered")
                runner.stage_extended_manifest(
                    original,base/"manifest.json",2000,source_loader=admitted)

    def test_cache_only_no_native_and_partial_attempt_refuses_repeat(self):
        with tempfile.TemporaryDirectory() as folder:
            ctx,binary,out=self.fixture(folder)
            with mock.patch.object(runner.engine,"execute_one",side_effect=fake_native), \
                 mock.patch.object(runner.oil,"ingest_native_bytes",side_effect=fake_ingest_bytes):
                first=runner.run(ctx,F,binary,out,max_native_calls=6,
                                 cache_only=True)
                self.assertEqual(first["status"],"PAUSED_CACHE_ONLY")
                self.assertEqual(first["native_attempts_cumulative"],0)
                parent=runner.case_folder(out,0).parent
                runner.atomic(parent/"V065_PROGRESS.json",
                              {"native_attempts":1,"status":"RUNNING_NATIVE"})
                with self.assertRaisesRegex(runner.LongRunBlocked,
                                            "PARTIAL_NATIVE_NEEDS_EXPLICIT_RECOVERY"):
                    runner.run(ctx,F,binary,out,max_native_calls=6)
if __name__=="__main__":
    unittest.main()
