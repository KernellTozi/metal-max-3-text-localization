"""Synthetic tests of the translation import, control-code parser, font/width checks and build-output safety.
No game data: every fixture is built here.

Run from the tools folder:  python -X utf8 -B -m unittest discover -s testes -v
"""
import contextlib
import importlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

from kit import codes as C, nftr, translation as T, widths as W   # noqa: E402
from textdoc import registros as R                                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit import Font as _FontTest                               # noqa: E402

JP = '\u3053\u3093\u306b\u3061\u306f'  # five kana (escaped: public files carry no source-language text)
HEAD = 'origem\tarquivo\tchave\ttraducao\n'
REC = {'pak/a/b.MSG': {'K1:p0': dict(texto='Hi $_1@w30$WW', info={}, categoria='dialogos', chave='K1:p0'),
                       'K2:p0': dict(texto=JP + '\0' + JP, info={}, categoria='dialogos', chave='K2:p0'),
                       '00001234': dict(texto='x', info={}, categoria='tabelas', chave='00001234')}}


def tsv(text, encoding='utf-8', bom=False):
    d = tempfile.mkdtemp()
    p = Path(d) / 't.tsv'
    raw = text.encode(encoding)
    p.write_bytes((b'\xef\xbb\xbf' if bom else b'') + raw)
    return p


def errors(entries, **kw):
    return [x for x in T.check(entries, REC, **kw) if x[0] == 'error']


class TsvImport(unittest.TestCase):
    def test_minimal(self):
        e = T.read_tsv(tsv(HEAD + 'pak\ta/b.MSG\tK1:p0\tOlá $_1@w30$WW\n'))
        self.assertEqual(e, [('pak', 'a/b.MSG', 'K1:p0', None, 'Olá $_1@w30$WW')])
        self.assertEqual(errors(e), [])

    def test_bom_utf16_and_accents(self):
        line = HEAD + 'pak\ta/b.MSG\tK1:p0\tAção $_1@w30$WW\n'
        for p in (tsv(line, bom=True), tsv(line, 'utf-16')):
            self.assertEqual(T.read_tsv(p)[0][4], 'Ação $_1@w30$WW')
        with self.assertRaises(ValueError):
            T.read_tsv(tsv(line, 'cp1252'))

    def test_escapes_breaks_nul_backslash(self):
        e = T.read_tsv(tsv(HEAD + 'pak\ta/b.MSG\tK2:p0\tA\\nB\\0C\\\\D\\t\n'))
        self.assertEqual(e[0][4], 'A\nB\0C\\D\t')
        # a spreadsheet quotes a cell holding real line breaks (and doubles its quotes)
        e = T.read_tsv(tsv(HEAD.replace('\n', '\r\n') + 'pak\ta/b.MSG\tK2:p0\t"A\r\nB ""x"""\r\n'))
        self.assertEqual(e[0][4], 'A\nB "x"')

    def test_columns_any_order_extra_and_english(self):
        e = T.read_tsv(tsv('note\ttranslation\tkey\tfile\torigin\nzz\tT\tK1:p0\ta/b.MSG\tpak\n'))
        self.assertEqual(e, [('pak', 'a/b.MSG', 'K1:p0', None, 'T')])

    def test_invalid_header(self):
        with self.assertRaises(ValueError) as cm:
            T.read_tsv(tsv('origem\tarquivo\ttexto\npak\ta\tb\n'))
        self.assertIn('chave', str(cm.exception))

    def test_empty_and_explicit_empty(self):
        e = T.read_tsv(tsv(HEAD + 'pak\ta/b.MSG\tK1:p0\t\npak\ta/b.MSG\tK2:p0\t<!empty>\n\n'))
        self.assertEqual(e, [('pak', 'a/b.MSG', 'K2:p0', None, '')])
        self.assertTrue(any('empty translation' in x[3] for x in errors(e)))

    def test_duplicates_invalid_keys_leading_zeros(self):
        e = T.read_tsv(tsv(HEAD + 'pak\ta/b.MSG\tK1:p0\tHi $_1@w30$WW\npak\ta/b.MSG\tK1:p0\tYo $_1@w30$WW\n'
                           'pak\ta/b.MSG\tNOPE\tx\npak\ta/b.MSG\t1234\ty\n'))
        msgs = [x[3] for x in T.check(e, REC)]
        self.assertTrue(any('two different translations' in m for m in msgs))
        self.assertTrue(any('unknown file/key' in m for m in msgs))
        self.assertTrue(any('leading zeros' in m for m in msgs))

    def test_divergent_original(self):
        e = T.read_tsv(tsv('origem\tarquivo\tchave\toriginal\ttraducao\n'
                           'pak\ta/b.MSG\tK1:p0\tHello $_1@w30$WW\tOi $_1@w30$WW\n'))
        self.assertTrue(any('msgid' in x[3] for x in errors(e)))
        self.assertEqual(errors(e, allow_changed_msgid=True), [])

    def test_original_with_escapes_matches(self):
        e = T.read_tsv(tsv('origem\tarquivo\tchave\toriginal\ttraducao\n'
                           f'pak\ta/b.MSG\tK2:p0\t{JP}\\0{JP}\tA\\0B\n'))
        self.assertEqual(errors(e), [])


class Codes(unittest.TestCase):
    O = '$WQ$_0 ' + JP + '$WSB(' + JP + ',' + JP + ')$WZ'

    def test_equivalent(self):
        self.assertEqual(C.compare(self.O, '$WQWhich $_0?$WSB(Yes,No)$WZ'), [])

    def test_choice_options_order_and_window(self):
        self.assertTrue(C.compare(self.O, '$WQ$_0?$WSB(Yes)$WZ'))                 # option lost
        self.assertTrue(C.compare(self.O, '$WQ$_0 $WZ$WSB(Y,N)'))                  # order of window codes
        self.assertTrue(C.compare(self.O, '$_0?$WSB(Y,N)$WZ'))                     # window code lost
        self.assertTrue(C.compare(self.O, '$WQ$_0$WSB(Y,N$WZ'))                    # unclosed
        self.assertTrue(C.compare(self.O, '$WQ$_0$WSB(Y,)$WZ'))                    # empty option

    def test_variables_may_move_but_not_change(self):
        o = '$_2 ' + JP + ' $_0 $?s(a,b) $_1@w30$WW'
        self.assertEqual(C.compare(o, '$_0 gave $?s(him,her) $_1 to $_2.@w30$WW'), [])
        self.assertTrue(C.compare(o, '$_0 $_0 $?s(a,b) $_1@w30$WW'))               # $_2 -> $_0
        self.assertTrue(C.compare(o, '$_0 $?m(a,b) $_1 $_2@w30$WW'))              # other condition
        self.assertTrue(C.compare(o, '$_0 $?s(a) $_1 $_2@w30$WW'))                # option count
        self.assertTrue(C.compare(o, '$_0 $?s(a,b) $_1 $_2$WW@w30'))              # pause after the key wait

    def test_nested_conditions_and_pages(self):
        o = '$?r(a$?r(b,c),d)\0$WW'
        self.assertEqual(C.compare(o, '$?r(x$?r(y,z),w)\0$WW'), [])
        self.assertTrue(C.compare(o, '$?r(x,y)$?r(z,w)\0$WW'))
        self.assertTrue(C.compare(o, '$?r(x$?r(y,z),w)$WW'))                       # page lost

    def test_printf_and_unknown_codes(self):
        self.assertTrue(C.compare('%d x %s', '%s y %d'))
        self.assertEqual(C.compare('%d x %s', 'y %d z %s'), [])
        self.assertTrue(C.compare('%5g', '%d'))
        self.assertEqual(C.compare('50 ' + JP, '50% off'), [])                     # no printf in the original
        self.assertTrue(C.compare('a', 'a $X b'))
        self.assertEqual(C.visible_text('$WQ$_0 hi $WSB(a,b)$WZ'), ' hi a,b)')

    def test_printf_stays_in_its_branch(self):
        bad = [('$?s(%s,ABC)', '$?s(ABC,%s)'), ('%d $?s(a,b)', '$?s(%d a,b)'), ('$?m($?s(%d,x),y)', '$?m($?s(x,%d),y)'),
               ('$WSA(%d G,No)', '$WSA(No,%d G)'), ('$?s(%d a,%d b)', '$?s(%d %d a,b)')]
        for a, b in bad:
            self.assertTrue(C.compare(a, b, True), (a, b))
            self.assertEqual(C.compare(a, a, True), [])
        for a, b in [('$?s(%s abc,x)', '$?s(abc %s!,y)'), ('%d $?s(a %s,b)', 'n %d: $?s(%s z,w)'),
                     ('$_1 %d $?s(a,b)', '$?s(c,d) %d $_1')]:
            self.assertEqual(C.compare(a, b, True), [], (a, b))

    def test_unknown_codes_stay_where_they_are(self):
        self.assertTrue(C.compare('$?s($Xq,b)', '$?s(b,$Xq)'))           # to another branch
        self.assertTrue(C.compare('$Xq a\0b', 'a\0$Xq b'))               # to another page
        self.assertEqual(C.compare('$Xq a', 'a'), [])                    # left out: allowed (a typing mistake)
        self.assertTrue(C.compare('$Xq a', '$Xq$Xq a'))                  # doubled
        self.assertEqual(C.compare('$Xq a b', 'b a $Xq'), [])            # inside its page: allowed, as a substitution
        self.assertEqual(C.compare('$_' + JP, '$_abc'), [])              # what follows the code is text


class FontsAndWidths(unittest.TestCase):
    def setUp(self):
        self.font = _FontTest.make_font(None)          # glyphs 'A' and 'e', advance 5

    def test_font_rules(self):
        fonts = {'F': nftr.reachable(self.font)}
        rules = [('F', lambda f, r: True, 'error', 'test font')]
        rec = {'pak/a.NAM': {'c1': dict(texto='A', info={}, categoria='tabelas', chave='c1')}}
        p = T.check([('pak', 'a.NAM', 'c1', None, 'Ae')], rec, fonts=fonts, font_rules=rules)
        self.assertEqual([x for x in p if x[0] == 'error'], [])
        p = T.check([('pak', 'a.NAM', 'c1', None, 'AeZ')], rec, fonts=fonts, font_rules=rules)
        self.assertTrue(any('F cannot draw Z' in x[3] for x in p))
        new = nftr.add_glyphs(self.font, {'Z': dict(rows=['1111', '..1.', '.1..', '1111'], left=0, width=4,
                                                     advance=5)})
        p = T.check([('pak', 'a.NAM', 'c1', None, 'AeZ')], rec, fonts={'F': nftr.reachable(new)}, font_rules=rules)
        self.assertEqual([x for x in p if x[0] == 'error'], [])

    def test_widths(self):
        recs = {'pak/a.MSG': {'k': dict(texto='AAA\nAe$WSB(e,AAAA)', chave='k', categoria='dialogos')}}
        ch = W.Checker({'F': self.font}, [('g', lambda f, r: True, 'F')], recs, sub_chars=3)
        self.assertEqual(ch.limits[('g', 'F')], 20)               # option 'AAAA' = 4 x 5 px
        self.assertEqual(ch.check('pak/a.MSG', recs['pak/a.MSG']['k'], 'AAAA'), [])
        self.assertEqual(ch.check('pak/a.MSG', recs['pak/a.MSG']['k'], 'AAAAe')[0][0], 'warning')
        self.assertEqual(ch.check('pak/a.MSG', recs['pak/a.MSG']['k'], 'A' * 52)[0][0], 'error')   # > 256 px
        self.assertEqual(ch.check('pak/a.MSG', recs['pak/a.MSG']['k'], 'AA$_0')[0][0], 'warning')  # estimate
        self.assertEqual(list(W.lines('a$WPb\0c$?s(xx,y)')),
                         [(0, 0, 'a', 0), (0, 1, 'b', 0), (1, 0, 'cxx', 0)])


class ReportsAndProvenance(unittest.TestCase):
    def test_empty_report_is_written(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'r.tsv'
            p.write_text('old\nstale\n', encoding='utf-8')
            R.gravar(p, [], campos=['a', 'b'])
            self.assertEqual(p.read_text(encoding='utf-8').strip(), 'a\tb')

    def test_po_header_source(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x.po'
            p.write_text('msgid ""\nmsgstr ""\n"X-Origem: pak\\n"\n"X-Arquivo: a.MSG\\n"\n'
                         '"X-Source-SHA256: abc\\n"\n\nmsgctxt "k"\nmsgid "a"\nmsgstr "b"\n', encoding='utf-8')
            self.assertEqual(T.po_header(p)['X-Source-SHA256'], 'abc')
            entries, sources = T.read_translations(Path(d))
            self.assertEqual(sources, {str(p): 'abc'})
            self.assertEqual(entries, [('pak', 'a.MSG', 'k', 'a', 'b')])


class BuildOutputs(unittest.TestCase):
    def run15(self, *args):
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(TOOLS / '15_montar_rom.py'), *args],
                           capture_output=True, text=True, cwd=str(TOOLS))
        return r.returncode, r.stdout + r.stderr

    def test_refuses_existing_outputs_and_the_original(self):
        with tempfile.TemporaryDirectory() as d:
            rom = Path(d) / 'orig.nds'
            rom.write_bytes(b'\0' * 64)
            (Path(d) / 'new.bps').write_bytes(b'x')                 # only the patch exists
            code, out = self.run15('t.po', f'--rom={rom}', f'--out={Path(d) / "new.nds"}', '--bps')
            self.assertNotEqual(code, 0)
            self.assertIn('refusing to overwrite', out)
            self.assertFalse((Path(d) / 'new.nds').exists())
            code, out = self.run15('t.po', f'--rom={rom}', f'--out={rom}')
            self.assertIn('original ROM', out)
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()), ['new.bps', 'orig.nds'])


class GuessedFont(unittest.TestCase):
    def test_wider_than_the_screen_is_a_warning_when_the_font_is_a_guess(self):
        font = _FontTest().make_font()
        recs = {'pak/a.NAM': {'c1': dict(texto='Ae', chave='c1', info={})}}
        for extra, level in (((), 'error'), (('warning',), 'warning')):
            c = W.Checker({'x.NFTR': font}, [('names', lambda f, r: True, 'x.NFTR', *extra)], recs)
            self.assertEqual([x[0] for x in c.check('pak/a.NAM', recs['pak/a.NAM']['c1'], 'A' * 80)], [level])


class Levels(unittest.TestCase):
    """Step 14 says only what it really did (resumo.json: level, checks, not_checked). Synthetic project, no game data."""
    KEY = ('pak', 'a/b.MSG', 'K1:p0')

    def setUp(self):
        self.V = importlib.import_module('14_validar_traducao')
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / 'saida'
        self.sha = 'ab' * 32
        (self.out / 'textos_origem').mkdir(parents=True)
        R.gravar(self.out / 'textos_origem/todos.tsv',
                 [dict(categoria='dialogos', origem='pak', arquivo='a/b.MSG', chave='K1:p0', deslocamento='0',
                       traduzivel='sim', texto='Ae', info={})])
        self.step('textos_origem/resumo.json')
        self.step('referencias_nam/nam_references.json')

    def step(self, rel):
        p = self.out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({'_provenance': {'source': {'rom_sha256': self.sha}}}), encoding='utf-8')

    def extraction(self, font=True):
        ext = self.root / 'ext'
        (ext / 'rom').mkdir(parents=True)
        (ext / 'manifesto.json').write_text(json.dumps({'sha256': self.sha}), encoding='utf-8')
        if font:
            (ext / 'rom/F.NFTR').write_bytes(_FontTest().make_font())
        return {'rom': str(ext / 'rom'), 'pak': str(ext / 'pak')}

    def run_it(self, *opt, text='eA', source=True, fs=None, limits='checked', extra=None):
        from kit import namecodes as N
        po = self.root / 't.tsv'
        src = f'\t{self.sha}' if source else ''
        po.write_text('origem\tarquivo\tchave\ttraducao' + ('\tsource_sha256' if source else '') +
                      f'\n{self.KEY[0]}\t{self.KEY[1]}\t{self.KEY[2]}\t{text}{src}\n', encoding='utf-8')
        P = self.V.P
        with mock.patch.object(self.V, 'SAIDA', self.out), mock.patch.object(P, 'FONTES', fs or {'rom': 'nowhere'}), \
                mock.patch.object(P, 'ARQUIVOS_DE_FONTE', ('rom/F.NFTR',) + (extra or ()), create=True), \
                mock.patch.object(P, 'ROM_ORIGINAL', '', create=True), \
                mock.patch.object(P, 'FONTES_DO_TEXTO', None, create=True), \
                mock.patch.object(P, 'LARGURAS', [('all', lambda f, r: True, 'F.NFTR')], create=True), \
                mock.patch.object(self.V, 'conferir_extracao', lambda fs: dict(extra=[], missing=[])), \
                mock.patch.object(self.V.namecodes, 'name_limits', lambda *a: N.NameLimits(limits, 'why' * (limits != 'checked'))), \
                contextlib.redirect_stdout(io.StringIO()):
            self.V.run([str(po), *opt])
        return json.loads((self.out / 'validacao/resumo.json').read_text(encoding='utf-8'))

    def test_without_rom_and_extraction_only_the_text_was_read(self):
        r = self.run_it(limits='unavailable')
        self.assertEqual((r['status'], r['level']), ('ok', []))
        self.assertEqual(r['checks']['texts'], 'ok')
        for c in ('provenance', 'fonts', 'widths', 'name_limits', 'dry_run'):
            self.assertTrue(r['checks'][c].startswith('not run'), (c, r['checks'][c]))
            self.assertIn(c, r['not_checked'])
        self.assertIn('structural', r['not_checked'])

    def test_complete_text_and_structural(self):
        r = self.run_it(fs=self.extraction())
        self.assertEqual(r['level'], ['text', 'structural'], r['checks'])
        self.assertEqual([c for c, s in r['checks'].items() if s != 'ok'], ['dry_run'])

    def test_every_gap_takes_the_level_away(self):
        fs = self.extraction()
        for kw, opt, level, check in (
                ({}, ['--no-fonts'], ['structural'], 'fonts'), ({}, ['--no-widths'], ['structural'], 'widths'),
                (dict(limits='incompatible'), [], ['structural'], 'name_limits'),
                (dict(limits='corrupt'), [], ['structural'], 'name_limits'),
                (dict(extra=('rom/MISSING.NFTR',)), [], ['structural'], 'fonts'),
                (dict(source=False), [], ['text'], 'provenance'),
                (dict(text='$WW'), [], ['structural'], 'texts')):
            r = self.run_it(*opt, fs=fs, **kw)
            self.assertEqual(r['level'], level, (kw, opt, r['checks']))
            self.assertNotEqual(r['checks'][check], 'ok')
            self.assertIn(check, r['not_checked'])

    def test_load_addresses(self):
        from types import SimpleNamespace as NS
        rom = NS(reg={'arm9': {'ram': 0x02000000}}, overlays={'9': [{'id': 0, 'ram': 0x02280000}]})
        cfg = {'rom/sys/arm9.bin': dict(base=0x02000000), 'rom/sys/overlay9/overlay9_0000.bin': dict(base=0x02280000)}
        self.assertEqual(self.V.check_addresses(NS(rom=rom), cfg), [])
        rom.overlays['9'][0]['ram'] += 0x20
        self.assertIn('0x02280020', self.V.check_addresses(NS(rom=rom), cfg)[0][3])
        rom.overlays['9'] = []
        self.assertIn('not in this ROM', self.V.check_addresses(NS(rom=rom), cfg)[0][3])

    def test_other_source_is_not_structural(self):
        fs = self.extraction()
        self.sha = 'cd' * 32
        self.step('textos_origem/resumo.json')
        self.assertEqual(self.run_it(fs=fs)['checks']['provenance'], 'errors')
        r = self.run_it('--allow-other-source', fs=fs)
        self.assertTrue(r['checks']['provenance'].startswith('partial'))
        self.assertEqual(r['level'], ['text'])


if __name__ == '__main__':
    unittest.main()
