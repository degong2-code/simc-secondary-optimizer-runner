"""Research-only exact WCL talent histogram and pinned SimC ID namespace join.

No exported names/report codes, no talent generation, no selection thresholds,
no claim that WCL's default partition is the exact current client build.
"""
from __future__ import annotations
import collections
import re
import urllib.request
from v229_simc_only_source_seed import git_blob

PIN="8a1213ee4484879044d5f045170de770d44aef7c"
BUILD="12.1.7.71401"
TRAIT_BLOB="acbfd685bc82b0ac79079de9b778ed4cbbec0b37"
TRAIT_BYTES=686572
URL="https://raw.githubusercontent.com/simulationcraft/simc/"+PIN+"/engine/dbc/generated/trait_data.inc"

def load_traits(*,opener=urllib.request.urlopen):
    req=urllib.request.Request(URL,headers={"User-Agent":"SSfindout-AddonB-TraitResearch/1.0"})
    with opener(req,timeout=25) as res:
        if res.status!=200 or res.geturl()!=URL:
            raise ValueError("TRAIT_SOURCE_ENDPOINT_INVALID")
        raw=res.read(TRAIT_BYTES+1)
    if len(raw)!=TRAIT_BYTES or git_blob(raw)!=TRAIT_BLOB:
        raise ValueError("TRAIT_SOURCE_SHA_MISMATCH")
    return parse_traits(raw)

def parse_traits(raw):
    lines=raw.decode("utf8").splitlines()
    if lines[0]!="// Player trait definitions, wow build "+BUILD:
        raise ValueError("TRAIT_SOURCE_BUILD_MISMATCH")
    m=re.fullmatch(r"static constexpr std::array<trait_data_t, (\d+)> __trait_data_data \{ \{",lines[1])
    if not m:
        raise ValueError("TRAIT_ARRAY_HEADER_INVALID")
    count=int(m.group(1))
    if not 0<count<=10000:
        raise ValueError("TRAIT_ARRAY_SIZE_INVALID")
    pattern=re.compile(r"^\s*\{\s*"+r"\s*,\s*".join([r"(-?\d+)"]*13)+r'\s*,\s*"')
    rows=[]
    for line in lines[2:2+count]:
        m=pattern.match(line)
        if m is None:
            raise ValueError("TRAIT_ROW_INVALID")
        values=list(map(int,m.groups()))
        # Field order taken from the exact pinned engine/dbc/trait_data.hpp.
        tree,cls,entry,node,max_rank,_,definition,spell,*_=values
        rows.append({"tree":tree,"class":cls,"entry":entry,"node":node,
                     "max_rank":max_rank,"definition":definition,"spell":spell})
    if len(rows)!=count:
        raise ValueError("TRAIT_ROW_COUNT_INVALID")
    return rows

def summarize(rankings,*,traits=None):
    if type(rankings) is not dict or type(rankings.get("rankings")) is not list:
        raise ValueError("WCL_RANKINGS_ROWS_INVALID")
    rows=rankings["rankings"]
    if len(rows)>500:
        raise ValueError("WCL_RANKINGS_PAGE_LIMIT")
    by_identity=collections.defaultdict(set)
    missing=collections.Counter()
    point_counts=collections.Counter()
    characters=set()
    for row in rows:
        try:
            if type(row) is not dict:
                raise ValueError("ROW_TYPE")
            if str(row.get("class","")).casefold()!="mage" or str(row.get("spec","")).casefold()!="fire":
                raise ValueError("CLASS_SPEC_MISMATCH")
            report=row["report"]
            server=row["server"]
            code=report["code"];fight=report["fightID"];name=row["name"];realm=server["id"]
            if (not isinstance(code,str) or not code or type(fight) is not int or fight<=0
                or not isinstance(name,str) or not name or type(realm) is not int or realm<=0):
                raise ValueError("IDENTITY_MISSING")
            talent=row["talents"]
            if not isinstance(talent,list) or not 0<len(talent)<=256:
                raise ValueError("TALENT_LIST_MISSING")
            ids={}
            for item in talent:
                tid=item["talentID"];points=item["points"]
                if type(tid) is not int or tid<=0 or type(points) is not int or not 0<=points<=100:
                    raise ValueError("TALENT_ROW_INVALID")
                if tid in ids:
                    raise ValueError("TALENT_ID_REPEATED")
                ids[tid]=points
            signature=tuple(sorted(ids.items()))
            if not any(v>0 for v in ids.values()):
                raise ValueError("NO_POSITIVE_TALENT_POINTS")
            by_identity[(code,fight,realm,name.casefold())].add(signature)
            characters.add((realm,name.casefold()))
        except (ValueError,KeyError,TypeError,AttributeError) as exc:
            code=str(exc)
            missing[code if code in {"ROW_TYPE","CLASS_SPEC_MISMATCH","IDENTITY_MISSING",
                "TALENT_LIST_MISSING","TALENT_ROW_INVALID","TALENT_ID_REPEATED",
                "NO_POSITIVE_TALENT_POINTS"} else "REQUIRED_FIELD_MISSING"]+=1
    groups=collections.Counter()
    conflicts=0
    for signatures in by_identity.values():
        if len(signatures)!=1:
            conflicts+=1
            continue
        signature=next(iter(signatures))
        groups[signature]+=1
        point_counts.update(p for _,p in signature)
    total=sum(groups.values())
    # Counts refer to a ranking-page proxy identity, not certified actor IDs.
    result={"rows":len(rows),"provider_count":rankings.get("count") if type(rankings.get("count")) is int else None,
        "provider_has_more_pages":rankings.get("hasMorePages") if type(rankings.get("hasMorePages")) is bool else None,
        "provider_page":rankings.get("page") if type(rankings.get("page")) is int else None,
        "identity_kind":"REPORT_FIGHT_SERVER_CHARACTER_NAME_PROXY_NOT_ACTOR_ID",
        "valid_unique_rank_observations":total,"distinct_character_proxies":len(characters),
        "conflicting_proxy_identities":conflicts,"rejected_rows":dict(missing),
        "exact_raw_build_count":len(groups),"point_histogram":dict(point_counts),
        "exact_raw_builds":[{"talent_pairs":list(sig),"count":count,
            "percent_of_valid_sample":100*count/total}
            for sig,count in sorted(groups.items(),key=lambda p:(-p[1],p[0]))],
        "representative_selection_performed":False,"population_usage_estimated":False}
    if traits is not None:
        positive=collections.defaultdict(set)
        for sig in groups:
            for tid,rank in sig:
                if rank>0:positive[tid].add(rank)
        maps={}
        for namespace in ("entry","node","definition","spell"):
            index=collections.defaultdict(list)
            for trait in traits:
                index[trait[namespace]].append(trait)
            unique=ambiguous=unmatched=rank_conflicts=0
            class_ids=collections.Counter()
            for tid,ranks in positive.items():
                matches=index.get(tid,[])
                if not matches:unmatched+=1
                elif len(matches)>1:ambiguous+=1
                else:
                    unique+=1
                    class_ids[matches[0]["class"]]+=1
                    if max(ranks)>matches[0]["max_rank"]:rank_conflicts+=1
            maps[namespace]={"unique":unique,"ambiguous":ambiguous,"unmatched":unmatched,
                "unique_rank_conflicts":rank_conflicts,"matched_class_ids":dict(class_ids)}
        result["simc_namespace_observation"]={"source_sha":PIN,"source_build":BUILD,
            "source_git_blob":TRAIT_BLOB,"source_bytes":TRAIT_BYTES,"source_rows":len(traits),
            "distinct_positive_wcl_ids":len(positive),"namespaces":maps,
            "exact_wcl_client_build_verified":False,"talent_export_verified":False}
    return result
