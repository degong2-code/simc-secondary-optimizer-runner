"""Exact metadata reuse across two selected Start previews, no Native/network."""
from __future__ import annotations
import json,pathlib,statistics,sys,tempfile,time,unittest
from unittest import mock
from tests.test_perf26_joint_metadata import generated,write_seed,consumer_for
import v098_target_user_scenario_bootstrap as bootstrap
import v208_internal_exact_special_L_hydrator as hydrator
import v230_simc_item_metadata as item
import v229_simc_only_source_seed as seed


class PreparationMetadata(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=pathlib.Path(t.name)/'seed';self.raw=generated();write_seed(self.root,self.raw)
        self.ids=[9001,9002,9003,9004]
        self.rows={s:{'item_id':i} for s,i in zip(('head','chest','wrists','finger1'),self.ids)}
        self.choice={'chest':7,'wrists':8}

    def preview(self,shared=None,choice=None,*,socket=True):
        choice=self.choice if choice is None else choice
        c=consumer_for(self.root)
        if shared is not None:c.metadata_factory=shared.view
        observed=c.read_socket_metadata(self.root,self.ids) if socket else None
        if len(choice)>1:c.prepare_final_rows(self.rows,choice)
        return observed,[c(s,self.rows[s]['item_id'],eid) for s,eid in choice.items()]

    def twice(self,share,choice=None,*,socket=True):
        memo=bootstrap._SelectedPreparationItemMetadata() if share else None
        return [self.preview(memo,choice,socket=socket) for _ in range(2)]

    def test_two_previews_share_only_parse_and_keep_authentication(self):
        for choice,socket in [(self.choice,True),({'chest':7},True),(self.choice,False)]:
            with self.subTest(choice=choice,socket=socket), \
                 mock.patch.object(item,'parse_exact',wraps=item.parse_exact) as scan, \
                 mock.patch.object(seed,'bounded_read',wraps=seed.bounded_read) as reads:
                before=self.twice(False,choice,socket=socket)
                self.assertEqual((scan.call_count,reads.call_count),(2,4))
                scan.reset_mock();reads.reset_mock()
                self.assertEqual(before,self.twice(True,choice,socket=socket))
                self.assertEqual((scan.call_count,reads.call_count),(1,4))

    def test_single_enchant_without_socket_keeps_strict_path(self):
        with mock.patch.object(item,'from_seed',wraps=item.from_seed) as scan:
            self.assertEqual(self.twice(False,{'chest':7},socket=False),
                             self.twice(True,{'chest':7},socket=False))
            self.assertEqual(scan.call_count,4)
            self.assertNotIn('allow_missing',scan.call_args.kwargs)

    def test_scope_directory_and_valid_replacement_force_fresh_parse(self):
        memo=bootstrap._SelectedPreparationItemMetadata()
        other=self.root.parent/'other';write_seed(other,self.raw)
        with mock.patch.object(item,'parse_exact',wraps=item.parse_exact) as scan:
            memo.read(self.root,self.ids);memo.read(self.root,self.ids[:2]);memo.read(other,self.ids[:2])
            self.assertEqual(scan.call_count,3)
            changed=self.raw.replace(b'Fixture 0,',b'Changed 0,');write_seed(other,changed)
            result=memo.read(other,self.ids[:2]);self.assertEqual(scan.call_count,4)
            self.assertEqual(result['source_sha256'],seed.digest(changed))

    def test_changed_bytes_and_receipt_fail_closed(self):
        memo=bootstrap._SelectedPreparationItemMetadata();memo.read(self.root,self.ids)
        (self.root/'item_data.inc').write_bytes(self.raw+b'\n')
        with self.assertRaisesRegex(item.ItemMetadataBlocked,'BYTES_NOT_IN_PINNED_SEED'):
            memo.read(self.root,self.ids)
        write_seed(self.root,self.raw)
        receipt_path=self.root/seed.RECEIPT
        forged=json.loads(receipt_path.read_text());forged['simc_revision']='b'*40
        receipt_path.write_text(seed.canonical(forged))
        with self.assertRaisesRegex(item.ItemMetadataBlocked,'SEED_RECEIPT_HASH_MISMATCH'):
            memo.read(self.root,self.ids)

    def test_missing_and_mutation_do_not_leak_to_next_preview(self):
        memo=bootstrap._SelectedPreparationItemMetadata();ids=[9001,9999]
        initial=memo.read(self.root,ids);initial['items'][0]['item_id']=9999
        result=memo.read(self.root,ids);self.assertEqual(result['missing_item_ids'],[9999])
        self.assertEqual([r['item_id'] for r in result['items']],[9001])
        result['items'].clear();self.assertEqual(len(memo.read(self.root,ids)['items']),1)
        with mock.patch.object(item,'parse_exact',wraps=item.parse_exact) as scan:
            self.assertEqual(memo.read(self.root,ids),bootstrap._SelectedPreparationItemMetadata().read(self.root,ids))
            self.assertEqual(scan.call_count,1)

    def test_equal_numeric_keys_never_bypass_exact_id_validation(self):
        class IntegerSubclass(int):pass
        for valid,invalid in ((9001,9001.0),(1,True),(9001,IntegerSubclass(9001))):
            with self.subTest(valid=valid,invalid=invalid):
                memo=bootstrap._SelectedPreparationItemMetadata()
                expected=memo.read(self.root,[valid])
                for read in (lambda:item.from_seed(directory=self.root,item_ids=[invalid],allow_missing=True),
                             lambda:memo.read(self.root,[invalid])):
                    with self.assertRaisesRegex(item.ItemMetadataBlocked,'V230_EXACT_ITEM_REQUEST_IDS_INVALID'):
                        read()
                self.assertEqual(memo.read(self.root,[valid]),expected)

    def test_replay_cannot_accept_preparation_memo(self):
        fresh={'normal_build_entry':True,'zero_history_build':{'environment_ready':True},
               'source_compilation':{'verified_environment_install':{
                 'environment_ready':True,'environment_installed':True,
                 'status':'FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY',
                 'stage_output_path':'unused'}}}
        with self.assertRaisesRegex(bootstrap.UserScenarioBlocked,'B8_PREPARATION_ITEM_METADATA_SELECTED_START_ONLY'):
            bootstrap.preview_from_environment_build({'special_items':[{}]},self.root,'unused','a'*40,
                environment_result=fresh,allow_existing_effect_refresh=False,
                _preparation_item_metadata=bootstrap._SelectedPreparationItemMetadata())

    def test_web_selected_start_forwards_same_memo_to_two_previews(self):
        import v113_local_web_api as web
        from fastapi import HTTPException
        binary=self.root/'simc';binary.write_bytes(b'not executed')
        jobs=web.LocalJobs(self.root/'runs')
        controls=web.sessions.standard_controls(("mage","frost"))
        controls["special_items"]=[{"slot":"head","item_id":290111,"options":{}}]
        params=web.UserRequest(controls=controls,binary=str(binary),revision="a"*40,
            current_season_product=True,installed_season_game_build="12.1.5.70961",
            installed_manifest_sha256="a"*64)
        fresh={"verified_target_ilevel":334,"verified_oil_item_ids_by_hand":{},
            "source_compilation":{"source_catalog_path":str(self.root/"catalog.json"),
                "verified_environment_install":{"manifest_sha256":"a"*64,
                    "stage_output_path":str(self.root/"installed.json")}}}
        def lookup(*a,**kw):
            kw["_reuse_proof"]["fresh"]=fresh
            return fresh
        with (mock.patch.object(jobs,"load_fresh_profile_for_user",side_effect=lookup),
              mock.patch.object(jobs,"_reuse_selected_preparation",return_value=fresh),
              mock.patch.object(web.exact_L,"hydrate",return_value={"static_cache_path":"selected-cache.json"}) as hydrate,
              mock.patch.object(web,"_v680_preflight_optional_consumables",return_value={}),
              mock.patch.object(web.bootstrap,"preview_from_environment_build",
                  side_effect=web.environment_manifest.EnvironmentBlocked("STOP_AFTER_SELECTED_PREVIEW")) as preview,
              mock.patch.object(web.subprocess,"Popen",side_effect=AssertionError("NO_NATIVE"))):
            with self.assertRaises(HTTPException) as caught:
                jobs.prepare_with_internal_special_L(params)
        self.assertEqual(caught.exception.detail["code"],"STOP_AFTER_SELECTED_PREVIEW")
        self.assertIsInstance(hydrate.call_args.kwargs["_preparation_item_metadata"],
                              bootstrap._SelectedPreparationItemMetadata)
        self.assertIs(hydrate.call_args.kwargs["_preparation_item_metadata"],
                      preview.call_args.kwargs["_preparation_item_metadata"])

    def test_hydrator_forwards_exact_memo(self):
        binary=self.root/'simc';binary.write_bytes(b'not executed')
        memo=bootstrap._SelectedPreparationItemMetadata()
        with mock.patch.object(bootstrap,'preview_from_environment_build',side_effect=ValueError('STOP')) as call:
            with self.assertRaisesRegex(ValueError,'STOP'):
                hydrator.hydrate({'special_items':[{}]},self.root,binary,'a'*40,
                                 environment_result={},_preparation_item_metadata=memo)
        self.assertIs(call.call_args.kwargs['_preparation_item_metadata'],memo)
        self.assertTrue(call.call_args.kwargs['static_special_probe_only'])


if __name__=='__main__':
    if '--benchmark' not in sys.argv:unittest.main(verbosity=2)
    else:
        test=PreparationMetadata();test.setUp()
        try:
            raw=generated(48000);write_seed(test.root,raw);times={False:[],True:[]}
            for shared in [False,True,True,False,False,True]:
                start=time.perf_counter();result=test.twice(shared);times[shared].append(time.perf_counter()-start)
                if 'expected' not in locals():expected=result
                else:assert expected==result
            print(json.dumps({'synthetic_rows':48000,'source_bytes':len(raw),
                'separate_seconds':times[False],'shared_seconds':times[True],
                'median_separate':statistics.median(times[False]),'median_shared':statistics.median(times[True]),
                'exact_result_match':True,'native_calls':0},indent=2))
        finally:test.doCleanups()
