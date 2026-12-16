"""Product-boundary regression: explicit opt-in, no new SimC process."""
import pathlib
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import lab178_parallel_group as v1
import parallel_native_contract as parallel
import parallel_extended_contract as extended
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
        for count in (2,3,4,8,16):
            selected=sessions.user_scenario(dict(c,research_parallel_workers=count))
            self.assertEqual(selected['combat']['research_parallel_workers'],count)
            self.assertNotEqual(sessions.canonical(selected),sessions.canonical(ordinary))
        for count in (True,False,1,5,7,9,15,17,4.0,8.0,'4',None):
            with self.subTest(count=count), self.assertRaises(ValueError):
                sessions.user_scenario(dict(c,research_parallel_workers=count))
        with self.assertRaises(ValueError):
            sessions.user_scenario(dict(c,research_parallel_workers=4,research_cubic24=False))

    def test_incomplete_revision_stops_before_source_preparation(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs=web.LocalJobs(pathlib.Path(tmp)/'runs')
            c=dict(self.controls(),research_parallel_workers=4)
            r=web.LongRunStartRequest(controls=c,binary='not-executed',revision='a'*7,
                installed_season_game_build='12.1.7.71423',installed_manifest_sha256='b'*64,
                max_native_calls=64)
            with mock.patch.object(jobs,'prepare_with_internal_special_L') as prepare:
                with self.assertRaises(web.HTTPException) as caught:jobs.longrun_prepare(r)
                self.assertEqual(caught.exception.status_code,422)
                self.assertEqual(caught.exception.detail['code'],'PARALLEL_FULL_SIMC_REVISION_REQUIRED')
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
                    'revision':'b'*40})
                with self.assertRaisesRegex(RuntimeError,'reached existing source boundary'):jobs.longrun_prepare(selected)
                self.assertEqual(prepare.call_count,2)


    def test_bootstrap_exposes_existing_revision_policy_without_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=web.create_app(root=pathlib.Path(tmp)/'runs')
            route=next(r for r in app.routes if r.path=='/api/v1/bootstrap')
            with mock.patch.object(parallel,'available_cpu_count',return_value=16):
                doc=route.endpoint()
            self.assertEqual(doc['parallel_cpu_capacity'],16)
            self.assertEqual(doc['parallel_contract'],parallel.CONTRACT)
            self.assertEqual(doc['parallel_supported_workers'],[2,3,4,8,16])

    def test_sealed_executor_selection_preserves_historical_v1(self):
        revision='c'*40
        adapter,mode=parallel.select(revision,4)
        self.assertIs(adapter,parallel)
        self.assertEqual(parallel.select(revision,4,mode),(adapter,mode))
        old={"schema":v1.SCHEMA,"workers":4,"child_threads":1,
             "source_sha256":v1.sha(pathlib.Path(v1.__file__).read_bytes()),
             "requested_iterations_preserved":True,"counted_samples_preserved":True}
        self.assertIs(parallel.select(v1.SUPPORTED_REVISION,4,old)[0],v1)
        self.assertIs(parallel.select(v1.SUPPORTED_REVISION,4)[0],parallel)
        for stale in (old,dict(mode,source_sha256='0'*64),
                      dict(mode,validator_source_sha256='0'*64),
                      dict(mode,contract='unknown')):
            with self.subTest(stale=stale),self.assertRaises(ValueError):
                parallel.select(revision,4,stale)

    def test_extended_seals_and_old_identity(self):
        revision='c'*40
        for count in (2,3,4):
            self.assertEqual(extended.select(revision,count),parallel.select(revision,count))
        old={"schema":v1.SCHEMA,"workers":4,"child_threads":1,
             "source_sha256":v1.sha(pathlib.Path(v1.__file__).read_bytes()),
             "requested_iterations_preserved":True,"counted_samples_preserved":True}
        self.assertIs(extended.select(v1.SUPPORTED_REVISION,4,old)[0],v1)
        for count in (8,16):
            adapter,mode=extended.select(revision,count)
            self.assertIs(adapter,extended)
            self.assertEqual(mode["contract"],extended.CONTRACT)
            self.assertEqual(extended.select(revision,count,mode),(adapter,mode))
            for bad in (old,parallel.select(revision,4)[1],dict(mode,workers=4),
                        dict(mode,source_sha256='0'*64),dict(mode,validator_source_sha256='0'*64)):
                with self.assertRaises(ValueError):extended.select(revision,count,bad)
            with self.assertRaises(ValueError):extended.select(revision[:7],count)
        for count in (True,False,1,5,7,9,15,17,8.0,'8',None):
            with self.assertRaises(ValueError):extended.select(revision,count)

    @unittest.skipUnless(shutil.which('node'),'Node unavailable for UI regression')
    def test_revision_ui_admission_and_preserved_stale_intent(self):
        script=r"""
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('runner/webui/app.js','utf8');
const a=source.indexOf('function parallelRevisionAvailable(){'),
      b=source.indexOf('function setExecutionReviewControls(source){',a);
assert(a>=0&&b>a);
const supported='b'.repeat(40),state={parallelContract:'native_result_validated_v2',parallelCpuCapacity:16};
const workers={value:'1',options:[1,2,3,4,8,16].map(n=>({value:String(n)}))};
const buttons=workers.options.map(o=>({dataset:{executionWorker:o.value},setAttribute(k,v){this[k]=v;}}));
const nodes={revision:{value:'a'.repeat(7)},'execution-parallel-workers':workers,
  'execution-method-choice':{value:'',options:[{value:'cubic24:64'}],querySelectorAll:()=>[]},
  'execution-method-note':{},'execution-worker-choices':{querySelectorAll:()=>buttons},
  'execution-setting-conflict':{},'execution-setting-conflict-text':{},'execution-use-lean':{},
  'execution-parallel-capacity':{},'execution-report-mode':{value:'lean'},
  'execution-profileset-size':{value:'64'},'execution-search-method':{value:'cubic24'}};
vm.runInNewContext(source.slice(a,b)+`
  syncExecutionReviewControls();
  assert.equal(workers.options.map(o=>Number(o.disabled)).join(','),'0,1,1,1,1,1');
  assert.equal(buttons.map(o=>Number(o.disabled)).join(','),'0,1,1,1,1,1');
  assert.equal(nodes['execution-method-choice'].value,'cubic24:64');
  assert.equal(buttons[0]['aria-pressed'],'true');
  assert.equal(Object.hasOwn(readExecutionReviewControls(),'research_parallel_workers'),false);
  workers.value='4';syncParallelRevisionAvailability();
  assert.equal(workers.value,'4');
  assert.equal(nodes['execution-setting-conflict'].hidden,false);
  assert.equal(buttons[3]['aria-pressed'],'true');
  assert.throws(()=>readExecutionReviewControls(),e=>e.localInputCode==='EXECUTION_SETTINGS_CONFLICT');
  nodes.revision.value=supported;syncExecutionReviewControls();
  assert.equal(workers.options.map(o=>Number(o.disabled)).join(','),'0,0,0,0,1,1');
  assert.equal(readExecutionReviewControls().research_parallel_workers,4);
  state.parallelSupportedWorkers=[2,3,4,8,16];syncParallelRevisionAvailability();
  assert.equal(workers.options.map(o=>Number(o.disabled)).join(','),'0,0,0,0,0,0');
  assert.equal(buttons.map(o=>Number(o.disabled)).join(','),'0,0,0,0,0,0');
  workers.value='16';assert.equal(readExecutionReviewControls().research_parallel_workers,16);
  state.parallelCpuCapacity=8;syncParallelRevisionAvailability();
  assert.equal(workers.value,'16');
  assert.throws(()=>readExecutionReviewControls(),e=>e.localInputCode==='EXECUTION_SETTINGS_CONFLICT');
  workers.value='8';assert.equal(readExecutionReviewControls().research_parallel_workers,8);
  workers.value='4';
  state.parallelCpuCapacity=3;syncParallelRevisionAvailability();
  assert.equal(workers.options[3].disabled,true);
  assert.throws(()=>readExecutionReviewControls(),e=>e.localInputCode==='EXECUTION_SETTINGS_CONFLICT');
  workers.value='1';assert.equal(Object.hasOwn(readExecutionReviewControls(),'research_parallel_workers'),false);
  state.parallelContract=undefined;syncParallelRevisionAvailability();
  assert.equal(workers.options[1].disabled,true);
`,{state,$:id=>nodes[id],workers,nodes,buttons,supported,assert,syncReportCheckboxes160(){}});
"""
        result=subprocess.run([shutil.which('node'),'-'],input=script,text=True,
            capture_output=True,cwd=pathlib.Path(__file__).resolve().parents[1],timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=='__main__':unittest.main(verbosity=2)
