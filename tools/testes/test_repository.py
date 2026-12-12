"""Publication audit of the repository itself (runs only when tools/ sits inside the public repository), and tests of
the audit on small repositories made here. The rules live in kit/audit.py: step 08 uses the same ones.

Also checked here: every relative link in the Markdown files points to a file or folder that exists.
"""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
from kit import audit as A  # noqa: E402

ROOT = TOOLS.parent
IS_PUBLIC = TOOLS.name == 'tools' and (ROOT / 'README.md').is_file() and (ROOT / 'LICENSE').is_file()
LINK = re.compile(r'\]\(([^)\s]+)\)')


@unittest.skipUnless(IS_PUBLIC, 'runs inside the public repository only')
class Publication(unittest.TestCase):
    def test_gitignore_blocks_game_files(self):
        """Every forbidden extension and the tools' output folders are ignored by git."""
        patterns = A.ignored_patterns(ROOT)
        falta = [e for e in sorted(A.FORBIDDEN_EXT | {'.png'}) if not A.is_ignored(f'x/a{e}', patterns)]
        falta += [d for d in ('extraido', 'saida') if not A.is_ignored(f'{d}/a.txt', patterns)]
        self.assertEqual(falta, [])

    def test_audit(self):
        """Tracked files, untracked files that git would take, and the content of the index."""
        self.assertEqual(A.audit(ROOT)['problems'], [])

    def test_markdown_links(self):
        bad = []
        for rel in A.published_files(ROOT):
            f = ROOT / rel
            if f.suffix != '.md':
                continue
            text = re.sub(r'```.*?```', '', f.read_text(encoding='utf-8'), flags=re.S)
            for link in LINK.findall(text):
                if re.match(r'[a-z]+:', link) or link.startswith('#'):
                    continue
                target = (f.parent / link.split('#', 1)[0]).resolve()
                if not target.exists():
                    bad.append(f'{rel} -> {link}')
        self.assertEqual(bad, [])


@unittest.skipUnless(shutil.which('git'), 'git is not installed')
class AuditTools(unittest.TestCase):
    """The audit itself, on a small repository made here."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.t = Path(tmp.name)
        self.git('init', '-q')
        self.put('.gitignore', '*.po\nsaida/\n')
        self.git('add', '.gitignore')

    def git(self, *a):
        subprocess.run(['git', '-C', str(self.t), '-c', 'core.autocrlf=false', *a], check=True, capture_output=True)

    def put(self, rel, content):
        p = self.t / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content if isinstance(content, bytes) else content.encode('utf-8'))

    def problems(self, **kw):
        return A.audit(self.t, **kw)['problems']

    def test_every_state_is_seen(self):
        self.put('data/a.tsv', 'key\ttexto\n1\t\u3053\u3093\n')
        self.put('x.po', 'x')
        self.git('add', 'data/a.tsv')
        self.git('add', '-f', 'x.po')
        self.put('data/a.tsv', 'key\n1\n')                       # clean on the disk only
        self.put('saida/b.txt', 'private \u3053')                 # ignored: not published
        self.put('new.md', 'made in C:\\Users\\someone\\x')       # untracked: `git add .` would take it
        found = self.problems()
        for want in ('data/a.tsv: source-language text [staged]', 'data/a.tsv: column texto [staged]',
                     'x.po: forbidden file type [tracked]', 'x.po: in the index although .gitignore names it [forced]'):
            self.assertIn(want, found)
        self.assertTrue([p for p in found if p.startswith('new.md') and p.endswith('[untracked, not ignored]')])
        self.assertFalse([p for p in found if 'saida' in p])
        self.assertEqual(A.git_state(self.t)['ignored'], ['saida/b.txt'])
        self.assertTrue((self.t / 'saida/b.txt').is_file())        # nothing is deleted

    def test_dirty_on_the_disk_clean_in_the_index(self):
        self.put('a.md', 'fine')
        self.git('add', 'a.md')
        self.assertEqual(self.problems(), [])
        self.put('a.md', 'someone@example.org')
        self.assertEqual(self.problems(), ['a.md: someone@example.org [tracked]'])

    def test_deleted_on_the_disk_still_in_the_index(self):
        self.put('a.md', 'someone@example.org')
        self.git('add', 'a.md')
        (self.t / 'a.md').unlink()
        self.assertEqual(self.problems(), ['a.md: someone@example.org [staged]'])

    def test_maintainer_patterns(self):
        self.put('a.md', 'a private name')
        self.assertEqual(len(self.problems(extra=[re.compile('private name')])), 1)

    def test_outside_a_clone(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / '.gitignore').write_text('saida/\n', encoding='utf-8')
            (t / 'saida').mkdir()
            (t / 'saida/a.txt').write_text('\u3053', encoding='utf-8')
            (t / 'b.txt').write_text('\u3053', encoding='utf-8')
            self.assertEqual(A.audit(t)['problems'], ['b.txt: source-language text'])

    def test_content_rules(self):
        bad = {'docs/a.md': b'see C:\\Users\\someone\\x', 'docs/b.md': b'write to someone@example.org',
               'LICENSE': b'token ghp_' + b'a1' * 18, 'notes': b'/home/someone/x', 'a.nds': b'', 'a.PNG': b'', 'a.sav': b'',
               'a.zip': b'', 'rom.txt': b'\xff\x00\x80game', 'b.txt': b'a\0b', 'big.txt': b'a' * 5_000_001,
               'x.cfg': '\u3053'.encode()}
        for rel, d in bad.items():
            self.assertTrue(A.content_problems(rel, d), rel)
        for rel, d in {'docs/a.md': b'D:\\dumps\\mm3.nds and plain text', 'docs/img/a.png': b'\x89PNG\xff',
                       'tools/textdoc/x.py': '\u3053'.encode(),
                       'docs/c.md': b'1+a@users.noreply.github.com'}.items():
            self.assertEqual(A.content_problems(rel, d), [], rel)


class EmptyReports(unittest.TestCase):
    """Reports are rewritten even when empty, with provenance first (comum.gravar_json / limpar_relatorios)."""

    def test_gravar_json_and_cleanup(self):
        import json
        import sys
        import tempfile
        sys.path.insert(0, str(TOOLS))
        import comum
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / 'old_problems.tsv').write_text('stale\n', encoding='utf-8')
            comum.limpar_relatorios(t)
            self.assertFalse((t / 'old_problems.tsv').exists())
            comum.gravar_json(t / 'r.json', {'problems': []}, {'tool_version': 'x', 'source_rom_sha256': None})
            d = json.loads((t / 'r.json').read_text(encoding='utf-8'))
            self.assertEqual(list(d)[0], '_provenance')
            self.assertEqual(d['problems'], [])


if __name__ == '__main__':
    unittest.main()
