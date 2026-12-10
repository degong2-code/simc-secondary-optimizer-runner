"""P0-E bounded comparison on pinned PUBLIC SimC representative profile.

Five cumulative cases (four isolated transitions), one exact CLI, fixed 320
iterations per case. No user archive, season rebuild, DPS correction, custom
APL, solver change or independent effect certification. Diagnostic IDs below
are public QA fixture inputs, never production admission rules.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"runner"))
import v046_static_item_cache as cache
import v055_simc_item_selection as items
import v063_numeric_injection as numeric
import v091_weapon_oil_external_adapter as oil
import v092_approved_inclusive_CHMV_policy as total
import v193_simc_local_updater as updater
import v271_user_socket_gem_layout as sockets
import v706_selectable_bonus_effect_candidates as review

REV="04e8e41dba7876cf9853224bf74fb7f7c60a8cab"
BUILD="12.1.7.71319"
PUBLIC_PROFILE_BLOB="8e07f58dd4f2e1f5920fedb6ecf15182d8df4d4e"
RAW_SHA={
    "ItemXBonusTree":"d512ffbf0929267e0a69a9e70862f168aa8d5e20d3fef7d8ed7ab434f9a21d11",
    "ItemBonusTreeNode":"b6629269f737ec2778c9b24efaaab593fe730d10a35852eb1490f18441572fe1",
    "ItemBonusListGroupEntry":"f07be2bfe219aa9ebd0d2fcfffe716678d951cc8b7b9fd01d7bed5a3cb5ec31c",
    "ItemBonus":"2717beab7b1d2754d09dba0a459684511439f79587926f4b5204dde372a5a22b"}
ITEM=268265
EFFECT=13987
SOCKET=13668
TRINKETS={"trinket1":270164,"trinket2":270169}
STATS=numeric.STATS
N=320
# Public prior exact same-revision Fire probe observed the +165 flask
# component. This is a controlled QA rating vector, NOT an installed G/J/F
# receipt or a user's target. Oil is off throughout this fixture.
F={s:(165 if s=="versatility_rating" else 0) for s in STATS}
BASE={s:700+F[s] for s in STATS}
ZERO=dict.fromkeys(STATS,0)

def need(ok,code):
    if not ok:raise ValueError(code)

def load_source(root):
    root=pathlib.Path(root)
    receipt=json.loads((root/"EXACT_BONUS_SOURCE.json").read_text(encoding="utf8"))
    need(receipt["game_build"]==BUILD and receipt["status"]=="EXACT_SOURCE_PROJECTION_OBSERVED",
         "P0_E_SOURCE_RECEIPT_SCOPE")
    paths={}
    for table,sha in RAW_SHA.items():
        path=root/"source"/("raw_"+table+".csv")
        need(path.is_file() and not path.is_symlink() and
             path.stat().st_size<=review.MAX_BYTES[table],"P0_E_SOURCE_FILE")
        with path.open("rb") as stream:actual=hashlib.file_digest(stream,"sha256").hexdigest()
        need(actual==sha==receipt["raw"][table]["sha256"] and
             path.stat().st_size==receipt["raw"][table]["bytes"],"P0_E_SOURCE_SHA_DRIFT:"+table)
        paths[table]=path
    projected=review.discover({ITEM},paths)
    need(projected==receipt["projection"],"P0_E_RETAINED_PROJECTION_DRIFT")
    return source_proofs(projected)

def source_proofs(projected):
    effect=next(r for r in projected["context_free_effect_bonus_candidates"]
                if r["item_id"]==ITEM)
    need(effect["bonus_ids"]==[EFFECT] and effect["variant_source_conditions_resolved"] is True,
         "P0_E_EFFECT_ROOT_DRIFT")
    socket=projected["socket_bonus_source_only"]
    owner=next(r for r in socket["items"] if r["item_id"]==ITEM)
    row=next(r for r in socket["bonus_lists"] if r["bonus_id"]==SOCKET)
    need(SOCKET in owner["candidate_bonus_list_ids"] and row["source_bonus_ids"]==[SOCKET]
         and 6 in row["bonus_types"] and set(row["bonus_types"])<={6,26}
         and all(r["source_bonus_id"]==SOCKET and str(r["Type"])=="6"
                 for r in row["socket_rows"])
         and sum(int(r["Value_0"]) for r in row["socket_rows"])==1,
         "P0_E_SOCKET_SOURCE_DRIFT")
    return {"effect":effect,"socket":row}

def rows_and_settings(public):
    rows={};settings=[]
    for line in public.splitlines():
        if not line or line.startswith("#") or line.startswith("actions"):continue
        slot,sep,value=line.partition("=")
        if slot in items.SLOTS:
            _,opts=cache.parse_encoded(value)
            iid,ilvl=int(opts.pop("id")),int(opts.pop("ilevel"))
            opts.pop("source",None)
            need(slot not in rows,"P0_E_DUPLICATE_SLOT")
            rows[slot]={"slot":slot,"item_id":iid,"ilevel":ilvl,"options":opts}
        elif slot=="temporary_enchant":
            continue
        elif slot=="augmentation":
            settings.append("augmentation=disabled")
        else:
            need(not slot.startswith("gear_") and slot not in
                 {"json2","iterations","threads","seed","target_error","max_time",
                  "fixed_time","vary_combat_length","fight_style","desired_targets",
                  "default_actions","item_db_source","optimal_raid"},"P0_E_SOURCE_OVERRIDE_DRIFT")
            settings.append(line)
    need(set(rows)==items.SLOTS,"P0_E_PUBLIC_PHYSICAL_SCOPE")
    neck=rows["neck"]
    need(neck["item_id"]==ITEM and
         {str(EFFECT),str(SOCKET)}<=set(neck["options"]["bonus_id"].split("/")) and
         len(neck["options"]["gem_id"].split("/"))==2,"P0_E_PUBLIC_NECK_WITNESS_DRIFT")
    # Actual public fixture is fixed at explicit 334 for the three incident
    # items. Other representative gear remains official source, not the PC.
    for slot,iid in TRINKETS.items():
        rows[slot]={"slot":slot,"item_id":iid,"ilevel":334,"options":{}}
    rows["neck"]={**neck,"ilevel":334,"options":{
        "bonus_id":str(SOCKET),"gem_id":neck["options"]["gem_id"]}}
    settings.extend(["default_actions=1","item_db_source=local","fight_style=Patchwerk",
        "desired_targets=1","max_time=300","fixed_time=1","vary_combat_length=0",
        "optimal_raid=1","iterations="+str(N),"threads=2","seed=1","target_error=0"])
    settings.extend("gear_"+s+"=700" for s in STATS)
    settings.append("json2=__P0_E_JSON2__")
    return rows,settings

def profile(rows,settings,*,resolve):
    return "\n".join(settings+[items.equipment_line(s,r["item_id"],r["ilevel"],
        r["options"],resolve_name=resolve) for s,r in rows.items()])+"\n"

def set_assignment(text,key,value):
    lines=text.splitlines()
    need(sum(x.startswith(key+"=") for x in lines)==1,"P0_E_ASSIGNMENT_DRIFT:"+key)
    return "\n".join(key+"="+str(value) if x.startswith(key+"=") else x for x in lines)+"\n"

def differences(a,b):
    aa=a.splitlines();bb=b.splitlines()
    need(len(aa)==len(bb),"P0_E_LINE_COUNT_DRIFT")
    return [(x,y) for x,y in zip(aa,bb) if x!=y]

def name_pair(rows,settings):
    old=profile(rows,settings,resolve=False)
    new=profile(rows,settings,resolve=True)
    dif=differences(old,new)
    need(len(dif)==len(rows) and all(
        a.partition("=")[0]==b.partition("=")[0] and
        a.partition(",")[2]==b.partition(",")[2] and
        a.partition("=")[2].startswith("selected_") and
        b.partition("=")[2].startswith(",id=") for a,b in dif),"P0_E_NAME_ONLY_DRIFT")
    return old,new

def observed_trinkets(native_bytes,reference):
    records=cache.native_records(native_bytes,selected_slots=set(TRINKETS),expected_revision=REV)
    need({r["observed_slot"] for r in records}==set(TRINKETS),"P0_E_TRINKET_SLOT_DRIFT")
    rows=[]
    for r in records:
        s=r["observed_slot"];i=r["identity"]
        need(i["item_id"]==TRINKETS[s] and i["ilevel"]==334 and i["options"]=={},
             "P0_E_TRINKET_PHYSICAL_VARIANT_DRIFT")
        rows.append({"slot":s,"item_id":i["item_id"],"native_static_if_reported":r["static"]["secondary"]})
    return oil.external_trinket_accounting({"static_budget":{"selected_trinkets":rows}},reference)

def external_case(reference,external,binary_sha):
    # Direct QA of the actual v092 bridge with the v063 renderer's explicit
    # test vector. Not a v090 installed budget preparation or optimizer run.
    rendered=numeric.render_static_chmv_candidate(reference,BASE,F,"p0-e-output.json",N)
    request={**rendered,"status":"PROPOSED_STATIC_C_NO_NATIVE",
        "rating_semantics":"STATIC_CHMV_C_V1","official_total":sum(BASE.values()),
        "target":BASE,"static_flask_F_vector":F,
        "profile_stable_sha256":rendered["stable_profile_sha256"],
        "case_key":"a"*64,"simc_binary_sha256":binary_sha,"native_revision":REV,
        "iterations":N}
    corrected=total.adjust_native_request(request,total.calculate(sum(BASE.values()),ZERO),
        BASE,external_trinkets=external)
    corrected_text=set_assignment(corrected["input"],"json2","__P0_E_JSON2__")
    dif=differences(reference,corrected_text)
    need(all(a.startswith("gear_") and a.partition("=")[0]==b.partition("=")[0]
             for a,b in dif),"P0_E_EXTERNAL_ONLY_DRIFT")
    need(corrected["target"]==BASE and corrected["official_total"]==sum(BASE.values()),
         "P0_E_POLICY_T_DRIFT")
    return corrected_text,corrected["native_static_target_including_known_trinkets"]

def effect_case(reference,proofs):
    # Exact same slot, gem_id and ilvl. Apply two independently sourced
    # options using production v271, not arbitrary list concatenation.
    need(proofs["effect"]["item_id"]==ITEM and proofs["socket"]["bonus_id"]==SOCKET,
         "P0_E_COMPOSITION_PROOF_SCOPE")
    line=next(x for x in reference.splitlines() if x.startswith("neck="))
    _,opts=cache.parse_encoded(line.partition("=")[2])
    iid,ilvl=int(opts.pop("id")),int(opts.pop("ilevel"));opts.pop("source",None)
    need(iid==ITEM and ilvl==334 and opts["bonus_id"]==str(SOCKET),"P0_E_NECK_INPUT_DRIFT")
    row={"slot":"neck","item_id":iid,"ilevel":ilvl,"options":{**opts,"bonus_id":str(EFFECT)}}
    rows={"neck":row}
    plan={"socket_counts":{"neck":2},sockets.SOCKET_BONUS_FIELD:{
        "neck":{"item_id":iid,"bonus_id":SOCKET,"added_socket_count":1}}}
    effects={"neck":{"item_id":iid,"ilevel":ilvl,"bonus_id":EFFECT}}
    sockets.apply_source_socket_bonuses(rows,plan,need,effect_bonus_by_slot=effects)
    sockets.apply_source_socket_bonuses(rows,plan,need,verify_only=True,effect_bonus_by_slot=effects)
    new=items.equipment_line("neck",iid,ilvl,row["options"],resolve_name=True)
    result=set_assignment(reference,"neck",new.partition("=")[2])
    need(differences(reference,result)==[(line,new)] and
         row["options"]["gem_id"]==opts["gem_id"],"P0_E_EFFECT_ONLY_DRIFT")
    return result

def run(simc,public_raw,proofs,out):
    actual=hashlib.sha1(b"blob "+str(len(public_raw)).encode()+b"\0"+public_raw).hexdigest()
    need(actual==PUBLIC_PROFILE_BLOB,"P0_E_PUBLIC_PROFILE_BLOB_DRIFT")
    rows,settings=rows_and_settings(public_raw.decode("utf8"))
    alias,resolved=name_pair(rows,settings)
    simc=pathlib.Path(simc).resolve()
    updater.probe_cli(simc,expected_build=BUILD)
    binary_sha=updater.sha256(simc)
    out=pathlib.Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    doc={"schema":"p0_e_public_matched_factors_v1","status":"STARTED",
        "source_revision":REV,"game_build":BUILD,"binary_sha256":binary_sha,
        "public_source_blob":actual,"scope":"PUBLIC_QA_NOT_USER_PC_OR_FULL_OPTIMIZER",
        "iterations":N,"seed":1,"threads":2,"policy_test_T":sum(BASE.values()),
        "F_test_vector":F,"O_test_vector":ZERO,"native_attempts":0,
        "raw_source_sha256":RAW_SHA,"cases":{},"comparisons":[]}
    def save():
        (out/"receipt.json").write_text(json.dumps(doc,indent=2,sort_keys=True)+"\n",encoding="utf8")
        print("P0_E_FACTOR_RECEIPT",json.dumps(doc,sort_keys=True),flush=True)
    def one(name,text):
        d=out/name;d.mkdir(exist_ok=False)
        text=set_assignment(text,"json2",str(d/"result.json").replace("\\","/"))
        part=numeric.input_parts(text)
        raw=text.encode("utf8");(d/"input.simc").write_bytes(raw)
        doc["native_attempts"]+=1;doc["last_attempt"]=name;save()
        with (d/"simc.log").open("wb") as stream:
            p=subprocess.run([str(simc),str(d/"input.simc")],cwd=simc.parent,
                stdout=stream,stderr=subprocess.STDOUT,timeout=150)
        need(p.returncode==0,"P0_E_NATIVE_EXIT:"+name+":"+str(p.returncode))
        data=(d/"result.json").read_bytes()
        report=json.loads(data)
        log=(d/"simc.log").read_text(encoding="utf8",errors="replace")
        need(numeric.same_simc_commit_revision(report.get("git_revision"),REV) and
             (BUILD in json.dumps({k:v for k,v in report.items() if k!="sim"}) or BUILD in log),
             "P0_E_NATIVE_REVISION_BUILD_DRIFT")
        observed=numeric.from_native(text,report)
        player=report["sim"]["players"][0]
        cd=player["collected_data"];dps=cd["dps"]
        native= numeric.validate_static_native(report,{
            "raw_gear_override":part["gear_override"],"flask_component_in_T":F,
            "expected_static_rating":{s:part["gear_override"][s]+F[s] for s in STATS}},REV)
        wanted=("hex_lords_dooming_idol","venomcursed_ascendance","hex_lords_doom")
        def matches(group):
            value=player.get(group,[])
            if not isinstance(value,list):return []
            return [r for r in value if isinstance(r,dict) and
                    str(r.get("name","")) in wanted]
        gear=player.get("gear",{})
        need(set(rows)<=set(gear),"P0_E_NATIVE_GEAR_SCOPE")
        doc["cases"][name]={
            "dps_mean":native["dps_mean"],"dps_sem":native["dps_sem"],
            "samples":native["dps_samples"],"observed_buffed_rating":observed["final_native"],
            "raw_gear":part["gear_override"],"observed_offset":observed["offset"],
            "stable_profile_sha256":part["stable_sha256"],
            "input_sha256":hashlib.sha256(raw).hexdigest(),
            "json2_sha256":hashlib.sha256(data).hexdigest(),
            "fight_length":cd.get("fight_length"),
            "relevant_actions":matches("stats"),"relevant_buffs":matches("buffs"),
            "gear":{s:gear[s].get("encoded_item") for s in ("neck",*TRINKETS)},
            "name_warning_lines":[s for s in log.splitlines()
                if "name" in s.lower() and ("match" in s.lower() or "inconsisten" in s.lower())][:24]}
        save()
        return data
    try:
        one("00_legacy_alias",alias)
        resolved_data=one("01_canonical_names",resolved)
        external=observed_trinkets(resolved_data,resolved)
        need(external is not None and not external["unknown_slots"],"P0_E_TRINKET_EVIDENCE_MISSING")
        doc["external_trinkets"]=external
        corrected,target=external_case(resolved,external,binary_sha)
        doc["native_static_target_including_known_R"]=target
        if corrected!=resolved:
            one("02_preserve_R",corrected)
        else:
            doc["R_case_skipped"]="NO_NONZERO_CLASSIFIED_R_OBSERVED"
        combined=effect_case(corrected,proofs)
        one("03_effect_with_socket",combined)
        varied=set_assignment(combined,"vary_combat_length","0.2")
        need(len(differences(combined,varied))==1,"P0_E_COMBAT_ONLY_DRIFT")
        one("04_vary20",varied)
        for first,second in zip(doc["cases"],list(doc["cases"])[1:]):
            a,b=doc["cases"][first],doc["cases"][second]
            doc["comparisons"].append({"first":first,"second":second,
                **numeric.compare_pair([a,b]),
                "shared_seed_covariance_unobserved":True,
                "approx95_not_paired_confidence_interval":True})
        # Report actual input/output; not an effect-activation gate. Do not
        # declare the user's observed DPS gap explained by these public runs.
        doc["status"]="PASS_REAL_MATCHED_FACTOR_RUNS"
        save()
    except Exception as exc:
        doc["status"]="BLOCKED";doc["reason"]=str(exc)[:500];save();raise

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source-root",required=True)
    p.add_argument("--check-source-only",action="store_true")
    p.add_argument("--simc")
    p.add_argument("--source-profile",type=pathlib.Path)
    p.add_argument("--out")
    a=p.parse_args()
    proofs=load_source(a.source_root)
    if a.check_source_only:
        print("P0_E_EXACT_RAW_REUSED",json.dumps(proofs,sort_keys=True),flush=True)
    else:
        need(a.simc and a.source_profile and a.out,"P0_E_RUN_ARGUMENTS")
        run(a.simc,a.source_profile.read_bytes(),proofs,a.out)
