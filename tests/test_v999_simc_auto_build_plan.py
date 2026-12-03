import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"integration_probes"))
import v999_simc_auto_build_plan as auto

BUILD="12.1.7.71263"
SHA="a"*40
LIVE={"status":"LIVE_RETAIL_BUILD_SOURCE_OBSERVED","region":"KR","game_build":BUILD}

class AutoPlan(unittest.TestCase):
    def setUp(self):
        self.manager=mock.Mock()
        self.manager.check_for_retail_compatibility.return_value={
            "retail_compatibility":{"status":"MATCHING_SOURCE_REQUIRES_BUILD",
                "source_only_candidate":{"source_build":BUILD,"source_headers_checked":3,
                                         "revision_full":SHA}}}
        self.manager._candidate_source_proof.return_value={
            "source_build":BUILD,"source_headers_checked":3}
    def plan(self,releases):
        with mock.patch.object(auto.provision,"published_candidates",side_effect=releases):
            return auto.plan(self.manager,live_loader=lambda **kw:LIVE)
    def test_exact_source_build_request(self):
        self.assertEqual(self.plan(lambda *a,**k:[]),
                         {"status":"BUILD_REQUIRED","game_build":BUILD,"source_sha":SHA})
    def test_existing_cache_prevents_compile(self):
        self.assertEqual(self.plan(lambda *a,**k:[{"source_sha":SHA}])["status"],"PUBLIC_CACHE_AVAILABLE")
    def test_official_candidate_precedes_cache(self):
        self.manager.check_for_retail_compatibility.return_value={
            "retail_compatibility":{"status":"SOURCE_BUILD_MATCHED_BINARY_UNVERIFIED"},
            "candidate":{"filename":"fixture"}}
        self.assertEqual(self.plan(lambda *a,**k:self.fail("NO_CACHE_QUERY"))["status"],"OFFICIAL_CANDIDATE_AVAILABLE")
    def test_source_mismatch_no_compile(self):
        self.manager.check_for_retail_compatibility.return_value={
            "retail_compatibility":{"status":"SIMC_SOURCE_BUILD_MISMATCH"}}
        self.assertEqual(self.plan(lambda *a,**k:[])["status"],"MATCHING_SOURCE_NOT_VERIFIED")
    def test_source_failure_is_not_cache_miss(self):
        with self.assertRaises(OSError):
            self.plan(OSError("network"))
    def test_invalid_live_build_stops_before_lookup(self):
        with self.assertRaises(auto.provision.ProvisionBlocked):
            auto.plan(self.manager,live_loader=lambda **kw:{})
        self.manager.check_for_retail_compatibility.assert_not_called()
