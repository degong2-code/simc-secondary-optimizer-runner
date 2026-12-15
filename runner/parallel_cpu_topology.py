"""Read-only CPU topology for the local execution settings, not a worker policy.

Logical admission remains owned by the existing executor.  A physical core is
available if at least one of its logical processors is in the observed process
affinity.  Uncertain topology is reported as unknown, never estimated from SMT.
"""
from __future__ import annotations

import os
import pathlib
import struct


def _windows_core_masks(raw):
    """Decode Win64 SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX/RelationProcessorCore.

    Each core record carries one or more GROUP_AFFINITY masks.  The masks are
    group-local; logical CPU 0 in two groups is not the same processor.
    """
    cores = []
    occupied = {}
    offset = 0
    while offset < len(raw):
        if len(raw) - offset < 32:
            raise ValueError("CPU_TOPOLOGY_SHORT_RECORD")
        relation, size = struct.unpack_from("<II", raw, offset)
        count = struct.unpack_from("<H", raw, offset + 30)[0]
        if relation != 0 or not count or size != 32 + 16 * count or size > len(raw) - offset:
            raise ValueError("CPU_TOPOLOGY_INVALID_RECORD")
        masks = {}
        for i in range(count):
            mask, group = struct.unpack_from("<QH", raw, offset + 32 + 16 * i)
            if not mask or group in masks or occupied.get(group, 0) & mask:
                raise ValueError("CPU_TOPOLOGY_OVERLAPPING_MASK")
            masks[group] = mask
            occupied[group] = occupied.get(group, 0) | mask
        cores.append(masks)
        offset += size
    if not cores:
        raise ValueError("CPU_TOPOLOGY_EMPTY")
    return cores


def _windows_topology():
    import ctypes
    from ctypes import wintypes
    if ctypes.sizeof(ctypes.c_void_p) != 8:
        return None, None, "windows_unsupported_pointer_width"
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    query = kernel.GetLogicalProcessorInformationEx
    query.argtypes = (wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD))
    query.restype = wintypes.BOOL
    size = wintypes.DWORD()
    # Standard Win32 size query; do not allocate an unbounded response.
    if query(0, None, ctypes.byref(size)) or ctypes.get_last_error() != 122 or not 0 < size.value <= 4 * 1024 * 1024:
        raise OSError("CPU_TOPOLOGY_SIZE_QUERY")
    buf = ctypes.create_string_buffer(size.value)
    if not query(0, buf, ctypes.byref(size)) or not 0 < size.value <= len(buf):
        raise OSError("CPU_TOPOLOGY_QUERY")
    cores = _windows_core_masks(buf.raw[:size.value])
    groups = {group for core in cores for group in core}
    # GetProcessAffinityMask is group-local.  Avoid inferring the group or
    # physical capacity on a multi-group process (including Win11 defaults).
    process = kernel.GetCurrentProcess
    process.restype = wintypes.HANDLE
    group_query = kernel.GetProcessGroupAffinity
    group_query.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.USHORT), ctypes.POINTER(wintypes.USHORT))
    group_query.restype = wintypes.BOOL
    group_count = wintypes.USHORT(max(1, len(groups)))
    group_ids = (wintypes.USHORT * group_count.value)()
    if not group_query(process(), ctypes.byref(group_count), group_ids) or group_count.value != 1:
        return len(cores), None, "windows_group_affinity_unknown"
    affinity = kernel.GetProcessAffinityMask
    affinity.argtypes = (wintypes.HANDLE, ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t))
    affinity.restype = wintypes.BOOL
    mask, system = ctypes.c_size_t(), ctypes.c_size_t()
    if not affinity(process(), ctypes.byref(mask), ctypes.byref(system)) or not mask.value:
        return len(cores), None, "windows_group_affinity_unknown"
    group = group_ids[0]
    observed = 0
    count = 0
    for core in cores:
        included = core.get(group, 0) & mask.value
        if included:
            count += 1
            observed |= included
    if observed != mask.value:
        return len(cores), None, "windows_affinity_topology_mismatch"
    return len(cores), (mask.value.bit_count(), count), "windows_core_masks"


def _linux_available_cores(allowed, root=pathlib.Path("/sys/devices/system/cpu")):
    # Linux's thread_siblings_list identifies a physical core across packages,
    # including nonuniform SMT.  Read only CPUs actually in process affinity.
    siblings = {}
    for cpu in sorted(allowed):
        raw = (root / ("cpu" + str(cpu)) / "topology" / "thread_siblings_list").read_text(encoding="ascii").strip()
        if not raw:
            raise ValueError("CPU_TOPOLOGY_EMPTY_SIBLINGS")
        # Canonical sysfs list, e.g. 0,8 or 0-1. Intersect without expanding
        # arbitrary ranges. No inference from a presumed SMT ratio.
        ranges = []
        for token in raw.split(","):
            parts = token.split("-")
            if len(parts) not in (1, 2) or any(not s.isascii() or not s.isdecimal() for s in parts):
                raise ValueError("CPU_TOPOLOGY_INVALID_SIBLINGS")
            lo, hi = int(parts[0]), int(parts[-1])
            if lo > hi:
                raise ValueError("CPU_TOPOLOGY_INVALID_SIBLINGS")
            ranges.append((lo, hi))
        members = frozenset(n for n in allowed if any(lo <= n <= hi for lo, hi in ranges))
        if cpu not in members:
            raise ValueError("CPU_TOPOLOGY_MISSING_CPU")
        siblings[cpu] = members
    if any(siblings[n] != members for members in siblings.values() for n in members):
        raise ValueError("CPU_TOPOLOGY_INCONSISTENT_SIBLINGS")
    return len(set(siblings.values()))


def describe(available_logical):
    """Best-effort display observation; cannot change admission or worker count."""
    result = {"system_logical": os.cpu_count(), "system_physical": None,
              "available_logical": available_logical, "available_physical": None,
              "basis": "unavailable"}
    try:
        if os.name == "nt":
            system_cores, available, basis = _windows_topology()
        elif hasattr(os, "sched_getaffinity") and pathlib.Path("/sys/devices/system/cpu").is_dir():
            allowed = os.sched_getaffinity(0)
            system_cores, available, basis = None, (len(allowed), _linux_available_cores(allowed)), "linux_affinity_siblings"
        else:
            return result
        result.update(system_physical=system_cores, basis=basis)
        if available is not None:
            logical, physical = available
            if logical == available_logical and 0 < physical <= logical:
                result["available_physical"] = physical
            else:
                result["basis"] = "affinity_capacity_mismatch"
    except (OSError, AttributeError, ValueError, struct.error, OverflowError):
        # Optional metadata; no startup block, no subprocess, no hardware guess.
        pass
    return result
