import base64
import hashlib
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "runner"))
import season_source_inventory as inventory
import season_source_research as research
import v193_simc_local_updater as updater
from tests.test_season_source_inventory import Response

A, B = "a"*40, "b"*40
BUILD = "12.1.7.71319"


class ResearchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.manager = updater.SimCManager(pathlib.Path(temp.name)/"managed")
        self.blobs = {}

    def blob(self, text):
        raw = text.encode() if isinstance(text, str) else text
        sha = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        self.blobs[sha] = {"sha": sha, "encoding": "base64", "size": len(raw),
                           "content": base64.b64encode(raw).decode()}
        return "100644 blob " + sha

    def store(self, rev, entries):
        inventory._store(self.manager, {"schema": inventory.SCHEMA,
            "source_sha": rev, "game_build": BUILD, "scope": inventory.SCOPE,
            "identity_domain": inventory.DOMAIN, "entries": entries})

    def opener(self):
        return mock.Mock(side_effect=lambda req, timeout:
                         Response(req.full_url, self.blobs[req.full_url.rsplit("/",1)[-1]]))

    def run_research(self, **kwargs):
        return research.investigate(self.manager, revision=B, game_build=BUILD, **kwargs)

    def test_unknown_file_format_and_profile_join(self):
        old = self.blob('add_option( opt_bool("prior", a) );')
        new = self.blob('add_option( opt_unseen("future", b) );')
        unknown = self.blob('entirely_new_registration("new", struct);')
        profile = self.blob('future=2/4:3\nfuture[0]=red\n')
        self.store(A, {"engine": old, "profile": profile})
        self.store(B, {"engine": new, "new.unknown": unknown, "profile": profile})
        get = self.opener()
        got = self.run_research(baseline_revision=A, profile_paths=["profile"], opener=get)
        rows = {r["path"]: r for r in got["files"]}
        self.assertEqual(rows["engine"]["registrations"]["records"][0]["helper"], "opt_unseen")
        self.assertEqual(rows["new.unknown"]["status"], "COVERAGE_REVIEW_REQUIRED")
        observed = rows["profile"]["current_inputs"]["records"][0]
        self.assertEqual(observed["key"], "future")
        self.assertEqual(observed["literal_evidence"][0]["path"], "engine")
        self.assertEqual(observed["ownership"], "UNRESOLVED")
        self.assertEqual(rows["profile"]["unparsed_lines"]["records"], [2])
        self.assertEqual(get.call_count, 4)  # shared profile once
        self.assertFalse(got["module_admitted"])

    def test_blob_tamper_and_non_text_stay_unresolved(self):
        bad = self.blob("x")
        self.blobs[bad.split()[-1]]["content"] = base64.b64encode(b"y").decode()
        binary = self.blob(b"\0x")
        self.store(B, {"bad": bad, "binary": binary, "link": "120000 blob " + "c"*40})
        get = self.opener()
        got = self.run_research(paths=["bad","binary","link"], opener=get)
        self.assertEqual([r["current_status"] for r in got["files"]],
            ["SOURCE_BLOB_UNAVAILABLE","NON_TEXT_OR_UNKNOWN_ENCODING","NON_REGULAR_BLOB"])
        self.assertEqual(get.call_count, 2)

    def test_missing_inventory_and_no_baseline_not_assumed_complete(self):
        no_http = mock.Mock(side_effect=AssertionError("NO_HTTP"))
        self.assertEqual(self.run_research(opener=no_http)["status"], "CURRENT_INVENTORY_UNAVAILABLE")
        self.store(B, {"x": self.blob("x")})
        self.assertEqual(self.run_research(opener=no_http)["status"], "EXPLICIT_SCOPE_REQUIRED")
        self.assertEqual(self.run_research(baseline_revision=A, opener=no_http)["status"], "BASELINE_UNAVAILABLE")
        with self.assertRaises(ValueError):
            self.run_research(paths=["not-in-tree"], opener=no_http)

    def test_bounded_batches_and_unchanged_source_skip(self):
        ident = self.blob("new structure")
        self.store(A, {"same": ident, "deleted": ident})
        self.store(B, {"same": ident, **{str(i): ident for i in range(7)}})
        get = self.opener()
        first = self.run_research(baseline_revision=A, opener=get)
        self.assertEqual(first["next_offset"], 6)
        self.assertEqual(get.call_count, 1)
        second = self.run_research(baseline_revision=A, offset=6, opener=get)
        self.assertIsNone(second["next_offset"])
        self.assertEqual(second["files"][-1]["status"], "REMOVED_PATH_REVIEW")
        skip = self.run_research(baseline_revision=A, paths=["same"], opener=get)
        self.assertEqual(skip["files"][0]["status"], "UNCHANGED_IDENTITY")
        self.assertEqual(skip["unique_blob_attempts"], 0)


if __name__ == "__main__":
    unittest.main()
