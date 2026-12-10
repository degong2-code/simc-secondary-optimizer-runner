"""v193: offline official-nightly checks, safe 7z and management lifecycle."""
import hashlib,json,pathlib,ssl,subprocess,sys,tempfile,time,unittest,urllib.error
from unittest import mock

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v193_simc_local_updater as mod

ORIGINAL_PROBE_CLI=mod.probe_cli
NAME="simc-1215-01-win64-710c240.7z"
OFFICIAL_GITHUB_NAME="simc-1210.01.710c240-win64.7z"
INDEX="""<html><a href="simc-1210-03-win64-7bc1071.7z">old</a>
<a href="simc-1215-01-win64-710c240.7z">latest</a>
<a href="https://evil.example/simc-9999-win64-fdef789.7z">bad</a>
<a href="../../evil.7z">bad</a>
<a href="simc-1215-01-winarm64-710c240.7z">wrong arch</a>
</html>"""
LIST="7-Zip 24.09\nPath = file.7z\nType = 7z\n\n----------\nPath = simc.exe\nSize = 200001\nAttributes = A\nEncrypted = -\n\nPath = profiles\nSize = 0\nAttributes = D\nEncrypted = -\n"
class SimCUpdateUnit(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.path=pathlib.Path(self.t.name)
        self.m=mod.SimCManager(self.path/"managed",platform="win32")
        # Existing lifecycle fixtures deliberately use a synthetic PE, not a
        # genuine SimC executable. Verify the real probe separately below.
        probe_patch=mock.patch.object(mod,"probe_cli",return_value=True)
        self.mock_probe=probe_patch.start()
        self.addCleanup(probe_patch.stop)

    def test_official_plural_host_and_bounded_github_fallback(self):
        self.assertEqual(mod.BASE,"https://downloads.simulationcraft.org/nightly/")
        self.assertIn("per_page=4",mod.GITHUB_RUNS)
        self.assertEqual(mod.candidate_urls(
            '<a href="simc-1215-01-win64-710c240.7z">x</a>')[0]["url"],
            mod.BASE+NAME)
        for invalid in [
           'https://download.simulationcraft.org/nightly/'+NAME,
           'https://evil.example/nightly/'+NAME,
           'https://downloads.simulationcraft.org/not-nightly/'+NAME]:
            self.assertEqual(mod.candidate_urls('<a href="'+invalid+'">x</a>'),[])

    def test_cli_non_simulation_smoke_exact_command_failure_and_timeout(self):
        from pathlib import Path
        real=mod.probe_cli
        # setUp mocked this global function; this test deliberately executes
        # the actual implementation captured via original fixture import below.
        real=getattr(self,"original_probe_cli",None) or ORIGINAL_PROBE_CLI
        binary=Path(self.path)/"managed"/"versions"/"simc.exe"
        completed=mock.Mock(returncode=0,stdout=b"SimulationCraft 1215-01\n",
                            stderr=b"")
        with mock.patch.object(mod.subprocess,"run",return_value=completed) as run:
            self.assertTrue(real(binary))
        self.assertEqual(run.call_args.args[0],[str(binary),"display_build=2"])
        self.assertEqual(run.call_args.kwargs["cwd"],str(binary.parent))
        self.assertLessEqual(run.call_args.kwargs["timeout"],20)
        for failure,code in [
            (mock.Mock(returncode=4,stdout=b"Error",stderr=b""),"SIMC_CLI_SMOKE_FAILED"),
            (mock.Mock(returncode=0,stdout=b"other tool",stderr=b""),"SIMC_CLI_SMOKE_OUTPUT_INVALID")]:
            with self.subTest(code=code),mock.patch.object(mod.subprocess,"run",return_value=failure):
                with self.assertRaisesRegex(mod.UpdateBlocked,code):
                    real(binary)
        with mock.patch.object(mod.subprocess,"run",
               side_effect=subprocess.TimeoutExpired("simc",20)):
            with self.assertRaisesRegex(mod.UpdateBlocked,"SIMC_CLI_SMOKE_TIMEOUT"):
                real(binary)
        with mock.patch.object(mod.subprocess,"run",side_effect=OSError("dll missing")):
            with self.assertRaisesRegex(mod.UpdateBlocked,"SIMC_CLI_LAUNCH_FAILED"):
                real(binary)

    def test_duplicate_official_revision_skips_network_extract_and_probe(self):
        self.m.check(INDEX)
        def download(_url,path):
            path.write_bytes(mod.MAGIC+b"good"*32000)
            return {"sha256":mod.sha256(path),"bytes":path.stat().st_size}
        def extract(_archive,folder,_tool):
            exe=folder/"simc.exe"
            exe.write_bytes(b"MZ"+b"real_probe_mock_fixture"*11000)
            return exe
        first=self.m.install(NAME,downloader=download,extractor=extract,sevenzip="mock7z")
        self.assertEqual(first["status"],"NEW_MANAGED_SIMC_ACTIVATED")
        self.assertEqual(first["native_calls_now"],1)
        self.assertEqual(first["non_dps_cli_smoke_calls"],1)
        self.assertEqual(first["dps_native_calls_now"],0)
        self.assertEqual(self.mock_probe.call_count,1)
        before=(self.path/"managed"/"installed.json").read_bytes()
        self.m.check(INDEX)
        def must_not_download(*_):
            raise AssertionError("OFFICIAL_DOWNLOAD_SHOULD_BE_SKIPPED")
        second=self.m.install(NAME,downloader=must_not_download,
                              extractor=extract,sevenzip="mock7z")
        self.assertEqual(second["status"],"MANAGED_SIMC_ALREADY_CURRENT")
        self.assertEqual(second["native_calls_now"],0)
        self.assertEqual(second["non_dps_cli_smoke_calls"],0)
        self.assertEqual(second["active_binary"],first["active_binary"])
        self.assertEqual((self.path/"managed"/"installed.json").read_bytes(),before)
        self.assertEqual(self.mock_probe.call_count,1)

    def test_compatible_official_install_checks_cli_and_reuses_verified_same_build(self):
        from v660_simc_one_click_provision import prepare_one_click
        build="12.1.5.70961"
        live=lambda region: {"status":"LIVE_RETAIL_BUILD_SOURCE_OBSERVED",
                             "region":region,"game_build":build}
        source=lambda revision: {"source_revision":revision,
                                 "source_build":build,"source_headers_checked":3}
        def offer():
            with mock.patch.object(mod,"fetch_index",return_value=INDEX):
                checked=self.m.check_for_retail_compatibility(
                    live_loader=live,source_loader=source)
            self.assertEqual(checked["retail_compatibility"]["status"],
                             "SOURCE_BUILD_MATCHED_BINARY_UNVERIFIED")
        def download(_url,path):
            path.write_bytes(mod.MAGIC+b"good"*32000)
            return {"sha256":mod.sha256(path),"bytes":path.stat().st_size}
        def extract(_archive,folder,_tool):
            exe=folder/"simc.exe"
            exe.write_bytes(b"MZ"+b"real_probe_mock_fixture"*11000)
            return exe
        # A prior raw-index official install cannot yet be reused as proof.
        self.m.check(INDEX)
        first=self.m.install(NAME,downloader=download,extractor=extract,sevenzip="fake")
        self.assertNotIn("source_game_build",first["installed"])
        pointer=self.path/"managed"/"installed.json"
        before=pointer.read_bytes()
        offer()
        with mock.patch.object(mod,"probe_cli",
                   side_effect=mod.UpdateBlocked("SIMC_CLI_EMBEDDED_BUILD_NOT_MATCHED")):
            with self.assertRaisesRegex(mod.UpdateBlocked,"EMBEDDED_BUILD_NOT_MATCHED"):
                self.m.install(NAME,downloader=mock.Mock(side_effect=AssertionError("download")))
        self.assertEqual(pointer.read_bytes(),before)
        offer()
        no_download=mock.Mock(side_effect=AssertionError("download"))
        verified=self.m.install(NAME,downloader=no_download)
        no_download.assert_not_called()
        self.mock_probe.assert_called_with(pathlib.Path(first["active_binary"]),
                                            expected_build=build)
        self.assertEqual(verified["non_dps_cli_smoke_calls"],1)
        self.assertEqual(verified["installed"]["source_game_build"],build)
        self.assertEqual(verified["installed"]["activated_at_utc"],
                         first["installed"]["activated_at_utc"])
        # Reopen the actual persisted installation, not a fake status object.
        reopened=mod.SimCManager(self.path/"managed",platform="win32")
        recorded=pointer.read_bytes()
        probe=mock.Mock(return_value=True)
        no_check=mock.Mock(side_effect=AssertionError("release discovery"))
        reused=prepare_one_click(reopened,live_loader=live,
            official_checker=no_check,release_loader=no_check,cli_probe=probe)
        self.assertEqual(reused["status"],"ALREADY_COMPATIBLE_MANAGED")
        probe.assert_called_once_with(first["active_binary"],expected_build=build)
        no_check.assert_not_called()
        self.assertEqual(pointer.read_bytes(),recorded)
        next_live=lambda region: {**live(region),"game_build":"12.1.5.70962"}
        discover=mock.Mock(return_value={"candidate":None,"retail_compatibility":{}})
        prepare_one_click(reopened,live_loader=next_live,
                          official_checker=discover,release_loader=lambda url:[])
        discover.assert_called_once()
        self.assertEqual(pointer.read_bytes(),recorded)

    def test_new_compatible_official_install_refuses_wrong_embedded_build(self):
        build="12.1.5.70961"
        live=lambda region: {"status":"LIVE_RETAIL_BUILD_SOURCE_OBSERVED",
                             "region":region,"game_build":build}
        source=lambda revision: {"source_revision":revision,
                                 "source_build":build,"source_headers_checked":3}
        def offer():
            with mock.patch.object(mod,"fetch_index",return_value=INDEX):
                self.m.check_for_retail_compatibility(live_loader=live,source_loader=source)
        def download(_url,path):
            path.write_bytes(mod.MAGIC+b"good"*32000)
            return {"sha256":mod.sha256(path),"bytes":path.stat().st_size}
        def extract(_archive,folder,_tool):
            exe=folder/"simc.exe"
            exe.write_bytes(b"MZ"+b"fixture"*22000)
            return exe
        offer()
        # Exercise actual display_build parsing at the subprocess boundary.
        completed=mock.Mock(returncode=0,stdout=b"SimulationCraft 12.1.5.70783",stderr=b"")
        with mock.patch.object(mod,"probe_cli",side_effect=ORIGINAL_PROBE_CLI), \
             mock.patch.object(mod.subprocess,"run",return_value=completed):
            with self.assertRaisesRegex(mod.UpdateBlocked,"EMBEDDED_BUILD_NOT_MATCHED"):
                self.m.install(NAME,downloader=download,extractor=extract,sevenzip="fake")
        self.assertIsNone(self.m.status()["active_binary"])
        self.assertFalse((self.path/"managed"/"installed.json").exists())
        offer()
        completed.stdout=b"SimulationCraft 12.1.5.70961"
        with mock.patch.object(mod,"probe_cli",side_effect=ORIGINAL_PROBE_CLI), \
             mock.patch.object(mod.subprocess,"run",return_value=completed):
            result=self.m.install(NAME,downloader=download,extractor=extract,sevenzip="fake")
        self.assertEqual(result["installed"]["source_game_build"],build)
        self.assertEqual(result["non_dps_cli_smoke_calls"],1)

    def test_smoke_failure_does_not_replace_active_managed_version(self):
        first="simc-1215-01-win64-710c240.7z"
        next_name="simc-1215-02-win64-710c241.7z"
        def download(_url,path):
            path.write_bytes(mod.MAGIC+b"new"*45000)
            return {"sha256":mod.sha256(path),"bytes":path.stat().st_size}
        def extract(_archive,folder,_tool):
            exe=folder/"simc.exe"
            exe.write_bytes(b"MZ"+self.m.offer["filename"].encode()*12000)
            return exe
        self.m.check(INDEX)
        before=self.m.install(first,downloader=download,extractor=extract,sevenzip="mock7z")
        old_pointer=(self.path/"managed"/"installed.json").read_bytes()
        self.m.check(INDEX.replace(first,next_name))
        with mock.patch.object(mod,"probe_cli",
                               side_effect=mod.UpdateBlocked("SIMC_CLI_LAUNCH_FAILED")):
            with self.assertRaisesRegex(mod.UpdateBlocked,"SIMC_CLI_LAUNCH_FAILED"):
                self.m.install(next_name,downloader=download,extractor=extract,
                               sevenzip="mock7z")
        self.assertEqual((self.path/"managed"/"installed.json").read_bytes(),old_pointer)
        self.assertEqual(self.m.status()["active_binary"],before["active_binary"])
        self.assertEqual(len(list((self.path/"managed"/"versions").iterdir())),1,
                         "Failed probe must not leave orphan managed binaries")

    def test_only_official_windows_nightly_and_no_arbitrary_url(self):
        selected=mod.candidate_urls(INDEX)
        self.assertEqual(len(selected),2)
        self.assertEqual(selected[0]["filename"],NAME)
        self.assertEqual(selected[0]["revision_short"],"710c240")
        for html in ['<a href="https://attacker.example/simc-1215-01-win64-710c240.7z">',
                     '<a href="simc-1215-01-win64-710c240.7z?evil=1">',
                     '<a href="http://download.simulationcraft.org/nightly/simc-1215-01-win64-710c240.7z">']:
            with self.subTest(html=html):
                self.assertEqual(mod.candidate_urls(html),[])

    def test_invalid_tls_is_reported_and_github_alternative_does_not_install(self):
        failure=urllib.error.URLError(ssl.SSLCertVerificationError("self-signed certificate"))
        self.assertEqual(mod.index_error_code(failure),
                         "OFFICIAL_NIGHTLY_TLS_CERTIFICATE_INVALID")
        alternative={"source":"OFFICIAL_SIMC_GITHUB_ACTIONS",
                     "run_id":40999844143,"artifact_id":12953786078,
                     "artifact_zip_url":"https://github.com/simulationcraft/simc-publish/actions/runs/40999844143/artifacts/12953786078"}
        with mock.patch.object(mod,"fetch_index",side_effect=failure),\
             mock.patch.object(mod,"fetch_github_nightly",return_value=alternative) as github:
            result=self.m.check()
        github.assert_called_once()
        self.assertIsNone(result["candidate"])
        self.assertFalse(result["direct_install_available"])
        self.assertTrue(result["manual_archive_required"])
        self.assertEqual(result["official_index_problem"],
                         "OFFICIAL_NIGHTLY_TLS_CERTIFICATE_INVALID")
        self.assertEqual(result["github_alternative"],alternative)
        self.assertIsNone(self.m.offer)
        self.assertFalse((self.path/"managed").exists())

    def test_official_github_artifact_found_even_if_nightly_run_failed(self):
        calls=[]
        def fake(url):
            calls.append(url)
            if url==mod.GITHUB_RUNS:
                return {"workflow_runs":[{"id":40999844143,"name":"Nightly",
                       "conclusion":"failure","created_at":"2026-10-30T03:53:23Z"}]}
            return {"artifacts":[{"id":12953786078,
                "name":"simc-nightly-win64-midnight","expired":False},
                {"id":12953786079,"name":"simc-nightly-winarm64-midnight",
                 "expired":False}]}
        with mock.patch.object(mod,"fetch_github_json",side_effect=fake):
            result=mod.fetch_github_nightly()
        self.assertEqual(result["artifact_id"],12953786078)
        self.assertEqual(result["run_url"],
                         "https://github.com/simulationcraft/simc-publish/actions/runs/40999844143")
        self.assertNotIn("artifact_zip_url",result,
                         "Direct artifact detail URLs can 404 without GitHub login")
        self.assertEqual(result["name"],"simc-nightly-win64-midnight")
        self.assertFalse(result["direct_install_available"])
        self.assertEqual(len(calls),2)

    def test_official_and_github_network_failures_return_manual_instructions(self):
        with mock.patch.object(mod,"fetch_index",
                               side_effect=urllib.error.URLError("network down")),\
             mock.patch.object(mod,"fetch_github_nightly",
                               side_effect=urllib.error.URLError("network down")):
            response=self.m.check()
        self.assertEqual(response["official_index_problem"],
                         "OFFICIAL_NIGHTLY_CONNECTION_UNAVAILABLE")
        self.assertIsNone(response["github_alternative"])
        self.assertTrue(response["github_actions_url"].startswith("https://github.com/"))
        self.assertFalse(response["direct_install_available"])

    def test_real_official_github_actions_cpack_filename_is_accepted(self):
        # Grounded in real simc-publish Nightly Win64 artifact 12953786078:
        # simc-version + simc-1210.01.710c240-win64.7z (120946271 bytes).
        identity=mod.nightly_identity(OFFICIAL_GITHUB_NAME)
        self.assertEqual(identity,{"filename":OFFICIAL_GITHUB_NAME,
                                 "series":"1210.01",
                                 "revision_short":"710c240"})
        cases=[(NAME,"1215-01","710c240"),
               (OFFICIAL_GITHUB_NAME,"1210.01","710c240")]
        for name,series,revision in cases:
            with self.subTest(name=name):
                self.assertEqual(mod.nightly_identity(name)["series"],series)
                self.assertEqual(mod.nightly_identity(name)["revision_short"],revision)
        self.assertEqual(mod.candidate_urls(
            '<a href="'+OFFICIAL_GITHUB_NAME+'">official nightly</a>')[0]["filename"],
            OFFICIAL_GITHUB_NAME)
        for invalid in ("simc-1210.01.710c240-winarm64.7z",
                        "simc-1210.01.710c240-win64.zip",
                        "../simc-1210.01.710c240-win64.7z",
                        "simc-1210.01.not-a-hash-win64.7z"):
            if "/" not in invalid:
                self.assertIsNone(mod.nightly_identity(invalid))

    def test_local_install_accepts_real_github_7z_filename_without_rename(self):
        archive=self.path/OFFICIAL_GITHUB_NAME
        archive.write_bytes(mod.MAGIC+b"nightly"*20000)
        def extractor(source,stage,tool):
            exe=stage/"simc.exe"
            exe.write_bytes(b"MZ"+b"portable_fake_pe"*11000)
            return exe
        result=self.m.install_local(str(archive),extractor=extractor,
                                    sevenzip="mock7z")
        self.assertEqual(result["installed"]["filename"],OFFICIAL_GITHUB_NAME)
        self.assertEqual(result["installed"]["revision_short"],"710c240")
        self.assertTrue(result["active_binary"])
        self.assertTrue(result["manual_binary_never_modified"])

    def test_v655_retail_build_match_is_not_binary_attestation(self):
        live=lambda region: {
            "status":"LIVE_RETAIL_BUILD_SOURCE_OBSERVED",
            "region":region,"game_build":"12.1.5.70961",
            "source_url":"https://us.version.battle.net/wow/versions",
            "source_sha256":"a"*64}
        source=lambda revision: {
            "source_revision":revision,"source_build":"12.1.5.70961",
            "source_headers_checked":3}
        with mock.patch.object(mod,"fetch_index",return_value=INDEX):
            result=self.m.check_for_retail_compatibility(
                live_loader=live,source_loader=source)
        compatible=result["retail_compatibility"]
        self.assertEqual(compatible["status"],
                         "SOURCE_BUILD_MATCHED_BINARY_UNVERIFIED")
        self.assertEqual(compatible["kr_game_build"],"12.1.5.70961")
        self.assertFalse(compatible["binary_embedded_build_verified"])
        self.assertFalse(compatible["season_ready"])
        self.assertEqual(result["candidate"]["filename"],NAME)
        self.assertEqual(result["matching_download_url"],mod.BASE+NAME)
        self.assertEqual(self.m.offer["filename"],NAME)

    def test_v655_never_exposes_in_flight_offer_to_other_tabs(self):
        live=lambda region:{
            "status":"LIVE_RETAIL_BUILD_SOURCE_OBSERVED",
            "region":region,"game_build":"12.1.5.70961",
            "source_url":"https://us.version.battle.net/wow/versions",
            "source_sha256":"a"*64}
        self.m.check(INDEX)
        self.assertIsNotNone(self.m.offer,
                             "Legacy check still keeps its historical contract")
        def at_source_validation(revision):
            self.assertIsNone(self.m.offer,
                              "Installing while checking source is forbidden")
            return {"source_revision":revision,
                    "source_build":"12.1.5.70961",
                    "source_headers_checked":3}
        with mock.patch.object(mod,"fetch_index",return_value=INDEX):
            r=self.m.check_for_retail_compatibility(
                live_loader=live,source_loader=at_source_validation)
        self.assertEqual(r["retail_compatibility"]["status"],
                         "SOURCE_BUILD_MATCHED_BINARY_UNVERIFIED")
        self.assertEqual(self.m.offer["filename"],NAME)

    def test_v655_rejects_stale_70783_and_never_suggests_match(self):
        live=lambda region: {
            "status":"LIVE_RETAIL_BUILD_SOURCE_OBSERVED",
            "region":region,"game_build":"12.1.5.70961",
            "source_url":"https://us.version.battle.net/wow/versions",
            "source_sha256":"a"*64}
        stale=lambda revision: {
            "source_revision":revision,"source_build":"12.1.5.70783",
            "source_headers_checked":3}
        with mock.patch.object(mod,"fetch_index",return_value=INDEX):
            result=self.m.check_for_retail_compatibility(
                live_loader=live,source_loader=stale)
        self.assertEqual(result["retail_compatibility"]["status"],
                         "SIMC_SOURCE_BUILD_MISMATCH")
        self.assertEqual(result["retail_compatibility"]["simc_generated_build"],
                         "12.1.5.70783")
        self.assertIsNone(result["candidate"])
        self.assertIsNone(result["matching_download_url"])
        self.assertIsNone(self.m.offer)
        self.assertFalse(result["direct_install_available"])

    def test_v655_missing_live_or_source_never_auto_offers(self):
        def unknown_region(*,region):
            raise TimeoutError("offline")
        live=lambda region:{
            "status":"LIVE_RETAIL_BUILD_SOURCE_OBSERVED","region":region,
            "game_build":"12.1.5.70961","source_url":"https://example.invalid",
            "source_sha256":"b"*64}
        def unavailable(revision):
            raise urllib.error.URLError("certificate validation blocked")
        for source,loader,expected in [
            (live,unavailable,"SIMC_SOURCE_BUILD_UNVERIFIED"),
            (unknown_region,unavailable,"LIVE_BUILD_UNKNOWN")]:
            with self.subTest(expected=expected),mock.patch.object(
                    mod,"fetch_index",return_value=INDEX):
                result=self.m.check_for_retail_compatibility(
                    live_loader=source,source_loader=loader)
                self.assertEqual(result["retail_compatibility"]["status"],
                                 expected)
                self.assertIsNone(result["candidate"])
                self.assertIsNone(result["matching_download_url"])
                self.assertIsNone(self.m.offer)

    def test_head_source_observation_preserves_mismatch_and_lookup_failure(self):
        live=lambda region: {"status":"LIVE_RETAIL_BUILD_SOURCE_OBSERVED",
                            "region":region,"game_build":"12.1.5.70961"}
        head="a"*40
        def source(revision):
            return {"source_revision":revision,"source_build":"12.1.5.70783",
                    "source_headers_checked":0}
        with mock.patch.object(mod,"fetch_index",return_value=INDEX):
            result=self.m.check_for_retail_compatibility(
                live_loader=live,source_loader=source,head_loader=lambda:head)
            match=result["retail_compatibility"]
            self.assertEqual(match["head_source"],{"status":"BUILD_MISMATCH",
                "revision_full":head,"source_build":"12.1.5.70783","source_headers_checked":0})
            self.assertIsNone(match["source_only_candidate"])
            self.assertIsNone(self.m.offer)
            def fail():
                raise TimeoutError("private path")
            result=self.m.check_for_retail_compatibility(
                live_loader=live,source_loader=source,head_loader=fail)
            obs=result["retail_compatibility"]["head_source"]
            self.assertEqual(obs["status"],"UNVERIFIED")
            self.assertIsNone(obs["source_build"])
            self.assertEqual(obs["problem"],"SIMC_HEAD_SOURCE_CHECK_FAILED")
            self.assertNotIn("private path",str(obs))
            self.assertIsNone(self.m.offer)

    def test_v655_actual_source_header_validation_and_redirect_refusal(self):
        rev="9933ffb"
        known={"item_set_bonus.inc":"// Set bonus data, wow build ",
               "gem_data.inc":"// Gem properties, wow build ",
               "temporary_enchant.inc":"// Temporary item enchants, wow build "}
        class Fake:
            status=200
            def __init__(self,url,first):
                self.url=url
                self.buf=(first+"\nmore data").encode("utf8")
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def geturl(self):return self.url
            def read(self,n):return self.buf[:n]
        def loader(request,timeout):
            self.assertEqual(timeout,8)
            name=request.full_url.rsplit("/",1)[-1]
            return Fake(request.full_url,known[name]+"12.1.5.70961")
        proof=mod.generated_source_build(rev,open_url=loader)
        self.assertEqual(proof["source_headers_checked"],3)
        self.assertEqual(proof["source_build"],"12.1.5.70961")
        self.assertFalse(proof["binary_embedded_build_verified"])
        with self.assertRaisesRegex(mod.UpdateBlocked,
                                     "SIMC_SOURCE_REVISION_INVALID"):
            mod.generated_source_build("not-a-revision",open_url=loader)
        def drift(request,timeout):
            name=request.full_url.rsplit("/",1)[-1]
            build="12.1.5.70783" if name=="gem_data.inc" else "12.1.5.70961"
            return Fake(request.full_url,known[name]+build)
        with self.assertRaisesRegex(mod.UpdateBlocked,
                                     "SIMC_SOURCE_GENERATED_BUILDS_CONFLICT"):
            mod.generated_source_build(rev,open_url=drift)
        def redirect(request,timeout):
            return Fake("https://evil.example/not-simc",
                        "// Set bonus data, wow build 12.1.5.70961")
        with self.assertRaisesRegex(mod.UpdateBlocked,
                                     "SIMC_SOURCE_REDIRECT_OR_HOST_INVALID"):
            mod.generated_source_build(rev,open_url=redirect)

    def test_v655_route_and_ui_display_provenance(self):
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
const line=node("simc-update-candidate"),button=node("simc-check-btn"),install=node("simc-install-btn");
const url="https://downloads.simulationcraft.org/nightly/simc-1215-01-win64-710c240.7z";
let report={candidate:{filename:"simc-1215-01-win64-710c240.7z",revision_short:"710c240"},
 retail_compatibility:{status:"SOURCE_BUILD_MATCHED_BINARY_UNVERIFIED",kr_game_build:"12.1.5.70961",
 simc_generated_build:"12.1.5.70961",saved_simc_observed_build:"12.1.5.70575",saved_simc_matches_kr_build:false},
 matching_download_url:url,archive_extractor_available:true};
const requests=[];
api=async(path,opt)=>{
 requests.push([path,opt.method,opt.payload]);
 assert.equal(button.disabled,true);assert.equal(install.disabled,true);
 assert.match(line.textContent,/公式|공식 배포 목록 확인 중/);
 return report;
};
const shown=()=>Array.from(line.children,c=>c.textContent).join("");
const links=()=>Array.from(line.children).filter(c=>c.tagName==="A");
await checkSimcUpdater();
assert.deepEqual(requests,[["/api/v1/simc-updates/check-compatible","POST",{}]]);
assert.match(shown(),/실제 실행파일 내장 빌드.*설치 후 검증 필요/);
assert.match(shown(),/12\.1\.5\.70575 \(불일치\).*현재 재검증은 별도/);
assert.equal(links()[0].href,url);assert.equal(links()[0].rel,"noopener noreferrer");
assert.equal(install.disabled,false);assert.equal(button.disabled,false);
report={...report,archive_extractor_available:false};await checkSimcUpdater();assert.equal(install.disabled,true);
report={...report,matching_download_url:"https://evil.example/simc.7z"};
await checkSimcUpdater();assert.equal(links().length,0);
report={candidate:null,archive_extractor_available:true,retail_compatibility:{
 status:"SIMC_SOURCE_BUILD_MISMATCH",kr_game_build:"12.1.5.70961",official_candidates_checked:4}};
await checkSimcUpdater();
assert.match(shown(),/일치하지 않았습니다.*자동 설치는 차단/);
assert.equal(install.disabled,true);assert.equal(simcOffer,null);
""")

    def test_inventory_blocks_absolute_traversal_duplicates_links_and_bombs(self):
        self.assertEqual(mod.verify_inventory(LIST),["simc.exe","profiles"])
        for bad in [LIST.replace("simc.exe","../../outside.exe"),
                    LIST.replace("simc.exe","C:\\pwn\\simc.exe"),
                    LIST.replace("Attributes = A","Attributes = LA"),
                    LIST.replace("Encrypted = -","Encrypted = +"),
                    LIST.replace("Size = 200001","Size = 99999999999"),
                    LIST+"Path = simc.exe\nSize = 22\nAttributes = A\n\n",
                    "not a 7z listing"]:
            with self.subTest(bad=bad[:55]):
                with self.assertRaises(mod.UpdateBlocked):
                    mod.verify_inventory(bad)

    def test_read_only_attributes_and_unix_permissions_are_not_links(self):
        # Real 7z -slt Windows R is read-only; POSIX 'r' is permission.
        # Neither can authorize symlink/reparse nor skip path checks.
        for attrs in ("R","RA",".R..A","....A","A",
                      "-rw-r--r--","-rwxr-xr-x","drwxr-xr-x"):
            with self.subTest(attrs=attrs):
                listing=LIST.replace("Attributes = A","Attributes = "+attrs)
                self.assertEqual(mod.verify_inventory(listing),
                                 ["simc.exe","profiles"])
        for attrs in ("LA","L",".L..A","lrwxrwxrwx",
                      "brw-------","crw-------","prw-------"):
            with self.subTest(attrs=attrs):
                listing=LIST.replace("Attributes = A","Attributes = "+attrs)
                with self.assertRaisesRegex(mod.UpdateBlocked,
                                             "ARCHIVE_LINK_OR_ENCRYPTION_REFUSED"):
                    mod.verify_inventory(listing)
        for extra in ("Symbolic Link = ../other",
                      "Hard Link = ../other"):
            with self.subTest(extra=extra):
                listing=LIST.replace("Encrypted = -",
                      extra+"\nEncrypted = -",1)
                with self.assertRaisesRegex(mod.UpdateBlocked,
                                             "ARCHIVE_LINK_OR_ENCRYPTION_REFUSED"):
                    mod.verify_inventory(listing)
        encrypted=LIST.replace("Encrypted = -","Encrypted = +",1)
        with self.assertRaisesRegex(mod.UpdateBlocked,
                                     "ARCHIVE_ENCRYPTION_REFUSED"):
            mod.verify_inventory(encrypted)
        unknown=LIST.replace("Attributes = A","Attributes = J",1)
        with self.assertRaisesRegex(mod.UpdateBlocked,
                                     "ARCHIVE_ATTRIBUTES_UNRECOGNIZED"):
            mod.verify_inventory(unknown)

    def test_github_run_page_and_manual_installer_warnings_are_connected(self):
        page=(ROOT/"runner"/"webui"/"index.html").read_text(encoding="utf8")
        self.assertIn('7z.exe',page)
        self.assertIn('SimC 연결 확인·저장',page)
        from tests.webui_behavior import run_web_behavior
        run_web_behavior(self, r"""
setupOptimizerRequestFixture();
const line=node("simc-update-candidate");
const alt={source:"OFFICIAL_SIMC_GITHUB_ACTIONS",
 run_url:"https://github.com/simulationcraft/simc-publish/actions/runs/123456",
 artifact_zip_url:"https://api.github.com/repos/simulationcraft/simc-publish/actions/artifacts/123/zip",
 created_at:"2026-11-01",name:"Windows x64"};
let report={candidate:null,archive_extractor_available:false,
 retail_compatibility:{status:"LIVE_BUILD_UNKNOWN"},github_alternative:alt};
let calls=[];
api=async(path,opt)=>{calls.push([path,opt.method,opt.payload]);return report;};
await checkSimcUpdater();
const links=()=>Array.from(line.children).filter(x=>x.tagName==="A");
assert.equal(links().length,1);assert.equal(links()[0].href,alt.run_url);
assert.match(Array.from(line.children,c=>c.textContent).join(""),/Artifacts.*일치한다는 뜻은 아닙니다/);
assert.equal(node("simc-install-btn").disabled,true);
report={...report,github_alternative:{...alt,run_url:"https://evil.example/actions/runs/1"}};
await checkSimcUpdater();
assert.equal(links()[0].href,"https://github.com/simulationcraft/simc-publish/actions");
node("simc-local-archive").value="C:/fixture/simc.7z";
const path=field("binary"),rev=field("revision");
window.confirm=()=>false;
await installLocalSimcUpdater();assert.equal(calls.length,2);
window.confirm=()=>true;
for(const [code,pattern] of [
 ["ARCHIVE_ATTRIBUTES_UNRECOGNIZED",/안전하게 판별할 수 없어 설치하지 않았습니다/],
 ["ARCHIVE_ENCRYPTION_REFUSED",/암호화된 항목.*설치하지 않았습니다/],
 ["SEVEN_ZIP_REQUIRED",/7z.exe/]]){
 api=async(url,opt)=>{calls.push([url,opt.method,opt.payload]);throw Error(code);};
 await assert.rejects(installLocalSimcUpdater,new RegExp(code));
 assert.deepEqual(calls.at(-1),["/api/v1/simc-updates/install-local","POST",{archive_path:"C:/fixture/simc.7z"}]);
 assert.match(node("simc-local-install-status").textContent,pattern);
 assert.equal(field("binary"),path);assert.equal(field("revision"),rev);
}
""")

    def test_status_read_only_offer_user_consent_install_and_first_rollback(self):
        self.assertFalse((self.path/"managed").exists())
        initial=self.m.status()
        self.assertIsNone(initial["active_binary"])
        self.assertFalse((self.path/"managed").exists())
        with self.assertRaisesRegex(mod.UpdateBlocked,"EXPLICIT_RECENT"):
            self.m.install(NAME,sevenzip="fake")
        self.m.check(INDEX)
        with self.assertRaisesRegex(mod.UpdateBlocked,"EXPLICIT_RECENT"):
            self.m.install("simc-1215-01-win64-badbad0.7z",sevenzip="fake")
        def downloader(url,archive):
            self.assertEqual(url,mod.BASE+NAME)
            archive.write_bytes(mod.MAGIC+b"abcd"*30000)
            return {"sha256":mod.sha256(archive),"bytes":archive.stat().st_size}
        def extractor(archive,stage,sevenzip):
            self.assertEqual(sevenzip,"fake")
            e=stage/"subdir"/"simc.exe";e.parent.mkdir()
            e.write_bytes(b"MZ"+b"SimC"*60000)
            return e
        result=self.m.install(NAME,downloader=downloader,
                              extractor=extractor,sevenzip="fake")
        self.assertEqual(result["status"],"NEW_MANAGED_SIMC_ACTIVATED")
        self.assertEqual(result["installed"]["revision_short"],"710c240")
        exe=pathlib.Path(result["active_binary"])
        self.assertTrue(exe.is_file())
        self.assertTrue(result["can_rollback"])
        self.assertEqual(mod.sha256(exe),result["installed"]["sha256"])
        self.assertEqual(self.m.status()["active_binary"],str(exe))
        self.assertEqual(self.m.rollback()["status"],
                         "MANAGED_SIMC_DEACTIVATED_USE_PREVIOUS_MANUAL_BINARY")
        self.assertIsNone(self.m.status()["active_binary"])
        self.assertTrue(exe.is_file())
        self.assertFalse(self.m.status()["can_rollback"])
        with self.assertRaisesRegex(mod.UpdateBlocked,"NO_MANAGED_SIMC"):
            self.m.rollback()
        self.assertIsNone(self.m.offer)

    def test_second_version_rollback_restores_exact_first_binary(self):
        def install(ver):
            self.m.check(INDEX.replace(NAME,ver))
            def d(url,archive):
                archive.write_bytes(mod.MAGIC+ver.encode()*8000)
                return {"sha256":mod.sha256(archive),"bytes":archive.stat().st_size}
            def x(a,folder,tool):
                exe=folder/"simc.exe";exe.write_bytes(b"MZ"+ver.encode()*14000)
                return exe
            return self.m.install(ver,downloader=d,extractor=x,sevenzip="fake")
        first=install(NAME)
        ver="simc-1215-02-win64-710c241.7z"
        second=install(ver)
        self.assertNotEqual(first["active_binary"],second["active_binary"])
        back=self.m.rollback()
        self.assertEqual(back["active_binary"],first["active_binary"])
        self.assertEqual(back["installed"]["filename"],NAME)
        self.assertTrue(pathlib.Path(second["active_binary"]).is_file())

    def test_failed_download_cannot_replace_existing_pointer_or_files(self):
        self.m.check(INDEX)
        def broken(*args):
            raise mod.UpdateBlocked("NIGHTLY_DOWNLOAD_INTERRUPTED")
        with self.assertRaisesRegex(mod.UpdateBlocked,"INTERRUPTED"):
            self.m.install(NAME,downloader=broken,sevenzip="fake")
        self.assertFalse((self.path/"managed"/"installed.json").exists())

    def test_local_7z_install_explicit_origin_not_authenticated(self):
        f=self.path/NAME
        f.write_bytes(mod.MAGIC+b"x"*150000)
        def extractor(archive,stage,sevenzip):
            exe=stage/"simc.exe"
            exe.write_bytes(b"MZ"+b"portable_fake_pe"*11000)
            return exe
        result=self.m.install_local(str(f),extractor=extractor,sevenzip="mock7z")
        self.assertEqual(result["installed"]["archive_source"],
                         "USER_LOCAL_FILE_ORIGIN_NOT_AUTHENTICATED")
        self.assertFalse(result["installed"]["upstream_signature_verified"])
        self.assertTrue(result["active_binary"])
        # An attacker can't inject remote URLs or arbitrary extensions.
        with self.assertRaisesRegex(mod.UpdateBlocked,
                                    "LOCAL_NIGHTLY_FILE_NOT_FOUND"):
            self.m.install_local(str(self.path/"evil.exe"),sevenzip="mock7z")

    def test_pe64_header_validation_blocks_mz_only_and_untrusted_architecture(self):
        with mock.patch.object(mod.subprocess,"run") as command:
            command.return_value=mock.Mock(returncode=0,stdout=LIST)
            root=self.path/"extract";root.mkdir()
            archive=self.path/"simc.7z";archive.write_bytes(mod.MAGIC)
            def fake_extract(*_args,**_kwargs):
                exe=root/"simc.exe"
                exe.write_bytes(b"MZ"+b"0"*199999)
                return mock.Mock(returncode=0,stdout="")
            command.side_effect=[
                mock.Mock(returncode=0,stdout=LIST),
                mock.Mock(returncode=0,stdout="")
            ]
            # Real archive parsing succeeds but the extracted invalid MZ
            # must fail before install and cannot touch the previous binary.
            (root/"simc.exe").write_bytes(b"MZ"+b"0"*199999)
            with self.assertRaisesRegex(mod.UpdateBlocked,"PE_OFFSET"):
                mod.extract_safe(archive,root,"mock7z")
            self.assertFalse((self.path/"managed").exists())

    @unittest.skipUnless(sys.platform=="win32","Windows actual 7-Zip subprocess required")
    def test_real_windows_7z_roundtrip_synthetic_pe_only(self):
        sevenzip=mod.find_sevenzip()
        if not sevenzip:self.skipTest("7-Zip executable not installed on runner")
        source=self.path/"input";source.mkdir()
        body=bytearray(b"MZ"+hashlib.shake_256(b"simc-v193-safe-test").digest(200000))
        body[0x3c:0x40]=(0x80).to_bytes(4,"little")
        body[0x80:0x86]=b"PE"+bytes((0,0,0x64,0x86))
        (source/"simc.exe").write_bytes(body)
        archive=self.path/NAME
        created=subprocess.run([sevenzip,"a","-t7z",str(archive),"simc.exe"],
               cwd=source,capture_output=True,text=True,timeout=30)
        self.assertEqual(created.returncode,0,created.stderr[-300:])
        result=self.m.install_local(str(archive),sevenzip=sevenzip)
        self.assertTrue(pathlib.Path(result["active_binary"]).is_file())
        self.assertEqual(result["installed"]["archive_source"],
                         "USER_LOCAL_FILE_ORIGIN_NOT_AUTHENTICATED")
        self.assertIsNone(self.m.rollback()["active_binary"])

    def test_linux_platform_install_not_supported(self):
        linux=mod.SimCManager(self.path/"linux",platform="linux")
        self.assertFalse(linux.status()["windows_supported"])
        with self.assertRaisesRegex(mod.UpdateBlocked,"WINDOWS_ONLY"):
            linux.check(INDEX)

if __name__=="__main__": unittest.main()
