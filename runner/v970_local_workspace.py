"""Local web workspace selection. Reset never deletes/moves existing data.

A single small pointer outside both workspaces selects the next launch.
No user-supplied path, no source or cache migration, no remote work.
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
