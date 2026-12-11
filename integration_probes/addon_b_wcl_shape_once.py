"""One-page authenticated WCL research, not a product client or candidate selector.

Reuse the existing v155 OAuth/HTTP limits. Only sanitized aggregate JSON
shape, source hashes and (explicit analysis mode only) anonymous talent-ID
histograms leave the runner. No names, report codes, credentials, raw
rankings or claimed current-build coverage.
"""
from __future__ import annotations

import collections
import datetime
import hashlib
import json
import os
import pathlib
import sys

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"runner"))
import v155_season_api_probe as source

# Explicit research case, NOT default production season/raid/spec.
SCOPE={"encounter":3421,"difficulty":5,"className":"Mage","specName":"Fire","page":1}
QUERY="""query AddonBShape($encounter:Int!,$difficulty:Int!,$className:String!,
$specName:String!,$page:Int!) {
 worldData { encounter(id:$encounter) {
   id name
   characterRankings(difficulty:$difficulty,className:$className,
     specName:$specName,page:$page,metric:dps,includeCombatantInfo:true)
 } }
}"""
# Avoid user-generated strings/keys in output; only known schema-style keys
# from objects. No arbitrary dict keys, report/character values or snippets.
KNOWN={"rankings","data","entries","rows","rank","total","totalRanks","page",
       "count","hasMorePages","lastPage","partition","difficulty","duration",
       "startTime","report","reportCode","code","fightID","fightId","actorID",
       "sourceID","id","spec","class","className","specName","name","server",
       "region","guild","character","characterID","combatantInfo","talents",
       "talentTree","talentCode","talentExport","talentLoadout","talentHash",
       "heroTalents","heroTalent","heroTalentTree","nodeID","nodeId","entryID",
       "entryId","rank","spellID","spellId","ranks","points","gear","items",
       "itemLevel","amount","patch","bracket","startTime","endTime","timestamp",
       "faction","key","value","type","guid","guidID","rating","score","metric",
       "talentID","talentId","choice","choiceID","selected","talentString"}
def shape(value):
    counts=collections.Counter()
    truncated=False
    visited=0
    def visit(x,p,d):
        nonlocal truncated,visited
        if visited>=120000 or d>12:
            truncated=True
            return
        visited+=1
        kind=type(x).__name__
        counts[(p,kind)]+=1
        if isinstance(x,dict):
            for k,v in x.items():
                visit(v,p+"."+k if k in KNOWN else p+".<other>",d+1)
        elif isinstance(x,list):
            for v in x:visit(v,p+"[]",d+1)
    visit(value,"rankings",0)
    return {"paths":[{"path":p,"type":k,"count":n}
                     for (p,k),n in sorted(counts.items())],
            "truncated":truncated,"visited":visited}

def run(client_id,secret,*,transport=source.urlopen,analyzer=None):
    source.need(bool(client_id) and bool(secret),"WCL_CREDENTIAL_PAIR_NOT_CONFIGURED")
    token=source.oauth_token(source.WCL_BASE+"/oauth/token",client_id,secret,transport=transport)
    payload=json.dumps({"query":QUERY,"variables":SCOPE},separators=(",",":")).encode()
    proof={}
    doc=source.request_json(source.WCL_BASE+"/api/v2/client",method="POST",
        data=payload,headers={"Authorization":"Bearer "+token,
        "Content-Type":"application/json"},transport=transport,source_proof=proof)
    source.need(not doc.get("errors"),"WCL_GRAPHQL_ERRORS")
    world=doc.get("data",{}).get("worldData",{})
    encounter=world.get("encounter") if isinstance(world,dict) else None
    source.need(type(encounter) is dict and encounter.get("id")==SCOPE["encounter"]
                and encounter.get("name")=="The Twin Fangs","WCL_ENCOUNTER_SCOPE_UNVERIFIED")
    rankings=encounter.get("characterRankings")
    source.need(type(rankings) in (dict,list),"WCL_RANKINGS_JSON_INVALID")
    result={"schema":"addon_b_wcl_shape_research_v1",
        "status":"AUTHENTICATED_RESPONSE_SHAPE_OBSERVED",
        "scope":dict(SCOPE,encounter_name=encounter["name"],
                     partition="provider_default_not_verified"),
        "observed_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "request_body_sha256":hashlib.sha256(payload).hexdigest(),**proof,
        "query_count":1,"shape":shape(rankings),
        "ranking_sample_only":True,"current_game_build_verified":False,
        "talent_export_verified":False,"representative_candidates_verified":False,
        "native_dps_calls":0}
    if analyzer is not None:result["talent_sample"]=analyzer(rankings)
    return result

def main():
    try:
        analyzer=None
        if sys.argv[1:]==["--talent-analysis"]:
            import addon_b_talent_sample_analysis as analysis
            def analyzer(rankings):
                # Keep useful anonymized WCL observations even if a pinned
                # SimC trait-source read is unavailable. Never retry WCL here.
                try:
                    traits=analysis.load_traits()
                except (OSError,ValueError,TypeError,KeyError,IndexError):
                    sample=analysis.summarize(rankings)
                    sample["simc_namespace_status"]="TRAIT_SOURCE_UNVERIFIED"
                    return sample
                return analysis.summarize(rankings,traits=traits)
        elif sys.argv[1:]:
            raise ValueError("UNSUPPORTED_RESEARCH_ARGUMENT")
        result=run(os.environ.get("WCL_CLIENT_ID"),os.environ.get("WCL_CLIENT_SECRET"),
                   analyzer=analyzer)
    except (source.ProbeBlocked,ValueError,TypeError,KeyError,AttributeError,OSError) as exc:
        # Never print remote bodies, exception details or credentials.
        allowed={"WCL_CREDENTIAL_PAIR_NOT_CONFIGURED","WCL_GRAPHQL_ERRORS",
            "WCL_ENCOUNTER_SCOPE_UNVERIFIED","WCL_RANKINGS_JSON_INVALID",
            "RESPONSE_TOO_LARGE","NETWORK_UNAVAILABLE","OAUTH_TOKEN_NOT_RETURNED"}
        code=str(exc)
        result={"schema":"addon_b_wcl_shape_research_v1","status":"BLOCKED",
                "reason":code if code in allowed or
                    code in {"HTTP_401","HTTP_403","HTTP_429"} else "SOURCE_REQUEST_FAILED",
                "scope":SCOPE,"native_dps_calls":0,
                "representative_candidates_verified":False}
    out=pathlib.Path("out/addon-b-wcl-shape.json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("ADDON_B_WCL_SHAPE",result["status"],result.get("reason",""),flush=True)
    if result["status"]!="AUTHENTICATED_RESPONSE_SHAPE_OBSERVED":sys.exit(2)
if __name__=="__main__":main()
