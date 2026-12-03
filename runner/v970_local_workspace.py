"""Local web workspace selection. Reset never deletes/moves existing data.

A small pointer outside both workspaces selects the next launch.
SimC management is independent of workspace selection; existing installations
are adopted in place, never copied or deleted. No remote work.
"""
from __future__ import annotations
import json
import os
import pathlib
import re
import stat
import tempfile
import uuid

import v106_user_session_controller as sessions

DEFAULT_NAME="SIMC_Secondary_Optimizer"
SCHEMA="v970_local_workspace_selection_v1"
NAME=re.compile(r"SIMC_Secondary_Optimizer(?:_fresh_[a-f0-9]{32})?")


class WorkspaceBlocked(ValueError):
    pass


def ordinary(path):
    """Refuse symlinks and Windows junction/reparse points."""
    try:
        info=path.lstat()
    except FileNotFoundError:
        return True
    return not (stat.S_ISLNK(info.st_mode) or
        getattr(info,"st_file_attributes",0)&getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0x400))


class WorkspaceManager:
    def __init__(self,home):
        self.home=pathlib.Path(home).expanduser().resolve()
        self.control=self.home/(DEFAULT_NAME+"_control")
        self.pointer=self.control/"active.json"
        self.simc_pointer=self.control/"simc-location.json"

    def _path(self,name):
        if type(name) is not str or NAME.fullmatch(name) is None:
            raise WorkspaceBlocked("WORKSPACE_SELECTION_INVALID")
        path=self.home/name
        if not ordinary(path):
            raise WorkspaceBlocked("WORKSPACE_PATH_UNSAFE")
        if path.exists() and not path.is_dir():
            raise WorkspaceBlocked("WORKSPACE_PATH_UNSAFE")
        return path

    def _read(self):
        if not ordinary(self.control) or not ordinary(self.pointer):
            raise WorkspaceBlocked("WORKSPACE_SELECTION_UNSAFE")
        if not self.pointer.exists():
            return {"schema":SCHEMA,"active":DEFAULT_NAME,"previous":None}
        try:
            if not self.pointer.is_file() or self.pointer.stat().st_size>4096:
                raise ValueError()
            data=json.loads(self.pointer.read_text(encoding="utf8"))
            if (type(data) is not dict or set(data)!={"schema","active","previous"} or
                    data["schema"]!=SCHEMA or
                    (data["previous"] is not None and data["previous"]==data["active"])):
                raise ValueError()
            if not self._path(data["active"]).is_dir():
                raise ValueError()
            if data["previous"] is not None:
                self._path(data["previous"])
            return data
        except (OSError,ValueError,TypeError,KeyError) as exc:
            raise WorkspaceBlocked("WORKSPACE_SELECTION_INVALID") from exc

    def current(self):
        return self._path(self._read()["active"])

    def _simc_location(self,name):
        root=(self.control/"simc-common" if name=="common" else self._path(name))
        managed=root/"simc-managed"
        if (not ordinary(root) or (root.exists() and not root.is_dir()) or
                not ordinary(managed) or (managed.exists() and not managed.is_dir()) or
                not ordinary(root/"simc-managed"/"installed.json") or
                not ordinary(root/"simc-user-connection.json")):
            raise WorkspaceBlocked("SIMC_COMMON_LOCATION_UNSAFE")
        return root

    def common_simc_root(self):
        """Select one stable location before starting a real local server.

        Prefer the active legacy installation/settings, then the previous
        workspace, then the original default. Keep its bytes in place and
        persist the location independently of future reset/restore operations.
        Existing validation/CLI checks remain authoritative for compatibility.
        """
        if not ordinary(self.control) or not ordinary(self.simc_pointer):
            raise WorkspaceBlocked("SIMC_COMMON_LOCATION_UNSAFE")
        self.control.mkdir(parents=True,exist_ok=True)
        if not ordinary(self.control/"V106_WORKER.lock"):
            raise WorkspaceBlocked("WORKSPACE_SELECTION_UNSAFE")
        try:
            with sessions.worker_lock(self.control):
                if self.simc_pointer.exists():
                    if (not self.simc_pointer.is_file() or
                            self.simc_pointer.stat().st_size>4096):
                        raise WorkspaceBlocked("SIMC_COMMON_LOCATION_INVALID")
                    try:
                        saved=json.loads(self.simc_pointer.read_text(encoding="utf8"))
                        if (type(saved) is not dict or set(saved)!={"schema","location"} or
                                saved["schema"]!="v997_simc_location_v1"):
                            raise ValueError()
                        return self._simc_location(saved["location"])
                    except (OSError,ValueError,TypeError,KeyError) as exc:
                        raise WorkspaceBlocked("SIMC_COMMON_LOCATION_INVALID") from exc
                data=self._read()
                name="common"
                for candidate in dict.fromkeys((data["active"],data["previous"],DEFAULT_NAME)):
                    if candidate is None:
                        continue
                    path=self._simc_location(candidate)
                    if ((path/"simc-managed"/"installed.json").is_file() or
                            (path/"simc-user-connection.json").is_file()):
                        name=candidate
                        break
                root=self._simc_location(name)
                tmp=None
                try:
                    with tempfile.NamedTemporaryFile(mode="w",encoding="utf8",
                            dir=self.control,delete=False,prefix="simc-location-",suffix=".tmp") as stream:
                        tmp=pathlib.Path(stream.name)
                        json.dump({"schema":"v997_simc_location_v1","location":name},stream)
                        stream.write("\n")
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(tmp,self.simc_pointer)
                finally:
                    if tmp is not None:
                        tmp.unlink(missing_ok=True)
                return root
        except sessions.SessionBlocked as exc:
            raise WorkspaceBlocked("WORKSPACE_CHANGE_BUSY") from exc

    def status(self,opened):
        data=self._read()
        opened=pathlib.Path(opened)
        pending=opened!=self._path(data["active"])
        previous=data["previous"]
        return {"name":opened.name,"restart_required":pending,
                "can_restore":not pending and previous is not None and
                    self._path(previous).is_dir()}

    def change(self,opened,action):
        if action not in ("reset","restore"):
            raise WorkspaceBlocked("WORKSPACE_ACTION_INVALID")
        if not ordinary(self.control):
            raise WorkspaceBlocked("WORKSPACE_SELECTION_UNSAFE")
        self.control.mkdir(exist_ok=True)
        if not ordinary(self.control/"V106_WORKER.lock"):
            raise WorkspaceBlocked("WORKSPACE_SELECTION_UNSAFE")
        try:
            with sessions.worker_lock(self.control):
                data=self._read()
                old=self._path(data["active"])
                if pathlib.Path(opened)!=old:
                    raise WorkspaceBlocked("WORKSPACE_RESTART_REQUIRED")
                if action=="restore":
                    if not data["previous"] or not self._path(data["previous"]).is_dir():
                        raise WorkspaceBlocked("WORKSPACE_PREVIOUS_NOT_AVAILABLE")
                    new=self._path(data["previous"])
                else:
                    new=self._path(DEFAULT_NAME+"_fresh_"+uuid.uuid4().hex)
                    new.mkdir(exist_ok=False)
                temp=None
                try:
                    with tempfile.NamedTemporaryFile(mode="w",encoding="utf8",
                            dir=self.control,delete=False,prefix="workspace-",suffix=".tmp") as stream:
                        temp=pathlib.Path(stream.name)
                        json.dump({"schema":SCHEMA,"active":new.name,"previous":old.name},stream)
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temp,self.pointer)
                except OSError:
                    if temp is not None:
                        temp.unlink(missing_ok=True)
                    if action=="reset":
                        new.rmdir()  # only our newly created, empty directory
                    raise
                return {"status":"WORKSPACE_RESTART_REQUIRED","restart_required":True,
                        "selected":new.name,"preserved":old.name,
                        "deleted_files":0,"native_calls":0,"network_calls":0}
        except sessions.SessionBlocked as exc:
            raise WorkspaceBlocked("WORKSPACE_CHANGE_BUSY") from exc
