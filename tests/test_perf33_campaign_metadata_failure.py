"""Check the actual A/B campaign SQLite lifecycle; no Native or real gear admission."""
from __future__ import annotations
import pathlib
import tempfile
import unittest
from unittest import mock

import ssfindout_addon_a_execution as lifecycle
import v106_user_session_controller as core
import v113_local_web_api as web


class CampaignFailureCleanup(unittest.TestCase):
    def fixture(self, root, schema):
        request=web.LongRunStartRequest(
            controls={"special_items":[{"item_id":9001}]},
            binary="not-executed",revision="a"*40,
            installed_season_game_build="12.1.7.71424",
            installed_manifest_sha256="b"*64)
        folder=root/"campaign"
        mode="trinkets" if schema==lifecycle.A_SCHEMA else "talents"
        lifecycle._create_campaign(folder,[{
            "ordinal":1,"locks":{},"start_request":request.model_dump(mode="json")
        }],mode=mode,schema=schema)
        with lifecycle._open(folder,schema=schema) as db:
            lifecycle._set(db,1,"PREPARED",sid="1"*20)
        owner=lifecycle._CampaignItemMetadataOwner()
        memo=owner.acquire(folder,schema,request)
        jobs=mock.Mock()
        jobs.folder.return_value=root/"session"
        jobs.shared_calculation_lane=False
        return folder,request,owner,memo,jobs

    def test_status_and_launch_failures_clear_without_changing_checkpoint(self):
        for schema in (lifecycle.A_SCHEMA,lifecycle.B_SCHEMA):
            for boundary in ("status","source","launch"):
                with self.subTest(schema=schema,boundary=boundary), tempfile.TemporaryDirectory() as tmp:
                    folder,request,owner,memo,jobs=self.fixture(pathlib.Path(tmp),schema)
                    problem=RuntimeError("fixture "+boundary)
                    with (mock.patch.object(lifecycle,"_inspect",return_value=("NOT_STARTED",None)) as inspect,
                          mock.patch.object(lifecycle,"_verify_launch_source") as verify):
                        if boundary=="status":inspect.side_effect=problem
                        if boundary=="source":verify.side_effect=problem
                        if boundary=="launch":jobs.longrun_launch.side_effect=problem
                        with self.assertRaises(RuntimeError) as caught:
                            lifecycle.advance(folder,jobs,schema=schema,_item_metadata_owner=owner)
                        self.assertIs(caught.exception,problem)
                        row=lifecycle.campaign_current(folder,schema=schema)
                        self.assertEqual(row["state"],"LAUNCHING" if boundary=="launch" else "PREPARED")
                        self.assertEqual(jobs.longrun_launch.call_count,int(boundary=="launch"))
                        jobs.longrun_prepare.assert_not_called()
                        self.assertIsNone(owner._entry)
                        self.assertIsNot(owner.acquire(folder,schema,request),memo)
                        if boundary=="launch":
                            # Launch intent remains held for reconciliation, never retried blindly.
                            self.assertEqual(lifecycle.advance(folder,jobs,schema=schema,_item_metadata_owner=owner)["state"],"HELD")
                            jobs.longrun_launch.assert_called_once()

    def test_normal_poll_and_busy_lock_do_not_discard_observation(self):
        for schema in (lifecycle.A_SCHEMA,lifecycle.B_SCHEMA):
            with self.subTest(schema=schema), tempfile.TemporaryDirectory() as tmp:
                folder,request,owner,memo,jobs=self.fixture(pathlib.Path(tmp),schema)
                with mock.patch.object(lifecycle,"_inspect",return_value=("ACTIVE",None)):
                    self.assertEqual(lifecycle.advance(folder,jobs,schema=schema,_item_metadata_owner=owner)["state"],"ACTIVE")
                    self.assertIs(owner.acquire(folder,schema,request),memo)
                    # Rejected concurrent request never owns the campaign lock.
                    with core.worker_lock(folder):
                        with self.assertRaisesRegex(core.SessionBlocked,"V106_SAME_SESSION_ALREADY_RUNNING"):
                            lifecycle.advance(folder,jobs,schema=schema,_item_metadata_owner=owner)
                    self.assertIs(owner.acquire(folder,schema,request),memo)
                jobs.longrun_prepare.assert_not_called()
                jobs.longrun_launch.assert_not_called()

    def test_failure_in_another_campaign_does_not_discard_current_owner(self):
        for schema in (lifecycle.A_SCHEMA,lifecycle.B_SCHEMA):
            with self.subTest(schema=schema), tempfile.TemporaryDirectory() as tmp:
                root=pathlib.Path(tmp)
                folder,request,owner,memo,jobs=self.fixture(root,schema)
                other=root/"other"
                newer=owner.acquire(other,schema,request)
                self.assertIsNot(newer,memo)
                with mock.patch.object(lifecycle,"_inspect",side_effect=RuntimeError("fixture status")):
                    with self.assertRaisesRegex(RuntimeError,"fixture status"):
                        lifecycle.advance(folder,jobs,schema=schema,_item_metadata_owner=owner)
                self.assertIs(owner.acquire(other,schema,request),newer)


if __name__=="__main__":unittest.main(verbosity=2)
