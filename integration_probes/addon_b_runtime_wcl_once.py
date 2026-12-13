"""Actual one-page provider + runtime aggregation; retained explicit QA scope.
No installed season UI or binary validation implied, no DPS/compile.
"""
import argparse,json,os,pathlib
from ssfindout_addon_b_wcl import Collect,fetch_sample,compile_sample
from ssfindout_talent_conversion import source_metadata,git_blob,digest,need
from addon_b_rebind_observed_once import NEW,NEW_BUILD,NEW_BLOB
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--trait",type=pathlib.Path,required=True)
    p.add_argument("--out",type=pathlib.Path,required=True)
    p.add_argument("--difficulty",type=int,choices=(4,5),default=5,
                   help="Explicit research scope; default preserves historical Mythic replay.")
    # Explicit research scopes only; Sszorak (single target) contrasted with Twin Fangs.
    # WCL zone 53: https://www.warcraftlogs.com/zone/statistics/53?boss=3420&sample=1
    # Heroic context: https://www.method.gg/guides/the-venomous-abyss/sszorak-heroic
    p.add_argument("--encounter",type=int,choices=(3421,3420),default=3421)
    a=p.parse_args()
    if a.encounter==3420 and a.difficulty!=4:
        p.error("Sszorak contrast is Heroic only")
    enc=dict(id=a.encounter,name={3421:"The Twin Fangs",3420:"Sszorak"}[a.encounter])
    a.out.mkdir(parents=True,exist_ok=False)
    raw=a.trait.read_bytes();need(git_blob(raw)==NEW_BLOB,"EXACT_RETAINED_TRAIT_REQUIRED")
    idx=source_metadata(raw,build=NEW_BUILD,trait_blob=NEW_BLOB,class_id=8)
    req=Collect(character_class="mage",spec="fire",game_build=NEW_BUILD,
        manifest_sha256="0"*64,target_ilevel=334,encounter_id=enc["id"],difficulty=a.difficulty)
    summary,proof=fetch_sample(req,enc,os.environ["WCL_CLIENT_ID"],os.environ["WCL_CLIENT_SECRET"])
    doc,diag=compile_sample(summary,proof,req,enc,NEW,idx)
    raw=(json.dumps(doc,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    (a.out/"evidence.json").write_bytes(raw)
    receipt=dict(status="PASS_ACTUAL_WCL_RUNTIME_AGGREGATION",scope="EXPLICIT_RETAINED_FIRE_ENCOUNTER_ONLY",
                 installed_scope_path_tested=False,difficulty=req.difficulty,
                 encounter_id=enc["id"],encounter_name=enc["name"],page=doc["source"]["page"],
                 partition=doc["source"]["partition"],observed_at=doc["source"]["observed_at"],
                 has_more_pages=doc["source"]["has_more_pages"],mapped_game_build=NEW_BUILD,
                 evidence_sha256=digest(raw),builds=len(doc["builds"]),
                 observations=doc["observations"],proposals=doc["proposals"],**diag)
    (a.out/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n",encoding="utf8")
    print("B_WCL_RUNTIME",json.dumps(receipt,sort_keys=True),flush=True)
if __name__=="__main__":main()
