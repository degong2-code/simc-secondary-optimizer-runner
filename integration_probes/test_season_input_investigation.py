import unittest
from season_input_investigation import compare_profiles, inspect_option_source, correlate, compare_option_sources, compare_source_inventory


class InvestigationTests(unittest.TestCase):
    def test_non_trait_shapes_and_owned_values(self):
        before = 'item=old,id=17\nowned=1\nformer=1\n'
        after = 'item=new,id=18,unknown=blue:2\nowned=2\nnew_flag=1\nnew_text=abc\nnew_list=2/4:3\nnew_object=a,b=c\n'
        report = compare_profiles(after, baseline=before, owned_keys={'item', 'owned'})
        obs = {r['key']: r for r in report['observations']}
        self.assertEqual(obs['item']['change'], 'FORM_CHANGED')
        self.assertEqual(obs['item']['ownership'], 'CORE')
        self.assertEqual(obs['owned']['change'], 'VALUE_CHANGED')
        self.assertEqual(obs['former']['change'], 'REMOVED_KEY')
        self.assertEqual(obs['new_flag']['change'], 'ADDED_KEY')
        self.assertEqual(len(obs), 7)
        self.assertNotIn('blue', repr(report))

    def test_new_syntax_and_exclusions_remain_visible(self):
        report = compare_profiles('# ignored\nfuture[0]=1\nfuture=2\nfuture+=3\nactions.x=/spell',
                                  owned_keys=set(), excluded_prefixes=('actions.',))
        self.assertEqual(report['current_unresolved_lines'], [2])
        self.assertEqual(report['current_excluded_counts'], {'actions.': 1})
        self.assertEqual(report['observations'][0]['current_forms'], [('=', 'N'), ('+=', 'N')])
        with self.assertRaises(ValueError):
            compare_profiles('x=1', owned_keys=set(), excluded_prefixes=('x',))

    def test_registration_helper_is_open_ended(self):
        src = '''add_option( opt_string( "future", text ) );
add_option( opt_never_seen_before( "future_blob", value ) );
add_option( opt_map( "future.", values ) );
add_option( opt_append( "future+", text ) );
add_option( opt_func( generated_name, handler ) );
add_option( custom_registration( argument ) );
add_option(
// add_option( opt_bool( "fake", x ) );
/* add_option( opt_bool( "fake2", x ) ); */'''
        result = inspect_option_source(src)
        self.assertEqual([r['helper'] for r in result['records']],
                         ['opt_string', 'opt_never_seen_before', 'opt_map', 'opt_append'])
        self.assertEqual(result['unresolved_lines'], [5, 6, 7])
        report = compare_profiles('future=x\nfuture.child=y\nfuture_blob=3\nother=9', owned_keys=set())
        linked = {r['key']: r for r in correlate(report, result['records'])}
        self.assertEqual(len(linked['future']['literal_evidence']), 2)
        self.assertEqual(len(linked['future.child']['prefix_evidence']), 1)
        self.assertEqual(linked['other']['literal_evidence'], [])

    def test_new_registration_callsite(self):
        self.assertEqual(inspect_option_source('register_new( opt_new("x", y) );',
                         registration_markers=('register_new',))['records'][0]['helper'], 'opt_new')

    def test_order_and_operator_changes_are_not_collapsed(self):
        r = compare_profiles('x=2\nx+=1', baseline='x=1\nx=2', owned_keys=set())
        self.assertEqual(r['observations'][0]['change'], 'FORM_CHANGED')
        self.assertEqual(r['observations'][0]['current_lines'], [1, 2])

    def test_empty_baseline_is_not_missing(self):
        self.assertEqual(compare_profiles('x=1', baseline='', owned_keys=set())['observations'][0]['change'], 'ADDED_KEY')
        self.assertEqual(compare_profiles('x=1', owned_keys=set())['observations'][0]['change'], 'OBSERVED')
        self.assertEqual(compare_profiles('x=1', baseline='x=1', owned_keys=set())['observations'], [])

    def test_unknown_source_structure_does_not_appear_unchanged(self):
        old = 'add_option( opt_bool("known", a) );'
        new = old + '\nbrand_new_schema.register("something", table);'
        report = compare_option_sources(new, baseline=old)
        self.assertTrue(report['source_changed'])
        self.assertEqual(report['registration_changes'], [])
        self.assertEqual(report['status'], 'SOURCE_CHANGED_WITHOUT_REGISTRATION_DELTA')
        self.assertEqual(compare_option_sources('brand_new_schema.register("something", table);',
                         baseline=old)['status'], 'COVERAGE_REVIEW_REQUIRED')

    def test_source_registration_delta_and_digest(self):
        old = 'add_option( opt_bool("known", a) );'
        new = 'add_option( opt_new("known", a) );'
        r = compare_option_sources(new, baseline=old)
        self.assertEqual(r['status'], 'SOURCE_CHANGED_WITH_REGISTRATION_DELTA')
        self.assertEqual(len(r['registration_changes']), 2)
        self.assertNotEqual(r['current_sha256'], r['baseline_sha256'])
        self.assertFalse(compare_option_sources(old, baseline=old)['source_changed'])

    def test_ambiguous_declarations_preserved(self):
        r = compare_profiles('x=1', owned_keys=set())
        dec = [{'literal':'x','helper':'opt_bool','source':'A'}, {'literal':'x','helper':'opt_func','source':'B'}]
        self.assertEqual(len(correlate(r, dec)[0]['literal_evidence']), 2)

    def test_unknown_line_change_with_same_location(self):
        r = compare_profiles('future[0]=blue', baseline='future[0]=red', owned_keys=set())
        self.assertEqual(r['observations'], [])
        self.assertEqual(r['current_unresolved_lines'], r['baseline_unresolved_lines'])
        self.assertTrue(r['unresolved_content_changed'])
        self.assertTrue(r['source_changed'])
        self.assertNotIn('blue', repr(r))
        self.assertFalse(compare_profiles('future[0]=red', baseline='future[0]=red',
                                          owned_keys=set())['unresolved_content_changed'])

    def test_inventory_unknown_paths_and_formats(self):
        before = {'engine/base.cpp': 'a', 'old.lua': 'b', 'stable': 'c'}
        after = {'engine/base.cpp': 'd', 'new/unknown.format': 'e', 'stable': 'c'}
        r = compare_source_inventory(after, baseline=before, complete_scope=True)
        self.assertEqual([(x['path'], x['change']) for x in r['changes']],
                         [('engine/base.cpp', 'MODIFIED'), ('new/unknown.format', 'ADDED'),
                          ('old.lua', 'REMOVED')])

    def test_partial_inventory_does_not_claim_removal(self):
        r = compare_source_inventory({'new': 'a'}, baseline={'old': 'b'})
        self.assertEqual([x['change'] for x in r['changes']], ['NEWLY_OBSERVED', 'NOT_OBSERVED'])
        self.assertEqual(compare_source_inventory({'new': 'a'})['changes'][0]['change'], 'OBSERVED')
        with self.assertRaises(ValueError):
            compare_source_inventory({'bad': None})


if __name__ == '__main__':
    unittest.main()
