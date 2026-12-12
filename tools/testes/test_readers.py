"""Synthetic tests of the readers (tools/leitores.py): dialogue labels, strings of the executable that are easy to
miss, tile set pairing. No game data: every fixture is built here.

Run from the tools folder:  python -X utf8 -B -m unittest discover -s testes -v
"""
import struct
import sys
import unittest
import zlib
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from comum import L, P, par_2d                      # noqa: E402
from kit import textfmt as F                          # noqa: E402

U = 'utf-16-le'
BASE = 0x02000000
HELLO = '\u3053\u3093\u306b\u3061\u306f'             # five kana
FULL = '\uff2e\uff2f\u3000\uff24\uff21\uff34\uff21'   # full-width letters only: no kana, no kanji


def z(s):
    return s.encode(U) + b'\0\0'


def labl(labels: dict) -> bytes:
    """A 'PaT0' trie: root -> common prefix 'T01_N' -> one leaf per label. labels = {suffix: TEXT offset}."""
    pool = bytearray(b'\0')
    nodes = [(0, 16, 1, 0)]
    at = len(pool)
    pool += b'T01_N\0'
    nodes.append((at, 32, len(labels), 0))
    for suffix, off in labels.items():
        at = len(pool)
        pool += suffix.encode() + b'\0'
        nodes.append((at, 0, 0x8000, off))
    return b'PaT0' + struct.pack('<I', len(nodes)) + b''.join(struct.pack('<4I', *n) for n in nodes) + bytes(pool)


def msg(labels, text, keys=None):
    tcrc = b''.join(struct.pack('<II', k, o) for k, o in
                    (keys or {zlib.crc32(b'T01_N' + s.encode()): o for s, o in labels.items()}).items())
    return b''.join(t + struct.pack('<I', len(d)) + d for t, d in ((b'LABL', labl(labels)), (b'TCRC', tcrc), (b'TEXT', text)))


class Dialogue(unittest.TestCase):
    def test_labels_come_from_the_file(self):
        text = z('Hello') + b'\0\0' + z('Bye')
        d = msg({'1_MSG1': 0, '2_MSG1': 14}, text)
        r = L.ler_msg('pak', 'npc/000_T01.MSG', d)
        self.assertEqual([x.texto for x in r], ['Hello', 'Bye'])
        self.assertEqual(r[0].info['rotulo'], 'T01_N1_MSG1')
        self.assertEqual(r[0].chave, f'{zlib.crc32(b"T01_N1_MSG1"):08X}:p0')
        # rebuilding moves the two indexes together, and the reader still accepts the file
        new, _ = F.msg_rebuild(d, {r[0].chave: 'A much longer line'})
        r2 = L.ler_msg('pak', 'npc/000_T01.MSG', new)
        self.assertEqual([(x.chave, x.texto, x.info['rotulo']) for x in r2],
                         [(r[0].chave, 'A much longer line', 'T01_N1_MSG1'), (r[1].chave, 'Bye', 'T01_N2_MSG1')])

    def test_indexes_that_disagree_are_refused(self):
        with self.assertRaises(L.FormatoInvalido):
            L.ler_msg('pak', 'npc/000_T01.MSG', msg({'1_MSG1': 0}, z('Hello'), keys={0x1234: 0}))


class Executable(unittest.TestCase):
    """Strings that a plain 'text after a NUL' rule does not see."""
    def read(self, data, pointers):
        # the hand-reviewed offsets of projeto.py belong to the real ARM9, not to this one
        with mock.patch.object(L, '_ponteiros', lambda grupo: {BASE + p for p in pointers}), \
                mock.patch.object(P, 'EXE_ACEITAR', {}), mock.patch.object(P, 'EXE_RUIDO', {}):
            return {x.deslocamento: x for x in L.ler_executavel('rom', 'sys/arm9.bin', bytes(data))}

    def test_string_right_after_a_field(self):
        # u16 field, then the string: no NUL before it, only a direct pointer to its first character
        d = bytearray(64) + struct.pack('<H', 0x0105) + z(HELLO) + bytes(16)
        self.assertEqual(self.read(d, [66])[66].texto, HELLO)

    def test_string_after_an_ascii_name(self):
        d = bytearray(64) + b'ShopInn\0' + z(HELLO) + bytes(16)       # one NUL byte, not two
        self.assertEqual(self.read(d, [72])[72].texto, HELLO)

    def test_full_width_letters_count_as_text(self):
        d = bytearray(64) + z(FULL) + bytes(16)
        r = self.read(d, [64])
        self.assertEqual(r[64].texto, FULL)
        self.assertTrue(L._largura_cheia(FULL))
        self.assertFalse(L._largura_cheia('ABC'))

    def test_string_without_pointer_is_marked(self):
        d = bytearray(64) + z(HELLO) + bytes(16)
        self.assertEqual(self.read(d, [])[64].info.get('referencia'), 'sem_ponteiro_direto')

    def test_pointer_into_a_longer_text_does_not_cut_it(self):
        # overlays share one address range: a pointer of another overlay can fall in the middle of a text of this one
        d = bytearray(64) + z(HELLO + HELLO) + bytes(16)
        found = self.read(d, [64 + 6])
        self.assertEqual([x.texto for x in found.values()], [HELLO + HELLO])

    def test_machine_code_is_not_a_development_message(self):
        # bytes that happen to decode as Shift-JIS: ASCII and two or three Japanese characters, no pointer
        code = '*\u6804Ix\u718a'.encode('cp932')
        real = ('X:' + HELLO + ' %d').encode('cp932')
        d = bytearray(64) + code + b'\0' + real + b'\0' * 9
        found = self.read(d, [])
        self.assertNotIn(64, found)
        self.assertEqual(found[65 + len(code)].info['codificacao'], 'shift_jis')


class Reviewed(unittest.TestCase):
    def test_hand_reviewed_offsets_hold_only_for_the_bytes_reviewed(self):
        d = bytes(range(64))
        reviewed = {8: zlib.crc32(d[8:16]), 32: zlib.crc32(d[32:40])}
        self.assertEqual(L.revisados(reviewed, d), {8, 32})
        other = d[:33] + b'\xff' + d[34:]                          # another version of the file
        self.assertEqual(L.revisados(reviewed, other), {8})
        self.assertEqual(L.revisados(reviewed, b''), set())
        self.assertEqual(L.revisados((4, 8), d), {4, 8})         # a plain list is not checked


class Pairing(unittest.TestCase):
    def test_reviewed_pairs_win_over_the_name(self):
        g = ['003_BASE.NCGR', '005_BASE1.NCGR', '009_DOLL_BG0.NCGR', '131_VENDOR1.NCGR']
        self.assertEqual(par_2d('pak/SubMenu/pack_data.pak', '140_VENDOR2_B0.NSCR', g, '.NCGR'), '131_VENDOR1.NCGR')
        self.assertEqual(par_2d('pak/SubMenu/pack_data.pak', '040_INU_B0.NSCR', g, '.NCGR'), '009_DOLL_BG0.NCGR')
        self.assertEqual(par_2d('pak/Other/pack_data.pak', '006_BASE1_B0.NSCR', g, '.NCGR'), '005_BASE1.NCGR')
        self.assertTrue(P.PARES_2D)


if __name__ == '__main__':
    unittest.main()
