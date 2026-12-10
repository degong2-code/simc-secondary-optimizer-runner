import pathlib
import sys
import tempfile
import unittest
from unittest import mock
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import v1000_local_simc_source_build as local
import v193_simc_local_updater as updater
import v660_simc_one_click_provision as one

BUILD="12.1.7.71263"
SHA="a"*40
SOURCE={"revision_full":SHA,"source_build":BUILD,"source_headers_checked":3}

class LocalBuild(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.manager=updater.SimCManager(self.temp.name,platform="win32")
        self.builder=local.LocalBuilder(self.manager)
    def test_no_tools_without_consent_does_not_install_or_download(self):
        with mock.patch.object(local,"discover_tools",return_value=None), \
             mock.patch.object(local,"install_tools",side_effect=AssertionError("NO_INSTALL")), \
             mock.patch.object(local,"fetch_source",side_effect=AssertionError("NO_FETCH")):
            got=self.builder.build(SOURCE,BUILD)
        self.assertEqual(got["status"],"LOCAL_BUILD_TOOLS_REQUIRED")
        self.assertFalse(self.builder.progress()["active"])
        self.assertIsNone(self.manager.status()["installed"])
    def test_invalid_source_never_installs(self):
        with mock.patch.object(local,"discover_tools",side_effect=AssertionError("NO_TOOLS")):
            with self.assertRaisesRegex(updater.UpdateBlocked,"SIMC_LOCAL_SOURCE_PIN_INVALID"):
                self.builder.build({**SOURCE,"source_build":"12.1.5.70961"},BUILD,allow_tool_install=True)
    def test_tool_restart_keeps_old_state(self):
        with mock.patch.object(local,"discover_tools",return_value=None), \
             mock.patch.object(local,"install_tools",return_value=True):
            self.assertEqual(self.builder.build(SOURCE,BUILD,allow_tool_install=True)["status"],"LOCAL_BUILD_RESTART_REQUIRED")
        self.assertIsNone(self.manager.status()["installed"])
    def test_existing_tools_compile_once_and_activate(self):
        with mock.patch.object(local,"discover_tools",return_value={"fixture":True}), \
             mock.patch.object(local,"install_tools",side_effect=AssertionError("NO_INSTALL")), \
             mock.patch.object(local.retail,"discover",return_value={"game_build":BUILD}), \
             mock.patch.object(local,"fetch_source",return_value={}) as fetch, \
             mock.patch.object(local,"compile_cli",return_value=(pathlib.Path("simc.exe"),2)) as compile, \
             mock.patch.object(self.manager,"activate_local_compiled",return_value={"installed":{"source_game_build":BUILD}}) as activate:
            got=self.builder.build(SOURCE,BUILD)
        self.assertEqual(got["status"],"LOCAL_SOURCE_BUILT_INSTALLED")
        self.assertTrue(got["new_compilation"])
        fetch.assert_called_once();compile.assert_called_once();activate.assert_called_once()
        self.assertEqual(list((self.manager.root/"local-build").glob("src-*")),[])
    def test_live_change_before_activation(self):
        with mock.patch.object(local,"discover_tools",return_value={}), \
             mock.patch.object(local.retail,"discover",side_effect=[{"game_build":BUILD},{"game_build":"12.1.7.71264"}]), \
             mock.patch.object(local,"fetch_source",return_value={}), \
             mock.patch.object(local,"compile_cli",return_value=(pathlib.Path("simc.exe"),2)), \
             mock.patch.object(self.manager,"activate_local_compiled",side_effect=AssertionError("NO_ACTIVATION")):
            with self.assertRaisesRegex(updater.UpdateBlocked,"SIMC_LOCAL_LIVE_BUILD_CHANGED"):
                self.builder.build(SOURCE,BUILD)
        self.assertIsNone(self.manager.status()["installed"])
    def test_failure_stage_and_current_log_are_bound_to_attempt(self):
        root=self.manager.root/"local-build"
        root.mkdir(parents=True)
        old_log=root/"last-build.log"
        old_log.write_bytes(b"previous attempt")
        with mock.patch.object(local,"discover_tools",side_effect=OSError("private path")):
            with self.assertRaises(local.LocalBuildFailed) as error:
                self.builder.build(SOURCE,BUILD)
        self.assertEqual(error.exception.detail,{"code":"SIMC_LOCAL_BUILD_FAILED",
            "stage":"SIMC_LOCAL_BUILD","build_phase":"TOOLS"})
        self.assertEqual(error.exception.http_status,409)
        self.assertEqual(old_log.read_bytes(),b"previous attempt")
        self.assertFalse(self.builder.progress()["active"])
        # Use the real compile_cli stage transitions, not a phase inferred
        # from the error name. The mocked subprocess writes the actual log.
        for failed_code,phase in (("SIMC_LOCAL_CMAKE_CONFIG_FAILED","CONFIGURE"),
                                  ("SIMC_LOCAL_COMPILE_FAILED","COMPILE")):
            def command(*args,code,log,**kw):
                with log.open("ab") as stream:stream.write(code.encode())
                if code==failed_code:raise updater.UpdateBlocked(code)
                return b""
            with mock.patch.object(local,"discover_tools",return_value={"cmake":"cmake","ninja":"ninja"}), \
                 mock.patch.object(local.retail,"discover",return_value={"game_build":BUILD}), \
                 mock.patch.object(local,"fetch_source",return_value={}), \
                 mock.patch.object(local,"_command",side_effect=command), \
                 mock.patch.object(self.manager,"activate_local_compiled",side_effect=AssertionError("NO_ACTIVATE")):
                with self.assertRaises(local.LocalBuildFailed) as error:
                    self.builder.build(SOURCE,BUILD)
            self.assertEqual(error.exception.http_status,422)
            self.assertEqual(error.exception.detail,{"code":failed_code,"stage":"SIMC_LOCAL_BUILD",
                "build_phase":phase,"build_log_path":str(old_log)})
            self.assertIn(failed_code.encode(),old_log.read_bytes())
            self.assertNotIn(b"previous attempt",old_log.read_bytes())
            self.assertFalse(self.builder.progress()["active"])
            self.assertIsNone(self.manager.status()["installed"])
            self.assertEqual(list(root.glob("src-*")),[])

    def test_activation_pe_and_failed_probe_preserve_pointer(self):
        root=pathlib.Path(self.temp.name)
        exe=root/"simc.exe"
        binary=bytearray(100001);binary[:2]=b"MZ";binary[60:64]=(64).to_bytes(4,"little")
        binary[64:70]=b"PE\x00\x00\x64\x86";exe.write_bytes(binary)
        receipt={"source_sha":SHA}
        got=self.manager.activate_local_compiled(exe,source_sha=SHA,game_build=BUILD,build_receipt=receipt,probe=lambda *a,**kw:True)
        self.assertEqual(got["installed"]["archive_source"],"LOCAL_OFFICIAL_SOURCE_BUILD")
        self.assertIsNone(got["installed"]["archive_sha256"])
        before=(root/"installed.json").read_bytes()
        binary[-1]=1;exe.write_bytes(binary)
        with self.assertRaisesRegex(updater.UpdateBlocked,"FAILED"):
            self.manager.activate_local_compiled(exe,source_sha=SHA,game_build=BUILD,build_receipt=receipt,
                probe=mock.Mock(side_effect=updater.UpdateBlocked("FAILED")))
        self.assertEqual((root/"installed.json").read_bytes(),before)
        self.assertEqual(self.manager.status()["active_binary"],got["active_binary"])

    def test_compatible_binary_does_not_enter_local_builder(self):
        live={"status":"LIVE_RETAIL_BUILD_SOURCE_OBSERVED","region":"KR","game_build":BUILD}
        managed={"active_binary":"C:/managed/simc.exe","installed":{"source_game_build":BUILD,"source_revision_full":SHA}}
        with mock.patch.object(self.manager,"status",return_value=managed):
            got=one.prepare_one_click(self.manager,live_loader=lambda **kw:live,
                cli_probe=lambda *a,**kw:True,
                local_builder=mock.Mock(side_effect=AssertionError("NO_LOCAL_BUILD")))
        self.assertEqual(got["status"],"ALREADY_COMPATIBLE_MANAGED")

    def test_source_only_fallback_calls_local_builder(self):
        live={"status":"LIVE_RETAIL_BUILD_SOURCE_OBSERVED","region":"KR","game_build":BUILD}
        checked={"retail_compatibility":{"status":"MATCHING_SOURCE_REQUIRES_BUILD","source_only_candidate":SOURCE}}
        builder=mock.Mock(return_value={"status":"LOCAL_BUILD_TOOLS_REQUIRED","new_compilation":False})
        got=one.prepare_one_click(self.manager,live_loader=lambda **kw:live,
            official_checker=lambda _live:checked,release_loader=lambda url:[],local_builder=builder)
        builder.assert_called_once_with(SOURCE,BUILD)
        self.assertEqual(got["status"],"LOCAL_BUILD_TOOLS_REQUIRED")
        self.assertFalse(got["server_build_trigger_available"])

    def test_no_compatible_binary_preserves_actual_head_diagnostic(self):
        live={"status":"LIVE_RETAIL_BUILD_SOURCE_OBSERVED","region":"KR","game_build":BUILD}
        for observed in ({"status":"BUILD_MISMATCH","source_build":"12.1.7.71260"},
                         {"status":"UNVERIFIED","problem":"SIMC_HEAD_SOURCE_CHECK_FAILED"}):
            with self.subTest(observed=observed):
                checked={"retail_compatibility":{"status":"SIMC_SOURCE_BUILD_MISMATCH",
                    "head_source":observed},"official_index_problem":"OFFICIAL_NIGHTLY_CONNECTION_TIMEOUT"}
                builder=mock.Mock(side_effect=AssertionError("NO_LOCAL_BUILD"))
                got=one.prepare_one_click(self.manager,live_loader=lambda **kw:live,
                    official_checker=lambda _live:checked,release_loader=lambda url:[],
                    local_builder=builder)
                self.assertEqual(got["status"],"NO_COMPATIBLE_BINARY_AVAILABLE")
                self.assertEqual(got["source_diagnostics"]["head_source"],observed)
                self.assertEqual(got["source_diagnostics"]["official_index_problem"],
                    "OFFICIAL_NIGHTLY_CONNECTION_TIMEOUT")
                builder.assert_not_called()
                self.assertIsNone(self.manager.status()["installed"])
