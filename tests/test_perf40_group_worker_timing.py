"""Opt-in timing in the existing worker log; no Native or receipt changes."""
import contextlib
import io
import json
import pathlib
import tempfile
import unittest
from unittest import mock

import v293_local_longrun_session as local


class GroupWorkerTiming(unittest.TestCase):
    def invoke(self, folder, *, trace=False, fail=False, log_fail=False):
        saved={'native_budget':64,'research_profileset_group_size':24,
               'research_cubic24':True,'research_parallel_workers':4}
        context={'bundle':{'prepared':{'scenario':{'scenario':{'combat':{
            'report_options':{'report_details':False,'collect_action_sequence':False}}}}}}}
        prepared={'context':context,'flask':{},'paths':{'output_dir':folder/'out',
                  'native_binary':folder/'dummy','cancel_file':folder/'CANCEL'}}
        def prepare(*args,**kwargs):
            if '_prepare_timing' in kwargs:
                kwargs['_prepare_timing']('V098_PROFILE_BUDGET_BUILD')
            return prepared
        result={'status':'BUDGET_EXHAUSTED','new_native_this_invocation':64}
        stdout,stderr=io.StringIO(),io.StringIO()
        with (mock.patch.object(local.sessions,'worker_lock',return_value=contextlib.nullcontext()),
              mock.patch.object(local,'config',return_value=saved),
              mock.patch.object(local,'requested_execution_mode',return_value=(24,True,4)),
              mock.patch.object(local,'prepare',side_effect=prepare) as prep,
              mock.patch.object(local.durable,'run',return_value=result,
                  side_effect=ValueError('fixture failure') if fail else None) as run,
              contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr)):
            with (mock.patch('builtins.print',side_effect=OSError('log unavailable'))
                  if log_fail else contextlib.nullcontext()):
                code=local.run_worker(folder,64,4,continuous=True,case_timing_trace=trace)
        return code,stdout.getvalue(),stderr.getvalue(),run.call_args,prep.call_args

    def test_trace_records_nonoverlapping_boundaries_without_changing_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=pathlib.Path(tmp)
            off=self.invoke(folder); saved=local.worker_state_path(folder).read_bytes()
            on=self.invoke(folder,trace=True)
            self.assertEqual((off[0],on[0]),(0,0))
            self.assertEqual(off[3],on[3]);self.assertNotIn('case_timing_trace',on[3].kwargs)
            self.assertEqual(saved,local.worker_state_path(folder).read_bytes())
            self.assertEqual(off[1],'');self.assertNotIn('_prepare_timing',off[4].kwargs)
            lines=on[1].splitlines();self.assertEqual(len(lines),2)
            self.assertTrue(lines[0].startswith('V293_WORKER_PREPARE_TIMING '))
            prefix,raw=lines[1].split(' ',1)
            self.assertEqual(prefix,'V293_WORKER_GROUP_RUN_TIMING')
            doc=json.loads(raw);self.assertEqual(doc['schema'],'v293_worker_group_run_timing_v1')
            self.assertEqual(doc['status'],'BUDGET_EXHAUSTED')
            marks=doc['marks'];phases=[m['phase'] for m in marks];values=[m['elapsed_seconds'] for m in marks]
            self.assertEqual(values,sorted(values));self.assertGreaterEqual(values[0],0)
            self.assertEqual(phases[-3:],['V293_GROUP_RUN_BEGIN','V293_GROUP_RUN_END','V293_TERMINAL_STATE_WRITTEN'])
            self.assertLess(phases.index('V293_PREPARE_END'),phases.index('V293_GROUP_RUN_BEGIN'))
            self.assertIn('V098_PROFILE_BUDGET_BUILD',phases)
            self.assertIsInstance(doc['observed_utc_epoch'],float)
            self.assertEqual([p.name for p in folder.iterdir()],['V293_WORKER_STATE.json'])

    def test_failed_run_retains_original_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=pathlib.Path(tmp);code,out,err,*_=self.invoke(folder,trace=True,fail=True)
            self.assertEqual(code,3);self.assertIn('fixture failure',err)
            doc=json.loads(out.splitlines()[-1].split(' ',1)[1]);self.assertEqual(doc['status'],'BLOCKED')
            self.assertEqual(doc['marks'][-1]['phase'],'V293_GROUP_RUN_BLOCKED')
            state=json.loads(local.worker_state_path(folder).read_bytes())
            self.assertEqual(state['status'],'BLOCKED_OR_PARTIAL')
            self.assertEqual(state['reason'],'ValueError:fixture failure')

    def test_log_failure_not_a_calculation_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.invoke(pathlib.Path(tmp),trace=True,log_fail=True)[0],0)

if __name__=='__main__':unittest.main(verbosity=2)
