import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import sys
import unittest
from unittest import mock
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "runner"))
import v1000_local_simc_source_build as local
import v193_simc_local_updater as updater

BUILD = "12.1.7.71319"


class SourceInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.git = shutil.which("git")
        if not self.git:
            self.skipTest("Git unavailable")
        self.tools = {"git": self.git, "env": dict(os.environ)}
        self.env = local._source_env(self.tools)
        self.run_git("init", "--quiet")
        self.run_git("config", "user.name", "Test")
        self.run_git("config", "user.email", "test@example.invalid")
        (self.source / "no_extension").write_text("before", encoding="utf8")
        (self.source / "existing.cpp").write_text("old", encoding="utf8")
        self.first = self.commit()
        self.store = self.root / "managed"
        self.store.mkdir()

    def run_git(self, *args):
        return subprocess.check_output([self.git, *args], cwd=self.source, env=self.env)

    def commit(self):
        self.run_git("add", "--all")
        self.run_git("commit", "--quiet", "-m", "test")
        return self.run_git("rev-parse", "HEAD").decode().strip()

    def capture(self, sha):
        return local.capture_source_inventory(self.tools, self.source, self.store, sha, BUILD, self.env)

    def read(self, sha):
        path = self.store / "source-inventory" / (sha + ".json")
        raw = path.read_bytes()
        return json.loads(raw), hashlib.sha256(raw).hexdigest()

    def test_real_git_unknown_paths_changes_and_exact_revision(self):
        one = self.capture(self.first)
        (self.source / "existing.cpp").write_text("new", encoding="utf8")
        (self.source / "no_extension").unlink()
        (self.source / "future.unknown").write_text("new syntax", encoding="utf8")
        second = self.commit()
        (self.source / "untracked.secret").write_text("not committed", encoding="utf8")
        two = self.capture(second)
        old, old_hash = self.read(self.first)
        new, new_hash = self.read(second)
        self.assertEqual(one["sha256"], old_hash)
        self.assertEqual(two["sha256"], new_hash)
        self.assertEqual(one["status"], "SOURCE_INVENTORY_CAPTURED")
        self.assertEqual(set(old["entries"]), {"no_extension", "existing.cpp"})
        self.assertEqual(set(new["entries"]), {"future.unknown", "existing.cpp"})
        self.assertNotEqual(old["entries"]["existing.cpp"], new["entries"]["existing.cpp"])
        self.assertEqual(self.capture(self.first), one)

    def test_malformed_output_and_git_failure_are_optional(self):
        for bad in (b"invalid", b"100644 blob " + b"a"*40 + b"\tx\0" +
                    b"100644 blob " + b"b"*40 + b"\tx\0"):
            with mock.patch.object(local, "_command", return_value=bad):
                self.assertEqual(self.capture(self.first)["status"], "SOURCE_INVENTORY_UNAVAILABLE")
        with mock.patch.object(local, "_command", side_effect=updater.UpdateBlocked("FAILED")):
            self.assertEqual(self.capture(self.first)["status"], "SOURCE_INVENTORY_UNAVAILABLE")
        self.assertFalse((self.store / "source-inventory").exists())

    def test_local_builder_records_capture_before_cleanup(self):
        manager = updater.SimCManager(self.store, platform="win32")
        builder = local.LocalBuilder(manager)
        source = {"revision_full": self.first, "source_build": BUILD, "source_headers_checked": 3}
        def fetched(tools, folder, sha, build, log):
            shutil.copytree(self.source, folder)
            return self.env
        with mock.patch.object(local, "discover_tools", return_value=self.tools), \
             mock.patch.object(local.retail, "discover", return_value={"game_build": BUILD}), \
             mock.patch.object(local, "fetch_source", side_effect=fetched), \
             mock.patch.object(local, "compile_cli", return_value=(pathlib.Path("simc.exe"), 2)), \
             mock.patch.object(manager, "activate_local_compiled", return_value={}) as activate:
            result = builder.build(source, BUILD)
        self.assertTrue(result["new_compilation"])
        receipt = activate.call_args.kwargs["build_receipt"]["source_inventory"]
        self.assertEqual(receipt["status"], "SOURCE_INVENTORY_CAPTURED")
        self.assertEqual(receipt["source_sha"], self.first)
        self.assertTrue((manager.root / "local-build" / "source-inventory" / (self.first + ".json")).is_file())
        self.assertFalse(list((manager.root / "local-build").glob("src-*")))

    def test_local_builder_inventory_failure_does_not_block(self):
        manager = updater.SimCManager(self.store, platform="win32")
        builder = local.LocalBuilder(manager)
        source = {"revision_full": self.first, "source_build": BUILD, "source_headers_checked": 3}
        with mock.patch.object(local, "discover_tools", return_value=self.tools), \
             mock.patch.object(local.retail, "discover", return_value={"game_build": BUILD}), \
             mock.patch.object(local, "fetch_source", return_value=self.env), \
             mock.patch.object(local, "compile_cli", return_value=(pathlib.Path("simc.exe"), 2)), \
             mock.patch.object(manager, "activate_local_compiled", return_value={}) as activate:
            result = builder.build(source, BUILD)
        self.assertTrue(result["new_compilation"])
        self.assertEqual(activate.call_args.kwargs["build_receipt"]["source_inventory"],
                         {"status": "SOURCE_INVENTORY_UNAVAILABLE"})


if __name__ == "__main__":
    unittest.main()
