"""Read-only saved ProfileSet winner evidence. No Native, cache admission or rebuild."""
from __future__ import annotations

import pathlib
import json
import lab131_profileset_group as group
import v291_durable_multiscale_native_runner as durable
import v063_numeric_injection as numeric
import v046_static_item_cache as cache


def need(ok, reason):
    if not ok:
        raise ValueError("LAB152_"+reason)


def read(path, maximum):
    need(path.is_file() and not path.is_symlink() and path.resolve()==path,
         "EVIDENCE_PATH")
    with path.open("rb") as stream:
        raw=stream.read(maximum+1)
    need(0<len(raw)<=maximum,"EVIDENCE_SIZE")
    return raw


def resolve(output, rows, winner, identity, saved, report):
    """Resolve one committed child; read only its group and necessary JSON2.

    The original group is not a standalone profile. Reconstruct the original
    proposed standalone bytes solely from the batch and saved manifest hash.
    Do not generate a new execution receipt or write a candidate cache entry.
    """
    start=winner["profileset_group_start"]
    index=winner["index"]
    need(type(start) is int and type(index) is int and
         0<=start<=index<len(rows),"GROUP_INDEX")
    seal=json.loads(read(output/"V291_SESSION.json",2_000_000))
    mode=seal["experimental_profileset_group"]
    ctx=seal["context"]
    workers=saved.get("research_parallel_workers")
    parallel_mode=seal.get("experimental_profileset_parallel")
    execution_schema=group.SCHEMA
    joint_mode=seal.get("joint_group_execution")
    joint_identity=seal.get("joint_proposal_identity")
    if joint_mode is not None:
        import joint_static_group as joint_group
        import joint_static_runtime as joint
        need(type(joint_identity) is dict and saved.get("joint_execution") is True and
             parallel_mode is None and joint_identity["base_context_sha256"]==cache.digest(ctx) and
             report.get("joint_proposal_identity")==joint_identity,"JOINT_SESSION_BINDING")
        workers=1 if workers is None else workers
        _,expected_mode=joint_group.select(ctx["revision"],workers,joint_mode)
        shown=report.get("joint_group_execution",{})
        need(all(shown.get(k)==v for k,v in expected_mode.items()),"JOINT_SESSION_BINDING")
        execution_schema=joint_group.SCHEMA
    elif workers is not None:
        import parallel_extended_contract as parallel_contract
        need(type(parallel_mode) is dict,"PARALLEL_SESSION_BINDING")
        parallel,expected_mode=parallel_contract.select(ctx["revision"],workers,parallel_mode)
        shown=report.get("experimental_profileset_parallel",{})
        need(all(shown.get(k)==v for k,v in expected_mode.items()),"PARALLEL_SESSION_BINDING")
        execution_schema=parallel.SCHEMA
    else:
        need(parallel_mode is None,"PARALLEL_SESSION_BINDING")
    need(seal["schema"]==durable.SCHEMA and mode["schema"]==group.SCHEMA and
         2<=mode["max_group_size"]<=64 and
         mode["ordinary_portable_cache_admission"] is False and
         seal["max_native_calls"]==saved["native_budget"] and
         seal["statistical_confidence"]==0.95 and
         ctx["binary_sha256"]==identity["simc_binary_sha256"] and
         ctx["revision"]==identity["simc_revision"] and
         report["base_B"]==ctx["base_B"]==seal["B"] and
         report["final_T"]==ctx["approved_final_T"] and
         report["fixed_O"]==ctx["oil_vector"],"SESSION_BINDING")
    root=group.group_root(output,start)
    manifest=json.loads(read(root/"plan.json",2_000_000))
    complete=json.loads(read(root/"complete.json",2_000_000))
    plans=manifest["plans"]
    results=complete["results"]
    keys=manifest["ordinary_request_keys"]
    hashes=manifest["ordinary_input_sha256"]
    n=len(plans)
    slot=index-start
    attempt_id=complete["attempt"]
    need(manifest["schema"]==complete["schema"]==execution_schema and
         complete["manifest"]==manifest and
         manifest["binary_sha256"]==ctx["binary_sha256"] and
         2<=n<=mode["max_group_size"] and start+n<=len(rows) and
         0<=slot<n and len(results)==len(keys)==len(hashes)==n and
         len(set(keys))==n and type(attempt_id) is int and attempt_id>0,
         "GROUP_MANIFEST")
    if joint_mode is not None:
        need(manifest.get("workers")==workers and manifest.get("child_threads")==1 and
             manifest.get("joint_context_sha256")==cache.digest(joint_identity) and
             manifest.get("allocation_sha256")==[
                 r["joint_allocation"]["allocation_sha256"] for r in rows[start:start+n]],
             "JOINT_MANIFEST")
    elif workers is not None:
        need(manifest.get("workers")==workers and manifest.get("child_threads")==1 and
             manifest.get("legacy_source_sha256")==group.sha(pathlib.Path(group.__file__).read_bytes()),
             "PARALLEL_MANIFEST")
    attempt=root/("attempt_%06d"%attempt_id)
    exit_record=json.loads(read(attempt/"exit.json",64_000))
    need(exit_record==complete["exit"] and exit_record["returncode"]==0,
         "GROUP_EXIT")
    launch=json.loads(read(attempt/"launch.json",2_000_000))
    batch=read(attempt/"input.simc",2_000_000)
    batch_sha=group.sha(batch)
    need(launch["schema"]==execution_schema and launch["candidate_count"]==n and
         launch["logical_plan"]==manifest and launch["input_sha256"]==batch_sha,
         "BATCH_BINDING")
    # Bind all logical rows to the committed group, without reparsing every
    # child's JSON2 or rereading the potentially large stdout/stderr.
    owner_rows=[];flask_rows=[]
    for i,(plan,native) in enumerate(zip(plans,results)):
        r=rows[start+i]
        key=group.sha(group.canonical({"schema":execution_schema,"batch":batch_sha,
                                       "slot":i,"ordinary_key":keys[i],
                                       **({"workers":workers} if workers is not None else {})}))
        if joint_mode is not None:
            w=r["joint_allocation"]
            tokens={q["owner"]:q["token"] for q in w["options"]}
            need(joint.geometry.digest({k:v for k,v in w.items() if k!="allocation_sha256"})==
                 w["allocation_sha256"] and w["domain_sha256"]==joint_identity["domain_sha256"] and
                 len(tokens)==len(w["options"]) and
                 set(tokens)==set(joint_identity["selected_tokens"]) and
                 any(tokens==allowed for allowed in joint_identity["source_owned_compatibility"]["allowed_tokens"]) and
                 joint.vector(r["v092_base_target"])==tuple(w["base"]) and
                 joint.vector(r["final_T"])==tuple(w["final"]) and
                 native["joint_native_options"]==r["joint_native_options"] and
                 native["joint_native_options"]["allocation_sha256"]==w["allocation_sha256"],
                 "JOINT_ROW_ALLOCATION")
            for owner,token in tokens.items():
                joint._validate_replacement(owner,joint_identity["selected_tokens"][owner],token)
            f=dict(zip(numeric.STATS,w["flask"]))
            need(native["flask_F_component"]==f and
                 all(native["raw_gear_override"][s]+f[s]==r["final_T"][s]+
                     (ctx.get("external_trinkets") or {}).get("known_vector",{}).get(s,0)
                     for s in numeric.STATS),"JOINT_ROW_STATIC_ACCOUNTING")
            owner_rows.append(tokens);flask_rows.append(f)
        if workers is not None:
            threads=workers if i==0 else 1
            need(type(native.get("actual_threads")) is int and native["actual_threads"]==threads and
                 type(native.get("reported_iterations")) is int and
                 native["reported_iterations"]==plan["iterations"]+threads-1 and
                 r.get("actual_threads")==threads and r.get("reported_iterations")==native["reported_iterations"] and
                 r["samples"]==plan["iterations"]-1,"PARALLEL_ROW_ACCOUNTING")
        need(plan["index"]==r["index"]==start+i and
             r.get("profileset_group_start")==start and
             all(plan[k]==r[k] for k in ("phase","target","iterations")) and
             r["v092_base_target"]==plan["target"] and
             r["final_T"]=={s:plan["target"][s]+ctx["oil_vector"][s]
                            for s in numeric.STATS} and
             sum(r["final_T"].values())==ctx["approved_final_T"] and
             r["case_key"]==key and r["input_sha256"]==batch_sha and
             all(native.get(k)==v for k,v in {
                 "case_key":key,"target":r["final_T"],"iterations":r["iterations"],
                 "input_sha256":batch_sha,"native_json_sha256":r["native_sha256"],
                 "dps_mean":r["dps_mean"],"dps_sem":r["dps_sem"],
                 "dps_samples":r["samples"],"simc_seed":r["simc_seed"],
                 "simc_binary_sha256":ctx["binary_sha256"],
                 "scenario_digest":ctx["scenario_digest"],
                 "native_revision":ctx["revision"]}.items()),"GROUP_ROW_BINDING")
    need(len({r["simc_seed"] for r in results})==n,"GROUP_SEEDS")
    native=results[slot]
    lines=batch.decode("utf8").splitlines()
    # Historical suffix remains exactly 5 rows/child. Joint mode adds
    # each explicit F/P assignment, including unchanged values.
    width=5+(len(owner_rows[0]) if joint_mode is not None else 0)
    cut=len(lines)-2-width*(n-1)
    need(cut>0 and lines[cut:cut+2]==
         ["profileset_work_threads=1","profileset_init_threads=1"],"BATCH_SHAPE")
    base=lines[:cut]
    if workers is not None:
        need([l for l in base if l.startswith("threads=")]==[f"threads={workers}"],
             "PARALLEL_BATCH_THREADS")
    parent=numeric.input_parts("\n".join(base)+"\n")
    if joint_mode is not None:
        need(joint._settings("\n".join(base)+"\n",owner_rows[0])==owner_rows[0],
             "JOINT_PARENT_OPTIONS")
    destinations=[l[6:] for l in base if l.startswith("json2=")]
    need(len(destinations)==1,"BATCH_DESTINATION")
    # Use the recorded path syntax even for a copied Windows session.
    path_type=(pathlib.PureWindowsPath if "\\" in destinations[0]
               else pathlib.PurePosixPath)
    original=path_type(destinations[0])
    need(original.name=="case_000.json" and
         original.parent.name==attempt.name and original.parent.parent.name==root.name
         and original.parent.parent.parent.name=="groups","BATCH_DESTINATION")
    original_output=original.parents[3]
    # The absolute root can move, but the original session ID and budget
    # directory must still identify this saved session, not another group.
    need(original_output.parts[-4:]==output.parts[-4:],"BATCH_SESSION_PATH")
    ratings=parent["gear_override"]
    for i in range(1,n):
        offset=cut+2+width*(i-1)
        prefix='profileset."candidate_%03d"+=' % i
        gear=results[i]["raw_gear_override"]
        expected=[prefix+"gear_"+s+"="+str(gear[s]) for s in numeric.STATS]
        if joint_mode is not None:
            expected.extend(prefix+owner+"="+token for owner,token in sorted(owner_rows[i].items()))
        expected.append(prefix+"json2="+str(original.parent/("case_%03d.json"%i)))
        need(lines[offset:offset+width]==expected,"BATCH_CHILD_PROJECTION")
        if i==slot:
            ratings=gear
    need(ratings==native["raw_gear_override"] and
         parent["gear_override"]==results[0]["raw_gear_override"],"WINNER_RATING")
    flask=flask_rows[slot] if joint_mode is not None else seal["flask_F"]
    for s in numeric.STATS:
        need(ratings[s]+flask[s]==winner["final_T"][s]+
             (ctx.get("external_trinkets") or {}).get("known_vector",{}).get(s,0),
             "STATIC_ACCOUNTING")
    proposed_path=original_output/"cases"/("case_%05d"%index)/"native"/"result.json"
    proposed=[]
    for line in base:
        key=line.partition("=")[0]
        if key.startswith("gear_") and key[5:] in ratings:
            line=key+"="+str(ratings[key[5:]])
        elif key=="json2":
            line="json2="+str(proposed_path)
        elif key=="threads" and workers is not None:
            line="threads=1"
        elif joint_mode is not None and key in owner_rows[slot]:
            line=key+"="+owner_rows[slot][key]
        proposed.append(line)
    profile=("\n".join(proposed)+"\n").encode("utf8")
    need(group.sha(profile)==hashes[slot],"ORDINARY_PROPOSAL_HASH")
    observed=read(attempt/("case_%03d.json"%slot),cache.MAX_NATIVE_BYTES)
    need(group.sha(observed)==winner["native_sha256"],"WINNER_JSON_HASH")
    # Existing authoritative v091/v064 static rating, DPS/SEM and oil parser.
    request={"schema":durable.oil.port.SCHEMA,"rating_semantics":"STATIC_CHMV_C_V1",
         "case_key":winner["case_key"],"target":winner["final_T"],
         "iterations":winner["iterations"],"input_sha256":batch_sha,
         "simc_binary_sha256":ctx["binary_sha256"],"scenario_digest":ctx["scenario_digest"],
         "native_revision":ctx["revision"],"raw_gear_override":ratings,
         "static_flask_F_vector":flask,
         "v091_expected_temporary_enchant":ctx["oil_temporary_enchant"],
         "v091_oil_hands":ctx["oil_hands"],"v091_declaration_O":ctx["oil_vector"],
         "v092_base_B":ctx["base_B"],"v092_final_T":ctx["approved_final_T"]}
    if "external_trinkets" in ctx:
        request["external_trinkets"]=ctx["external_trinkets"]
        request["native_static_target_including_known_trinkets"]={
            s:winner["final_T"][s]+ctx["external_trinkets"]["known_vector"][s]
            for s in numeric.STATS}
    actual,doc=durable.oil.ingest_native_bytes(request,observed)
    if joint_mode is not None:
        request["joint_allocation"]=winner["joint_allocation"]
        actual["joint_native_options"]=joint.accept_options(request,doc)
    opts=doc["sim"]["options"]
    actual["simc_seed"]=opts["seed"]
    threads=(workers if slot==0 else 1) if workers is not None else 1
    reported=winner["iterations"]
    if workers is not None:
        reported=winner["reported_iterations"]
        actual.update(reported_iterations=opts["iterations"],actual_threads=opts["threads"])
        need(opts.get("target_error")==0 and opts.get("deterministic")==0 and
             actual["dps_samples"]==reported-threads==winner["iterations"]-1,
             "PARALLEL_WINNER_ACCOUNTING")
    need(actual==native and opts["iterations"]==reported and
         opts["threads"]==threads and type(opts["seed"]) is int and opts["seed"]>0,
         "WINNER_RECEIPT_DRIFT")
    if slot:
        parent_raw=read(attempt/"case_000.json",cache.MAX_NATIVE_BYTES)
        need(group.sha(parent_raw)==results[0]["native_json_sha256"],"PARENT_JSON_HASH")
        parent_doc=json.loads(parent_raw)
    else:
        parent_doc=doc
    summaries=parent_doc["sim"]["profilesets"]["results"]
    need(len(summaries)==n-1 and
         {s["name"] for s in summaries}=={"candidate_%03d"%i for i in range(1,n)},
         "PARENT_SUMMARY")
    for entry in summaries:
        child=results[int(entry["name"].split("_")[1])]
        need(entry["mean"]==child["dps_mean"] and
             entry["mean_stddev"]==child["dps_sem"] and
             entry["iterations"]==child["iterations"],"PARENT_CHILD_DRIFT")
    return native,profile,{"slot":slot,"group_start":start,"attempt":attempt_id,
        "batch":batch,"observed":observed,"ordinary_input_sha256":hashes[slot],
        "ordinary_case_key":keys[slot],"source_profile_sha256":ctx["source_profile_sha256"],
        "scenario_digest":ctx["scenario_digest"]}
