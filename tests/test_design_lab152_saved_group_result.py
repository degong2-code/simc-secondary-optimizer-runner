"""Lab152 read-only integration with real group writer/consumer, synthetic JSON2."""
import copy
import io
import json
import pathlib
import shutil
import tempfile
import unittest
import zipfile
from unittest import mock

import lab131_profileset_group as group
import parallel_extended_contract as extended
import v291_durable_multiscale_native_runner as durable
import v293_local_longrun_session as local
import v063_numeric_injection as numeric

S=numeric.STATS
def vec(*v):
    return dict(zip(S,v))

def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(group.canonical(obj))


class SavedGroupResult(unittest.TestCase):
    def fixture(self,d,winner=1,ordinary=False,identity_variant=None,workers=None):
        rev="0123456789abcdef0123456789abcdef01234567"
        user={"character":{"talents":"test_talent"}}
        identity={"schema":local.sessions.SCHEMA,"user":user,
                  "simc_binary_sha256":"a"*64,"simc_revision":rev}
        if identity_variant is not None:
            identity["test_source_variant"]=identity_variant
        folder=pathlib.Path(d)/local.sessions.sha(local.sessions.canonical(identity).encode("utf8"))[:20]
        folder.mkdir()
        write(folder/"V106_SESSION_IDENTITY.json",identity)
        write(folder/"user.json",user)
        write(folder/"generated/manifest.json",{})
        budget=64 if workers is not None else 16
        iterations=56 if workers is not None else 35
        saved={"schema":local.SCHEMA,"native_budget":budget,
               "manifest_sha256":local.source_identity(folder)}
        if workers is not None:
            saved.update(research_profileset_group_size=64,research_cubic24=True,
                         research_parallel_workers=workers,scout_iterations=56)
        write(local.config_path(folder),saved)
        out=local.stage_path(folder,budget)/"simc_results"
        out.mkdir(parents=True)
        F=vec(0,0,0,165)
        O=vec(16,16,0,0)
        R=vec(70,0,0,0)
        ext={"known_vector":R,"slots":[],"unknown_slots":[],"outside_T":True}
        bases=[vec(600,800,1000,600),vec(1000,700,800,500)]
        if workers is not None:bases=[vec(600+40*i,800-40*i,1000,600) for i in range(8)]
        ctx={"binary_sha256":identity["simc_binary_sha256"],"revision":rev,
             "scenario_digest":"b"*64,"source_profile_sha256":"c"*64,
             "base_B":3000,"approved_final_T":3032,"oil_vector":O,
             "oil_hands":["main_hand"],"oil_temporary_enchant":"test_oil",
             "external_trinkets":ext}
        seal={"schema":durable.SCHEMA,"max_native_calls":budget,"B":3000,
              "statistical_confidence":0.95,"context":ctx,"flask_F":F,
              "experimental_profileset_group":{"schema":group.SCHEMA,
               "max_group_size":64,"ordinary_portable_cache_admission":False}}
        if workers is not None:
            _,mode=extended.select(rev,workers)
            seal["experimental_profileset_parallel"]=mode
        write(out/"V291_SESSION.json",seal)
        requests=[];plans=[]
        for i,base in enumerate(bases[:1] if ordinary else bases):
            final={s:base[s]+O[s] for s in S}
            full={s:final[s]+R[s] for s in S}
            rating={s:full[s]-F[s] for s in S}
            path=durable.case_folder(out,i)/"result.json"
            source="mage=test\nspec=fire\ntalents=test_talent\nthreads=1\nreport_details=0\ncollect_action_sequence=0\niterations="+str(iterations)+"\n"
            source+="".join("gear_"+s+"="+str(rating[s])+"\n" for s in S)
            source+="json2="+str(path)+"\n"
            requests.append({"schema":durable.oil.port.SCHEMA,
                "rating_semantics":"STATIC_CHMV_C_V1","case_key":str(i+1)*64,
                "input":source,"input_sha256":group.sha(source.encode()),
                "json2_location":str(path),"raw_gear_override":rating,
                "iterations":iterations,"simc_binary_sha256":ctx["binary_sha256"],
                "scenario_digest":ctx["scenario_digest"],"native_revision":rev,
                "target":final,"v092_base_target":base,"v092_base_B":3000,
                "v092_final_T":3032,"static_flask_F_vector":F,
                "v091_expected_temporary_enchant":"test_oil",
                "v091_oil_hands":["main_hand"],"v091_declaration_O":O,
                "external_trinkets":ext,"native_static_target_including_known_trinkets":full})
            plans.append({"index":i,"phase":"scout","target":base,"iterations":iterations})
        means=[110000 if winner==i else 100000 for i in range(len(requests))]
        def document(i):
            threads=workers if i==0 and workers is not None else 1
            sim={"options":{"seed":100+i,"iterations":iterations+threads-1,"threads":threads,
                            "target_error":0,"deterministic":0},
                 "players":[{"temporary_enchant":"test_oil","collected_data":{
                 "buffed_stats":{"stats":requests[i]["target"]},
                 "dps":{"count":iterations-1,"mean":means[i],"mean_std_dev":500}}}]}
            if i==0 and not ordinary:
                sim["profilesets"]={"results":[{"name":"candidate_%03d"%j,"mean":means[j],
                   "mean_stddev":500,"iterations":iterations} for j in range(1,len(requests))]}
            return {"report_version":"2.0.0","git_revision":rev,"sim":sim}
        if ordinary:
            case=durable.case_folder(out,0)
            case.mkdir(parents=True)
            req=requests[0]
            raw=group.canonical(document(0))
            actual,doc=durable.oil.ingest_native_bytes(req,raw)
            actual["simc_seed"]=100
            (case/"input.simc").write_bytes(req["input"].encode())
            (case/"result.json").write_bytes(raw)
            write(case/"native_receipt.json",actual)
            rows=[durable._compact(req,actual,"NEW_NATIVE",plans[0])]
            attempt=case
        else:
            # Actual group writer, not handcrafted manifest/receipt.
            root=group.group_root(out,0)
            def process(args,**kwargs):
                attempt=pathlib.Path(args[1]).parent
                for i in range(len(requests)):
                    write(attempt/("case_%03d.json"%i),document(i))
                return mock.Mock(returncode=0)
            binary=folder/"dummy"
            with mock.patch.object(extended,"available_cpu_count",return_value=16), \
                    mock.patch.object(group.subprocess,"run",side_effect=process) as proc:
                adapter=group if workers is None else extended
                projected,actuals,fresh=adapter.execute_or_replay(root,plans,requests,binary,
                    **({"workers":workers} if workers is not None else {}))
                self.assertTrue(fresh)
                self.assertEqual(proc.call_count,1)
            rows=[durable._compact(q,a,"NEW_NATIVE",p)|{"profileset_group_start":0}
                  for q,a,p in zip(projected,actuals,plans)]
            attempt=root/"attempt_000001"
        (out/"V291_JOURNAL.jsonl").write_bytes(b"".join(durable._journal_line(r) for r in rows))
        row=rows[winner]
        summary={"final_T":3032,"underlying_B":3000,"fixed_O":O,
                 "observed_best_T":row["final_T"],"observed_best_dps":row["dps_mean"],
                 "observed_best_sem":row["dps_sem"],"material_alternatives":[],
                 "observed_unique_targets":len(rows)}
        report={"summary":summary,"confidence_for_display":0.95,
                "no_global_optimum_proof":True,"status":"PAUSED_INVOCATION_NATIVE_BUDGET",
                "base_B":3000,"fixed_O":O,"final_T":3032,
                "completed_cases":len(rows),"native_attempts_cumulative":len(rows)}
        if workers is not None:report["experimental_profileset_parallel"]=mode
        write(out/"V291_RESULT.json",report)
        return folder,out,attempt,rows,requests

    def snapshot(self,folder):
        return {str(p.relative_to(folder)):group.sha(p.read_bytes())
                for p in folder.rglob("*") if p.is_file()}

    def test_child_winner_context_and_export_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            folder,out,attempt,rows,requests=self.fixture(d)
            before=self.snapshot(folder)
            with mock.patch.object(group.subprocess,"run",side_effect=AssertionError("Native forbidden")),                  mock.patch.object(local,"prepare",side_effect=AssertionError("Rebuild forbidden")):
                for _ in range(2):
                    c=local.result_context(folder)
                    self.assertEqual(c["profileset_evidence"]["slot"],1)
                    self.assertEqual(c["raw_gear_override"],{s:str(requests[1]["raw_gear_override"][s]) for s in S})
                    self.assertEqual(c["user_result"]["observed_first_choice"]["absolute_rating_T"],rows[1]["final_T"])
                    self.assertEqual(c["user_result"]["confidence_level"],.95)
                    self.assertFalse(c["user_result"]["global_optimum_proven"])
                    z=zipfile.ZipFile(io.BytesIO(local.export_best(folder,rows[1]["case_key"],2)))
                    with z:
                        self.assertEqual(set(z.namelist()),{"candidate.simc","executed_batch.simc","result.json","observation.json"})
                        self.assertEqual(z.read("candidate.simc"),requests[1]["input"].encode())
                        self.assertEqual(z.read("executed_batch.simc"),(attempt/"input.simc").read_bytes())
                        self.assertEqual(z.read("result.json"),(attempt/"case_001.json").read_bytes())
                        meta=json.loads(z.read("observation.json"))
                        self.assertFalse(meta["candidate_profile_executed"])
                        self.assertTrue(meta["executed_batch_original_bytes"])
                        self.assertEqual(meta["profileset_evidence"]["slot"],1)
                        for name,sha in meta["sha256"].items():
                            self.assertEqual(group.sha(z.read(name)),sha)
                with self.assertRaisesRegex(ValueError,"V959_RESULT_CONTEXT_CHANGED"):
                    local.export_best(folder,rows[0]["case_key"],2)
            self.assertEqual(before,self.snapshot(folder))

    def test_extended_parent_and_child_export(self):
        for workers in (8,16):
            for winner in (0,7):
                with self.subTest(workers=workers,winner=winner), tempfile.TemporaryDirectory() as d:
                    folder,out,attempt,rows,requests=self.fixture(d,winner=winner,workers=workers)
                    before=self.snapshot(folder)
                    with mock.patch.object(group.subprocess,"run",side_effect=AssertionError("Native forbidden")):
                        c=local.result_context(folder)
                        self.assertEqual(c["profileset_evidence"]["slot"],winner)
                        with zipfile.ZipFile(io.BytesIO(local.export_best(folder,rows[winner]["case_key"],8))) as z:
                            self.assertEqual(z.read("candidate.simc"),requests[winner]["input"].encode())
                            self.assertEqual(z.read("executed_batch.simc"),(attempt/"input.simc").read_bytes())
                            self.assertEqual(z.read("result.json"),(attempt/("case_%03d.json"%winner)).read_bytes())
                    self.assertEqual(before,self.snapshot(folder))

    def test_parent_winner(self):
        with tempfile.TemporaryDirectory() as d:
            folder,out,attempt,rows,requests=self.fixture(d,winner=0)
            c=local.result_context(folder)
            self.assertEqual(c["profileset_evidence"]["slot"],0)
            self.assertEqual(c["raw_gear_override"],{s:str(requests[0]["raw_gear_override"][s]) for s in S})
            with zipfile.ZipFile(io.BytesIO(local.export_best(folder,rows[0]["case_key"],2))) as z:
                self.assertEqual(z.read("result.json"),(attempt/"case_000.json").read_bytes())

    def test_ordinary_export_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            folder,out,case,rows,requests=self.fixture(d,winner=0,ordinary=True)
            c=local.result_context(folder)
            self.assertNotIn("profileset_evidence",c)
            with zipfile.ZipFile(io.BytesIO(local.export_best(folder,rows[0]["case_key"],1))) as z:
                self.assertEqual(set(z.namelist()),{"input.simc","result.json","observation.json"})
                self.assertEqual(z.read("input.simc"),requests[0]["input"].encode())
                self.assertTrue(json.loads(z.read("observation.json"))["original_bytes"])

    def test_reject_changed_raw_batch_slot_and_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            folder,out,attempt,rows,requests=self.fixture(d)
            for name in ("case_001.json","case_000.json","input.simc"):
                path=attempt/name
                old=path.read_bytes()
                path.write_bytes(old+b" ")
                with self.assertRaisesRegex(ValueError,"LAB152_"):
                    local.result_context(folder)
                path.write_bytes(old)
            path=out/"V291_JOURNAL.jsonl"
            old=path.read_bytes()
            bad=copy.deepcopy(rows)
            bad[1]["profileset_group_start"]=1
            path.write_bytes(b"".join(durable._journal_line(r) for r in bad))
            with self.assertRaisesRegex(ValueError,"LAB152_"):
                local.result_context(folder)
            path.write_bytes(old)
            path=attempt.parent/"plan.json"
            old=path.read_bytes()
            bad=json.loads(old);bad["ordinary_input_sha256"][1]="0"*64
            write(path,bad)
            with self.assertRaisesRegex(ValueError,"LAB152_"):
                local.result_context(folder)
            path.write_bytes(old)
            self.assertEqual(local.result_context(folder)["profileset_evidence"]["slot"],1)

    def test_relocated_session_allowed_but_foreign_session_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            parent=pathlib.Path(d)
            first=parent/"first";first.mkdir()
            second=parent/"second";second.mkdir()
            folder,out,_,rows,_=self.fixture(first)
            moved=parent/"moved"/folder.name
            shutil.copytree(folder,moved)
            self.assertEqual(local.result_context(moved)["profileset_evidence"]["slot"],1)
            other,other_out,_,_,_=self.fixture(second,identity_variant="other-source")
            shutil.rmtree(other_out)
            shutil.copytree(out,other_out)
            with self.assertRaisesRegex(ValueError,"LAB152_BATCH_SESSION_PATH"):
                local.result_context(other)
