"""Windows-only, consented local CLI fallback. No DPS, remote dispatch or GUI."""
from __future__ import annotations
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import threading
import time

import v193_simc_local_updater as updater
import v289_retail_live_build_source as retail
from v970_local_workspace import ordinary

REPO="https://github.com/simulationcraft/simc.git"
VC="Microsoft.VisualStudio.Component.VC.Tools.x86.x64"
CMAKE="Microsoft.VisualStudio.Component.VC.CMake.Project"
SDK="Microsoft.VisualStudio.Component.Windows11SDK.26100"
WORKLOAD="Microsoft.VisualStudio.Workload.VCTools"
FLAGS=getattr(subprocess,"CREATE_NO_WINDOW",0)


def need(ok,code):
    if not ok:
        raise updater.UpdateBlocked(code)


def _command(args, *, env=None,cwd=None,timeout=60,code,log=None):
    try:
        if log is None:
            proc=subprocess.run(args,cwd=cwd,env=env,timeout=timeout,
                                capture_output=True,creationflags=FLAGS)
        else:
            with open(log,"ab") as stream:
                proc=subprocess.run(args,cwd=cwd,env=env,timeout=timeout,
                    stdout=stream,stderr=subprocess.STDOUT,creationflags=FLAGS)
    except (OSError,subprocess.SubprocessError) as exc:
        raise updater.UpdateBlocked(code) from exc
    need(proc.returncode==0,code)
    return proc.stdout if log is None else b""


def _program_files():
    return [pathlib.Path(p) for p in (os.environ.get("ProgramFiles(x86)"),
             os.environ.get("ProgramFiles"),os.environ.get("ProgramW6432")) if p]


def _find_git():
    for path in [shutil.which("git.exe")]+[str(p/"Git"/"cmd"/"git.exe") for p in _program_files()]:
        if path and pathlib.Path(path).is_file():
            return str(pathlib.Path(path).resolve())
    return None


def _vswhere():
    for p in _program_files():
        exe=p/"Microsoft Visual Studio"/"Installer"/"vswhere.exe"
        if exe.is_file():return str(exe)
    return None


def _vs_instances(*,product="*",requires=()):
    tool=_vswhere()
    if not tool:return []
    raw=_command([tool,"-products",product,"-requires",*requires,"-format","json","-utf8"]
                 if requires else [tool,"-products",product,"-format","json","-utf8"],
                 code="SIMC_LOCAL_VS_DISCOVERY_FAILED")
    try:
        records=json.loads(raw.decode("utf-8-sig"))
        return [pathlib.Path(x["installationPath"]) for x in records
                if x.get("isComplete") is True and x.get("isLaunchable") is True]
    except (ValueError,KeyError,TypeError) as exc:
        raise updater.UpdateBlocked("SIMC_LOCAL_VS_DISCOVERY_FAILED") from exc


def discover_tools():
    git=_find_git()
    if not git:return None
    for root in _vs_instances(requires=(VC,CMAKE)):
        bat=root/"VC"/"Auxiliary"/"Build"/"vcvars64.bat"
        cmake=root/"Common7"/"IDE"/"CommonExtensions"/"Microsoft"/"CMake"/"CMake"/"bin"/"cmake.exe"
        ninja=root/"Common7"/"IDE"/"CommonExtensions"/"Microsoft"/"CMake"/"Ninja"/"ninja.exe"
        if not all(p.is_file() for p in (bat,cmake,ninja)):continue
        # cmd.exe only for the vendor-owned vcvars batch. No source input in command.
        cmd=pathlib.Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"cmd.exe"
        if any(c in str(bat) for c in '"\r\n%&|<>^'):continue
        try:
            raw=_command(f'"{cmd}" /u /d /s /c ""{bat}" >nul && set"',
                         code="SIMC_LOCAL_VCVARS_FAILED")
            env={k:v for line in raw.decode("utf-16-le").splitlines()
                   if "=" in line and not line.startswith("=")
                   for k,v in [line.split("=",1)]}
            # Windows environment keys are case insensitive; normalize PATH.
            path=next((v for k,v in env.items() if k.upper()=="PATH"),"")
            env={k:v for k,v in env.items() if k.upper()!="PATH"}
            env["PATH"]=str(pathlib.Path(git).parent)+os.pathsep+str(ninja.parent)+os.pathsep+path
            if not all(shutil.which(x,path=env["PATH"]) for x in ("cl.exe","link.exe","rc.exe")):continue
            if not env.get("WindowsSdkDir") and not any(k.upper()=="WINDOWSSDKDIR" for k in env):continue
            return {"git":git,"cmake":str(cmake),"ninja":str(ninja),"env":env}
        except (ValueError,UnicodeError):
            continue
    return None


def install_tools(log):
    """Only after explicit user consent. Use signed/hash-checked winget packages."""
    winget=shutil.which("winget.exe")
    # Existing Build Tools may lack components; modify only Build Tools, not IDE.
    existing=_vs_instances(product="Microsoft.VisualStudio.Product.BuildTools")
    common=["--passive","--wait","--norestart","--add",WORKLOAD,"--add",VC,
            "--add",CMAKE,"--add",SDK]
    if not discover_tools():
        if not _find_git():
            need(winget,"SIMC_LOCAL_WINGET_UNAVAILABLE")
            _command([winget,"install","--id","Git.Git","--exact","--source","winget",
                "--accept-package-agreements","--accept-source-agreements","--disable-interactivity"],
                timeout=1800,code="SIMC_LOCAL_GIT_INSTALL_FAILED",log=log)
        if discover_tools():return False
        if existing:
            setup=pathlib.Path(_vswhere()).parent/"setup.exe"
            need(setup.is_file(),"SIMC_LOCAL_VS_INSTALLER_MISSING")
            args=[str(setup),"modify","--installPath",str(existing[0]),*common]
        else:
            need(winget,"SIMC_LOCAL_WINGET_UNAVAILABLE")
            args=[winget,"install","--id","Microsoft.VisualStudio.2022.BuildTools",
                  "--exact","--source","winget","--accept-package-agreements",
                  "--accept-source-agreements","--disable-interactivity",
                  "--override"," ".join(common)]
        try:
            with open(log,"ab") as stream:
                proc=subprocess.run(args,timeout=3600,stdout=stream,
                    stderr=subprocess.STDOUT,creationflags=FLAGS)
        except (OSError,subprocess.SubprocessError) as exc:
            raise updater.UpdateBlocked("SIMC_LOCAL_TOOL_INSTALL_FAILED") from exc
        if proc.returncode in (3010,1641):return True
        need(proc.returncode==0,"SIMC_LOCAL_TOOL_INSTALL_FAILED")
    return False


def _source_env(tools):
    # Avoid inherited Git URL rewriting, hooks or alternate object stores.
    env={k:v for k,v in tools["env"].items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_TERMINAL_PROMPT="0")
    return env


def fetch_source(tools,folder,sha,build,log):
    need(re.fullmatch(r"[a-f0-9]{40}",sha) and updater.EXACT_BUILD.fullmatch(build),
         "SIMC_LOCAL_SOURCE_PIN_INVALID")
    env=_source_env(tools)
    git=[tools["git"],"-c","core.hooksPath="+os.devnull,"-c","http.sslVerify=true"]
    folder.mkdir()
    def run(args,timeout=120):
        return _command(git+args,cwd=str(folder),env=env,timeout=timeout,
                        code="SIMC_LOCAL_SOURCE_FETCH_FAILED",log=log)
    run(["init","--quiet"])
    run(["fetch","--depth=1","--no-tags",REPO,sha],600)
    run(["checkout","--detach","FETCH_HEAD"])
    actual=_command(git+["rev-parse","HEAD"],cwd=str(folder),env=env,
                    code="SIMC_LOCAL_SOURCE_HEAD_FAILED").decode("ascii").strip()
    need(actual==sha,"SIMC_LOCAL_SOURCE_HEAD_MISMATCH")
    generated=folder/"engine"/"dbc"/"generated"
    version=(generated/"client_data_version.inc").read_text("utf8")
    need(re.findall(r'^#define CLIENT_DATA_WOW_VERSION "([^"]+)"$',version,re.M)==[build],
         "SIMC_LOCAL_SOURCE_BUILD_MISMATCH")
    for filename,prefix in updater.GENERATED_SOURCE_FILES:
        with (generated/filename).open("r",encoding="utf8") as src:
            need(src.readline().rstrip("\r\n")==prefix+build,"SIMC_LOCAL_SOURCE_HEADER_MISMATCH")
    return env


def capture_source_inventory(tools, folder, root, sha, build, env):
    """Preserve Git's tracked leaf identities before the existing scratch cleanup.

    Optional research evidence, not a binary/season admission check. No source
    download, working-tree reads, per-file hashing, or content interpretation.
    Gitlinks are atomic entries; their nested repositories are not inspected.
    """
    try:
        if not (folder / ".git").is_dir():
            return {"status": "SOURCE_INVENTORY_UNAVAILABLE"}
        need(re.fullmatch(r"[a-f0-9]{40}", sha) and updater.EXACT_BUILD.fullmatch(build),
             "SOURCE_INVENTORY_PIN_INVALID")
        git = [tools["git"], "-c", "core.hooksPath=" + os.devnull]
        raw = _command(git + ["ls-tree", "-r", "-z", "--full-tree", sha],
                       cwd=str(folder), env=env, timeout=20,
                       code="SOURCE_INVENTORY_GIT_FAILED")
        need(0 < len(raw) <= 16 * 1024 * 1024 and raw.endswith(b"\0"),
             "SOURCE_INVENTORY_SIZE_OR_FORMAT")
        entries = {}
        for record in raw[:-1].split(b"\0"):
            identity, sep, name = record.partition(b"\t")
            need(sep and name and re.fullmatch(rb"[0-7]{6} (?:blob|commit) [a-f0-9]{40}", identity),
                 "SOURCE_INVENTORY_ENTRY_INVALID")
            path = name.decode("utf8")
            need(path not in entries, "SOURCE_INVENTORY_DUPLICATE_PATH")
            entries[path] = identity.decode("ascii")
        document = {"schema": "simc_source_inventory_v1", "source_sha": sha,
                    "game_build": build, "scope": "GIT_TRACKED_LEAVES",
                    "identity_domain": "GIT_SHA1_MODE_TYPE_OBJECT", "entries": entries}
        encoded = json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf8")
        need(len(encoded) <= 32 * 1024 * 1024, "SOURCE_INVENTORY_SIZE_OR_FORMAT")
        directory = root / "source-inventory"
        target = directory / (sha + ".json")
        need(ordinary(directory) and ordinary(target), "SOURCE_INVENTORY_PATH_UNSAFE")
        directory.mkdir(exist_ok=True)
        need(not target.exists() or target.is_file(), "SOURCE_INVENTORY_PATH_UNSAFE")
        # Atomic write in the already validated managed root; no source checkout retention.
        fd, name = tempfile.mkstemp(dir=directory)
        scratch = pathlib.Path(name)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(encoded)
            os.replace(scratch, target)
        finally:
            scratch.unlink(missing_ok=True)
        return {"status": "SOURCE_INVENTORY_CAPTURED", "source_sha": sha,
                "game_build": build, "entry_count": len(entries),
                "sha256": hashlib.sha256(encoded).hexdigest()}
    except (OSError, ValueError):
        # Optional discovery must never prevent valid SimC installation.
        return {"status": "SOURCE_INVENTORY_UNAVAILABLE"}


def compile_cli(tools,source,build_dir,env,log,stage):
    # Conservative bounded parallelism; preserve Release/IPO used by existing CI.
    parallel=max(1,min(2,os.cpu_count() or 1))
    stage("CONFIGURE")
    _command([tools["cmake"],"-S",str(source),"-B",str(build_dir),"-G","Ninja",
              "-DCMAKE_MAKE_PROGRAM="+tools["ninja"],"-DBUILD_GUI=OFF",
              "-DBUILD_TESTING=OFF","-DCMAKE_BUILD_TYPE=Release",
              "-DCMAKE_INTERPROCEDURAL_OPTIMIZATION=ON"],env=env,cwd=str(source),
             timeout=300,code="SIMC_LOCAL_CMAKE_CONFIG_FAILED",log=log)
    stage("COMPILE")
    _command([tools["cmake"],"--build",str(build_dir),"--target","simc",
              "--parallel",str(parallel)],env=env,cwd=str(source),timeout=3600,
             code="SIMC_LOCAL_COMPILE_FAILED",log=log)
    exe=build_dir/"simc.exe"
    need(exe.is_file(),"SIMC_LOCAL_COMPILE_OUTPUT_MISSING")
    return exe,parallel


class LocalBuildFailed(updater.UpdateBlocked):
    """Request-local failure evidence, never a stale progress/log observation."""
    def __init__(self,exc,phase,log):
        code=str(exc)
        known=isinstance(exc,updater.UpdateBlocked) and re.fullmatch(r"[A-Z][A-Z0-9_]{1,119}",code)
        super().__init__(code if known else "SIMC_LOCAL_BUILD_FAILED")
        self.http_status=422 if isinstance(exc,updater.UpdateBlocked) else 409
        self.detail={"code":str(self),"stage":"SIMC_LOCAL_BUILD","build_phase":phase}
        if log is not None:
            # Fixed server-owned path, created by this attempt only. No log read,
            # upload or arbitrary exception text in the response.
            self.detail["build_log_path"]=str(log)


class LocalBuilder:
    def __init__(self,manager):
        self.manager=manager
        self.lock=threading.Lock()
        self.state_lock=threading.Lock()
        self.active=False
        self.started=0.0
        self.stage=None

    def _stage(self,stage):
        with self.state_lock:self.stage=stage

    def progress(self):
        with self.state_lock:
            return {"active":self.active,"stage":self.stage,
                    "elapsed_seconds":max(0,int(time.monotonic()-self.started)) if self.active else 0}

    def build(self,source,build,*,allow_tool_install=False):
        need(self.manager.platform=="win32","SIMC_LOCAL_BUILD_WINDOWS_ONLY")
        sha=source.get("revision_full")
        need(isinstance(sha,str) and re.fullmatch(r"[a-f0-9]{40}",sha)
             and updater.EXACT_BUILD.fullmatch(build) and source.get("source_build")==build
             and source.get("source_headers_checked")==3,"SIMC_LOCAL_SOURCE_PIN_INVALID")
        need(self.lock.acquire(blocking=False),"SIMC_LOCAL_BUILD_ALREADY_RUNNING")
        with self.state_lock:
            self.active=True;self.started=time.monotonic();self.stage="CHECK_EXISTING"
        current_log=None
        try:
            with self.manager.lock:
                # No second build when a concurrent request just installed this build.
                old=self.manager.status()
                if (old.get("active_binary") and (old.get("installed") or {}).get("source_game_build")==build):
                    self._stage("VERIFY_EXISTING")
                    updater.probe_cli(old["active_binary"],expected_build=build)
                    return {**old,"status":"ALREADY_COMPATIBLE_MANAGED","new_compilation":False}
                self._stage("TOOLS")
                tools=discover_tools()
                if tools is None and not allow_tool_install:
                    return {"status":"LOCAL_BUILD_TOOLS_REQUIRED","new_compilation":False,
                            "source_only_candidate":source}
                self._stage("PREPARE_LOG")
                root=self.manager.root/"local-build"
                need(ordinary(root),"SIMC_LOCAL_BUILD_ROOT_UNSAFE")
                root.mkdir(parents=True,exist_ok=True)
                # Keep last diagnostic only; no source/build tree accumulation.
                log=root/"last-build.log"
                need(ordinary(log) and (not log.exists() or log.is_file()),"SIMC_LOCAL_BUILD_LOG_INVALID")
                log.write_bytes(b"")
                current_log=log
                if tools is None:
                    self._stage("INSTALL_TOOLS")
                    if install_tools(log):
                        return {"status":"LOCAL_BUILD_RESTART_REQUIRED","new_compilation":False}
                    tools=discover_tools()
                    need(tools is not None,"SIMC_LOCAL_TOOLS_NOT_READY")
                # User may have installed tools after the game changed.
                self._stage("CHECK_LIVE")
                need(retail.discover(region="KR")["game_build"]==build,"SIMC_LOCAL_LIVE_BUILD_CHANGED")
                # Source and build scratch are removed on success or failure; tools and
                # content-addressed active/previous executables survive workspace reset.
                with tempfile.TemporaryDirectory(prefix="src-",dir=root) as td:
                    temp=pathlib.Path(td)
                    self._stage("SOURCE")
                    env=fetch_source(tools,temp/"upstream",sha,build,log)
                    exe,parallel=compile_cli(tools,temp/"upstream",temp/"build",env,log,self._stage)
                    self._stage("VERIFY")
                    need(retail.discover(region="KR")["game_build"]==build,"SIMC_LOCAL_LIVE_BUILD_CHANGED")
                    receipt={"schema":"v1000_local_simc_cli_v1","source_sha":sha,
                             "game_build":build,"source_headers_checked":4,
                             "mode":"MSVC_RELEASE_CLI_IPO","parallel":parallel,
                             "native_dps_calls":0,
                             **({"source_branch":source["source_branch"],
                                 "source_origin":"OFFICIAL_LIVE_UPDATE_UNMERGED_POSSIBLE"}
                                if source.get("source_origin")=="OFFICIAL_LIVE_UPDATE_UNMERGED_POSSIBLE" else {}),
                             "source_inventory":capture_source_inventory(
                                 tools,temp/"upstream",root,sha,build,env)}
                    result=self.manager.activate_local_compiled(exe,source_sha=sha,
                         game_build=build,build_receipt=receipt)
                    return {**result,"status":"LOCAL_SOURCE_BUILT_INSTALLED",
                            "new_compilation":True,"provision_origin":"LOCAL_OFFICIAL_SOURCE_BUILD"}
        except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
            # Capture under this attempt's ownership, before releasing the lock.
            # Do not read global progress or a previous attempt's last-build.log.
            with self.state_lock:
                phase=self.stage
            raise LocalBuildFailed(exc,phase,current_log) from exc
        finally:
            with self.state_lock:self.active=False
            self.lock.release()
