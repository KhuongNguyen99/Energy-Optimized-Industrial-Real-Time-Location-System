"""Offline checks for the deployment guards. No J-Link process is started."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from intelhex import IntelHex


TDOA = Path(__file__).resolve().parents[1] / 'tdoa'
sys.path.insert(0, str(TDOA))
original_cwd = Path.cwd()
import probe  # noqa: E402 -- probe changes cwd on import
import update_anchors  # noqa: E402
os.chdir(original_cwd)


class UpdateUplinkTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name)
        self.root = self.workspace / 'tdoa'
        (self.root / 'build').mkdir(parents=True)
        self.cwd = Path.cwd()
        os.chdir(self.root / 'build')
        self.addCleanup(os.chdir, self.cwd)

    def test_current_assignments_have_distinct_boards(self):
        self.assertEqual(probe.PROBES[1], 760230792)
        self.assertEqual(probe.PROBES[2], 760228835)
        self.assertEqual(probe.PROBES[3], 760229110)
        self.assertEqual(probe.PROBES[4], 760228979)
        self.assertEqual(probe.PROBES[5], 760230830)
        self.assertEqual(probe.PROBES[6], 760230828)
        self.assertEqual(len(set(probe.PROBES.values())), len(probe.PROBES))

    def test_role_rejects_other_boards_before_backup(self):
        for role, serial in ((2, 760230792), (3, 760230830), (3, 760228835),
                             (4, 760229110), (4, 760230792), (1, 760228979),
                             (5, 760229110), (5, 760230828), (6, 760230830)):
            with self.subTest(role=role, serial=serial), \
                    patch.object(update_anchors, 'root', self.root), \
                    patch.object(update_anchors, 'validated_image', return_value=b'NEW'), \
                    patch.object(update_anchors, 'cmd', return_value=f'S/N: {serial}\n10000100 = 00052833\n') as command, \
                    patch.object(update_anchors, 'run') as flash:
                with self.assertRaisesRegex(RuntimeError, 'part check failed'):
                    update_anchors.update(role, True)
                command.assert_called_once_with(role, f'identify-{probe.NAMES[role]}', ['mem32 0x10000100 1'])
                flash.assert_not_called()

    def test_wrong_serial_stops_before_backup(self):
        with patch.object(update_anchors, 'root', self.root), \
                patch.object(update_anchors, 'validated_image', return_value=b'NEW'), \
                patch.object(update_anchors, 'cmd', return_value='S/N: 760228835\n10000100 = 00052833\n') as command, \
                patch.object(update_anchors, 'run') as flash:
            with self.assertRaisesRegex(RuntimeError, 'part check failed'):
                update_anchors.update(6, True)
        self.assertEqual(command.call_count, 1)
        flash.assert_not_called()

    def test_current_backup_passed_without_overwriting_recovery_image(self):
        image = b'NEW'
        captured = []
        recovery = self.workspace / 'backups/760230828-flash.bin'
        recovery.parent.mkdir()
        recovery.write_bytes(b'FACTORY RECOVERY')

        def fake_cmd(role, label, steps):
            captured.append(label)
            if label.startswith('backup-'):
                path = Path(steps[-1].split()[1]).resolve()
                path.write_bytes(b'OLD' + bytes(524288 - 3))
            return 'S/N: 760230828\n10000100 = 00052833\n'

        with patch.object(update_anchors, 'root', self.root), \
                patch.object(update_anchors, 'validated_image', return_value=image), \
                patch.object(update_anchors, 'cmd', side_effect=fake_cmd), \
                patch.object(update_anchors, 'run') as flash:
            update_anchors.update(6, True)
        self.assertEqual(captured, ['identify-T2', 'backup-T2'])
        self.assertEqual(recovery.read_bytes(), b'FACTORY RECOVERY')
        backup = flash.call_args.kwargs['current_backup']
        self.assertEqual(backup.read_bytes()[:3], b'OLD')
        self.assertEqual(backup.stat().st_size, 524288)
        flash.assert_called_once_with(6, 'flash', current_backup=backup)

    def test_up_to_date_image_skips_flash(self):
        def fake_cmd(role, label, steps):
            if label.startswith('backup-'):
                Path(steps[-1].split()[1]).resolve().write_bytes(b'NEW' + bytes(524288 - 3))
            return 'S/N: 760230828\n10000100 = 00052833\n'

        with patch.object(update_anchors, 'root', self.root), \
                patch.object(update_anchors, 'validated_image', return_value=b'NEW'), \
                patch.object(update_anchors, 'cmd', side_effect=fake_cmd), \
                patch.object(update_anchors, 'run') as flash:
            update_anchors.update(6, True)
        flash.assert_not_called()
        self.assertFalse((self.workspace / 'backups/760230828-flash.bin').exists())

    def test_build_only_packages_without_flashed_binaries(self):
        shutil.copyfile(TDOA / 'package_images.py', self.root / 'package_images.py')
        stack = IntelHex()
        stack[0] = 0xA5
        stack.write_hex_file(str(self.root / 'build/softdevice.hex'))
        for role in range(1, 7):
            app = IntelHex()
            app[0x27000] = role
            app.write_hex_file(str(self.root / f'build/{role}.hex'))
        result = subprocess.run([sys.executable, str(self.root / 'package_images.py'), '--build-only'],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(list((self.root / 'images').glob('*.hex'))), 6)

    def test_runtime_role_id_required_after_verify(self):
        (self.root / 'build/1.map').write_text('0x200068bc diag\n')
        serial = probe.PROBES[1]
        recovery = self.workspace / f'backups/{serial}-flash.bin'
        recovery.parent.mkdir()
        recovery.write_bytes(b'FACTORY RECOVERY')
        backup = self.workspace / f'backups/A1-{serial}-current.bin'
        backup.write_bytes(bytes(524288))

        class FakeHex:
            def __init__(self, path):
                self.start_addr = None
            def minaddr(self):
                return 0x27000
            def maxaddr(self):
                return 0x28000
            def merge(self, other):
                pass
            def tobinfile(self, path):
                Path(path).write_bytes(b'NEW')

        class Result:
            returncode = 0
            def __init__(self, role_id):
                self.stdout = (f'S/N: {serial}\n10000100 = 00052833\n'
                               f'Verify successful.\n200068BC = {role_id:08X} 00000000\n').encode()

        with patch.object(probe, 'root', self.root), patch.object(probe, 'IntelHex', FakeHex), \
                patch.object(probe.subprocess, 'run', return_value=Result(0x414e4301)):
            probe.run(1, 'flash', current_backup=backup)
        with patch.object(probe, 'root', self.root), patch.object(probe, 'IntelHex', FakeHex), \
                patch.object(probe.subprocess, 'run', return_value=Result(0x414e4303)):
            with self.assertRaisesRegex(RuntimeError, 'firmware ID'):
                probe.run(1, 'flash', current_backup=backup)
        self.assertEqual(recovery.read_bytes(), b'FACTORY RECOVERY')

    def test_supplied_backup_must_be_full_flash_inside_backup_dir(self):
        (self.root / 'build/1.map').write_text('0x200068bc diag\n')
        outside = self.workspace / 'outside.bin'
        outside.write_bytes(bytes(524288))
        inside = self.workspace / 'backups/current.bin'
        inside.parent.mkdir()
        inside.write_bytes(b'partial')
        with patch.object(probe, 'root', self.root), patch.object(probe.subprocess, 'run') as jlink:
            for path in (outside, inside):
                with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'backup'):
                    probe.run(1, 'flash', current_backup=path)
        jlink.assert_not_called()

    def test_launchers_reject_unknown_arguments_before_device_access(self):
        for name in ('Update Uplink.cmd', 'Update A1-A3.cmd', 'Update T1-T2.cmd'):
            for args in (('--bad',), ('--check', '--bad')):
                with self.subTest(name=name, args=args):
                    result = subprocess.run(['cmd.exe', '/d', '/c', str(TDOA / name), *args],
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn('Usage:', result.stdout)


if __name__ == '__main__':
    unittest.main()
