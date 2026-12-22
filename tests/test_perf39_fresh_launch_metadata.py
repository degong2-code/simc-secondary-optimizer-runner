"""Fresh deferred A launch borrows only in-process item parse; no Native."""
from __future__ import annotations
import json
import pathlib
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

import ssfindout_addon_a_execution as campaign
import v098_target_user_scenario_bootstrap as bootstrap
import v096_unified_product_entry as entry
import v293_local_longrun_session as local
import v113_local_web_api as web


class FreshLaunchMetadata(unittest.TestCase):
    def test_web_creation_timing_preserves_plan_and_is_diagnostic_only(self):
        import sys
        from fastapi.testclient import TestClient
        import ssfindout_addon_a_web as extension
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            controls=web.sessions.standard_controls(('mage','frost'))
            controls.update(talents='fixture',trinket_ids=[11,22],embellishments=[
                {'slot':'wrists','item_id':9001,'ilevel':334,'options':{'crafted_stats':'49/36','embellishment':'test_effect'}},
                {'slot':'feet','item_id':9002,'ilevel':334,'options':{'crafted_stats':'49/36','embellishment':'test_effect'}}])
            req=web.LongRunStartRequest(controls=controls,binary='fixture',revision='b'*40,
                installed_season_game_build='1.2.3.4',installed_manifest_sha256='a'*64)
            payload={'base_request':req.model_dump(mode='json'),'trinket_ids':[11,22,33],'mode':'trinkets'}
            expected_folder=root/'untimed'
            count=campaign.create_campaign(expected_folder,payload['base_request'],[11,22,33],mode='trinkets',sessions_root=root/'sessions')
            expected=campaign.campaign_status(expected_folder)
            self.assertFalse((expected_folder/"V_ADDON_A_PHASE_TIMINGS.jsonl").exists())
            app=web.create_app(root=root/'sessions',token='test-timing',optional_web_extension=extension)
            headers={'x-simc-local-token':'test-timing'}
            with TestClient(app,base_url="http://127.0.0.1:8765",headers=headers) as client:
                with (mock.patch.object(app.state.jobs,'longrun_prepare',side_effect=AssertionError("PREPARE_FORBIDDEN")),
                      mock.patch.object(app.state.jobs,'longrun_launch',side_effect=AssertionError("NATIVE_FORBIDDEN"))):
                    response=client.post(extension.PREFIX+"/campaigns",json=payload)
                    self.assertEqual(response.status_code,200,response.text)
                    doc=response.json();folder=app.state.jobs.root/'_addon_a_campaigns'/doc['campaign_id']
                    self.assertEqual(doc['planned_count'],count)
                    self.assertEqual(doc['status'],extension._safe_view(expected))
                    rows=[json.loads(line) for line in (folder/"V_ADDON_A_PHASE_TIMINGS.jsonl").read_text().splitlines()]
                    self.assertEqual(len(rows),1)
                    row=rows[0]
                    self.assertEqual((row['ordinal'],row['phase'],row['planned_count']),(0,"CAMPAIGN_CREATED",count))
                    self.assertEqual(row['python_implementation'],sys.implementation.name)
                    self.assertEqual(row['python_version'],list(sys.version_info[:3]))
                    self.assertEqual([r['stage'] for r in row['marks']],[
                        'PLAN_DB_OPEN','PLAN_ITERATION_BEGIN','PLAN_FIRST_CANDIDATE','PLAN_ITERATION_END',
                        'PLAN_COMMITTED','CREATE_STATUS_READY'])
                    offsets=[r['offset_seconds'] for r in row['marks']]
                    self.assertEqual(offsets,sorted(offsets))
                    self.assertLessEqual(offsets[-1],row['elapsed_seconds'])
                    # A diagnostic file open failure cannot prevent plan
                    # publication; normal create failure leaves no new folder.
                    original_open=pathlib.Path.open
                    def failed_open(path,*args,**kwargs):
                        if path.name=="V_ADDON_A_PHASE_TIMINGS.jsonl":raise OSError("diagnostic unavailable")
                        return original_open(path,*args,**kwargs)
                    with mock.patch.object(pathlib.Path,'open',failed_open):
                        response=client.post(extension.PREFIX+"/campaigns",json=payload)
                    self.assertEqual(response.status_code,200,response.text)
                    self.assertEqual(response.json()['status'],doc['status'])
                    dirs=set((app.state.jobs.root/'_addon_a_campaigns').iterdir())
                    response=client.post(extension.PREFIX+"/campaigns",json={**payload,'trinket_ids':[11]})
                    self.assertNotEqual(response.status_code,200)
                    self.assertEqual(dirs,set((app.state.jobs.root/'_addon_a_campaigns').iterdir()))

    def test_existing_only_owner_no_allocation_or_scope_switch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);owner=campaign._CampaignItemMetadataOwner()
            req=SimpleNamespace(installed_season_game_build='1.2.3.4',
                installed_manifest_sha256='a'*64,binary='fixture',revision='b'*40,
                controls={'special_items':[{}]})
            self.assertIsNone(owner.acquire(root,campaign.A_SCHEMA,req,existing_only=True))
            self.assertIsNone(owner._entry)
            memo=owner.acquire(root,campaign.A_SCHEMA,req)
            self.assertIs(owner.acquire(root,campaign.A_SCHEMA,req,existing_only=True),memo)
            for folder,schema in ((root/'other',campaign.A_SCHEMA),(root,campaign.B_SCHEMA),
                                  (root,campaign.A_RESEARCH_SCHEMA)):
                self.assertIsNone(owner.acquire(folder,schema,req,existing_only=True))
                self.assertIs(owner._entry[1],memo)
            req.revision='c'*40
            self.assertIsNone(owner.acquire(root,campaign.A_SCHEMA,req,existing_only=True))
            self.assertIs(owner._entry[1],memo)
            owner.clear(root,campaign.A_SCHEMA)
            self.assertIsNone(owner.acquire(root,campaign.A_SCHEMA,req,existing_only=True))

    def test_actual_campaign_checkpoint_only_fresh_deferred_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);folder=root/'campaign';owner=campaign._CampaignItemMetadataOwner()
            controls=web.sessions.standard_controls(('mage','frost'))
            controls.update(talents='fixture',trinket_ids=[11,22],embellishments=[
                {'slot':'wrists','item_id':9001,'ilevel':334,'options':{'crafted_stats':'49/36','embellishment':'test_effect'}},
                {'slot':'feet','item_id':9002,'ilevel':334,'options':{'crafted_stats':'49/36','embellishment':'test_effect'}}])
            req=web.LongRunStartRequest(controls=controls,binary='fixture',revision='b'*40,
                installed_season_game_build='1.2.3.4',installed_manifest_sha256='a'*64)
            campaign.create_campaign(folder,req.model_dump(mode='json'),[11,22,33],mode='trinkets')
            jobs=mock.Mock();jobs.root=root;sid='f'*20;prepared={}
            jobs.folder.return_value=root/sid
            def prepare(request,**kwargs):
                prepared['memo']=kwargs['_campaign_item_metadata']
                user=web.sessions.user_scenario(request.controls,allow_inherent_variable=True,default_ordinary_combat=True)
                jobs.inputs.return_value={'session_id':sid,'user':user,'current_season_product':True,
                    'installed_season_game_build':request.installed_season_game_build,
                    'installed_manifest_sha256':request.installed_manifest_sha256,'revision':request.revision,
                    'verified_oil_item_ids_by_hand':{h:123 for h in user['oil_hands']}}
                return {'session_id':sid,'native_attempt_ceiling_cumulative':request.max_native_calls,
                        'new_dps_native_calls':0,'worker_validation_deferred':True}
            jobs.longrun_prepare.side_effect=prepare;jobs.is_active.return_value=False
            def step(**kw):return campaign.advance(folder,jobs,defer_worker_validation=True,_item_metadata_owner=owner,**kw)
            with (mock.patch.object(campaign,'_inspect',return_value=('NOT_STARTED',None)) as inspect,
                  mock.patch.object(campaign,'_verify_launch_source') as verify):
                self.assertEqual(step()['state'],'PREPARED')
                self.assertEqual(step()['state'],'ACTIVE')
                self.assertIs(jobs.longrun_launch.call_args.kwargs['_campaign_item_metadata'],prepared['memo'])
                verify.assert_called_once()
                inspect.return_value=('PAUSED',None)
                self.assertEqual(step(resume=True)['state'],'ACTIVE')
                self.assertNotIn('_campaign_item_metadata',jobs.longrun_launch.call_args.kwargs)
                self.assertIsNone(owner._entry)

    def fixture(self,folder):
        generated=folder/'generated';generated.mkdir(parents=True)
        external=folder/'external';external.mkdir()
        for name in ('static.json','simc.exe','installed.json'):
            (external/name).write_bytes(b'fixture')
        manifest={'schema':entry.SCHEMA,'native_limit':6,
                  'profile_simc':'profile.simc','scenario_json':'scenario.json',
                  'fillers_json':'fillers.json','output_dir':'simc_results','cancel_file':'CANCEL',
                  'native_binary':str(external/'simc.exe'),'static_cache_json':str(external/'static.json'),
                  entry.SELECTED_FRESH_SEASON_FIELD:{'installed_environment_path':str(external/'installed.json')}}
        (generated/'manifest.json').write_text(json.dumps(manifest),encoding='utf8')
        (generated/'scenario.json').write_text(json.dumps({'runtime':{'max_native_calls':6}}),encoding='utf8')
        (generated/'profile.simc').write_bytes(b'mage=fixture\n')
        (generated/'fillers.json').write_bytes(b'[]\n')
        stage=local.stage_path(folder,64)
        result={'plan':{'budget_source':'ADMITTED_SELECTED_FRESH_SEASON_B8_V436',
                        'selected_source_replay_recomputed_at_native_entry':True},
                'paths':{'output_dir':stage/'simc_results','cancel_file':stage/'CANCEL'},
                'context':{'identity':{'scout_iterations':56},'bundle':{'prepared':{
                    'scenario':{'scenario':{'runtime':{'max_native_calls':64}}}}}}}
        return stage,result

    def test_fresh_stage_then_established_stage_reauthenticates_without_memo(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=pathlib.Path(tmp);stage,result=self.fixture(folder)
            memo=bootstrap._SelectedPreparationItemMetadata()
            with mock.patch.object(entry,'source',return_value=result) as source:
                self.assertEqual(local.establish(folder,64,_plan_replay_item_metadata=memo),result)
                source.assert_called_once_with(stage/'manifest.json',_plan_replay_item_metadata=memo)
                self.assertEqual(local.config(folder)['native_budget'],64)
                before={p.name:p.read_bytes() for p in stage.iterdir()}
                self.assertEqual(local.prepare(folder,64,_plan_replay_item_metadata=memo),result)
                source.assert_called_with(stage/'manifest.json')
                self.assertEqual(before,{p.name:p.read_bytes() for p in stage.iterdir()})
                self.assertEqual(source.call_count,2)
                (stage/'profile.simc').write_bytes(b'tampered')
                with self.assertRaisesRegex(ValueError,'LONGRUN_STAGED_SESSION_SOURCE_DRIFT'):
                    local.prepare(folder,64,_plan_replay_item_metadata=memo)
                self.assertEqual(source.call_count,2)

    def test_failed_fresh_stage_preserves_failure_and_no_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=pathlib.Path(tmp);stage,_=self.fixture(folder)
            memo=bootstrap._SelectedPreparationItemMetadata()
            with mock.patch.object(entry,'source',side_effect=ValueError('fixture raw source drift')) as source:
                with self.assertRaisesRegex(ValueError,'fixture raw source drift'):
                    local.establish(folder,64,_plan_replay_item_metadata=memo)
                source.assert_called_once_with(stage/'manifest.json',_plan_replay_item_metadata=memo)
                self.assertFalse(stage.exists())
                self.assertFalse(local.config_path(folder).exists())

    def test_web_fresh_launch_forwards_only_to_parent_and_not_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);jobs=web.LocalJobs(root/'runs');folder=jobs.root/('a'*20)
            folder.mkdir(parents=True);memo=bootstrap._SelectedPreparationItemMetadata()
            env={'fresh_v212_installed_manifest_sha256':'a'*64}
            with (mock.patch.object(jobs,'is_active',return_value=False),
                  mock.patch.object(jobs,'_read_environment_summary',return_value=env),
                  mock.patch.object(jobs,'args_for_existing') as precheck,
                  mock.patch.object(local,'config',return_value=None),
                  mock.patch.object(local,'establish') as establish,
                  mock.patch.object(local,'state'),
                  mock.patch.object(web.subprocess,'Popen',return_value=mock.Mock()) as spawn):
                jobs.longrun_launch(folder,budget=64,continuous=True,_campaign_item_metadata=memo)
                precheck.assert_called_once_with(folder,environment_summary=env)
                establish.assert_called_once_with(folder,64,_plan_replay_item_metadata=memo)
                args=spawn.call_args.args[0]
                self.assertTrue(all(type(x) is str for x in args))
                self.assertNotIn('metadata',' '.join(args))
                spawn.assert_called_once()


    def test_perf42b_web_fresh_campaign_launch_keeps_parent_identity_precheck(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp).resolve();jobs=web.LocalJobs(root/'runs');folder=jobs.root/('a'*20)
            folder.mkdir(parents=True);memo=bootstrap._SelectedPreparationItemMetadata()
            env={'fresh_v212_installed_manifest_sha256':'a'*64}
            with (mock.patch.object(jobs,'is_active',return_value=False),
                  mock.patch.object(jobs,'_read_environment_summary',return_value=env),
                  mock.patch.object(jobs,'args_for_existing') as precheck,
                  mock.patch.object(local,'config',return_value=None),
                  mock.patch.object(local,'fresh_unestablished',return_value=True),
                  mock.patch.object(local,'establish') as establish,
                  mock.patch.object(local,'state') as state,
                  mock.patch.object(web.subprocess,'Popen',return_value=mock.Mock()) as spawn):
                jobs.longrun_launch(folder,budget=64,continuous=True,_campaign_item_metadata=memo)
                precheck.assert_called_once_with(folder,environment_summary=env)
                establish.assert_called_once_with(folder,64,
                    _defer_fresh_joint_worker=True,_plan_replay_item_metadata=memo)
                state.assert_called_once_with(folder,"QUEUED")
                args=spawn.call_args.args[0]
                self.assertTrue(all(type(x) is str for x in args))
                self.assertNotIn("metadata"," ".join(args))
                self.assertNotIn("defer"," ".join(args))
                spawn.assert_called_once()


if __name__=='__main__':unittest.main(verbosity=2)
