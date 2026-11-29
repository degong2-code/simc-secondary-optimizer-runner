"""Synthetic new expansion, real source collectors and stage engine; no live HTTP/Native."""
import hashlib,io,json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
from urllib.parse import urlsplit
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runner'))
import v216_environment_build_coordinator as v216
import v275_pinned_simc_compiler_inputs as v275
import v229_simc_only_source_seed as seed
import v211_enchant_source_effect_classification as classifier
import v189_simc_consumable_embellishment_discovery as legacy

REV='a'*40
BUILD='13.1.0.99999'
SOURCE_PATH='engine/player/unique_gear_new_world.cpp'

def registry(namespace,major):
    return (f'''namespace unique_gear::{namespace}
{{
wowv_t version_min = {{ {major} }};
wowv_t version_max = {{ UINT8_MAX }};
void reset_version_check()
{{ version_min = {{ {major} }}; version_max = {{ UINT8_MAX }}; }}
void register_special_effects()
{{
  // Food
  unique_gear::register_special_effect( 1234567, consumables::food );
  // Flasks
  set_min_version( "{major}.1.0" );
  // Potions
  register_special_effect( 1234568, consumables::potion );
  reset_version_check();
  register_special_effect( 1234569, consumables::other_potion );
  // Oils
  set_max_version( wowv_t( {major}, 1, 0 ) );
  register_special_effect( 1234570, consumables::oil );
  reset_version_check();
  // Embellishments & Tinkers
  register_special_effect( 1234571, embellishments::lining );
  // Trinkets
}}
}}
''').encode()

def generated(build):
    return {
      'item_set_bonus.inc':(f'// Set bonus data, wow build {build}\n'
        'static constexpr std::array<item_set_bonus_t, 1> __set_bonus_data { {\n'
        '  { "Plain class set", "season_token_test", "SYN1", 3, 1234, 2, 1, 71, -1, 4567, { 9001, 9002, 9003, 9004, 9005, 0 } },\n} };\n').encode(),
      'gem_data.inc':(f'// Gem properties, wow build {build}\n'
        'static constexpr std::array<gem_property_data_t, 1> __gem_property_data { {\n'
        '  {    2,  2686, 0x00000002, 0 }, // +$k1 Strength\n} };\n').encode(),
      'temporary_enchant.inc':(f'// Temporary item enchants, wow build {build}\n'
        'static constexpr std::array<temporary_enchant_entry_t, 1> __temporary_enchant_data { {\n'
        '  {  2713,  0,   29453, "test_oil" },\n} };\n').encode()}

def compiler_files(build):
    return {
        v275.COMPILER_INPUTS['permanent_enchant.inc']:(f'// Permanent item enchants, wow build {build}\n'
            'static constexpr std::array<permanent_enchant_entry_t, 1> __permanent_enchant_data { {\n'
            '{ 91001, 2, 4, 0x800, 0x1f, "enchant_ring__new_haste" },\n} };\n').encode(),
        v275.COMPILER_INPUTS['spell_item_enchantment.inc']:(f'// SpellItemEnchantment, wow build {build}\n'
            '{ 91001, 0, -7, 0, 80, 120, 0, 0, 0, { 5, 0, 0 }, { 0, 0, 0 }, { 36, 0, 0 }, { 0.8623f, 0.0000f, 0.0000f }, 0, "New 91001" },\n').encode(),
        v275.COMPILER_INPUTS['spelltext_data.inc']:(f'// SpellText, wow build {build}\n'
            '{ 1234567, "Occasionally grants haste when striking.", 0, 0 },\n').encode(),
        v275.COMPILER_INPUTS['data_enums.hh']:b'enum item_enchantment_type { ITEM_ENCHANTMENT_STAT=5 };\n',
        v275.COMPILER_INPUTS['enchants.cpp']:b'case ITEM_ENCHANTMENT_STAT: break;\n'}

class Response(io.BytesIO):
    status=200
    def __enter__(self):return self
    def __exit__(self,*exc):self.close()

class Remote:
    def __init__(self,build=BUILD,extra=None):
        self.raw={**compiler_files(build),
            'engine/player/unique_gear_midnight.cpp':registry('midnight',12),
            'engine/player/unique_gear_thewarwithin.cpp':registry('thewarwithin',11),
            SOURCE_PATH:registry('new_world',13),
            'engine/player/unique_gear_unregistered.cpp':registry('unregistered',13)}
        self.names=['thewarwithin','midnight','new_world']
        if extra:
            self.names.append('another');self.raw['engine/player/unique_gear_another.cpp']=extra
        self.raw['engine/player/unique_gear.cpp']=(
            'void unique_gear::register_special_effects()\n{\n'+
            ''.join('  '+n+'::register_special_effects();\n' for n in self.names)+
            '  // unregistered::register_special_effects();\n}\n'
            'void unique_gear::unregister_special_effects()\n{}\n').encode()
        self.calls=[];self.corrupt=None
        self.trees={REV:[{'path':'engine','type':'tree','sha':'1'*40}],
            '1'*40:[{'path':p,'type':'tree','sha':str(i)*40} for p,i in [('player',2),('dbc',3),('item',4)]],
            '3'*40:[{'path':'generated','type':'tree','sha':'5'*40}]}
        dirs={'engine/player':'2'*40,'engine/dbc':'3'*40,'engine/item':'4'*40,'engine/dbc/generated':'5'*40}
        for path,raw in self.raw.items():
            directory,name=path.rsplit('/',1)
            self.trees.setdefault(dirs[directory],[]).append({'path':name,'type':'blob','sha':seed.git_blob(raw),'size':len(raw)})
    def fetch(self,req,timeout):
        self.calls.append(req.full_url)
        u=urlsplit(req.full_url)
        if u.hostname=='api.github.com':
            return Response(json.dumps({'tree':self.trees[u.path.split('/')[-1]],'truncated':False}).encode())
        assert u.hostname=='raw.githubusercontent.com',u.hostname
        path=u.path.split('/'+REV+'/',1)[1]
        raw=self.raw[path]
        return Response(raw+b'x' if path==self.corrupt else raw)

def prepare(root,build,expansion):
    wago=root/'wago';wago.mkdir()
    tables={}
    for name,raw in [('Item',b'ID,ClassID,SubclassID,InventoryType\n101,0,5,0\n102,0,1,0\n103,0,3,0\n104,0,8,0\n105,0,3,0\n'),
                     ('ItemSparse',(f'ID,ExpansionID,Display_lang\n101,{expansion},Feast\n102,{expansion},Potion\n103,{expansion},Flask\n104,{expansion},Oil\n105,{expansion-1},Old Flask\n').encode())]:
        (wago/(name+'.csv')).write_bytes(raw)
        tables[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    (wago/'receipt.json').write_text(json.dumps({'schema':'v161_wago_zero_seed_csv_snapshot_v1','status':'ALL_CSV_DOWNLOADED_NOT_YET_INTERPRETED','locale':'enUS','build':build,'tables':tables}))
    scope={'expansion_id':expansion,'source_basis':'LIVE_WCL_ACTIVE_ZONES_AND_SAME_BUILD_DB2'}
    source=root/'v163.json';source.write_text(json.dumps({'schema':v216.season_join.SCHEMA,'build':build,'source_provider':'WAGO_TOOLS_PINNED_DB2_WCL_LIVE','auto_source_scope':scope}))
    linked={'status':'DB2_WCL_CANDIDATES_JOINED_SEASON_CONDITIONS_PENDING','candidate_path':str(source),'source_scope':scope,'stage':{'receipt_sha256':'a'*64}}
    folder=root/'source/v229_pinned_generated';folder.mkdir(parents=True)
    data=generated(build)
    doc=seed.inventory(data,simc_revision=REV,expected_build=build,previous_game_build=None,season_event='cold_start',expected_git_blob={k:seed.git_blob(v) for k,v in data.items()})
    for name,raw in data.items():(folder/name).write_bytes(raw)
    (folder/seed.RECEIPT).write_text(json.dumps(doc))
    pin={'source_dir':str(folder),'simc_receipt_sha256':doc['receipt_sha256'],'source_stage':{'stage_id':'fresh-v229-pinned-simc-generated','status':'EXECUTED_AND_SEALED','receipt_sha256':'b'*64,'output_paths':{k:'source/v229_pinned_generated/'+k for k in (*data,seed.RECEIPT)}}}
    return dict(stage_root=root,wago_folder=wago,build=build,linked=linked,pinned_simc=pin)

class ExpansionSourceTests(unittest.TestCase):
    def test_new_major_source_to_existing_db2_join_compiler_and_reuse(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);remote=Remote();args=prepare(root,BUILD,12)
            with patch('subprocess.Popen',side_effect=AssertionError('NO_NATIVE')):
                first=v216._fresh_consumable_item_source_stage(**args,transport=remote.fetch)
                self.assertEqual(first['status'],'FRESH_FOOD_POTION_FLASK_ENHANCEMENT_DB2_CANDIDATES_NOT_USER_ADMITTED',first)
                self.assertEqual(first['network_calls_by_stage'],7)
                self.assertFalse(first['environment_ready'])
                self.assertEqual((first['J'],first['F'],first['O']),(None,None,None))
                doc=json.loads(pathlib.Path(first['simc_effect_source_receipt_path']).read_text())
                self.assertEqual(doc['source']['path'],SOURCE_PATH)
                self.assertEqual(doc['source']['sha256'],seed.digest(remote.raw[SOURCE_PATH]))
                self.assertEqual([r['minimum_game_version'] for r in doc['candidates']['potion']],[[13,1,0],[13,0,0]])
                self.assertEqual(doc['candidates']['food'][0]['minimum_game_version'],[13,0,0])
                self.assertEqual(doc['candidates']['embellishment_or_darkmoon'][0]['minimum_game_version'],[13,0,0])
                self.assertFalse(any('unregistered.cpp' in u for u in remote.calls))
                candidates=json.loads(pathlib.Path(first['candidate_path']).read_text())
                self.assertEqual({r['item_id'] for r in candidates['items']},{101,102,103,104})
                self.assertTrue(all(not r['ui_selectable'] for r in candidates['items']))
                before=len(remote.calls)
                second=v216._fresh_consumable_item_source_stage(**args,transport=remote.fetch)
                self.assertEqual(second['network_calls_by_stage'],0)
                self.assertEqual(second['source_stage']['status'],'REUSED_VERIFIED')
                self.assertEqual(len(remote.calls),before)
                # RUNNING outputs do not carry the completed dispatcher proof.
                # Only the unfinished source stage is replayed, never a Native.
                receipt_path=root/'.stage_receipts'/('fresh-v189-v190-consumable-physical-other.json')
                receipt=json.loads(receipt_path.read_text())
                stage=v216.stage_engine
                intent=stage._seal({k:receipt[k] for k in ('schema','stage_id','stage_version','input_fingerprint','output_paths')}|{'status':'RUNNING'})
                receipt_path.write_text(stage.canonical(intent)+'\n')
                replay=v216._fresh_consumable_item_source_stage(**args,transport=remote.fetch)
                self.assertEqual(replay['network_calls_by_stage'],7)
                self.assertEqual(replay['source_stage']['status'],'EXECUTED_AND_SEALED')
                first=replay
                compiled=v275.collect(stage_root=root,build=BUILD,pinned_simc=args['pinned_simc'],consumables=first,transport=remote.fetch)
                self.assertEqual(compiled['status'],'PINNED_V211_AND_GENERATED_SOURCES_SEALED',compiled)
                manifest=json.loads(pathlib.Path(compiled['manifest_path']).read_text())
                self.assertEqual(manifest['files']['unique_gear.cpp']['source_path'],SOURCE_PATH)
                classifier.load_fresh_sources(pathlib.Path(compiled['source_dir']),manifest,game_build=BUILD,simc_revision=REV)
                self.assertEqual(sum(SOURCE_PATH in u for u in remote.calls),2) # initial + unfinished replay, no compiler redownload
                before=len(remote.calls)
                cached=v275.collect(stage_root=root,build=BUILD,pinned_simc=args['pinned_simc'],consumables=first,transport=remote.fetch)
                self.assertEqual(cached['network_calls_by_stage'],0)
                self.assertEqual(len(remote.calls),before)
                raw=pathlib.Path(first['simc_effect_source_receipt_path']);raw.write_bytes(raw.read_bytes()+b' ')
                bad=v216._fresh_consumable_item_source_stage(**args,transport=remote.fetch)
                self.assertEqual(bad['status'],'FRESH_CONSUMABLE_HANDLER_OR_DB2_JOIN_PENDING')
                self.assertEqual(bad['network_calls_by_stage'],0)
    def test_no_guess_on_ambiguity_wrong_major_corruption_or_unsupported_control(self):
        for remote,build,reason in [(Remote(extra=registry('another',13)),BUILD,'AMBIGUOUS'),(Remote(),'14.1.0.99999','NOT_FOUND')]:
            with self.assertRaisesRegex(v275.SimCCompilerInputBlocked,reason):v275.discover_expansion_handlers(revision=REV,build=build,transport=remote.fetch)
        remote=Remote();remote.corrupt=SOURCE_PATH
        with self.assertRaisesRegex(v275.SimCCompilerInputBlocked,'GIT_BLOB_MISMATCH'):v275.discover_expansion_handlers(revision=REV,build=BUILD,transport=remote.fetch)
        raw=registry('new_world',13).replace(b'  // Food\n',b'  // Food\n  set_max_version( "13.1.0" );\n')
        with self.assertRaisesRegex(v275.SimCCompilerInputBlocked,'BOUNDED_REGISTRATION_UNSUPPORTED'):v275._discover_versioned_handlers(raw,SOURCE_PATH,REV,BUILD)
    def test_known_expansion_keeps_one_request_and_sealed_source_reuse(self):
        with tempfile.TemporaryDirectory() as td:
            build='12.1.5.99999';root=pathlib.Path(td);remote=Remote(build);args=prepare(root,build,11)
            first=v216._fresh_consumable_item_source_stage(**args,transport=remote.fetch)
            self.assertEqual(first['network_calls_by_stage'],1)
            self.assertEqual(first['status'],'FRESH_FOOD_POTION_FLASK_ENHANCEMENT_DB2_CANDIDATES_NOT_USER_ADMITTED',first)
            self.assertTrue(remote.calls[0].endswith(legacy.SOURCE))
            second=v216._fresh_consumable_item_source_stage(**args,transport=remote.fetch)
            self.assertEqual(second['network_calls_by_stage'],0)
            self.assertEqual(len(remote.calls),1)
            compiled=v275.collect(stage_root=root,build=build,pinned_simc=args['pinned_simc'],consumables=first,transport=remote.fetch)
            self.assertEqual(compiled['status'],'PINNED_V211_AND_GENERATED_SOURCES_SEALED',compiled)
            manifest=json.loads(pathlib.Path(compiled['manifest_path']).read_text())
            self.assertEqual(manifest['files']['unique_gear.cpp']['source_path'],legacy.SOURCE)

if __name__=='__main__':unittest.main()
