"""Anonymous one-page WCL observation aggregation; no credentials or I/O."""
import collections,re

def normalize(value):
    return re.sub(r"[^a-z0-9]","",value.casefold()) if isinstance(value,str) else ""

def summarize(rankings,*,class_name,spec_name):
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
            if normalize(row.get("class"))!=normalize(class_name) or normalize(row.get("spec"))!=normalize(spec_name):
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
            signature=tuple(sorted((e,r) for e,r in ids.items() if r>0))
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
    return result
