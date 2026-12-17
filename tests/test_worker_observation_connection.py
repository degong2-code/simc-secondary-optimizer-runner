"""Scoped selected replay connection; synthetic upstream selected layout, actual v096 dispatcher."""
import hashlib,json,pathlib,tempfile,unittest
from unittest import mock
from tests import test_v436_selected_v096_admission as v436
from tests.test_v230_simc_item_metadata import synthetic_item_data,BUILD,OLD,REVISION
from tests.test_v229_simc_only_source_seed import raw_sources
import joint_static_recipe_source as recipe
import joint_static_options as options
import v096_unified_product_entry as entry
import v098_target_user_scenario_bootstrap as bootstrap
import v216_environment_build_coordinator as coordinator
import v217_stage_execution_engine as stages
import v229_simc_only_source_seed as seed
import v230_simc_item_metadata as item

class Connection(unittest.TestCase):
    def test_actual_source_dispatch_reuses_only_independent_auto_selected_observation(self):
        f=v436.SelectedV436Receipt();f.setUp();self.addCleanup(f.doCleanups)
        raw=synthetic_item_data()
        root=f.root/('wago_'+BUILD);root.mkdir()
        data=raw_sources();data['item_data.inc']=raw
        doc=seed.inventory(data,simc_revision=REVISION,expected_build=BUILD,
            previous_game_build=OLD,expected_git_blob={k:seed.git_blob(v) for k,v in data.items()})
        data[seed.RECEIPT]=json.dumps(doc).encode();outputs={k:'source/v256_full_pinned_simc/'+k for k in data}
        def execute():
            for k,v in data.items():stages._atomic_write(root/outputs[k],v)
        stages.execute_stage(root=root,stage_id='fresh-v229-full-item-data-for-one-spec',
            stage_version='v229-reuse-three-download-one-v1',inputs={},outputs=outputs,execute=execute)
        source=root/'source/v256_full_pinned_simc'
        with mock.patch.object(recipe,'_GEOMETRY_PROJECTIONS',recipe._ProjectionMemo()):
            expected=recipe.read_selected_geometry(root,BUILD,[9001,9012])
        observed=item.from_seed(directory=source,item_ids=[9001,9012,99999],allow_missing=True)
        f.computed['seed_targets_B_unadmitted']=[]
        f.args['seed_targets']=[]
        identity={'simc_binary_sha256':hashlib.sha256(f.binary.read_bytes()).hexdigest(),
                  'fresh_v212_installed_manifest_sha256':f.doc['manifest_sha256']}
        (f.folder/'profile.simc').write_text(f.profile,encoding='utf8')
        (f.folder/'scenario.json').write_text(v436.canonical(f.cfg),encoding='utf8')
        (f.folder/'fillers.json').write_text('[]',encoding='utf8')
        manifest={'schema':entry.SCHEMA,'profile_simc':'profile.simc','scenario_json':'scenario.json',
            'fillers_json':'fillers.json','static_cache_json':str(f.cache),'weapon_layout':'single_two_hand',
            'oil_hands':[],'flask_F':f.flask,'seed_targets_B':[],'native_binary':str(f.binary),
            'native_revision':f.doc['simc_revision'],'output_dir':'results','scouts':1,'material_scouts':1,
            'native_limit':6,'step':100,'cancel_file':'CANCEL',entry.SELECTED_FRESH_SEASON_FIELD:f.season}
        parsed=json.loads(f.cache.read_bytes())
        for mode,parent,want in [('auto',False,True),('auto',True,False),('locked',False,False)]:
            with self.subTest(mode=mode,parent=parent):
                intent={'flask':'locked','crafted':{'head':mode}}
                f.user[entry.JOINT_FIELD]=intent
                f.receipt.write_bytes((v436.canonical(f.replay)+'\n').encode())
                f.season['selected_replay_sha256']=hashlib.sha256(f.receipt.read_bytes()).hexdigest()
                manifest[entry.JOINT_FIELD]=intent
                path=f.folder/'manifest.json';path.write_text(v436.canonical(manifest),encoding='utf8')
                seen=[]
                def preview(*args,**kwargs):
                    kwargs['_selected_cache_consumer'](f.cache.resolve(),
                        hashlib.sha256(f.cache.read_bytes()).hexdigest(),parsed)
                    consumer=kwargs.get('_selected_item_observation_consumer')
                    self.assertEqual(consumer is not None,want)
                    if consumer:
                        consumer(source,observed);seen.append(consumer.__self__)
                    return f.computed
                def allocate(**kwargs):
                    obs=kwargs.get('_item_observation')
                    self.assertEqual(obs is not None,want)
                    if want:self.assertIs(obs,seen[0])
                    with mock.patch.object(recipe,'_GEOMETRY_PROJECTIONS',recipe._ProjectionMemo()),mock.patch.object(item,'parse_exact',wraps=item.parse_exact) as scan:
                        self.assertEqual(recipe.read_selected_geometry(root,BUILD,[9001,9012],_item_observation=obs),expected)
                        self.assertEqual(scan.call_count,0 if want else 1)
                    raise RuntimeError('STOP_AFTER_GEOMETRY')
                prepared={'approved_total':{'base_B':3150,'final_T':3150},
                    'oil':{'declared_O':f.doc['official_O']},'prepared':{'scenario':f.cfg}}
                with (mock.patch.object(entry,'_joint_session_user',return_value=(intent,identity)),
                      mock.patch.object(coordinator,'find_verified_installed_season_environment',return_value=f.attested),
                      mock.patch.object(bootstrap,'preview_from_environment_build',side_effect=preview),
                      mock.patch.object(entry.oil_adapter,'prepare',return_value=prepared),
                      mock.patch.object(entry.adaptive,'prepare',return_value={}),
                      mock.patch.object(options,'prepare_from_selected',side_effect=allocate)):
                    with self.assertRaisesRegex(RuntimeError,'STOP_AFTER_GEOMETRY'):
                        entry.source(path,**({'_plan_replay_item_metadata':bootstrap._SelectedPreparationItemMetadata()} if parent else {}))

    def test_preview_observation_requires_selected_replay_scope(self):
        env={'normal_build_entry':True,'zero_history_build':{'environment_ready':True},
             'source_compilation':{'verified_environment_install':{'environment_ready':True,
                 'environment_installed':True,'status':'FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY','stage_output_path':'unused'}}}
        user={'special_items':[{}]};consumer=mock.Mock()
        args=dict(environment_result=env,selected_static_cache_path='fixture',allow_existing_effect_refresh=False,
                  _selected_cache_consumer=lambda *a:None)
        expected=bootstrap.preview_from_environment_build(user,'unused','unused','a'*40,**args)
        self.assertEqual(bootstrap.preview_from_environment_build(user,'unused','unused','a'*40,
            **args,_selected_item_observation_consumer=consumer),expected)
        consumer.assert_not_called()
        for change in ({'allow_existing_effect_refresh':True},{'_selected_cache_consumer':None},
                       {'selected_static_cache_path':None},{'_defer_selected_session_key':True},
                       {'static_special_probe_only':True},{'_plan_replay_item_metadata':bootstrap._SelectedPreparationItemMetadata()}):
            with self.subTest(change=change),self.assertRaisesRegex(bootstrap.UserScenarioBlocked,'B8_SELECTED_ITEM_OBSERVATION_SCOPE'):
                bootstrap.preview_from_environment_build(user,'unused','unused','a'*40,
                    **(args|change),_selected_item_observation_consumer=consumer)

if __name__=='__main__':unittest.main(verbosity=2)
