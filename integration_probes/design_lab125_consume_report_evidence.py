"""Lab125 diagnostic-only consumption of six actual Lab124 Native reports.

No product cache writes/admission. The diagnostic request identity is NOT a
reconstruction of the real v064/v091 scheduler case key or v291 journal.
"""
import copy,hashlib,json,pathlib,sys,zipfile
import v063_numeric_injection as numeric
import v064_adaptive_evaluator_port as port
import v091_weapon_oil_external_adapter as oil

def sha(b): return hashlib.sha256(b).hexdigest()

root,source=map(pathlib.Path,sys.argv[1:])
receipt_raw=(root/"receipt.json").read_bytes()
assert sha(receipt_raw)=="0e15613a1848563bd720c1dfa4f3b6c63b32fb44493c600fc26e02e52c59fb43"
receipt=json.loads(receipt_raw)
assert receipt["status"]=="PASS_MATCHED_SIX_NATIVE_NOT_PRODUCTION_ADMISSION"
assert receipt["completed"]==6==len(receipt["cases"])
arc=source/"craft_change-baseline.zip"
assert sha(arc.read_bytes())=="9d593d58b6daac61c7b8d3859cfe7fa85e247dc3875df9baabb483dc88bd5152"
with zipfile.ZipFile(arc) as z:
    prefix="cases/case_00000/native/"
    origin=json.loads(z.read(prefix+"native_receipt.json"))
    original_input=z.read(prefix+"input.simc")
    original_json=z.read(prefix+"result.json")
assert sha(original_input)==origin["input_sha256"]==receipt["source_input_sha256"]
assert sha(original_json)==origin["native_json_sha256"]
assert origin["simc_seed"]==receipt["source_seed"]
assert origin["simc_binary_sha256"]==receipt["binary_sha256"]
assert origin["native_revision"]==receipt["revision"]
assert origin["status"]=="PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT"
assert "temporary_enchant=disabled" in original_input.decode().splitlines()
zero=dict.fromkeys(numeric.STATS,0)
assert origin["external_trinkets"]["known_vector"]==zero
group={}; accepted=0; rejected=0
for case in receipt["cases"]:
    n,mode=case["iterations"],case["mode"]
    folder=root/str(n)/mode
    inp=(folder/"input.simc").read_bytes()
    raw=(folder/"result.json").read_bytes()
    assert sha(inp)==case["input_sha256"] and sha(raw)==case["native_sha256"]
    assert len(raw)==case["json_bytes"]
    part=numeric.input_parts(inp.decode())
    assert part["gear_override"]==origin["raw_gear_override"]
    flags={"full":(1,1),"action_off":(1,0),"lean":(0,0)}[mode]
    lines=inp.decode().splitlines()
    for k,v in zip(("report_details","collect_action_sequence"),flags):
        assert [l for l in lines if l.startswith(k+"=")]==[k+"="+str(v)]
    assert "seed="+str(origin["simc_seed"]) in lines
    # Explicit diagnostic namespace, not a real product case key or cache.
    key=sha(("LAB125_DIAGNOSTIC_ONLY:"+case["input_sha256"]).encode())
    req={"schema":port.SCHEMA,"rating_semantics":"STATIC_CHMV_C_V1",
         "case_key":key,"target":origin["target"],"iterations":n,
         "input_sha256":case["input_sha256"],"simc_binary_sha256":receipt["binary_sha256"],
         "scenario_digest":sha(("LAB125_DIAGNOSTIC_SCENARIO:"+mode).encode()),
         "raw_gear_override":part["gear_override"],
         "static_flask_F_vector":origin["flask_F_component"],
         "native_revision":receipt["revision"],"external_trinkets":origin["external_trinkets"],
         "native_static_target_including_known_trinkets":origin["native_static_rating_including_known_trinkets"],
         "v091_expected_temporary_enchant":"disabled","v091_oil_hands":[],
         "v091_declaration_O":zero,"v092_base_B":sum(origin["target"].values()),
         "v092_final_T":sum(origin["target"].values())}
    actual,native=oil.ingest_native_bytes(req,raw)
    assert actual["dps_mean"]==case["dps"] and actual["dps_sem"]==case["sem"]
    assert actual["dps_samples"]==case["samples"] and actual["rating_actual"]==origin["rating_actual"]
    assert actual["static_rating_verified"]==origin["target"]
    assert native["sim"]["options"]["seed"]==origin["simc_seed"]
    assert native["sim"]["options"]["iterations"]==n
    assert native["sim"]["options"]["threads"]==1
    # Verify existing v064 receipt/raw identity consumer only in memory.
    replay=port.verify_disk_cache(req,{"native_revision":receipt["revision"]},actual,raw)
    assert replay["native_json_sha256"]==case["native_sha256"]
    try:
        port.verify_disk_cache(req,{"native_revision":receipt["revision"]},actual,raw+b" ")
    except port.PortBlocked:
        rejected+=1
    else:
        raise AssertionError("changed raw bytes accepted")
    accepted+=1
    group.setdefault(n,[]).append((actual["dps_mean"],actual["dps_sem"],actual["dps_samples"],actual["rating_actual"],actual["static_rating_verified"]))
assert accepted==6==rejected
assert all(len(v)==3 and v[0]==v[1]==v[2] for v in group.values())
print("LAB125_ACTUAL_REPORT_CONSUMER_PASS",json.dumps({"accepted":accepted,"tampered_rejected":rejected,"new_native":0,"product_cache_writes":0,"full_case_key_reconstruction":False}))
