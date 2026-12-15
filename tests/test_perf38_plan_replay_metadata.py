"""Plan-only selected replay parse reuse; no Native or network."""
from __future__ import annotations
import pathlib, tempfile, unittest
from unittest import mock
import v098_target_user_scenario_bootstrap as bootstrap
import v096_unified_product_entry as entry
import v230_simc_item_metadata as item
import v229_simc_only_source_seed as seed


def fixture(count=8):
    build='12.1.7.71423'
    rows=['static const dbc_item_data_t::stats_t __item_stats_data[1] = {','  { 4, 100, 0.0 },','};',f'// Items, ilevel 1-1000, wow build {build}']
    for chunk,start in enumerate(range(0,count,16000)):
        n=min(count-start,16000)
        rows.append(f'static const std::array<dbc_item_data_t, {n}> __item_data_chunk{chunk} {{ {{')
        for i in range(start,start+n):
            fields=[f'"Fixture {i}"',str(9001+i),'0','0','0','335','80','0','0','4','9','4','4','0','0.0','0.0','0.0','&__item_stats_data[0]','1','0x2','0x0','{ 1, 0, 0 }','0','0','0','0','0','0']
            rows.append('  { '+', '.join(fields)+' },')
        rows.append('} };')
    return ('\n'.join(rows)+'\n').encode()


def write_seed(root,raw):
    receipt={'schema':seed.SCHEMA,'provenance_tree_blob_authenticated':True,'environment_ready':False,'G':None,'simc_generated_build':'12.1.7.71423','simc_revision':'a'*40,'source_files':{'item_data.inc':{'sha256':seed.digest(raw),'git_blob_sha1':seed.git_blob(raw)}}}
    receipt['receipt_sha256']=seed.digest(seed.canonical(receipt).encode('utf8'))
    (root/'item_data.inc').write_bytes(raw)
    (root/seed.RECEIPT).write_text(seed.canonical(receipt),encoding='utf8')


class PlanReplayMetadata(unittest.TestCase):
    def test_plan_only_forwarding_and_execution_exclusion(self):
        memo=bootstrap._SelectedPreparationItemMetadata()
        with mock.patch.object(entry,'source',return_value={'plan':{'ok':True}}) as source:
            self.assertEqual(entry.run_manifest('fixture',plan_only=True,_plan_replay_item_metadata=memo),{'ok':True})
            source.assert_called_once_with('fixture',_plan_replay_item_metadata=memo)
            for kwargs in ({},{'plan_only':True,'cache_only':True},{'cache_only':True}):
                with self.assertRaisesRegex(entry.EntryBlocked,'B8_PLAN_REPLAY_ITEM_METADATA_SCOPE'):
                    entry.run_manifest('fixture',_plan_replay_item_metadata=memo,**kwargs)
            self.assertEqual(source.call_count,1)
            entry.run_manifest('fixture',plan_only=True)
            source.assert_called_with('fixture')

    def test_preview_scope(self):
        memo=bootstrap._SelectedPreparationItemMetadata()
        env={'normal_build_entry':True,'zero_history_build':{'environment_ready':True},'source_compilation':{'verified_environment_install':{'environment_ready':True,'environment_installed':True,'status':'FRESH_SEASON_VERIFIED_ENVIRONMENT_INSTALLED_READY','stage_output_path':'unused'}}}
        user={'special_items':[{}]}
        kwargs={'environment_result':env,'selected_static_cache_path':'fixture','allow_existing_effect_refresh':False,'_selected_cache_consumer':lambda *args:None,'_plan_replay_item_metadata':memo}
        # Deliberately incomplete upstream source: reach the original pending
        # result, never fabricate an admitted profile or budget.
        expected=bootstrap.preview_from_environment_build(user,'unused','unused','a'*40,**{k:v for k,v in kwargs.items() if k!='_plan_replay_item_metadata'})
        self.assertEqual(expected,bootstrap.preview_from_environment_build(user,'unused','unused','a'*40,**kwargs))
        for changes in ({'allow_existing_effect_refresh':True},{'_selected_cache_consumer':None},{'selected_static_cache_path':None},{'_defer_selected_session_key':True},{'static_special_probe_only':True},{'plain_trinket_probe_only':True},{'_plan_replay_item_metadata':object()}):
            with self.subTest(changes=changes),self.assertRaisesRegex(bootstrap.UserScenarioBlocked,'B8_PLAN_REPLAY_ITEM_METADATA_SCOPE'):
                bootstrap.preview_from_environment_build(user,'unused','unused','a'*40,**(kwargs|changes))
        with self.assertRaisesRegex(bootstrap.UserScenarioBlocked,'B8_PLAN_REPLAY_ITEM_METADATA_SCOPE'):
            bootstrap.preview_from_environment_build({},'unused','unused','a'*40,**kwargs)

    def test_exact_parse_reuse_keeps_each_authentication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);raw=fixture();write_seed(root,raw);ids=[9001,9002,9999]
            memo=bootstrap._SelectedPreparationItemMetadata()
            expected=item.from_seed(directory=root,item_ids=ids,allow_missing=True)
            with mock.patch.object(item,'parse_exact',wraps=item.parse_exact) as scan,mock.patch.object(seed,'bounded_read',wraps=seed.bounded_read) as reads:
                a=memo.read(root,ids);a['items'].clear()
                self.assertEqual(memo.read(root,ids),expected)
                self.assertEqual((scan.call_count,reads.call_count),(1,4))
                (root/'item_data.inc').write_bytes(raw+b' ')
                with self.assertRaisesRegex(item.ItemMetadataBlocked,'BYTES_NOT_IN_PINNED_SEED'):
                    memo.read(root,ids)
                changed=raw.replace(b'Fixture 0',b'Changed 0');write_seed(root,changed)
                self.assertEqual(memo.read(root,ids)['source_sha256'],seed.digest(changed))
                self.assertEqual(scan.call_count,2)

if __name__=='__main__':unittest.main(verbosity=2)
