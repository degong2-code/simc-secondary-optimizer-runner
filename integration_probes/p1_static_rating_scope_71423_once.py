"""Bounded development-only check of player-level scaled static CHMV reuse.

Reuse a retained exact 71423 Windows CLI and already admitted archived Fire
profiles. No environment build, WCL, DPS optimization or runtime policy change.
Only the original v297/v278 before/after Native pair measures numbers.
"""
import argparse
import hashlib
import json
import pathlib
import re
import time
import urllib.request
import zipfile
import py7zr

import v296_pinned_oil_static_rating_source as scope
import v297_sealed_simc_oil_gear_delta as measure

REV = "801e4fd38167bb1e9c0c476e6441c6d6d33f9b4e"
BUILD = "12.1.7.71423"
CLI_ZIP_SHA = "39de91f467445c2b0fd65d0a1111fb3f93adfeba14ee64434a183b5fd31328b8"
CLI_SHA = "a22998e82e27f55a51bc0d84985ea3374b47c51aa0e99faecc5d2dd8e4c3b8b8"
DBC_BLOB = "15988e648b94becc602003a0148982865d49ecd7"
ARCHIVE_SHA = {
    "craft_change-baseline.zip": "9d593d58b6daac61c7b8d3859cfe7fa85e247dc3875df9baabb483dc88bd5152",
    "craft_and_trinket_change-baseline.zip": "7fe10d20261ab8a5685540e71b644cf01331a6f6da1787b708c4e8b8f3c2e557",
}
OIL_TOKEN = "main_hand:thalassian_phoenix_oil_2"
ENCHANT_ID = 8052
VECTOR = dict(zip(measure.CHMV, (16, 16, 0, 0)))
CAP = 6

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write(path, doc):
    path.write_text(json.dumps(doc, sort_keys=True, indent=2)+"\n", encoding="utf8")

def original_profile(path):
    need(sha(path.read_bytes()) == ARCHIVE_SHA[path.name], "ARCHIVED_CASE_ZIP_SHA")
    with zipfile.ZipFile(path) as z:
        prefix = "cases/case_00000/native/"
        raw = z.read(prefix+"input.simc")
        native = z.read(prefix+"result.json")
        receipt = json.loads(z.read(prefix+"native_receipt.json"))
    need(receipt["status"] == "PASS_NATIVE_DPS_AND_STATIC_CHMV_INPUT"
         and receipt["input_sha256"] == sha(raw)
         and receipt["native_json_sha256"] == sha(native)
         and receipt["native_revision"] == REV
         and receipt["simc_binary_sha256"] == CLI_SHA, "ORIGINAL_CASE_RECEIPT_DRIFT")
    report = json.loads(native)
    actor = report["sim"]["players"][0]
    need(actor["level"] == 90 and actor["race"] == "human"
         and actor["specialization"] == "Fire Mage"
         and report["sim"]["options"]["timewalk"] == -1
         and receipt["raw_gear_override"]["crit_rating"] > 0,
         "ORIGINAL_ARCHIVED_ACTOR_SCOPE")
    # Restore physical measurement input. Do not reuse DPS or injected CHMV.
    remove = ("gear_", "temporary_enchant=", "flask=", "food=", "potion=",
              "augmentation=", "iterations=", "threads=", "debug=", "json2=",
              "max_time=", "level=", "seed=", "vary_combat_length=")
    lines = [x for x in raw.decode("utf8").splitlines() if not x.startswith(remove)]
    need(sum(x.startswith("main_hand=") for x in lines) == 1
         and not any(x.startswith(("timewalk=", "scale_to_itemlevel=", "copy=", "profileset."))
                     for x in lines), "ARCHIVED_PHYSICAL_PROFILE_SCOPE")
    return "\n".join(lines + ["level=90", "max_time=2", "vary_combat_length=0"])+"\n", sha(raw)

def main():
    p = argparse.ArgumentParser()
    for name in ("cli-zip", "archived", "out"):
        p.add_argument("--"+name, type=pathlib.Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    result = {"schema":"research_static_rating_scope_71423_once_v1",
              "status":"STARTED", "game_build":BUILD, "simc_revision":REV,
              "binary_sha256":CLI_SHA, "native_ceiling":CAP, "new_native_calls":0,
              "environment_build_attempts":0, "new_wcl_calls":0, "cases":[],
              "runtime_admission_changed":False}
    def save():
        write(out/"receipt.json", result)
    save()
    start = time.perf_counter()
    try:
        need(sha(a.cli_zip.read_bytes()) == CLI_ZIP_SHA, "CLI_ZIP_SHA")
        with zipfile.ZipFile(a.cli_zip) as z:
            build = json.loads(z.read("build_receipt.json"))
            need(build["source_sha"] == REV and build["source_game_build"] == BUILD
                 and build["cli_sha256"] == CLI_SHA
                 and build["binary_embedded_build_verified"] is True, "CLI_BUILD_RECEIPT")
            archive = z.read(build["archive_name"])
        need(sha(archive) == build["archive_sha256"], "INNER_CLI_ARCHIVE_SHA")
        cli = out.parent/"cli"
        cli.mkdir()
        packed = cli/"simc.7z"
        packed.write_bytes(archive)
        with py7zr.SevenZipFile(packed) as z:
            need(z.getnames() == ["simc.exe"], "INNER_CLI_MEMBERS")
            z.extractall(path=cli)
        binary = cli/"simc.exe"
        need(sha(binary.read_bytes()) == CLI_SHA, "EXTRACTED_CLI_SHA")
        # Single source download, exact Git blob authenticated, no new season build.
        url = ("https://raw.githubusercontent.com/simulationcraft/simc/"+REV+
               "/engine/dbc/generated/spell_item_enchantment.inc")
        with urllib.request.urlopen(url, timeout=45) as response:
            dbc = response.read(4_000_001)
        need(len(dbc) <= 4_000_000, "DBC_SIZE_BOUND")
        need(hashlib.sha1(("blob %d\0"%len(dbc)).encode()+dbc).hexdigest() == DBC_BLOB,
             "PINNED_DBC_GIT_BLOB")
        source = scope.extract(generated_text=dbc.decode("utf8"), game_build=BUILD,
            simc_revision=REV, enchant_ids={ENCHANT_ID}, original_git_blob_sha1=DBC_BLOB,
            oil_application=True, include_source_rows=True)
        key = scope.research_player_scaled_scope(source=source, enchant_id=ENCHANT_ID,
            effective_player_level=90, audited_revision=REV)
        need(key is not None and key["effective_scaling_level"] == 80,
             "SOURCE_SCOPE_NOT_REUSABLE_CANDIDATE")
        write(out/"source_scope.json", {"source":source, "candidate_key":key})
        first, first_sha = original_profile(a.archived/"craft_change-baseline.zip")
        second, second_sha = original_profile(a.archived/"craft_and_trinket_change-baseline.zip")
        need(first != second and first_sha != second_sha, "DISTINCT_ARCHIVED_PROFILES_REQUIRED")
        def weapon(profile, level):
            lines = [s for s in profile.splitlines() if s.startswith("main_hand=")]
            need(len(lines) == 1 and "id=268203," in lines[0]
                 and "ilevel="+str(level)+"," in lines[0], "MAIN_HAND_PHYSICAL_VARIANT")
            return lines[0]
        need(weapon(first,334) == weapon(second,334), "ORIGINAL_WEAPON_CHANGED")
        old = weapon(first,334)
        third = first.replace(old, old.replace("ilevel=334,", "ilevel=330,"))
        need(weapon(third,330) != old and third != first, "WEAPON_LEVEL_VARIANT_REQUIRED")
        for label, profile, level, origin in (
            ("reference",first,334,first_sha),
            ("different_trinket",second,334,second_sha),
            ("different_weapon_ilevel",third,330,first_sha)):
            folder = out/label
            folder.mkdir()
            path = folder/"physical.simc"
            path.write_bytes(profile.encode("utf8"))
            record = {"label":label, "weapon_ilevel":level, "archived_input_sha256":origin,
                      "physical_profile_sha256":sha(path.read_bytes()), "candidate_key":key}
            result["cases"].append(record)
            save()
            t = time.perf_counter()
            observed = measure.measure(stage_root=folder,source_profile_path=path,
                binary=binary,simc_revision=REV,game_build=BUILD,target_ilevel=level,
                oil_token=OIL_TOKEN,enchant_id=ENCHANT_ID,expected_weapon_id=268203,
                timeout_seconds=90)
            record["elapsed_seconds"] = round(time.perf_counter()-t,6)
            record["measurement"] = observed
            result["new_native_calls"] += observed["new_native_calls"]
            save()
            need(observed["status"] == "SIMC_PRECOMBAT_TOTAL_GEAR_STATIC_NUMBER_SOURCE_ONLY"
                 and observed["new_native_calls"] == 2
                 and observed["static_CHMV_vector_unadmitted"] == VECTOR,
                 "MEASURED_SCOPE_VECTOR_MISMATCH:"+label)
            # Replay the original sealed pair; no new process.
            replay = measure.measure(stage_root=folder,source_profile_path=path,
                binary=binary,simc_revision=REV,game_build=BUILD,target_ilevel=level,
                oil_token=OIL_TOKEN,enchant_id=ENCHANT_ID,expected_weapon_id=268203,
                timeout_seconds=90,cache_only=True)
            need(replay["new_native_calls"] == 0
                 and all(replay[k] == observed[k] for k in
                         ("static_CHMV_vector_unadmitted","native_case_receipt_sha256",
                          "source_profile_sha256","binary_sha256")), "ORIGINAL_PAIR_REPLAY_DRIFT:"+label)
            record["cache_replay_native_calls"] = 0
            save()
            print("STATIC_SCOPE_CASE", label, observed["static_CHMV_vector_unadmitted"],
                  record["elapsed_seconds"], flush=True)
        need(result["new_native_calls"] == CAP, "NATIVE_COUNT_DRIFT")
        need(len({x["physical_profile_sha256"] for x in result["cases"]}) == 3,
             "DISTINCT_PHYSICAL_PROFILES_REQUIRED")
        result["status"] = "PASS_BOUNDED_NATIVE_SCOPE_COMPARISON_NOT_RUNTIME_ADMISSION"
    except Exception as exc:
        result["status"] = "FAIL_OR_BLOCKED"
        result["reason"] = str(exc)
        raise
    finally:
        result["wall_seconds"] = round(time.perf_counter()-start,6)
        save()
        print("STATIC_SCOPE_RECEIPT", json.dumps(result, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
