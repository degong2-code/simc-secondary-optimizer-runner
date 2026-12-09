import io
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "runner"))
import season_source_inventory as inventory
import v193_simc_local_updater as updater

BUILD = "12.1.7.71319"
A, B, TREE = "a"*40, "b"*40, "c"*40


class Response(io.BytesIO):
    status = 200

    def __init__(self, url, data):
        super().__init__(json.dumps(data).encode())
        self.url = url

    def geturl(self):
        return self.url


def leaf(path, sha=A, mode="100644", kind="blob"):
    return {"path": path, "mode": mode, "type": kind, "sha": sha}


class InventoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.manager = updater.SimCManager(pathlib.Path(temp.name) / "managed")
        self.proof = mock.patch.object(self.manager, "_candidate_source_proof",
            side_effect=lambda sha, build: {"source_revision": sha, "source_build": build,
                                           "source_headers_checked": 3}).start()
        self.addCleanup(mock.patch.stopall)

    def upstream(self, sha=A, rows=None, truncated=False, wrong_tree=False):
        rows = rows if rows is not None else [
            leaf("engine", mode="040000", kind="tree"),
            leaf("engine/new.unknown"), leaf("extensionless"),
            leaf("dependency", mode="160000", kind="commit")]
        commit = {"sha": sha, "tree": {"sha": TREE}}
        def get(req, timeout):
            url = req.full_url
            if url.endswith("/git/commits/" + sha):
                return Response(url, commit)
            if url.endswith("/commits/" + sha[:7]):
                return Response(url, {"sha": sha, "commit": {"tree": {"sha": TREE}}})
            if url.endswith("/git/trees/" + TREE + "?recursive=1"):
                return Response(url, {"sha": B if wrong_tree else TREE,
                                      "truncated": truncated, "tree": rows})
            raise AssertionError(url)
        return mock.Mock(side_effect=get)

    def run_research(self, revision=A, baseline=None, opener=None):
        return inventory.investigate(self.manager, revision=revision, game_build=BUILD,
                                     baseline_revision=baseline, opener=opener)

    def test_exact_pinned_tree_cache_and_no_content_filter(self):
        opener = self.upstream()
        got = self.run_research(opener=opener)
        self.assertEqual(got["status"], "SOURCE_INVENTORY_AVAILABLE")
        self.assertEqual(got["origin"], "OFFICIAL_PINNED_SOURCE_TREE")
        self.assertEqual(got["entry_count"], 3)
        self.assertFalse(got["binary_attested"])
        self.assertEqual(opener.call_count, 2)
        self.proof.assert_called_once_with(A, BUILD)
        cached = self.run_research(opener=mock.Mock(side_effect=AssertionError("NO_HTTP")))
        self.assertEqual(cached["origin"], "LOCAL_SOURCE_OBSERVATION")
        self.assertEqual(cached["inventory_sha256"], got["inventory_sha256"])
        self.proof.assert_called_once_with(A, BUILD)

    def test_short_resolution_and_explicit_baseline(self):
        self.run_research(opener=self.upstream())
        rows = [leaf("engine/new.unknown", B), leaf("brand-new.schema", B),
                leaf("dependency", mode="160000", kind="commit")]
        got = self.run_research(B[:7], A, self.upstream(B, rows))
        self.assertEqual(got["source_revision"], B)
        self.assertEqual(got["comparison"]["counts"], {"ADDED": 1, "REMOVED": 1, "MODIFIED": 1})
        self.assertEqual(got["comparison"]["unchanged"], 1)
        missing = self.run_research(B, "d"*40, mock.Mock(side_effect=AssertionError("NO_HTTP")))
        self.assertEqual(missing["comparison"]["status"], "BASELINE_UNAVAILABLE")

    def test_partial_or_wrong_tree_not_cached(self):
        for opener in (self.upstream(truncated=True), self.upstream(wrong_tree=True),
                       self.upstream(rows=[leaf("same"), leaf("same", B)])):
            self.assertEqual(self.run_research(opener=opener)["status"], "SOURCE_INVENTORY_UNAVAILABLE")
            self.assertIsNone(inventory.read_cached(self.manager, A))

    def test_mismatched_build_never_reads_tree(self):
        self.proof.side_effect = None
        self.proof.return_value = {"source_revision": A, "source_build": "12.1.7.71320",
                                   "source_headers_checked": 0}
        opener = self.upstream()
        self.assertEqual(self.run_research(opener=opener)["status"], "SOURCE_INVENTORY_UNAVAILABLE")
        self.assertEqual(opener.call_count, 1)
        self.assertIsNone(inventory.read_cached(self.manager, A))

    def test_local_build_schema_reuse_and_corruption(self):
        root = self.manager.root / "local-build" / "source-inventory"
        root.mkdir(parents=True)
        doc = {"schema": inventory.SCHEMA, "source_sha": A, "game_build": BUILD,
               "scope": inventory.SCOPE, "identity_domain": inventory.DOMAIN,
               "entries": {"any.format": "100644 blob " + B}}
        path = root / (A + ".json")
        path.write_text(json.dumps(doc), encoding="utf8")
        got = self.run_research(opener=mock.Mock(side_effect=AssertionError("NO_HTTP")))
        self.assertEqual(got["entry_count"], 1)
        self.proof.assert_not_called()
        path.write_text("not-json", encoding="utf8")
        self.assertEqual(self.run_research(opener=self.upstream())["origin"],
                         "OFFICIAL_PINNED_SOURCE_TREE")

    def test_wrong_commit_and_http_failure_are_optional(self):
        def wrong(req, timeout):
            return Response(req.full_url, {"sha": B, "tree": {"sha": TREE}})
        self.assertEqual(self.run_research(opener=wrong)["status"], "SOURCE_INVENTORY_UNAVAILABLE")
        self.proof.assert_not_called()
        self.assertEqual(self.run_research(opener=mock.Mock(side_effect=OSError("network")))["status"],
                         "SOURCE_INVENTORY_UNAVAILABLE")

    def test_no_arbitrary_path_or_ref(self):
        for revision in ("main", "../a", "a"*39, "https://example.invalid"):
            with self.assertRaises(ValueError):
                self.run_research(revision, opener=mock.Mock(side_effect=AssertionError("NO_HTTP")))


if __name__ == "__main__":
    unittest.main()
