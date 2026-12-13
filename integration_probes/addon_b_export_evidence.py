"""Project the exact anonymous sample + analysis into a compact B input file.
Historical source assertions remain unverified; no WCL/Native or player data.
"""
import argparse,hashlib,json,pathlib
from ssfindout_addon_b_evidence import validate
from ssfindout_talent_conversion import need
def export(sample_raw,analysis_raw):
    s=json.loads(sample_raw);r=json.loads(analysis_raw)
    sha=lambda b:hashlib.sha256(b).hexdigest()
    need(r["sample_json_sha256"]==sha(sample_raw) and r["scope"]==s["scope"],"SAMPLE_ANALYSIS_BINDING")
    # This exporter is for the retained Fire sample schema. Future exports
    # must use their exact spec/hero names, not silently copy these mappings.
    need(s["scope"]["className"]=="Mage" and s["scope"]["specName"]=="Fire","EXPORT_SCOPE_UNSUPPORTED")
    maps={k:{sid:g["signature_sha256"] for g in r["groups"][k] for sid in g["members"]}
          for k in ("spec","hero","joint")}
    orig=s["talent_sample"]["exact_raw_builds"]
    need(len(orig)==len(r["full_rows"])==r["full_builds"],"EXPORT_BUILD_COUNT")
    builds=[]
    for row,o in zip(r["full_rows"],orig,strict=True):
        need(row["raw_pairs"]==o["talent_pairs"] and row["count"]==o["count"],"EXPORT_RAW_BUILD_DRIFT")
        sid=row["id"]
        builds.append(dict(row=row["row"],count=row["count"],pairs=row["canonical_pairs"],
            hero_id=row["selected_hero"],hero_label={39:"Sunfury",41:"Frostfire"}[row["selected_hero"]],
            hold=row["hold"],spec_group=maps["spec"][sid],hero_group=maps["hero"][sid],joint_group=maps["joint"][sid]))
    scope=s["scope"];sample=s["talent_sample"]
    doc=dict(schema="addon_b_observed_evidence_v1",character_class="mage",spec="fire",
        mapped_game_build=r["game_build"],source_revision=r["source_sha"],
        source=dict(provider="Warcraft Logs",observed_at=s["observed_at_utc"],
            encounter_id=scope["encounter"],encounter_name=scope["encounter_name"],
            difficulty=scope["difficulty"],page=scope["page"],partition=scope["partition"],
            observation_unit=sample["identity_kind"],sample_sha256=sha(sample_raw),analysis_sha256=sha(analysis_raw),
            period=None,game_build_verified=False,has_more_pages=sample["provider_has_more_pages"]),
        observations=r["observations"],builds=builds,
        proposals={"joint_frequency":[c["row"] for c in r["joint_frequency_proposal"]["candidates"]],
                   "distinct_specialization":[c["row"] for c in r["distinct_specialization_proposal"]["candidates"]]})
    valid,groups=validate(doc)
    need(valid==doc,"EXPORT_NORMALIZATION_DRIFT")
    need(sample["valid_unique_rank_observations"]==doc["observations"],"EXPORT_COUNT_DRIFT")
    return doc
def main():
    ap=argparse.ArgumentParser()
    for name in ("sample","analysis","out"):ap.add_argument("--"+name,type=pathlib.Path,required=True)
    a=ap.parse_args();d=export(a.sample.read_bytes(),a.analysis.read_bytes())
    raw=(json.dumps(d,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_bytes(raw)
    print("ADDON_B_EVIDENCE_EXPORT",len(d["builds"]),d["observations"],len(raw),hashlib.sha256(raw).hexdigest())
if __name__=="__main__":main()
