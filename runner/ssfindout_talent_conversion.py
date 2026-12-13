"""Optional Addon B exact talent conversion on an already verified SimC CLI.

Shared with developer QA; no WCL, artifact pins, source downloads, installation,
DPS or hash encoder. Caller supplies exact Live trait bytes and verified installed
binary identity. Cache is a local conversion cache, independent of DPS cache.
Only Fire/71401 has actual prior round-trip evidence; other DPS actors are input
mappings, not Native coverage. No ordinary/A runtime dependency.
"""
from __future__ import annotations
import hashlib, json, os, pathlib, re, sqlite3, subprocess, tempfile
from v229_simc_only_source_seed import git_blob

# Official class/spec IDs; match existing product DPS26 names. Fixed legal
# dummy race is for talent initialization only, not the user's combat profile.
ACTORS={
 ("warrior","arms"):(1,71,"human"), ("warrior","fury"):(1,72,"human"),
 ("paladin","retribution"):(2,70,"human"),
 ("hunter","beast_mastery"):(3,253,"human"), ("hunter","marksmanship"):(3,254,"human"),
 ("hunter","survival"):(3,255,"human"),
 ("rogue","assassination"):(4,259,"human"), ("rogue","outlaw"):(4,260,"human"),
 ("rogue","subtlety"):(4,261,"human"), ("priest","shadow"):(5,258,"human"),
 ("deathknight","frost"):(6,251,"human"), ("deathknight","unholy"):(6,252,"human"),
 ("shaman","elemental"):(7,262,"orc"), ("shaman","enhancement"):(7,263,"orc"),
 ("mage","arcane"):(8,62,"human"), ("mage","fire"):(8,63,"human"),
 ("mage","frost"):(8,64,"human"), ("warlock","affliction"):(9,265,"human"),
 ("warlock","demonology"):(9,266,"human"), ("warlock","destruction"):(9,267,"human"),
 ("monk","windwalker"):(10,269,"human"), ("druid","balance"):(11,102,"night_elf"),
 ("druid","feral"):(11,103,"night_elf"), ("demonhunter","havoc"):(12,577,"night_elf"),
 ("demonhunter","devourer"):(12,1480,"night_elf"), ("evoker","devastation"):(13,1467,"dracthyr"),
}
SCHEMA="ssfindout_talent_conversion_v1"
HEX40=re.compile(r"[a-f0-9]{40}\Z")
HEX64=re.compile(r"[a-f0-9]{64}\Z")
BUILD_RE=re.compile(r"\d+\.\d+\.\d+\.\d{5,6}\Z")
TREE_KEYS={1:"class_talents",2:"spec_talents",3:"hero_talents"}
TAIL=re.compile(r',\s*"[^"]*"\s*,\s*\{([^}]*)\}\s*,\s*\{([^}]*)\}\s*,\s*(\d+)\s*,\s*(\d+)\s*\},\s*$')
ADD=re.compile(r"\badding .*?\(node=(\d+) entry=(\d+) rank=(\d+)/(\d+)\)")
GRANT=re.compile(r"\bgranted free .*?\(node=(\d+) entry=(\d+)\)")
HERO=re.compile(r"\bactivating sub tree .*?\((?:id=)?(\d+)\)")
HASH=re.compile(r"^talents=([A-Za-z0-9+/]+)\s*$",re.M)

def need(ok,reason):
    if not ok: raise ValueError(reason)

def digest(raw): return hashlib.sha256(raw).hexdigest()

def file_sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def write_json(path,value):
    path.write_text(json.dumps(value,indent=2,sort_keys=True)+"\n",encoding="utf8")

def source_metadata(raw, *, build, trait_blob, class_id):
    """Decode the exact generated Live trait table supplied by the caller.
    No acquisition, season discovery or fallback to historical trait data.
    """
    need(type(raw) is bytes and 0<len(raw)<=4_000_000,"TRAIT_SOURCE_SIZE")
    need(git_blob(raw)==trait_blob,"TRAIT_SOURCE_SHA_MISMATCH")
    lines=raw.decode("utf8").splitlines()
    need(len(lines)>2 and lines[0]=="// Player trait definitions, wow build "+build,
         "TRAIT_SOURCE_BUILD_MISMATCH")
    m=re.fullmatch(r"static constexpr std::array<trait_data_t, (\d+)> __trait_data_data \{ \{",lines[1])
    need(m is not None and 0<int(m[1])<=20000,"TRAIT_ARRAY_HEADER_INVALID")
    count=int(m[1])
    need(len(lines)>=count+3 and lines[2+count].strip()=="} };","TRAIT_ARRAY_BOUNDARY_INVALID")
    prefix=re.compile(r"^\s*\{\s*"+r"\s*,\s*".join([r"(-?\d+)"]*13)+r'\s*,\s*"')
    index={}
    for line in lines[2:2+count]:
        m=prefix.match(line)
        need(m is not None,"TRAIT_ROW_INVALID")
        tree,cls,entry,node,max_rank,_,definition,spell,*_=map(int,m.groups())
        if cls!=class_id: continue
        m=TAIL.search(line)
        need(m is not None,"TRAIT_TAIL_INVALID")
        spec,grant=({int(x) for x in part.split(",") if int(x)} for part in m.groups()[:2])
        need(entry not in index,"DUPLICATE_CLASS_ENTRY")
        index[entry]=dict(tree=tree,class_id=cls,entry=entry,node=node,max_rank=max_rank,
                          definition=definition,spell=spell,spec=spec,grant=grant,hero=int(m[3]),type=int(m[4]))
        # Preserve historical research field name.
        index[entry]["class"]=cls
    need(bool(index),"TRAIT_CLASS_EMPTY")
    return index

def project(pairs,index,*,spec_id):
    """Transport exact positive ranks, not a game-tree legality checker."""
    observed={}
    need(isinstance(pairs,(list,tuple)) and 0<len(pairs)<=256,"OBSERVED_PAIR_COUNT")
    for entry,rank in pairs:
        need(type(entry) is int and type(rank) is int and entry not in observed and entry in index,"OBSERVED_ENTRY_INVALID")
        t=index[entry]
        need(0<rank<=t["max_rank"],"OBSERVED_RANK_INVALID")
        need(t["tree"] in (1,2,3,4),"OBSERVED_TREE_INVALID")
        need(t["tree"]==3 or not t["spec"] or spec_id in t["spec"],"OBSERVED_SPEC_MISMATCH")
        observed[entry]=rank
    selected=[e for e in observed if index[e]["tree"]==4]
    need(len(selected)==1 and observed[selected[0]]==1,"OBSERVED_HERO_SELECTION_INVALID")
    hero=index[selected[0]]["hero"]
    need(hero>0 and spec_id in index[selected[0]]["spec"],"OBSERVED_HERO_SCOPE_INVALID")
    choice_nodes=set()
    for e in observed:
        t=index[e]
        need(t["tree"]!=3 or t["hero"]==hero,"OBSERVED_HERO_MISMATCH")
        if t["type"] in (2,3):
            need(t["node"] not in choice_nodes,"OBSERVED_CHOICE_CONFLICT")
            choice_nodes.add(t["node"])
    active={e for e,t in index.items() if spec_id in t["grant"] and (t["tree"]!=3 or t["hero"]==hero)}
    need(all(observed.get(e)==1 for e in active),"ACTIVE_GRANTED_NOT_OBSERVED")
    inactive={e for e,t in index.items() if spec_id in t["grant"] and t["tree"]==3 and t["hero"]!=hero}
    options={k:"/".join(f"{e}:{r}" for e,r in sorted(observed.items()) if index[e]["tree"]==tree and e not in active)
             for tree,k in TREE_KEYS.items()}
    need(all(options.values()),"EMPTY_TREE")
    return dict(observed=observed,hero=hero,selection=selected[0],options=options,inactive_granted=inactive,spec_id=spec_id)

def observed_trace(log,index,p,*,replay,regenerated=False):
    """Actual debug trace; tiered ranks need native hash regeneration evidence.
    Pinned parse_traits_hash consumes rank before logging it (zero).
    Exact regeneration from player_traits proves the encoded aggregate;
    pinned tier entry order constrains the individual allocated ranks.
    """
    observed={}; tiered={}
    def put(e,r):
        need(e in index and 0<r<=index[e]["max_rank"],"TRACE_RANK_OR_ENTRY")
        need(e not in observed or observed[e]==r,"TRACE_CONFLICT")
        observed[e]=r
    for m in ADD.finditer(log):
        node,e,r,_=map(int,m.groups())
        need(e in index,"TRACE_UNKNOWN_ENTRY")
        t=index[e];need(node==t["node"],"TRACE_NODE_MISMATCH")
        if replay and t["type"]==1:
            entries=[v for v in index.values() if v["node"]==node and v["type"]==1]
            need(entries and entries[0]["entry"]==e and r==0 and regenerated,
                 "TRACE_TIERED_REGENERATION_REQUIRED")
            # Source parser drains the aggregate into ordered entries before
            # the zero-rank log. Use the observed input aggregate ONLY after
            # independent native regeneration returned the exact same hash.
            total=sum(p["observed"].get(v["entry"],0) for v in entries)
            need(0<total<=sum(v["max_rank"] for v in entries),"TRACE_TIERED_EXPECTED_TOTAL")
            left=total
            for v in entries:
                n=min(left,v["max_rank"])
                if n: put(v["entry"],n)
                left-=n
            tiered[node]={"debug_residual":r,"verified_encoded_total":total,
                          "evidence":"EXACT_NATIVE_HASH_REGENERATION_AND_PINNED_TIER_ORDER"}
        else: put(e,r)
    for m in GRANT.finditer(log):
        node,e=map(int,m.groups())
        need(e in index,"TRACE_UNKNOWN_GRANTED_ENTRY")
        need(node==index[e]["node"] and p["spec_id"] in index[e]["grant"],"TRACE_GRANTED_MISMATCH")
        put(e,1)
    need("Overwriting talent" not in log,"REGENERATION_OVERRIDE_NOT_IDEMPOTENT")
    need({int(m[1]) for m in HERO.finditer(log)}=={p["hero"]},"TRACE_HERO_MISMATCH")
    expected=p["observed"];selection=p["selection"]
    # Manual initialization adds the selection entry after hero activation.
    # Replay must independently emit its selection entry.
    if not replay and selection not in observed: observed[selection]=1
    inactive={e:r for e,r in observed.items() if e in p["inactive_granted"]}
    need(all(r==1 for r in inactive.values()),"TRACE_INACTIVE_GRANT_RANK")
    effective={e:r for e,r in observed.items() if e not in inactive}
    need(effective==expected,"TRACE_EFFECTIVE_DIFF "+json.dumps({
        "missing":sorted(expected.keys()-effective.keys()),"extra":sorted(effective.keys()-expected.keys()),
        "rank_diff":sorted((e,expected[e],effective[e]) for e in expected.keys()&effective.keys() if expected[e]!=effective[e])}))
    return dict(effective_pairs=sorted(effective.items()),inactive_granted_pairs=sorted(inactive.items()),
                hero=p["hero"],selection_explicit_in_trace=replay,tiered_rank_evidence=tiered,native_hash_regenerated=regenerated)

def profile(p,code=None,*,regenerate=True,actor=("mage","fire","human")):
    lines=["save_profiles=1","save_full_profile=0","save_profile_with_actions=0",
           "debug=1","strict_parsing=1","enable_all_talents=0",
           f"{actor[0]}=addon_b_qa",f"spec={actor[1]}",f"race={actor[2]}","load_default_talents=0",
           "load_default_gear=0","save_talents=generated.simc"]
    if code is None: lines+=["talents="]+[f"{k}={v}" for k,v in p["options"].items()]
    else:
        need(HASH.fullmatch("talents="+code) is not None,"GENERATED_HASH_TOKEN_INVALID")
        lines+=["talents="+code]
        if regenerate:
            # Nonempty manual override forces SimC generate_traits_hash()
            # after import. Same existing rank: no intended talent change.
            lines+=["class_talents="+p["options"]["class_talents"].split("/")[0]]
    return "\n".join(lines)+"\n"

class InitError(ValueError):
    """Keep actual SimC error bytes even for a temporary work directory."""
    def __init__(self,reason,folder):
        self.reason=reason
        self.output={}
        self.truncated={}
        for name in ("stdout.log","stderr.log"):
            path=folder/name
            if path.is_file():
                # Preserve complete ordinary error output; bound exceptional huge traces.
                with path.open("rb") as f:
                    data=f.read(1_000_001)
                self.truncated[name]=len(data)>1_000_000
                if self.truncated[name]:
                    with path.open("rb") as f:
                        f.seek(max(0,path.stat().st_size-500_000))
                        data=data[:500_000]+b"\n[output truncated]\n"+f.read(500_000)
                self.output[name]=data
        super().__init__(reason+"\n"+"\n".join(name+":\n"+raw.decode("utf8","replace")
                                             for name,raw in self.output.items()))

def run_init(exe,out,p,index,receipt,*,code=None,actor=("mage","fire","human")):
    out.mkdir()
    inp=out/"input.simc";inp.write_text(profile(p,code,actor=actor),encoding="utf8")
    receipt["profile_init_attempts"]+=1
    try:
        with (out/"stdout.log").open("wb") as stdout, (out/"stderr.log").open("wb") as stderr:
            result=subprocess.run([str(exe),inp.name],cwd=out,stdout=stdout,stderr=stderr,
                                  timeout=60,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except subprocess.TimeoutExpired as exc:
        raise InitError("SIMC_PROFILE_INIT_TIMEOUT",out) from exc
    if result.returncode!=0:
        raise InitError("SIMC_PROFILE_INIT_EXIT_"+str(result.returncode),out)
    return read_init(out,p,index,code=code,actor=actor)

def read_init(out,p,index,*,code=None,actor=("mage","fire","human"),write=True):
    inp=out/"input.simc"
    need(inp.read_text(encoding="utf-8")==profile(p,code,actor=actor),"INIT_INPUT_CHANGED")
    need((out/"generated.simc").stat().st_size<=65536,"GENERATED_PROFILE_SIZE")
    need(sum((out/n).stat().st_size for n in ("stdout.log","stderr.log"))<=8_000_000,"INIT_TRACE_SIZE")
    raw=(out/"generated.simc").read_text(encoding="utf-8-sig")
    hashes=HASH.findall(raw);need(len(hashes)==1,"GENERATED_HASH_MISSING_OR_AMBIGUOUS")
    if code is not None: need(hashes[0]==code,"REIMPORT_HASH_CHANGED")
    proof=observed_trace(((out/"stdout.log").read_bytes()+(out/"stderr.log").read_bytes()).decode("utf8","replace"),index,p,replay=code is not None,regenerated=code is not None)
    proof.update(talents=hashes[0],input_sha256=file_sha(inp),generated_sha256=file_sha(out/"generated.simc"),
                 stdout_sha256=file_sha(out/"stdout.log"),stderr_sha256=file_sha(out/"stderr.log"))
    if write: write_json(out/"proof.json",proof)
    return hashes[0],proof


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)

def normalized_pairs(pairs):
    need(isinstance(pairs,(list,tuple)) and 0<len(pairs)<=256,"OBSERVED_PAIR_COUNT")
    seen=set();result=[]
    for pair in pairs:
        need(isinstance(pair,(list,tuple)) and len(pair)==2,"OBSERVED_PAIR_SHAPE")
        entry,rank=pair
        need(type(entry) is int and entry>0 and type(rank) is int and rank>=0
             and entry not in seen,"OBSERVED_PAIR_INVALID")
        seen.add(entry)
        if rank: result.append([entry,rank])
    need(bool(result),"OBSERVED_PAIRS_EMPTY")
    return sorted(result)

def _binary_stamp(path):
    s=path.stat()
    return (s.st_size,s.st_mtime_ns,s.st_ino,s.st_dev)

class Converter:
    """One admitted source/binary identity, one shared cache, bounded candidates.

    Per-candidate SQLite transaction serializes identical misses across callers;
    earlier complete candidates survive failures/cancellation. Partial init is
    not a reusable cache hit. Explicit evidence directory is optional; failures
    there retain original input/logs, never a successful cached result.
    """
    def __init__(self, *, executable, revision, game_build, binary_sha256,
                 trait_raw, trait_git_blob, cache_path):
        need(type(revision) is str and HEX40.fullmatch(revision),"REVISION_REQUIRED")
        need(type(game_build) is str and BUILD_RE.fullmatch(game_build),"GAME_BUILD_REQUIRED")
        need(type(binary_sha256) is str and HEX64.fullmatch(binary_sha256),"BINARY_SHA_REQUIRED")
        need(type(trait_git_blob) is str and HEX40.fullmatch(trait_git_blob),"TRAIT_BLOB_REQUIRED")
        self.exe=pathlib.Path(executable).resolve(strict=True)
        need(self.exe.is_file(),"SIMC_BINARY_REQUIRED")
        self.stamp=_binary_stamp(self.exe)
        need(file_sha(self.exe)==binary_sha256 and _binary_stamp(self.exe)==self.stamp,"SIMC_BINARY_CHANGED")
        need(type(trait_raw) is bytes and 0<len(trait_raw)<=4_000_000 and
             git_blob(trait_raw)==trait_git_blob,"TRAIT_SOURCE_SHA_MISMATCH")
        need(trait_raw.split(b"\n",1)[0].rstrip(b"\r")==b"// Player trait definitions, wow build "+game_build.encode(),
             "TRAIT_SOURCE_BUILD_MISMATCH")
        self.identity=dict(schema=SCHEMA,source_sha=revision,game_build=game_build,
                           binary_sha256=binary_sha256,trait_git_blob=trait_git_blob)
        self.raw=trait_raw;self.indexes={};self.smoked=False
        self.cache=pathlib.Path(cache_path)
        self.cache.parent.mkdir(parents=True,exist_ok=True)
        self.counters=dict(profile_init_attempts=0,cache_hits=0,imported=0,build_smokes=0)
        with self._db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS conversions (key TEXT PRIMARY KEY, result TEXT NOT NULL, sha256 TEXT NOT NULL)")

    def _db(self):
        # Explicitly close each connection; no process-global worker/runtime.
        return _Connection(self.cache)

    def _check_binary(self,*,rehash=False):
        need(_binary_stamp(self.exe)==self.stamp,"SIMC_BINARY_CHANGED")
        if rehash: need(file_sha(self.exe)==self.identity["binary_sha256"] and
                       _binary_stamp(self.exe)==self.stamp,"SIMC_BINARY_CHANGED")

    def _smoke(self):
        if self.smoked:return
        self._check_binary()
        self.counters["build_smokes"]+=1
        r=subprocess.run([str(self.exe),"display_build=3"],cwd=self.exe.parent,
                         capture_output=True,timeout=20,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        raw=r.stdout+r.stderr
        need(r.returncode==0 and 0<len(raw)<=16384,"SIMC_BUILD_SMOKE_FAILED")
        s=raw.decode("utf8","replace")
        rev=re.search(r"\bgit build\s+\S+\s+([a-f0-9]{7,40})\b",s,re.I)
        need(rev and self.identity["source_sha"].startswith(rev[1].lower()) and
             self.identity["game_build"] in re.findall(r"\b\d+\.\d+\.\d+\.\d{5,6}\b",s),
             "SIMC_BUILD_OR_REVISION_MISMATCH")
        self.smoked=True

    def _prepare(self,character_class,spec,pairs):
        need((character_class,spec) in ACTORS,"DPS_SPEC_UNSUPPORTED")
        cid,sid,race=ACTORS[(character_class,spec)]
        actor=(character_class,spec,race)
        if cid not in self.indexes:
            self.indexes[cid]=source_metadata(self.raw,build=self.identity["game_build"],
                                              trait_blob=self.identity["trait_git_blob"],class_id=cid)
        index=self.indexes[cid]
        exact=normalized_pairs(pairs)
        p=project(exact,index,spec_id=sid)
        # Check representable tier order before asking SimC to serialize.
        for node in {index[e]["node"] for e in p["observed"] if index[e]["type"]==1}:
            entries=[v for v in index.values() if v["node"]==node and v["type"]==1]
            total=sum(p["observed"].get(v["entry"],0) for v in entries)
            for v in entries:
                n=min(total,v["max_rank"]);total-=n
                need(p["observed"].get(v["entry"],0)==n,"TIERED_ALLOCATION_NOT_CANONICAL")
        identity=dict(**self.identity,character_class=character_class,spec=spec,
                      class_id=cid,spec_id=sid,dummy_race=race,exact_pairs=exact)
        key=digest(canonical(identity).encode())
        return key,identity,index,p,actor

    def _read(self,db,key,identity):
        row=db.execute("SELECT result,sha256 FROM conversions WHERE key=?",(key,)).fetchone()
        if row is None:return None
        payload,sha=row
        need(digest(payload.encode())==sha,"CONVERSION_CACHE_CORRUPT")
        data=json.loads(payload)
        need(data["identity"]==identity and data["key"]==key and data["status"]=="PASS"
             and HASH.fullmatch("talents="+data["talents"]) is not None,
             "CONVERSION_CACHE_IDENTITY_MISMATCH")
        for phase in ("manual","replay"):
            proof=data[phase]
            need(normalized_pairs(proof["effective_pairs"])==identity["exact_pairs"] and
                 proof["talents"]==data["talents"],"CONVERSION_CACHE_PROOF_MISMATCH")
        need(data["replay"]["native_hash_regenerated"] is True,"CONVERSION_CACHE_REGEN_REQUIRED")
        return data

    def _store(self,db,key,identity,code,manual,replay,origin):
        for proof in (manual,replay):
            need(normalized_pairs(proof["effective_pairs"])==identity["exact_pairs"] and
                 proof["talents"]==code,"CONVERSION_PROOF_MISMATCH")
        need(replay["native_hash_regenerated"] is True and HASH.fullmatch("talents="+code),
             "CONVERSION_REGEN_REQUIRED")
        data=dict(key=key,identity=identity,status="PASS",talents=code,
                  hero=manual["hero"],manual=manual,replay=replay,origin=origin)
        payload=canonical(data)
        db.execute("INSERT INTO conversions VALUES(?,?,?)",(key,payload,digest(payload.encode())))
        # Return exactly the JSON wire shape read on a subsequent cache hit.
        return json.loads(payload)

    def lookup(self,character_class,spec,pairs):
        """Read a complete exact cached conversion, never launch SimC."""
        key,identity,_,_,_=self._prepare(character_class,spec,pairs)
        self._check_binary()
        with self._db() as db:
            data=self._read(db,key,identity)
        if data is not None:
            self.counters["cache_hits"]+=1
        return data

    def convert(self,character_class,spec,pairs,*,evidence_dir=None):
        key,identity,index,p,actor=self._prepare(character_class,spec,pairs)
        self._check_binary()
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            data=self._read(db,key,identity)
            if data is not None:
                self.counters["cache_hits"]+=1
                return data
            self._smoke()
            # Hold one short conversion transaction to avoid parallel duplicate
            # initialization. No DPS or long-run job ownership is introduced.
            def execute(folder):
                code,manual=run_init(self.exe,folder/"manual",p,index,self.counters,actor=actor)
                _,replay=run_init(self.exe,folder/"replay",p,index,self.counters,code=code,actor=actor)
                self._check_binary(rehash=True)
                return self._store(db,key,identity,code,manual,replay,"ACTUAL_SIMC_PROFILE_INIT")
            if evidence_dir is None:
                with tempfile.TemporaryDirectory(prefix="ssfindout-talent-") as tmp:
                    return execute(pathlib.Path(tmp))
            folder=pathlib.Path(evidence_dir)
            folder.mkdir(parents=True,exist_ok=False)
            return execute(folder)

    def import_evidence(self,character_class,spec,pairs,*,manual_dir,replay_dir,prior_identity,prior_proof,receipt_sha256):
        """Explicit trusted-evidence reuse; no automatic search or artifact fetch.

        Caller is responsible for authentic prior receipt provenance. Verify
        binary/source/entry identity and raw hash bindings and re-read both
        saved profiles and traces, without mutating historical files.
        """
        key,identity,index,p,actor=self._prepare(character_class,spec,pairs)
        self._check_binary()
        need(prior_identity==identity and type(receipt_sha256) is str and HEX64.fullmatch(receipt_sha256),
             "PRIOR_CONVERSION_IDENTITY_MISMATCH")
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            data=self._read(db,key,identity)
            if data is not None:
                self.counters["cache_hits"]+=1
                return data
            def verify(folder,phase,code=None):
                folder=pathlib.Path(folder);old=prior_proof[phase]
                for name,k in (("input.simc","input_sha256"),("generated.simc","generated_sha256"),
                               ("stdout.log","stdout_sha256"),("stderr.log","stderr_sha256")):
                    need(file_sha(folder/name)==old[k],"PRIOR_CONVERSION_RAW_SHA")
                result,proof=read_init(folder,p,index,code=code,actor=actor,write=False)
                need(canonical(proof)==canonical(old),"PRIOR_CONVERSION_PROOF_CHANGED")
                return result,proof
            code,manual=verify(manual_dir,"manual")
            _,replay=verify(replay_dir,"replay",code)
            data=self._store(db,key,identity,code,manual,replay,
                             "REUSED_VERIFIED_RECEIPT:"+receipt_sha256)
            self.counters["imported"]+=1
            return data

class _Connection:
    def __init__(self,path):
        self.path=path
    def __enter__(self):
        self.db=sqlite3.connect(self.path,timeout=135)
        return self.db
    def __exit__(self,kind,value,tb):
        try:
            if kind is None:self.db.commit()
            else:self.db.rollback()
        finally:self.db.close()
