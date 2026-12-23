"""Real extracted Windows launcher check and loopback on the installed runtime.

Uses the existing v181 packager; no GUI, calculation, source collection or
personal/session data. This is a compatibility probe, not a timing test.
"""
import hashlib
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

from v181_windows_beta_packager import build, PREFIX


def main():
    assert sys.platform == "win32" and sys.version.split()[0] == "3.15.3"
    local = pathlib.Path(os.environ["LOCALAPPDATA"])
    managed = local / "SIMC_Secondary_Optimizer" / "managed-python" / "3.15.3-amd64"
    assert pathlib.Path(sys.executable).resolve() == (managed / "venv/Scripts/python.exe").resolve()
    with tempfile.TemporaryDirectory(prefix="SSfindout extracted ") as tmp:
        work = pathlib.Path(tmp)
        package = work / "product.zip"
        manifest = build(package, include_addon_b=True)
        with zipfile.ZipFile(package) as z:
            z.extractall(work)
        root = work / PREFIX
        rec = next(x for x in manifest["files"] if x["path"] == "SETUP_SSfindout_PYTHON.ps1")
        assert hashlib.sha256((root / rec["path"]).read_bytes()).hexdigest() == rec["sha256"]
        env = dict(os.environ, LOCALAPPDATA=str(local), USERPROFILE=str(work/"home"),
                   HOME=str(work/"home"), PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
                   PYTHONIOENCODING="utf-8")
        env.pop("PYTHONHOME", None)
        env.pop("PYTHONPATH", None)
        cmd = pathlib.Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe"
        env["PATH"] = str(cmd.parent)
        before = (managed / "ready.sha256").stat().st_mtime_ns
        p = subprocess.run([str(cmd),"/d","/c",str(root/"START_HERE_AUTO_SETUP_AND_RUN.bat"),"--check"],
                           cwd=root,env=env,stdin=subprocess.DEVNULL,capture_output=True,
                           text=True,encoding="utf8",errors="replace",timeout=40)
        assert p.returncode == 0, p.stdout+p.stderr
        assert "[READY] SSfindout managed Python 3.15.3." in p.stdout, p.stdout
        assert "[COMPAT]" not in p.stdout and "[SETUP]" not in p.stdout, p.stdout
        assert "[READY] Addon A and B included" in p.stdout, p.stdout
        assert (managed/"ready.sha256").stat().st_mtime_ns==before
        print("EXTRACTED_MANAGED_LAUNCHER_CHECK_PASS",flush=True)
        with socket.socket() as s:
            s.bind(("127.0.0.1",0));port=s.getsockname()[1]
        log = work/"loopback.log"
        with log.open("wb") as out:
            child = subprocess.Popen([sys.executable,str(root/"addons/ssfindout_addon_b_web.py"),
                                      "--port",str(port)],cwd=root,env=env,stdout=out,stderr=out)
            try:
                for _ in range(60):
                    if child.poll() is not None:
                        raise RuntimeError("Managed app exited before ready")
                    try:
                        with urllib.request.urlopen(f"http://127.0.0.1:{port}/",timeout=1) as response:
                            assert response.status==200 and b"SSfindout" in response.read()
                        break
                    except (OSError,urllib.error.URLError):
                        time.sleep(.25)
                else: raise RuntimeError("Managed app loopback not ready")
                print("EXTRACTED_MANAGED_LOOPBACK_PASS",flush=True)
            except Exception:
                out.flush()
                print(log.read_text(encoding="utf8",errors="replace")[-4000:],flush=True)
                raise
            finally:
                if child.poll() is None:
                    child.terminate()
                    child.wait(timeout=15)


if __name__ == "__main__":
    main()
