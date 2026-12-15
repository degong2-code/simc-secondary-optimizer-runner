"""Opt-in source ZIP/Windows launcher test; no real SimC or Native."""
import hashlib
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
import zipfile

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"integration_probes"))
import v181_windows_beta_packager as pack


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify(path,manifest):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        prefix=pack.PREFIX+"/"
        expected={prefix+row["path"]:row for row in manifest["files"]}
        assert set(z.namelist())==set(expected)|{prefix+"V181_PACKAGE_MANIFEST.json"}
        assert json.loads(z.read(prefix+"V181_PACKAGE_MANIFEST.json"))==manifest
        assert len({name.casefold() for name in z.namelist()})==len(z.namelist())
        for name,row in expected.items():
            raw=z.read(name)
            assert len(raw)==row["size"] and sha(raw)==row["sha256"],name


def main():
    with tempfile.TemporaryDirectory(prefix="addon-a-zip-") as directory:
        root=pathlib.Path(directory)
        normal=root/"normal.zip"
        optional=root/"optional.zip"
        combined="--combined" in sys.argv
        a=pack.build(normal)
        b=pack.build(optional,include_addon_a=True,include_addon_b=combined)
        verify(normal,a);verify(optional,b)
        originals={row["path"]:row for row in a["files"]}
        extended={row["path"]:row for row in b["files"]}
        assert set(extended)-set(originals)==set(pack.ADDON_A_FILES+(pack.ADDON_B_FILES if combined else ()))
        assert all(extended[name]==row for name,row in originals.items())
        assert "optional_extensions" not in a
        assert b["optional_extensions"]==(["addon_a","addon_b"] if combined else ["addon_a"])
        assert not any(name.startswith("addons/test_") or "campaign.sqlite" in name
                       for name in extended)
        print("ADDON_A_PACKAGE_SHA_PASS shared="+str(len(originals))+
              " optional="+str(len(pack.ADDON_A_FILES)),flush=True)
        extracted=root/"extracted"
        with zipfile.ZipFile(optional) as z:z.extractall(extracted)
        app=extracted/pack.PREFIX
        home=root/"home";home.mkdir()
        local=root/"local";local.mkdir()
        env=dict(os.environ,HOME=str(home),USERPROFILE=str(home),LOCALAPPDATA=str(local))
        python=sys.executable
        if os.name=="nt":
            # Same documented user runtime path; actual venv, no new pip
            # install or Python download (test deps already present).
            venv=local/"SIMC_Secondary_Optimizer"/"web-python"
            subprocess.run([python,"-m","venv","--system-site-packages",str(venv)],
                           check=True,env=env,timeout=90)
            python=str(venv/"Scripts"/"python.exe")
            assert not (app/"START_ADDON_A_WINDOWS.bat").exists()
            result=subprocess.run(["cmd","/d","/c","START_HERE_AUTO_SETUP_AND_RUN.bat","--check"],cwd=app,
                env=env,capture_output=True,text=True,timeout=40)
            assert result.returncode==0 and "[READY]" in result.stdout, result.stdout+result.stderr
            assert ("Addon A and B included" if combined else "Addon A included in the unified app") in result.stdout,result.stdout
            print("ADDON_A_WINDOWS_UNIFIED_SETUP_CHECK_PASS",flush=True)
            # The BAT must still request browser opening, but do not start a
            # real desktop Edge profile inside this temporary LOCALAPPDATA.
            # Chrome UI clicks are tested separately in the existing jobs.
            browser_probe=root/"browser_probe.py"
            browser_marker=root/"browser_url.txt"
            browser_probe.write_text(
                'import pathlib,sys\n'
                'pathlib.Path(__file__).with_name("browser_url.txt").write_text(sys.argv[1],encoding="utf8")\n',
                encoding="utf8")
            env["BROWSER"]=f'"{pathlib.Path(python).as_posix()}" "{browser_probe.as_posix()}" %s'
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",8765 if os.name=="nt" else 0))
            port=sock.getsockname()[1]
        base="http://127.0.0.1:"+str(port)
        # Actual user-facing Windows BAT, not a separate Addon launcher or
        # direct Python shortcut. The CI user runtime already exists.
        cmd=(["cmd","/d","/c","START_HERE_AUTO_SETUP_AND_RUN.bat"] if os.name=="nt" else
             [python,"-u",str(app/("addons/ssfindout_addon_b_web.py" if combined else "addons/ssfindout_addon_a_web.py")),"--port",str(port)])
        server=subprocess.Popen(cmd,cwd=app,env=env,
                                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(150):
                assert server.poll() is None,"extracted server exited"
                try:
                    with urlopen(base+"/api/v1/health",timeout=1) as response:
                        if response.status==200:break
                except OSError:time.sleep(.1)
            else:raise AssertionError("extracted server not ready")
            with urlopen(base+"/") as response:
                asset="/assets/addon-b.js" if combined else "/assets/addon-a.js"
                assert asset.encode() in response.read()
            with urlopen(base+asset) as response:
                script=response.read()
                assert b"/api/v1/addon-a/campaigns" in script
                if combined:
                    assert b"/api/v1/addon-b" in script and b"addon-b-combat-mode" in script
            if combined:
                from urllib.error import HTTPError
                try:
                    urlopen(base+"/api/v1/addon-b/campaigns")
                    raise AssertionError("B route missing authentication")
                except HTTPError as error:
                    assert error.code==403,error.code
            assert not list(home.rglob("campaign.sqlite3"))
            if os.name=="nt":
                for _ in range(100):
                    if browser_marker.is_file() and browser_marker.read_text("utf8")==base+"/":
                        break
                    time.sleep(.05)
                else:raise AssertionError("unified BAT browser-open URL not observed")
                print("ADDON_A_WINDOWS_BROWSER_OPEN_URL_PASS",flush=True)
            print("ADDON_A_EXTRACTED_LOOPBACK_PASS Native=0",flush=True)
            if os.name=="nt":print("ADDON_A_ACTUAL_UNIFIED_BAT_LOOPBACK_PASS",flush=True)
        finally:
            if os.name=="nt":
                subprocess.run(["taskkill","/PID",str(server.pid),"/T","/F"],
                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20)
            else:server.terminate()
            try:server.wait(timeout=10)
            except subprocess.TimeoutExpired:server.kill();server.wait()


if __name__=="__main__":main()
