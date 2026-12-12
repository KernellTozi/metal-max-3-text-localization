"""Executable string relocation (kit/exepack.py) on a synthetic ARM9 image: no game data needed."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kit import exepack as X  # noqa: E402

BASE = 0x02000000
KEY = 'rom/sys/arm9.bin'


def image(strings, gap=0):
    """Code area (pointer table at 0x100), then UTF-16 strings from 0x400 (4-aligned)."""
    data = bytearray(0x400)
    recs, pos = {}, 0x400
    for n, s in enumerate(strings):
        pos += -pos % 4
        recs[f'0x{BASE + pos:08X}'] = dict(texto=s, deslocamento=pos, info={'codificacao': 'utf-16le'})
        struct.pack_into('<I', data, 0x100 + 4 * n, BASE + pos)
        b = s.encode('utf-16-le') + b'\0\0'
        data[len(data):] = b'\0' * (pos - len(data)) + b
        pos += len(b) + gap
    data += b'\0' * 16
    return bytes(data), recs


def strings_via_pointers(data, n):
    out = []
    for k in range(n):
        p = struct.unpack_from('<I', data, 0x100 + 4 * k)[0] - BASE
        e = p
        while data[e:e + 2] != b'\0\0':
            e += 2
        out.append(data[p:e].decode('utf-16-le'))
    return out


class ExeRepack(unittest.TestCase):
    def setUp(self):
        self.orig = ['Attack', 'Defend', 'Items', 'Run away', 'Status', 'Tank menu']
        self.data, self.recs = image(self.orig)
        self.keys = list(self.recs)

    def repack(self, changes, allow=True, data=None):
        return X.repack_program({KEY: data or self.data}, {KEY: BASE}, {KEY: self.recs}, {KEY: changes}, allow)

    def test_fits_in_place(self):
        new, rep, n = self.repack({self.keys[0]: 'Hit'})
        self.assertEqual(n, 0)
        self.assertEqual(strings_via_pointers(new[KEY], 6)[0], 'Hit')

    def test_longer_needs_permission(self):
        with self.assertRaises(X.RepackError):
            self.repack({self.keys[0]: 'Attack now'}, allow=False)

    def test_run_is_laid_out_again(self):
        ch = {self.keys[0]: 'Attack now', self.keys[3]: 'Run', self.keys[5]: 'Tank'}
        new, rep, n = self.repack(ch)
        want = ['Attack now', 'Defend', 'Items', 'Run', 'Status', 'Tank']
        self.assertEqual(strings_via_pointers(new[KEY], 6), want)
        self.assertEqual(len(new[KEY]), len(self.data))
        self.assertGreater(n, 0)

    def test_no_room(self):
        with self.assertRaises(X.RepackError) as e:
            self.repack({self.keys[0]: 'A' * 80})
        self.assertIn('bytes needed', str(e.exception))

    def test_pointer_into_the_middle_blocks(self):
        d = bytearray(self.data)
        struct.pack_into('<I', d, 0x180, BASE + int(self.recs[self.keys[1]]['deslocamento']) + 4)
        with self.assertRaises(X.RepackError) as e:
            self.repack({self.keys[0]: 'Attack now', self.keys[3]: 'Run'}, data=bytes(d))
        self.assertIn('points into the run', str(e.exception))

    def test_suspicious_blocks(self):
        self.recs[self.keys[2]]['info']['suspeito'] = True
        with self.assertRaises(X.RepackError):
            self.repack({self.keys[0]: 'Attack now', self.keys[3]: 'Run'})

    def test_no_pointer_blocks(self):
        d = bytearray(self.data)
        d[0x100 + 4 * 4:0x100 + 4 * 5] = b'\0\0\0\0'         # 'Status' loses its pointer
        with self.assertRaises(X.RepackError) as e:
            self.repack({self.keys[0]: 'Attack now', self.keys[3]: 'Run'}, data=bytes(d))
        self.assertIn('reached by', str(e.exception))

    # ---- operations that could write over each other
    def conflict(self, changes, data, protected=(), recs=None):
        with self.assertRaises(X.RepackError) as e:
            X.repack_program({KEY: data}, {KEY: BASE}, {KEY: recs or self.recs}, {KEY: changes}, True, protected)
        return str(e.exception)

    GROW = property(lambda self: {self.keys[0]: 'Attack now', self.keys[3]: 'Run'})

    def with_far_string(self, text):
        """One more exported string, far from the run, whose bytes hold the address of 'Defend' (a string that moves)."""
        d = bytearray(self.data) + bytes(0x100)
        at = len(d)
        d += text + b'\0\0' + bytes(16)
        recs = {**self.recs, f'0x{BASE + at:08X}': dict(texto=text.decode('utf-16-le'), deslocamento=at,
                                                       info={'codificacao': 'utf-16le'})}
        return bytes(d), recs, f'0x{BASE + at:08X}', at

    def test_text_that_looks_like_a_pointer(self):
        addr = BASE + self.recs[self.keys[1]]['deslocamento']
        data, recs, far, at = self.with_far_string('ab'.encode('utf-16-le') + struct.pack('<I', addr) +
                                                   'cd'.encode('utf-16-le'))
        self.assertEqual(at % 4, 0)
        self.assertIn('inside the text', self.conflict(self.GROW, data, recs=recs))
        # the same when the other string is changed in place by the same build: the new text must survive
        self.assertIn('inside the text', self.conflict({**self.GROW, far: 'zz'}, data, recs=recs))

    def test_protected_tables(self):
        run = int(self.recs[self.keys[2]]['deslocamento'])
        self.assertIn('protected', self.conflict(self.GROW, self.data, [(KEY, run, run + 2, 'table', False)]))
        self.assertIn('protected', self.conflict({self.keys[2]: 'It'}, self.data, [(KEY, run, run + 2, 'table', False)]))
        # the pointer to 'Defend' (0x104) crosses a table of numbers / lies in a table of pointers
        self.assertIn('protected', self.conflict(self.GROW, self.data, [(KEY, 0x106, 0x108, 'numbers', False)]))
        new, _, _ = X.repack_program({KEY: self.data}, {KEY: BASE}, {KEY: self.recs}, {KEY: self.GROW}, True,
                                     [(KEY, 0x100, 0x118, 'name pointers', True)])
        self.assertEqual(strings_via_pointers(new[KEY], 6)[:2], ['Attack now', 'Defend'])

    def test_ledger(self):
        led = X.Ledger()
        led.text(KEY, 0x10, 0x20, 'run')
        led.text(KEY, 0x20, 0x24, 'next')                    # touching is not crossing
        led.pointer(KEY, 0x24, 'pointer')
        led.text('other file', 0x10, 0x20, 'run')
        for a in (0x0E, 0x1C, 0x26):
            with self.assertRaises(X.RepackError):
                led.pointer(KEY, a, 'pointer')
        with self.assertRaises(X.RepackError):
            led.text(KEY, 0x08, 0x40, 'string')

    def test_run_and_string_in_place_together(self):
        data, recs, far, at = self.with_far_string('Far away'.encode('utf-16-le'))
        new, _, _ = X.repack_program({KEY: data}, {KEY: BASE}, {KEY: recs}, {KEY: {**self.GROW, far: 'Near'}}, True)
        self.assertEqual(strings_via_pointers(new[KEY], 4), ['Attack now', 'Defend', 'Items', 'Run'])
        self.assertEqual(new[KEY][at:at + 18], 'Near'.encode('utf-16-le').ljust(18, b'\0'))

    def test_pointer_into_a_string_changed_in_place_is_reported(self):
        d = bytearray(self.data)
        struct.pack_into('<I', d, 0x180, BASE + int(self.recs[self.keys[1]]['deslocamento']) + 4)
        notes = []
        X.repack_program({KEY: bytes(d)}, {KEY: BASE}, {KEY: self.recs}, {KEY: {self.keys[1]: 'Guard'}}, True, (), notes)
        self.assertEqual([n[1] for n in notes], [self.keys[1]])

    def test_final_check_sees_a_stray_write(self):
        led = X.Ledger()
        led.text(KEY, 0x10, 0x20, 'run')
        a = bytes(0x40)
        ok, bad = bytearray(a), bytearray(a)
        ok[0x12] = bad[0x30] = 1
        X._verify({KEY: a}, {KEY: BASE}, {KEY: ok}, led, {})
        with self.assertRaises(X.RepackError):
            X._verify({KEY: a}, {KEY: BASE}, {KEY: bad}, led, {})


if __name__ == '__main__':
    unittest.main()
