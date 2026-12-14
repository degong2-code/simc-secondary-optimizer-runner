"""Focused offline integration: actual v291 orchestration, synthetic subprocess/JSON only."""
import hashlib,json,pathlib,tempfile,unittest
from unittest import mock
import v291_durable_multiscale_native_runner as runner
import lab131_profileset_group as group
from test_p3_hx_durable_longrun_offline import V291LongRun,F,fake_native,fake_ingest_bytes

class GroupIntegration(unittest.TestCase):
    def fixture(self,d):
        return V291LongRun().fixture(d,cap=16)
    def test_existing_policy_hash_and_profile_fallback(self):
        import subprocess
        p=pathlib.Path(runner.search.__file__)
        raw=p.read_bytes()
        self.assertEqual(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),
                         "ca67d5ae6c12ca9528de00c400a925442c093eb6")
        with tempfile.TemporaryDirectory() as d:
            ctx,binary,out=self.fixture(d)
            with mock.patch.object(runner.engine,"execute_one",side_effect=fake_native) as single, mock.patch.object(runner.oil,"ingest_native_bytes",side_effect=fake_ingest_bytes):
                r=runner.run(ctx,F,binary,out,max_native_calls=16,max_new_native_this_invocation=2,research_profileset_group_size=14)
                self.assertEqual(single.call_count,2)
                self.assertEqual(r["completed_cases"],2)
                self.assertEqual(r["experimental_profileset_group"]["group_process_launch_intents"],0)
    def test_actual_group_lifecycle(self):
        # The original fixture uses historical full report. Add explicit lean
        # flags to request output for this offline control test only.
        with tempfile.TemporaryDirectory() as d:
            ctx,binary,out=self.fixture(d)
            original=runner._request
            def request(*a,**k):
                q,p=original(*a,**k)
                q["input"]=q["input"].replace("threads=2","threads=1")
                if "threads=1" not in q["input"].splitlines():
                    q["input"]="\n".join("threads=1" if l.startswith("threads=") else l for l in q["input"].splitlines())+"\n"
                q["input"]+="report_details=0\ncollect_action_sequence=0\n"
                q["input_sha256"]=hashlib.sha256(q["input"].encode()).hexdigest()
                return q,p
            calls=[]
            fail=[True]
            stop=pathlib.Path(d)/"CANCEL"
            def process(args,**kw):
                path=pathlib.Path(args[1]);raw=path.read_bytes()
                calls.append(path)
                # Synthetic JSON2 carrying the projected identity; no DPS evidence.
                import re
                lines=raw.decode().splitlines()
                outputs=[pathlib.Path(l.split("=",1)[1]) for l in lines if l.startswith("json2=")]
                outputs += [pathlib.Path(l.split("+=json2=",1)[1]) for l in lines if "+=json2=" in l]
                if fail[0]:
                    outputs[0].write_text("{}")
                    return mock.Mock(returncode=1)
                for i,p in enumerate(outputs):
                    sim={"options":{"seed":100+i,"iterations":35,"threads":1}}
                    if i==0:
                        sim["profilesets"]={"results":[{"name":"candidate_%03d"%j,
                            "mean":100000+j,"mean_stddev":500,"iterations":35}
                            for j in range(1,len(outputs))]}
                    p.write_text(json.dumps({"slot":i,"sim":sim}))
                stop.write_text("cancel")
                return mock.Mock(returncode=0)
            def ingest(req,raw):
                doc=json.loads(raw)
                return {"case_key":req["case_key"],"native_json_sha256":hashlib.sha256(raw).hexdigest(),
                    "dps_mean":100000+doc["slot"],"dps_sem":500,"dps_samples":34},doc
            kw=dict(max_native_calls=16,max_new_native_this_invocation=4,research_profileset_group_size=14,cancel_file=stop)
            with mock.patch.object(runner,"_request",side_effect=request), mock.patch.object(group.subprocess,"run",side_effect=process), mock.patch.object(group.oil,"ingest_native_bytes",side_effect=ingest), mock.patch.object(runner.engine,"execute_one") as single:
                with self.assertRaisesRegex(ValueError,"LAB131_NATIVE_EXIT"):
                    runner.run(ctx,F,binary,out,**kw)
                self.assertFalse((out/"V291_JOURNAL.jsonl").exists())
                failed=json.loads((out/"V291_PROGRESS.json").read_bytes())
                self.assertEqual(failed["native_attempts_cumulative"],0)
                self.assertEqual(failed["experimental_profileset_group"]["group_candidate_slots_requested_including_retries"],4)
                self.assertTrue((out/"groups/group_00000/attempt_000001/case_000.json").exists())
                fail[0]=False
                original_atomic=group.atomic_bytes
                def crash_before_journal(path,raw):
                    if path.name=="V291_JOURNAL.jsonl":
                        raise OSError("test-only interruption before atomic journal commit")
                    return original_atomic(path,raw)
                with mock.patch.object(group,"atomic_bytes",side_effect=crash_before_journal):
                    with self.assertRaisesRegex(OSError,"before atomic journal"):
                        runner.run(ctx,F,binary,out,**kw)
                self.assertFalse((out/"V291_JOURNAL.jsonl").exists())
                self.assertTrue((out/"groups/group_00000/complete.json").is_file())
                self.assertEqual(len(calls),2)
                stop.unlink()
                r=runner.run(ctx,F,binary,out,**(kw|{"cache_only":True}))
                self.assertEqual(r["completed_cases"],4)
                self.assertEqual(r["native_attempts_cumulative"],4)
                self.assertEqual(r["status"],"PAUSED_CACHE_ONLY")
                self.assertEqual(r["new_native_this_invocation"],0)
                self.assertEqual(r["experimental_profileset_group"]["group_process_launch_intents"],2)
                self.assertEqual(r["experimental_profileset_group"]["group_candidate_slots_requested_including_retries"],8)
                self.assertEqual(len(calls),2)
                self.assertEqual(single.call_count,0)
                rows=runner._load_journal(out/"V291_JOURNAL.jsonl")
                actual_input=calls[-1].read_bytes()
                self.assertTrue(all(x["input_sha256"]==hashlib.sha256(actual_input).hexdigest() for x in rows))
                self.assertEqual(len({x["case_key"] for x in rows}),4)
                journal=out/"V291_JOURNAL.jsonl"
                saved_membership=journal.read_bytes()
                bad=[dict(x) for x in rows];bad[1].pop("profileset_group_start")
                journal.write_bytes(b"".join(runner._journal_line(x) for x in bad))
                with self.assertRaisesRegex(ValueError,"LAB151_GROUP_JOURNAL_MEMBERSHIP_DRIFT"):
                    runner.run(ctx,F,binary,out,**(kw|{"cache_only":True}))
                journal.write_bytes(saved_membership)
                replay=runner.run(ctx,F,binary,out,**(kw|{"max_new_native_this_invocation":0,"cache_only":True}))
                self.assertEqual(replay["completed_cases"],4)
                self.assertEqual(len(calls),2)
                self.assertEqual(runner._load_journal(out/"V291_JOURNAL.jsonl"),rows)
                # Existing pending state plus deleted committed history is
                # corruption, not a supported receipt-before-journal restart.
                journal=out/"V291_JOURNAL.jsonl"
                saved=journal.read_bytes()
                journal.unlink()
                with self.assertRaisesRegex(ValueError,"PENDING_CASE_NOT_CONTIGUOUS"):
                    runner.run(ctx,F,binary,out,**(kw|{"cache_only":True}))
                journal.write_bytes(saved)
                # Normal cancel is observed after one complete group.
                second=out.with_name("normal_cancel")
                paused=runner.run(ctx,F,binary,second,**kw)
                self.assertEqual(paused["status"],"PAUSED_USER_CANCEL")
                self.assertEqual(paused["completed_cases"],4)
                self.assertEqual(paused["new_native_this_invocation"],4)
                self.assertEqual(len(calls),3)
                stop.unlink()
                p=out/"groups/group_00000/attempt_000002/case_001.json"
                p.write_bytes(p.read_bytes()+b" ")
                with self.assertRaisesRegex(ValueError,"GROUP_RECEIPT_DRIFT"):
                    runner.run(ctx,F,binary,out,**kw)
                self.assertEqual(len(calls),3)

    def test_current_product_local_reuse_isolated_and_trace_unchanged(self):
        import v292_portable_native_case_cache as portable
        with tempfile.TemporaryDirectory() as d:
            ctx,binary,out=self.fixture(d)
            with mock.patch.object(runner.engine,"execute_one",side_effect=fake_native), mock.patch.object(runner.oil,"ingest_native_bytes",side_effect=fake_ingest_bytes), mock.patch.object(portable,"reuse_local_verified_prefix",return_value=False) as reuse:
                normal=runner.run(ctx,F,binary,out.with_name("ordinary"),max_native_calls=16,max_new_native_this_invocation=0,local_reuse_root=pathlib.Path(d),case_timing_trace=True)
                self.assertEqual(reuse.call_count,1)
                self.assertEqual(normal["experimental_local_cache_lookup"]["outcome"],"NO_IMPORT")
                self.assertEqual(normal["experimental_local_cache_lookup"]["verified_imported_cases"],0)
                grouped=runner.run(ctx,F,binary,out,max_native_calls=16,max_new_native_this_invocation=0,local_reuse_root=pathlib.Path(d),research_profileset_group_size=14)
                self.assertEqual(reuse.call_count,1)
                self.assertNotIn("experimental_local_cache_lookup",grouped)
                self.assertEqual(grouped["experimental_profileset_group"]["logical_candidate_count"],0)
                with self.assertRaisesRegex(ValueError,"LAB131_EXCLUSIVE"):
                    runner.run(ctx,F,binary,out.with_name("trace_group"),max_native_calls=16,max_new_native_this_invocation=0,case_timing_trace=True,research_profileset_group_size=14)
                self.assertEqual(reuse.call_count,1)
