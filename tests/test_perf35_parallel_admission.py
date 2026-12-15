"""Product-boundary regression: explicit opt-in, no new SimC process."""
import pathlib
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


if __name__=='__main__':unittest.main(verbosity=2)
