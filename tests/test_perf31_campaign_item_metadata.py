"""Optional campaign-scoped single-observation reuse; no Native or HTTP."""
from __future__ import annotations
import json,pathlib,statistics,tempfile,time,unittest,sys
from unittest import mock
from tests.test_perf26_joint_metadata import generated,write_seed,BUILD,REV
import v230_simc_item_metadata as item
import v229_simc_only_source_seed as seed
import v098_target_user_scenario_bootstrap as bootstrap
import v113_local_web_api as web
import ssfindout_addon_a_execution as lifecycle


def request(root):
    binary=root/'simc';binary.write_bytes(b'not executed')
    controls=web.sessions.standard_controls(('mage','frost'))
    controls.update(talents='fixture',trinket_ids=[11,22],embellishments=[
        {'slot':'wrists','item_id':9001,'ilevel':334,'options':{'crafted_stats':'49/36','embellishment':'test_effect'}},
        {'slot':'feet','item_id':9002,'ilevel':334,'options':{'crafted_stats':'49/36','embellishment':'test_effect'}}])
    return web.LongRunStartRequest(controls=controls,binary=str(binary),revision=REV,
        installed_season_game_build=BUILD,installed_manifest_sha256='a'*64)


class CampaignMetadata(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name)
        self.req=request(self.root);self.owner=lifecycle._CampaignItemMetadataOwner()
        self.folder=self.root/'campaign';self.other=self.root/'other';self.source=self.root/'seed'
        self.raw=generated(32);write_seed(self.source,self.raw)
        self.ids=list(range(9001,9017))

    def acquire(self,req=None,folder=None,schema=lifecycle.A_SCHEMA):
        return self.owner.acquire(folder or self.folder,schema,req or self.req)

    def test_exact_source_cross_combo_and_all_identity_boundaries(self):
        first=self.acquire();expected=first.read(self.source,self.ids)
        controls={**self.req.controls,'trinket_ids':[11,33],'talents':'different'}
        changed=self.req.model_copy(update={'controls':controls})
        self.assertIs(first,self.acquire(changed))
        with mock.patch.object(item,'parse_exact',wraps=item.parse_exact) as scan:
            self.assertEqual(expected,self.acquire(changed).read(self.source,self.ids))
            scan.assert_not_called()
            self.acquire(changed).read(self.source,self.ids[1:]);scan.assert_called_once()
        for changes in ({'installed_manifest_sha256':'b'*64},{'installed_season_game_build':'12.1.7.71424'},
                        {'revision':'b'*40},{'binary':'other-bin'}):
            a=self.acquire();self.assertIsNot(a,self.acquire(self.req.model_copy(update=changes)))
        a=self.acquire();self.assertIsNot(a,self.acquire(folder=self.other))
        a=self.acquire();self.assertIsNot(a,self.acquire(schema=lifecycle.B_SCHEMA))
        self.assertIsNone(self.acquire(schema=lifecycle.A_RESEARCH_SCHEMA))
        self.assertIsNone(self.acquire(self.req.model_copy(update={'installed_manifest_sha256':None})))
        self.assertIsNone(self.acquire(self.req.model_copy(update={'controls':{}})))
        a=self.acquire();self.owner.clear(self.other,lifecycle.A_SCHEMA);self.assertIs(a,self.acquire())
        self.owner.clear(self.folder,lifecycle.A_SCHEMA);self.assertIsNot(a,self.acquire())
        self.assertIsNot(self.acquire(),lifecycle._CampaignItemMetadataOwner().acquire(self.folder,lifecycle.A_SCHEMA,self.req))

    def test_reauthentication_and_mutation_isolation_on_next_combo(self):
        a=self.acquire();out=a.read(self.source,self.ids);out['items'].clear()
        self.assertEqual(len(self.acquire().read(self.source,self.ids)['items']),16)
        (self.source/'item_data.inc').write_bytes(self.raw+b' ')
        with self.assertRaisesRegex(item.ItemMetadataBlocked,'BYTES_NOT_IN_PINNED_SEED'):
            self.acquire().read(self.source,self.ids)
        changed=self.raw.replace(b'Fixture 0,',b'Changed 0,');write_seed(self.source,changed)
        self.assertEqual(self.acquire().read(self.source,self.ids),item.from_seed(directory=self.source,item_ids=self.ids,allow_missing=True))
        with self.assertRaisesRegex(item.ItemMetadataBlocked,'EXACT_ITEM_REQUEST_IDS_INVALID'):
            self.acquire().read(self.source,[float(x) for x in self.ids])

    def test_real_checkpoint_prepare_next_combo_cancel_and_failure(self):
        lifecycle.create_campaign(self.folder,self.req.model_dump(mode='json'),[11,22,33],mode='trinkets')
        jobs=mock.Mock();jobs.root=self.root;seen=[];saved={}
        def prepare(req,**kwargs):
            memo=kwargs['_campaign_item_metadata'];seen.append(memo)
            value=memo.read(self.source,self.ids)
            self.assertEqual(value,item.from_seed(directory=self.source,item_ids=self.ids,allow_missing=True))
            sid=f'{len(seen):020x}';user=web.sessions.user_scenario(req.controls,allow_inherent_variable=True,default_ordinary_combat=True)
            saved[sid]={'session_id':sid,'user':user,'current_season_product':True,
                'installed_season_game_build':req.installed_season_game_build,'installed_manifest_sha256':req.installed_manifest_sha256,
                'revision':req.revision,'verified_oil_item_ids_by_hand':{hand:123 for hand in user['oil_hands']}}
            return {'session_id':sid,'native_attempt_ceiling_cumulative':req.max_native_calls,'new_dps_native_calls':0}
        jobs.longrun_prepare.side_effect=prepare;jobs.folder.side_effect=lambda sid:sid;jobs.inputs.side_effect=lambda sid:saved[sid];jobs.is_active.return_value=False
        def step(**kwargs):return lifecycle.advance(self.folder,jobs,_item_metadata_owner=self.owner,**kwargs)
        with mock.patch.object(lifecycle,'_inspect',return_value=('COMPLETE',{'native_calls_cumulative':12})):
            self.assertEqual(step()['state'],'PREPARED');self.assertEqual(step()['state'],'COMPLETE')
            self.assertEqual(step()['state'],'PREPARED');self.assertIs(seen[0],seen[1])
            lifecycle.cancel(self.folder,jobs,_item_metadata_owner=self.owner)
            self.assertIsNone(self.owner._entry);self.assertEqual(step()['state'],'CAMPAIGN_PAUSED')
            self.assertEqual(step(resume=True)['state'],'COMPLETE')
            jobs.longrun_prepare.side_effect=RuntimeError('fixture failure')
            with self.assertRaisesRegex(RuntimeError,'fixture failure'):step()
            self.assertIsNone(self.owner._entry);self.assertEqual(step()['state'],'HELD')
        jobs.longrun_launch.assert_not_called()

    def test_real_core_selected_preparation_forwarding_and_ordinary_isolation(self):
        jobs=web.LocalJobs(self.root/'runs');memo=self.acquire()
        fresh={'verified_target_ilevel':334,'verified_oil_item_ids_by_hand':{},'source_compilation':{
            'source_catalog_path':str(self.root/'catalog.json'),'verified_environment_install':{
            'manifest_sha256':'a'*64,'stage_output_path':str(self.root/'installed.json')}}}
        def lookup(*args,**kwargs):
            kwargs['_reuse_proof']['fresh']=fresh
            return fresh
        with (mock.patch.object(jobs,'load_fresh_profile_for_user',side_effect=lookup),
              mock.patch.object(jobs,'_reuse_selected_preparation',return_value=fresh),
              mock.patch.object(web.exact_L,'hydrate',return_value={'static_cache_path':'selected-cache.json'}) as hydrate,
              mock.patch.object(web,'_v680_preflight_optional_consumables',return_value={}),
              mock.patch.object(web.bootstrap,'preview_from_environment_build',side_effect=web.environment_manifest.EnvironmentBlocked('STOP_AFTER_SELECTED_PREVIEW')) as preview,
              mock.patch.object(web.subprocess,'Popen',side_effect=AssertionError('NO_NATIVE'))):
            for kwargs in ({'_campaign_item_metadata':memo},{}):
                with self.assertRaises(web.HTTPException) as caught:jobs.longrun_prepare(self.req,**kwargs)
                self.assertEqual(caught.exception.detail['code'],'STOP_AFTER_SELECTED_PREVIEW')
                forwarded=hydrate.call_args.kwargs['_preparation_item_metadata']
                self.assertIs(forwarded,preview.call_args.kwargs['_preparation_item_metadata'])
                if kwargs:self.assertIs(forwarded,memo)
                else:self.assertIsNot(forwarded,memo)


def benchmark():
    with tempfile.TemporaryDirectory() as tmp:
        root=pathlib.Path(tmp);req=request(root);source=root/'seed';raw=generated(48000);write_seed(source,raw)
        ids=list(range(9001,9017));times={False:[],True:[]};expected=None
        for share in (False,True,True,False,False,True):
            owner=lifecycle._CampaignItemMetadataOwner();out=[];start=time.perf_counter()
            with mock.patch.object(item,'parse_exact',wraps=item.parse_exact) as scan, mock.patch.object(seed,'bounded_read',wraps=seed.bounded_read) as reads:
                for n in range(4):
                    if not share:owner=lifecycle._CampaignItemMetadataOwner()
                    changed=req.model_copy(update={'controls':{**req.controls,'trinket_ids':[11,22+n]}})
                    memo=owner.acquire(root/'campaign',lifecycle.A_SCHEMA,changed)
                    for _ in range(2):out.append(memo.read(source,ids))
                times[share].append(time.perf_counter()-start)
                assert scan.call_count==(1 if share else 4) and reads.call_count==16
            if expected is None:expected=out
            else:assert expected==out
        print(json.dumps({'rows':48000,'source_bytes':len(raw),'combos':4,'previews_per_combo':2,
            'original_seconds':times[False],'shared_seconds':times[True],
            'median_original':statistics.median(times[False]),'median_shared':statistics.median(times[True]),
            'exact_result_match':True,'native_calls':0},indent=2))


if __name__=='__main__':
    if '--benchmark' in sys.argv:benchmark()
    else:unittest.main(verbosity=2)
