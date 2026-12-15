"""CPU display facts only; no SimC, no worker-count change."""
import os
import pathlib
import struct
import tempfile
import unittest
from unittest import mock

import parallel_cpu_topology as topology
import parallel_native_contract as parallel
import v113_local_web_api as web


def core(*masks):
    return (struct.pack('<IIBB20xH', 0, 32+16*len(masks), 0, 0, len(masks))
            + b''.join(struct.pack('<QH6x', mask, group) for group, mask in masks))


class CpuTopology(unittest.TestCase):
    def test_windows_group_local_masks_and_nonuniform_smt(self):
        raw = core((0, 3)) + core((0, 4)) + core((1, 3)) + core((1, 4), (2, 1))
        self.assertEqual(topology._windows_core_masks(raw), [{0:3}, {0:4}, {1:3}, {1:4,2:1}])
        for bad in (b'', raw[:-1], core((0,0)), core((0,3))+core((0,2)), core((0,1),(0,2))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                topology._windows_core_masks(bad)

    def test_linux_partial_affinity_and_asymmetric_smt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            def write(cpu, siblings):
                p = root/f'cpu{cpu}'/'topology'/'thread_siblings_list'
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(siblings, encoding='ascii')
            write(0, '0,8');write(8, '0,8');write(3, '3');write(5, '5,13')
            self.assertEqual(topology._linux_available_cores({0,8,3,5}, root), 3)
            self.assertEqual(topology._linux_available_cores({8,5}, root), 2)
            write(8, '8')
            with self.assertRaises(ValueError):
                topology._linux_available_cores({0,8,3}, root)

    def test_actual_host_observation(self):
        cap = parallel.available_cpu_count()
        result = topology.describe(cap)
        self.assertEqual(result['available_logical'], cap)
        p = result['available_physical']
        if p is not None:
            self.assertTrue(1 <= p <= cap)
        if os.name == 'nt' and struct.calcsize('P') == 8:
            total, available, basis = topology._windows_topology()
            self.assertGreater(total, 0)
            self.assertEqual(result['system_physical'], total)
            if available is not None and available[0] == cap:
                self.assertEqual(p, available[1])
        print('CPU_TOPOLOGY_ACTUAL_HOST', result, flush=True)

    def test_bootstrap_optional_display_never_changes_admission(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = web.create_app(root=pathlib.Path(tmp)/'runs')
            route = next(r for r in app.routes if r.path == '/api/v1/bootstrap')
            with mock.patch.object(parallel, 'available_cpu_count', return_value=16), \
                    mock.patch.object(topology, 'describe', return_value={'available_logical':16,'available_physical':8}) as observe:
                doc = route.endpoint()
            observe.assert_called_once_with(16)
            self.assertEqual(doc['parallel_cpu_capacity'], 16)
            self.assertEqual(doc['parallel_cpu_topology']['available_physical'], 8)
            self.assertEqual(doc['parallel_contract'], parallel.CONTRACT)
            for n in (5,8,16):
                with self.assertRaises(ValueError):
                    parallel.checked_workers(n)

    def test_missing_os_metadata_is_unknown(self):
        target = '_windows_topology' if os.name == 'nt' else '_linux_available_cores'
        with mock.patch.object(topology, target, side_effect=OSError('not available')):
            result = topology.describe(4)
        self.assertEqual(result['available_logical'], 4)
        self.assertIsNone(result['available_physical'])
