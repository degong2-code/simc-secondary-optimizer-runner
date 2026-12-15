"""Request-local shared v230 source scan. No Native, network or real item DB."""
from __future__ import annotations
import json,pathlib,tempfile,time,unittest,statistics,sys
from unittest import mock
import v098_target_user_scenario_bootstrap as bootstrap
import v216_environment_build_coordinator as owner
import v230_simc_item_metadata as item
import v229_simc_only_source_seed as seed
BUILD='12.1.7.71423'; REV='a'*40


def generated(count=8):
    rows=['static const dbc_item_data_t::stats_t __item_stats_data[1] = {','  { 4, 100, 0.0 },','};',f'// Items, ilevel 1-1000, wow build {BUILD}']
    for chunk,start in enumerate(range(0,count,16000)):
        n=min(count-start,16000)
        rows.append(f'static const std::array<dbc_item_data_t, {n}> __item_data_chunk{chunk} {{ {{')
        for i in range(start,start+n):
            fields=[f'"Fixture {i}, \\"quoted\\" name"',str(9001+i),'0','0','0','335','80','0','0','4','9','4','4','0','0.0','0.0','0.0','&__item_stats_data[0]','1','0x2','0x0','{ 1, 0, 0 }','0','0','0','0','0','0']
            rows.append('  { '+', '.join(fields)+' },')
        rows.append('} };')
    return ('\n'.join(rows)+'\n').encode()


def write_seed(root,raw):
    root.mkdir(parents=True,exist_ok=True)
    receipt={'schema':seed.SCHEMA,'provenance_tree_blob_authenticated':True,'environment_ready':False,'G':None,'simc_generated_build':BUILD,'simc_revision':REV,'source_files':{'item_data.inc':{'sha256':seed.digest(raw),'git_blob_sha1':seed.git_blob(raw)}}}
    receipt['receipt_sha256']=seed.digest(seed.canonical(receipt).encode('utf8'))
    (root/'item_data.inc').write_bytes(raw)
    (root/seed.RECEIPT).write_text(seed.canonical(receipt),encoding='utf8')
    return receipt


def consumer_for(root):
    # Production request-local view and actual authenticated v230 scan. The
    # downstream mask consumer is represented by exact row+identity projection.
    def consume(slot,iid,eid,view):
        result=(view.read(root,[iid]) if view is not None else item.from_seed(directory=root,item_ids=[iid]))
        matching=[r for r in result['items'] if r['item_id']==iid]
        if not matching:raise item.ItemMetadataBlocked('V230_GENERATED_ITEM_DATA_INCOMPLETE_OR_REQUEST_MISSING')
        return (slot,eid,matching[0],result['source_sha256'],result['source_receipt_sha256'],result['game_build'],result['simc_revision'])
    return bootstrap._RequestSelectedEnchantSourceConsumer(consume,owner._SelectedEnchantMetadataView)


class JointMetadata(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name)/'seed';self.raw=generated();write_seed(self.root,self.raw)
        self.ids=[9001,9002,9003,9004];self.rows={s:{'item_id':i} for s,i in zip(('head','chest','wrists','finger1'),self.ids)};self.choice={'chest':7,'wrists':8}
    def exercise(self,root,shared,choice=None):
        choice=self.choice if choice is None else choice
        c=consumer_for(root)
        if shared:socket=c.read_socket_metadata(root,self.ids)
        else:socket=item.from_seed(directory=root,item_ids=self.ids,allow_missing=True)
        if len(choice)>1:c.prepare_final_rows(self.rows,choice)
        return socket,[c(s,self.rows[s]['item_id'],eid) for s,eid in choice.items()]
    def test_shared_multi_and_single_exact_output(self):
        for choice in (self.choice,{'chest':7}):
            with self.subTest(choice=choice),mock.patch.object(item,'from_seed',wraps=item.from_seed) as scan:
                before=self.exercise(self.root,False,choice);self.assertEqual(scan.call_count,2);scan.reset_mock();after=self.exercise(self.root,True,choice);self.assertEqual(scan.call_count,1);self.assertEqual(before,after)
    def test_no_socket_scan_preserves_existing_multi_and_single(self):
        c=consumer_for(self.root)
        with mock.patch.object(item,'from_seed',wraps=item.from_seed) as scan:
            c.prepare_final_rows(self.rows,self.choice)
            c('chest',9002,7);c('wrists',9003,8);self.assertEqual(scan.call_count,1)
            scan.reset_mock();consumer_for(self.root)('chest',9002,7);self.assertEqual(scan.call_count,1);self.assertNotIn('allow_missing',scan.call_args.kwargs)
    def test_outside_scope_reads_new_exact_source(self):
        c=consumer_for(self.root)
        with mock.patch.object(item,'from_seed',wraps=item.from_seed) as scan:
            c.read_socket_metadata(self.root,[9001]);c('chest',9002,7);self.assertEqual(scan.call_count,2)
            c.prepare_final_rows(self.rows,self.choice);c('wrists',9003,8);self.assertEqual(scan.call_count,3)
    def test_distinct_directory_cannot_share_observation(self):
        other=self.root.parent/'other';raw=self.raw.replace(b'Fixture 1,',b'Changed 1,');write_seed(other,raw)
        c=consumer_for(other)
        with mock.patch.object(item,'from_seed',wraps=item.from_seed) as scan:
            c.read_socket_metadata(self.root,self.ids);result=c('chest',9002,7);self.assertEqual(scan.call_count,2);self.assertEqual(result[3],seed.digest(raw))
    def test_missing_and_tampered_sources_fail_closed_next_preview(self):
        c=consumer_for(self.root);c.read_socket_metadata(self.root,[9001,9999])
        with self.assertRaisesRegex(item.ItemMetadataBlocked,'INCOMPLETE_OR_REQUEST_MISSING'):c('chest',9999,7)
        (self.root/'item_data.inc').write_bytes(self.raw+b'\n')
        with self.assertRaisesRegex(item.ItemMetadataBlocked,'BYTES_NOT_IN_PINNED_SEED'):consumer_for(self.root).read_socket_metadata(self.root,self.ids)
        with self.assertRaisesRegex(item.ItemMetadataBlocked,'BYTES_NOT_IN_PINNED_SEED'):consumer_for(self.root)('chest',9002,7)


if __name__=='__main__':
    if '--benchmark' not in sys.argv:unittest.main(verbosity=2)
    else:
        test=JointMetadata();test.setUp()
        try:
            raw=generated(48000);write_seed(test.root,raw);times={False:[],True:[]}
            for shared in [False,True,True,False,False,True]:
                start=time.perf_counter();result=test.exercise(test.root,shared);elapsed=time.perf_counter()-start;times[shared].append(elapsed)
                if 'expected' not in locals():expected=result
                else:assert expected==result
            print(json.dumps({'synthetic_rows':48000,'source_bytes':len(raw),'separate_seconds':times[False],'shared_seconds':times[True],'median_separate':statistics.median(times[False]),'median_shared':statistics.median(times[True]),'exact_result_match':True,'native_calls':0},indent=2))
        finally:test.doCleanups()
