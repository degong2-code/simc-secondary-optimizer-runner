#!/usr/bin/env python3
"""Revision-scoped, lazy official SimC example talents; no Native or gear import.

Only an exact pinned upstream Git tree/blob is a source. The ordinary user's
blank talent input is resolved once before profile creation/static L. Explicit
talents and saved sessions never depend on this source. No fallback to an old
revision when an example is absent or an upstream read fails.
"""
from __future__ import annotations
import base64
import hashlib
import json
import os
import pathlib
import re
import tempfile
import threading
from urllib.request import urlopen
import v229_simc_only_source_seed as source

SCHEMA="v958_revision_default_talents_v1"
BASE="https://api.github.com/repos/simulationcraft/simc/git/trees/"
REV=re.compile(r"[0-9a-f]{40}")
HINT=re.compile(r"(?:[0-9a-f]{7,12}|[0-9a-f]{40})")
FAMILY=re.compile(r"([A-Za-z]+)([1-9][0-9]*)")
TOKEN=re.compile(r"[A-Za-z0-9+/=]{16,1024}")
CLASSES={"deathknight":"Death_Knight","demonhunter":"Demon_Hunter",
 "druid":"Druid","evoker":"Evoker","hunter":"Hunter","mage":"Mage",
 "monk":"Monk","paladin":"Paladin","priest":"Priest","rogue":"Rogue",
 "shaman":"Shaman","warlock":"Warlock","warrior":"Warrior"}

class TalentSourceUnavailable(ValueError):pass

def need(condition):
    if not condition:
        raise TalentSourceUnavailable("V958_DEFAULT_TALENTS_SOURCE_UNAVAILABLE")

def seal(payload):
    return hashlib.sha256(json.dumps(payload,sort_keys=True,
        separators=(",",":"),ensure_ascii=False).encode("utf8")).hexdigest()

def names(family,key):
    cls,spec=key
    need(cls in CLASSES and re.fullmatch(r"[a-z_]+",spec) is not None)
    stem=family+"_"+CLASSES[cls]+"_"+spec.title()
    # SimC uses Beast_Mastery (and may use beastmastery as a spec token).
    if spec=="beastmastery":stem=family+"_"+CLASSES[cls]+"_Beast_Mastery"
    return (family+"/"+stem+".simc",
        "generators/"+family+"/"+family+"_Generate_"+cls.capitalize()+".simc")

def _token(value):
    need(type(value) is str and TOKEN.fullmatch(value) is not None)
    return value

def extract(raw,key,*,generator=False,primary=None):
    """Exact actor/spec/talents only. Never copy race, gear, APL or consumables.

    A missing generated example can have an explicitly commented canonical
    save block in the SAME revision generator. Such a row is an example,
    not a claim that the upstream raid batch enabled or tested that actor.
    """
    lines=raw.decode("utf8").splitlines()
    cls,spec=key
    accepted_specs={spec}
    if spec in ("beast_mastery","beastmastery"):
        accepted_specs={"beast_mastery","beastmastery"}
    actor=None; candidates=[]
    for original in lines:
        line=original.strip()
        comment=line.startswith("# ")
        if comment:
            if not generator:continue
            line=line[2:].strip()
        if not line or line.startswith("#") or "=" not in line:continue
        field,value=line.split("=",1)
        field=field.strip();value=value.strip().strip('"')
        if field in CLASSES:
            if actor is not None and not generator:
                candidates.append(actor)
            actor={"class":field,"commented":comment,"spec":[],"talents":[]}
        elif actor is not None and comment==actor["commented"]:
            if field in ("spec","talents"):
                actor[field].append(value)
            elif generator and field=="save" and value==primary:
                candidates.append(actor)
                actor=None
    if actor is not None and not generator:candidates.append(actor)
    need(len(candidates)==1)
    row=candidates[0]
    need(row["class"]==cls and len(row["spec"])==1 and
        row["spec"][0] in accepted_specs and len(row["talents"])==1)
    return _token(row["talents"][0]),(
        "COMMENTED_GENERATOR_EXAMPLE" if row["commented"] else
        "GENERATOR_EXAMPLE" if generator else "GENERATED_PROFILE")

class DefaultTalentCache:
    def __init__(self,root,*,transport=None):
        self.root=pathlib.Path(root)
        self.transport=transport or urlopen
        self.lock=threading.Lock()

    def _tree(self,ref,recursive=False):
        doc=source._http_json(BASE+ref+("?recursive=1" if recursive else ""),
                              self.transport)
        need(type(doc) is dict and doc.get("truncated") is not True and
             type(doc.get("tree")) is list)
        return doc["tree"]

    def _index(self,revision):
        root=self._tree(revision)
        profiles=[r for r in root if r.get("path")=="profiles" and
                  r.get("type")=="tree"]
        need(len(profiles)==1 and REV.fullmatch(profiles[0].get("sha","")))
        rows=self._tree(profiles[0]["sha"],True)
        paths={r["path"]:r for r in rows if r.get("type")=="blob"}
        # A unique numbered raid family at this revision, not a game season
        # assertion. Never guess across unrelated expansion-name families.
        groups=[]
        for p in paths:
            if not p.endswith("_Raid.simc") or "/" in p:continue
            family=p[:-len("_Raid.simc")]
            match=FAMILY.fullmatch(family)
            if match:
                groups.append((match[1],int(match[2]),family))
        need(groups and len({g[0] for g in groups})==1)
        family=max(groups,key=lambda g:g[1])[2]
        index={}
        for p,row in paths.items():
            if not (p.startswith(family+"/") or
                    p.startswith("generators/"+family+"/")):continue
            if not p.endswith(".simc"):continue
            if REV.fullmatch(str(row.get("sha",""))) and type(row.get("size")) is int and 0<row["size"]<=350000:
                index[p]={"sha":row["sha"],"size":row["size"]}
        return {"schema":SCHEMA,"revision":revision,"family":family,
                "index":index,"entries":{},"resolved_hints":[]}

    def _read(self,revision):
        p=self.root/(revision+".json")
        if not p.is_file() or p.is_symlink():return None
        try:
            if p.stat().st_size>1_000_000:return None
            doc=json.loads(p.read_text("utf8"))
            signature=doc.pop("content_sha256")
            if (signature!=seal(doc) or doc.get("schema")!=SCHEMA or
                doc.get("revision")!=revision or
                not FAMILY.fullmatch(doc.get("family","")) or
                type(doc.get("index")) is not dict or
                type(doc.get("entries")) is not dict or
                type(doc.get("resolved_hints")) is not list or
                any(type(x) is not str or not HINT.fullmatch(x) or
                    len(x)==40 or not revision.startswith(x)
                    for x in doc["resolved_hints"])):return None
            return doc
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            return None

    def _write(self,doc):
        self.root.mkdir(parents=True,exist_ok=True)
        data={**doc,"content_sha256":seal(doc)}
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf8",
                dir=self.root,prefix=".talents-",delete=False) as f:
            tmp=pathlib.Path(f.name)
            try:
                json.dump(data,f,sort_keys=True,separators=(",",":"))
                f.write("\n")
            except Exception:
                f.close();tmp.unlink(missing_ok=True);raise
        try:os.replace(tmp,self.root/(doc["revision"]+".json"))
        finally:tmp.unlink(missing_ok=True)

    def _blob(self,row):
        # Existing canonical Git blob endpoint/headers, no raw mirror or
        # profile download by user-supplied filename. Exact Git hash required.
        doc=source._http_json(source.GIT_BLOB_BASE+row["sha"],self.transport)
        need(doc.get("sha")==row["sha"] and doc.get("size")==row["size"] and
             doc.get("encoding")=="base64" and type(doc.get("content")) is str)
        raw=base64.b64decode(doc["content"],validate=False)
        need(len(raw)==row["size"] and source.git_blob(raw)==row["sha"])
        return raw

    def resolve(self,revision_hint,key):
        """First use: two small tree requests + one exact profile blob.
        Same revision/spec: local cache only, including after restart.
        Short hints may add the existing exact-commit resolution request.
        """
        need(type(revision_hint) is str and HINT.fullmatch(revision_hint))
        try:
            with self.lock:
                revision=revision_hint
                doc=None
                short=not REV.fullmatch(revision)
                if short:
                    # A cached full revision that merely starts with a hint
                    # is not evidence that GitHub resolved that short hint.
                    matches=[]
                    for p in self.root.glob(revision+"*.json"):
                        if not REV.fullmatch(p.stem):continue
                        row=self._read(p.stem)
                        if row is not None and revision_hint in row["resolved_hints"]:
                            matches.append(row)
                    if len(matches)==1:
                        doc=matches[0]
                        revision=doc["revision"]
                    else:
                        revision=source.resolve_exact_commit(revision,transport=self.transport)
                if doc is None:doc=self._read(revision)
                changed=False
                if doc is None:
                    doc=self._index(revision)
                    changed=True
                if short and revision_hint not in doc["resolved_hints"]:
                    doc["resolved_hints"].append(revision_hint)
                    changed=True
                if changed:self._write(doc)
                name="/".join(key)
                generated,generator=names(doc["family"],key)
                path=generated if generated in doc["index"] else generator
                need(path in doc["index"])
                row=doc["index"][path]
                need(type(row) is dict and REV.fullmatch(row.get("sha","")) and
                     type(row.get("size")) is int and 0<row["size"]<=350000)
                cached=doc["entries"].get(name)
                if cached is not None:
                    need(type(cached) is dict and cached.get("source_path")=="profiles/"+path and
                         cached.get("source_git_blob")==row["sha"] and
                         cached.get("source_kind") in ("GENERATED_PROFILE","GENERATOR_EXAMPLE","COMMENTED_GENERATOR_EXAMPLE"))
                    return _token(cached.get("talents"))
                code,kind=extract(self._blob(row),key,generator=path==generator,
                                  primary=generated.rsplit("/",1)[-1])
                doc["entries"][name]={"talents":code,"source_path":"profiles/"+path,
                    "source_git_blob":row["sha"],"source_kind":kind}
                self._write(doc)
                return code
        except TalentSourceUnavailable:raise
        except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
            raise TalentSourceUnavailable("V958_DEFAULT_TALENTS_SOURCE_UNAVAILABLE") from exc
