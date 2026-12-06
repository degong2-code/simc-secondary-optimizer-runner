#!/usr/bin/env python3
"""v665: optional, source-bound official item ICONS for displayed gear only.

This is presentation metadata. It neither certifies an item's season membership
nor changes source catalogues, CHMV, profiles, cache identity or SimC execution.
Uses the user's existing local Blizzard credentials; no browser token exposure.
"""
from __future__ import annotations

import re
import json
import os
import pathlib
import tempfile
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

import v155_season_api_probe as blizzard

SCHEMA="v665_official_blizzard_item_media_icons_v1"
MEDIA="https://kr.api.blizzard.com/data/wow/media/item/"
SUFFIX="?namespace=static-kr"
MAX_ITEMS=80
MAX_VISIBLE_ITEMS=2048
MAX_NEW_MEDIA_PER_REQUEST=160
ICON_PATH=re.compile(r"/[a-z]{2}/icons/(?:18|36|56|64|128)/[a-z0-9_/-]+\.(?:jpg|png|webp)\Z")

class IconBlocked(ValueError):pass

def need(value,why):
    if not value:raise IconBlocked(why)

def media_url(item_id):
    need(type(item_id) is int and 1<=item_id<=999999999,
         "ICON_ITEM_ID_INVALID")
    return MEDIA+str(item_id)+SUFFIX

def verified_icon_url(item_id,document):
    need(type(document) is dict and document.get("id")==item_id,
         "ICON_PROVIDER_ITEM_ID_MISMATCH")
    assets=document.get("assets")
    need(type(assets) is list and len(assets)<=16,
         "ICON_PROVIDER_ASSETS_INVALID")
    icons=[x.get("value") for x in assets if type(x) is dict
           and x.get("key")=="icon"]
    need(len(icons)==1 and type(icons[0]) is str and len(icons[0])<=320,
         "ICON_PROVIDER_ICON_MISSING")
    url=icons[0]
    parsed=urlsplit(url)
    need(parsed.scheme=="https" and parsed.hostname=="render.worldofwarcraft.com"
         and parsed.port is None and parsed.username is None
         and parsed.password is None and not parsed.query and
         not parsed.fragment and ICON_PATH.fullmatch(parsed.path) is not None,
         "ICON_MEDIA_URL_NOT_OFFICIAL")
    return url

def collect(item_ids,credentials,*,token_loader=None,reader=None):
    """One bounded batch; partial icon failure never blocks real product use."""
    ids=sorted(set(item_ids))
    need(0<len(ids)<=MAX_ITEMS and all(type(i) is int and
         1<=i<=999999999 for i in ids),"ICON_ITEM_BATCH_INVALID")
    return _collect_validated(ids,credentials,token_loader=token_loader,reader=reader)

def collect_display(item_ids,credentials,cache,*,token_loader=None,reader=None):
    """Exact visible IDs, successful same-build cache, bounded missing-only fetch.

    Caller owns season scoping and the lock. A partial result is never cached
    as a completed list: missing IDs may be retried on a subsequent request.
    """
    ids=sorted(set(item_ids))
    need(0<len(ids)<=MAX_VISIBLE_ITEMS and all(type(i) is int and
         1<=i<=999999999 for i in ids),"ICON_VISIBLE_IDS_INVALID")
    missing=[i for i in ids if str(i) not in cache]
    query=missing[:MAX_NEW_MEDIA_PER_REQUEST]
    fresh=(_collect_validated(query,credentials,token_loader=token_loader,reader=reader)
           if query else {"icons":{},"network_calls_now":0,"status":"COMPLETE"})
    cache.update(fresh["icons"])
    visible={str(i):cache[str(i)] for i in ids if str(i) in cache}
    status=("COMPLETE" if len(visible)==len(ids) else
            fresh["status"] if not visible and fresh["status"] in
                ("CREDENTIALS_NOT_CONFIGURED","MEDIA_PROVIDER_UNAVAILABLE") else "PARTIAL")
    return {"schema":SCHEMA,"status":status,"icons":visible,
            "requested":len(ids),"pending":len(ids)-len(visible),
            "network_calls_now":fresh["network_calls_now"],"native_calls":0,
            "display_only":True,"cached":not missing}

def _collect_validated(ids,credentials,*,token_loader=None,reader=None):
    return _collect_requests([(str(i),i,media_url(i)) for i in ids],
                             credentials,token_loader=token_loader,reader=reader)

def _collect_requests(requests,credentials,*,token_loader=None,reader=None):
    """Only server-derived, exact IDs and fixed official endpoints enter here."""
    ids=requests
    expected=("BLIZZARD_CLIENT_ID","BLIZZARD_CLIENT_SECRET")
    if not isinstance(credentials,dict) or not all(
            type(credentials.get(k)) is str and credentials[k] for k in expected):
        return {"schema":SCHEMA,"status":"CREDENTIALS_NOT_CONFIGURED",
                "icons":{},"requested":len(ids),"network_calls_now":0,
                "native_calls":0,"display_only":True}
    acquire=token_loader or (
        lambda cid,secret:blizzard.oauth_token(
            blizzard.BLIZZARD_TOKEN_URL,cid,secret))
    fetch=reader or blizzard.request_json
    try:
        token=acquire(credentials[expected[0]],credentials[expected[1]])
        need(type(token) is str and bool(token),"ICON_OAUTH_TOKEN_MISSING")
    except (Exception,):
        return {"schema":SCHEMA,"status":"MEDIA_PROVIDER_UNAVAILABLE",
                "icons":{},"requested":len(ids),"network_calls_now":1,
                "native_calls":0,"display_only":True}
    def one(request):
        key,item_id,url=request
        try:
            document=fetch(url,headers={"Authorization":"Bearer "+token})
            return key,verified_icon_url(item_id,document)
        except Exception:
            return key,None
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(one,ids))
    icons={key:url for key,url in results if url is not None}
    return {"schema":SCHEMA,
            "status":"COMPLETE" if len(icons)==len(ids) else "PARTIAL",
            "icons":icons,"requested":len(ids),
            "network_calls_now":1+len(ids),
            "native_calls":0,"display_only":True}


# Optional, persistent display metadata only. The exact installed source
# determines the request worklist; this cache never admits a gameplay option.
MEDIA_CACHE_SCHEMA="v1002_official_media_urls_v1"
MEDIA_KEY=re.compile(r"(?:class:|spec:)?[1-9][0-9]{0,8}\Z")
MAX_CACHE_ENTRIES=8192
MAX_CACHE_BYTES=3_500_000

def _cache_path(root,build):
    need(type(build) is str and re.fullmatch(r"\d+(?:\.\d+){3}",build),
         "MEDIA_CACHE_BUILD_INVALID")
    return (pathlib.Path(root).resolve()/"_fresh_season_sources"/
            ("wago_"+build)/"localization"/"v1002_official_media_urls.json")

def _safe_cache_values(rows):
    if type(rows) is not dict or len(rows)>MAX_CACHE_ENTRIES:return {}
    out={}
    for key,url in rows.items():
        if type(key) is not str or not MEDIA_KEY.fullmatch(key):continue
        try:
            i=int(key.rsplit(":",1)[-1])
            out[key]=verified_icon_url(i,{"id":i,"assets":[{"key":"icon","value":url}]})
        except (IconBlocked,ValueError,TypeError):continue
    return out

def read_media_cache(root,build):
    try:
        path=_cache_path(root,build)
        if not path.is_file() or path.is_symlink() or not 0<path.stat().st_size<=MAX_CACHE_BYTES:
            return {}
        doc=json.loads(path.read_text(encoding="utf8"))
        if doc.get("schema")!=MEDIA_CACHE_SCHEMA or doc.get("game_build")!=build:return {}
        return _safe_cache_values(doc.get("icons"))
    except (OSError,ValueError,TypeError,AttributeError,IconBlocked):return {}

def store_media_cache(root,build,cache):
    """Atomic best-effort persistence of successful official URL observations."""
    temp=None
    try:
        path=_cache_path(root,build)
        if path.is_symlink():return False
        rows=_safe_cache_values(cache)
        if not rows or len(rows)!=len(cache):return False
        raw=(json.dumps({"schema":MEDIA_CACHE_SCHEMA,"game_build":build,
                         "icons":rows},sort_keys=True,separators=(",",":"))+"\n").encode("utf8")
        if len(raw)>MAX_CACHE_BYTES:return False
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="wb",dir=path.parent,
                                         prefix=".media-",delete=False) as handle:
            temp=pathlib.Path(handle.name)
            handle.write(raw)
        os.replace(temp,path)
        return True
    except (OSError,ValueError,TypeError,IconBlocked):return False
    finally:
        if temp is not None:
            try:temp.unlink(missing_ok=True)
            except OSError:pass

def collect_menu_media(gear_ids,choice_ids,terms,credentials,cache,*,
                       token_loader=None,reader=None,complete_worklist=False):
    """Fetch missing exact menu IDs and verified playable IDs.

    Ordinary binds keep the existing 160-item batch. An explicit environment
    build may attempt the entire bounded visible roster once, with the same
    four workers and one OAuth acquisition. No retry loop or cache eviction.

    Class/spec ID namespaces are independent of item IDs. Race media is not
    supplied by the playable-race API; do not invent file names or substitute
    unrelated character icons. Give playable icons and both item groups
    a share of the same bounded batch; successful entries are never refetched.
    """
    gear=set(gear_ids);choices=set(choice_ids)
    ids=gear|choices
    need(len(ids)<=MAX_VISIBLE_ITEMS and all(type(i) is int and
         1<=i<=999999999 for i in ids),"ICON_VISIBLE_IDS_INVALID")
    requests={}
    terms=terms if type(terms) is dict else {}
    names=terms.get("names") or {}
    playable={}
    for kind,endpoint in (("class","playable-class"),("spec","playable-specialization")):
        for token,row in names.get(kind,{}).items():
            i=row["id"]
            need(type(i) is int and 1<=i<=999999999,"PLAYABLE_MEDIA_ID_INVALID")
            key=kind+":"+str(i)
            playable.setdefault(kind,{})[token]=key
            requests[key]=(key,i,"https://kr.api.blizzard.com/data/wow/media/"+endpoint+"/"+str(i)+SUFFIX)
    # Interleave item groups after playable IDs; shared IDs are deduplicated.
    # This avoids spending the entire first batch on compact menu choices.
    from itertools import zip_longest
    for pair in zip_longest(sorted(gear),sorted(choices-gear)):
        for i in pair:
            if i is not None:requests.setdefault(str(i),(str(i),i,media_url(i)))
    missing=[v for k,v in requests.items() if k not in cache]
    query=missing if complete_worklist else missing[:MAX_NEW_MEDIA_PER_REQUEST]
    fresh=(_collect_requests(query,credentials,token_loader=token_loader,reader=reader)
           if query else {"icons":{},"network_calls_now":0,"status":"COMPLETE"})
    cache.update(fresh["icons"])
    count=sum(key in cache for key in requests)
    status=("COMPLETE" if count==len(requests) else
            fresh["status"] if count==0 and fresh["status"] in
              ("CREDENTIALS_NOT_CONFIGURED","MEDIA_PROVIDER_UNAVAILABLE") else "PARTIAL")
    return {"schema":SCHEMA,"status":status,"display_only":True,"native_calls":0,
            "icons":{str(i):cache[str(i)] for i in sorted(gear) if str(i) in cache},
            "choice_icons":{str(i):cache[str(i)] for i in sorted(choices) if str(i) in cache},
            "playable_icons":{kind:{token:cache[key] for token,key in rows.items() if key in cache}
                              for kind,rows in playable.items()},
            "requested":len(requests),"pending":len(requests)-count,
            "attempted_missing":len(query) if fresh["network_calls_now"]>1 else 0,
            "unattempted_missing":len(missing)-(
                len(query) if fresh["network_calls_now"]>1 else 0),
            "provider_status":fresh["status"],
            "network_calls_now":fresh["network_calls_now"],"cached":not missing}

# Optional item detail uses the existing official item endpoint and local
# credentials. It is an API base preview, not target-ilvl scaled evidence.
DETAIL_SCHEMA="v985_official_item_preview_v1"

def verified_item_preview(item_id,document):
    need(type(document) is dict and type(document.get("id")) is int and
         document["id"]==item_id,"DETAIL_PROVIDER_ITEM_ID_MISMATCH")
    preview=document.get("preview_item")
    need(type(preview) is dict,"DETAIL_PROVIDER_PREVIEW_MISSING")
    def text(value):
        if type(value) is dict:value=value.get("ko_KR")
        return value.strip()[:1200] if type(value) is str and value.strip() else None
    def nested(obj,*keys):
        for key in keys:
            if type(obj) is not dict:return None
            obj=obj.get(key)
        return obj
    name=text(document.get("name"))
    need(name is not None,"DETAIL_PROVIDER_NAME_MISSING")
    lines=[]
    def add(value):
        line=text(value)
        if line and line not in lines and len(lines)<32:lines.append(line)
    for key in ("quality","inventory_type","binding"):
        add(nested(preview,key,"name") or nested(document,key,"name"))
    add(nested(preview,"level","display_string"))
    add(nested(preview,"armor","display","display_string"))
    add(nested(preview,"weapon","damage","display_string"))
    add(preview.get("unique_equipped"))
    for key,path in (("stats",("display","display_string")),
                     ("spells",("description",))):
        rows=preview.get(key)
        if type(rows) is list:
            for row in rows[:24]:add(nested(row,*path))
    add(preview.get("description"))
    add(document.get("description"))
    level=nested(preview,"level","value")
    return {"item_id":item_id,"name":name,"lines":lines,
            "preview_ilevel":level if type(level) is int and level>=0 else None}

def collect_item_preview(item_id,credentials,cache,*,token_loader=None,reader=None):
    from v332_blizzard_ko_item_labels import url_for
    url=url_for(item_id)
    base={"schema":DETAIL_SCHEMA,"item_id":item_id,"display_only":True,
          "native_calls":0,"network_calls_now":0}
    if item_id in cache:return {**base,"status":"COMPLETE","preview":cache[item_id]}
    expected=("BLIZZARD_CLIENT_ID","BLIZZARD_CLIENT_SECRET")
    if not isinstance(credentials,dict) or not all(
            type(credentials.get(k)) is str and credentials[k] for k in expected):
        return {**base,"status":"CREDENTIALS_NOT_CONFIGURED"}
    acquire=token_loader or (lambda cid,secret:blizzard.oauth_token(
        blizzard.BLIZZARD_TOKEN_URL,cid,secret))
    fetch=reader or blizzard.request_json
    calls=1
    try:
        token=acquire(credentials[expected[0]],credentials[expected[1]])
        need(type(token) is str and bool(token),"DETAIL_OAUTH_TOKEN_MISSING")
        calls+=1
        result=verified_item_preview(item_id,fetch(url,headers={"Authorization":"Bearer "+token}))
    except Exception:
        return {**base,"status":"DETAIL_PROVIDER_UNAVAILABLE","network_calls_now":calls}
    if len(cache)<MAX_VISIBLE_ITEMS:cache[item_id]=result
    return {**base,"status":"COMPLETE","preview":result,"network_calls_now":calls}
