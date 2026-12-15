"""Product-boundary regression: explicit opt-in, no new SimC process."""
import pathlib
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import lab178_parallel_group as parallel
import v106_user_session_controller as sessions
import v113_local_web_api as web


class ParallelAdmission(unittest.TestCase):
    def controls(self):
        c=sessions.standard_controls(('mage','fire'))
        c.update(report_options={'report_details':False,'collect_action_sequence':False},
                 research_profileset_group_size=24,research_cubic24=True)
        return c

    def test_explicit_input_only_and_distinct_identity(self):
        c=self.controls()
        ordinary=sessions.user_scenario(c)
        self.assertNotIn('research_parallel_workers',ordinary['combat'])
        for count in (2,3,4):
            selected=sessions.user_scenario(dict(c,research_parallel_workers=count))
            self.assertEqual(selected['combat']['research_parallel_workers'],count)
            self.assertNotEqual(sessions.canonical(selected),sessions.canonical(ordinary))
        for count in (True,False,1,5,4.0,'4',None):
            with self.subTest(count=count), self.assertRaises(ValueError):
                sessions.user_scenario(dict(c,research_parallel_workers=count))
        with self.assertRaises(ValueError):
            sessions.user_scenario(dict(c,research_parallel_workers=4,research_cubic24=False))

    def test_wrong_revision_stops_before_source_preparation(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs=web.LocalJobs(pathlib.Path(tmp)/'runs')
            c=dict(self.controls(),research_parallel_workers=4)
            r=web.LongRunStartRequest(controls=c,binary='not-executed',revision='a'*40,
                installed_season_game_build='12.1.7.71423',installed_manifest_sha256='b'*64,
                max_native_calls=64)
            with mock.patch.object(jobs,'prepare_with_internal_special_L') as prepare:
                with self.assertRaises(web.HTTPException) as caught:jobs.longrun_prepare(r)
                self.assertEqual(caught.exception.status_code,422)
                self.assertEqual(caught.exception.detail['code'],'LAB178_UNVERIFIED_SIMC_REVISION')
                self.assertEqual(caught.exception.detail['supported_revision'],parallel.SUPPORTED_REVISION)
                prepare.assert_not_called()

    def test_revision_guard_does_not_change_ordinary_admission(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs=web.LocalJobs(pathlib.Path(tmp)/'runs')
            r=web.LongRunStartRequest(controls=self.controls(),binary='not-executed',revision='a'*40,
                installed_season_game_build='12.1.7.71423',installed_manifest_sha256='b'*64,
                max_native_calls=64)
            with mock.patch.object(jobs,'prepare_with_internal_special_L',side_effect=RuntimeError('reached existing source boundary')) as prepare:
                with self.assertRaisesRegex(RuntimeError,'reached existing source boundary'):jobs.longrun_prepare(r)
                selected=r.model_copy(update={'controls':dict(r.controls,research_parallel_workers=4),
                    'revision':parallel.SUPPORTED_REVISION})
                with self.assertRaisesRegex(RuntimeError,'reached existing source boundary'):jobs.longrun_prepare(selected)
                self.assertEqual(prepare.call_count,2)


    def test_bootstrap_exposes_existing_revision_policy_without_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=web.create_app(root=pathlib.Path(tmp)/'runs')
            route=next(r for r in app.routes if r.path=='/api/v1/bootstrap')
            with mock.patch.object(parallel,'available_cpu_count',return_value=16):
                doc=route.endpoint()
            self.assertEqual(doc['parallel_cpu_capacity'],16)
            self.assertEqual(doc['parallel_supported_revision'],parallel.SUPPORTED_REVISION)

    @unittest.skipUnless(shutil.which('node'),'Node unavailable for UI regression')
    def test_revision_ui_admission_and_preserved_stale_intent(self):
        script=r"""
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('runner/webui/app.js','utf8');
const a=source.indexOf('function parallelRevisionAvailable(){'),
      b=source.indexOf('function setExecutionReviewControls(source){',a);
assert(a>=0&&b>a);
const supported='b'.repeat(40),state={parallelSupportedRevision:supported,parallelCpuCapacity:16};
const workers={value:'1',options:[1,2,3,4].map(n=>({value:String(n)}))};
const nodes={revision:{value:'a'.repeat(40)},'execution-parallel-workers':workers,
  'execution-parallel-capacity':{},'execution-report-mode':{value:'lean'},
  'execution-profileset-size':{value:'64'},'execution-search-method':{value:'cubic24'}};
vm.runInNewContext(source.slice(a,b)+`
  syncExecutionReviewControls();
  assert.equal(workers.options.map(o=>Number(o.disabled)).join(','),'0,1,1,1');
  assert.equal(Object.hasOwn(readExecutionReviewControls(),'research_parallel_workers'),false);
  workers.value='4';syncParallelRevisionAvailability();
  assert.equal(workers.value,'4');
  assert.throws(()=>readExecutionReviewControls(),e=>e.localInputCode==='LAB178_UNVERIFIED_SIMC_REVISION');
  nodes.revision.value=supported;syncExecutionReviewControls();
  assert.equal(workers.options.map(o=>Number(o.disabled)).join(','),'0,0,0,0');
  assert.equal(readExecutionReviewControls().research_parallel_workers,4);
  state.parallelCpuCapacity=3;syncParallelRevisionAvailability();
  assert.equal(workers.options[3].disabled,true);
  assert.throws(()=>readExecutionReviewControls(),/LAB178_LOCAL_CPU_BUDGET_UNAVAILABLE/);
  workers.value='1';assert.equal(Object.hasOwn(readExecutionReviewControls(),'research_parallel_workers'),false);
  state.parallelSupportedRevision=undefined;syncParallelRevisionAvailability();
  assert.equal(workers.options[1].disabled,true);
`,{state,$:id=>nodes[id],workers,nodes,supported,assert,syncReportCheckboxes160(){}});
"""
        result=subprocess.run([shutil.which('node'),'-'],input=script,text=True,
            capture_output=True,cwd=pathlib.Path(__file__).resolve().parents[1],timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=='__main__':unittest.main(verbosity=2)
