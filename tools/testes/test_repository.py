"""Publication audit of the repository itself (runs only when tools/ sits inside the public repository).

Checks, with no game data:
- no game files, ROMs, patches, translations or extracted images (by extension), nothing larger than 5 MB;
- no source-language (Japanese) characters in data, docs or tools, except the files that hold character-range
  regexes or escaped test strings (listed below);
- no local absolute paths (C:\\..., /home/<name>/..., /Users/<name>/...) and no e-mail addresses;
- every relative link in the Markdown files points to a file or folder that exists.
Inside a git clone the audit looks at what git would really publish: tracked, staged and untracked files that
.gitignore does not block, and the CONTENT of the index (a file can be clean on disk and staged with something else).
"""
import fnmatch
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
ROOT = TOOLS.parent
IS_PUBLIC = TOOLS.name == 'tools' and (ROOT / 'README.md').is_file() and (ROOT / 'LICENSE').is_file()

FORBIDDEN_EXT = {'.nds', '.srl', '.pak', '.nftr', '.nut', '.msg', '.nam', '.set', '.arr', '.ncgr', '.ncbr', '.nclr', '.nscr', '.sdat',
                 '.tex', '.po', '.pot', '.mo', '.bps', '.ips', '.xdelta', '.vcdiff', '.bak', '.tmp', '.sav', '.dsv'}
IMAGE_EXT = {'.png', '.bmp', '.gif', '.jpg', '.jpeg'}
JP = re.compile(r'[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uff66-\uff9f]')
JP_ALLOWED = ('tools/leitores.py', 'tools/05_verificacao_profunda.py')
LOCAL = re.compile(r'(?<![A-Za-z])[A-Z]:\\Users\\|(?<![A-Za-z])C:[\\/][A-Za-z]|/home/[a-z][^/\s]*/|/Users/[A-Za-z][^/\s]*/')
EMAIL = re.compile(r'[\w.+-]+@(?!users\.noreply\.github\.com)[\w-]+\.[\w.]+')
TEXT_EXT = {'.py', '.md', '.tsv', '.json', '.txt', '.yml', '.yaml', '.svg', '.csv'}
LINK = re.compile(r'\]\(([^)\s]+)\)')


def ignored_patterns():
    """Patterns of the repository's .gitignore (directory patterns end with '/'; '!' negations are not used here)."""
    gi = ROOT / '.gitignore'
    if not gi.is_file():
        return []
    return [l.strip() for l in gi.read_text(encoding='utf-8').splitlines() if l.strip() and not l.startswith(('#', '!'))]


def is_ignored(rel, patterns):
    """True when git would not commit this path: a user who ran the tools has extraido/, saida/, ROMs, .po files…
    in the folder, and the audit is about what can be published, not about the user's local work."""
    parts = rel.split('/')
    for pat in patterns:
        if pat.endswith('/'):
            if any(fnmatch.fnmatchcase(c, pat[:-1].lstrip('/')) for c in parts[:-1]):
                return True
        elif fnmatch.fnmatchcase(parts[-1], pat) or fnmatch.fnmatchcase(rel, pat.lstrip('/')):
            return True
    return False


def git_files(root):
    """(files git would publish, tracked files that .gitignore names) in a clone; (None, []) outside one. A file that
    is already tracked still goes to the server when .gitignore starts to name it."""
    if not (Path(root) / '.git').exists() or not shutil.which('git'):
        return None, []

    def ls(*a):
        r = subprocess.run(['git', '-C', str(root), '-c', 'core.quotepath=off', 'ls-files', '-z', *a],
                           capture_output=True, check=True)
        return [x for x in r.stdout.decode('utf-8').split('\0') if x]
    return (sorted(set(ls('--cached')) | set(ls('--others', '--exclude-standard'))),
            sorted(ls('--cached', '-i', '--exclude-standard')))


def index_blobs(root) -> dict:
    """{path: bytes} of every file in the git INDEX (what the next commit takes), which may differ from the disk."""
    r = subprocess.run(['git', '-C', str(root), '-c', 'core.quotepath=off', 'ls-files', '-s', '-z'],
                       capture_output=True, check=True)
    entries = []
    for x in r.stdout.decode('utf-8').split('\0'):
        if x:
            info, path = x.split('\t', 1)
            mode, blob, _stage = info.split()
            if mode != '160000':
                entries.append((path, blob))
    if not entries:
        return {}
    r = subprocess.run(['git', '-C', str(root), 'cat-file', '--batch'], capture_output=True, check=True,
                       input=''.join(f'{b}\n' for _, b in entries).encode())
    out, pos = {}, 0
    for path, _ in entries:
        end = r.stdout.index(b'\n', pos)
        size = int(r.stdout[pos:end].split()[2])
        out[path] = r.stdout[end + 1:end + 1 + size]
        pos = end + 2 + size
    return out


def content_problems(rel, data: bytes) -> list:
    """Reasons why this content must not be published: source-language text, local paths, e-mails, a text column."""
    ext = Path(rel).suffix.lower()
    if ext in FORBIDDEN_EXT or ext == '.bin' or (ext in IMAGE_EXT and not rel.startswith('docs/img/')):
        return [f'{rel}: forbidden file type']
    if len(data) > 5_000_000:
        return [f'{rel}: larger than 5 MB']
    if ext not in TEXT_EXT:
        return []
    t, out = data.decode('utf-8', 'ignore'), []
    if rel not in JP_ALLOWED and not rel.startswith('tools/textdoc/') and JP.search(t):
        out.append(f'{rel}: source-language text')
    if rel != 'tools/testes/test_repository.py':
        out += [f'{rel}: {m.group(0)}' for m in (LOCAL.search(t), EMAIL.search(t)) if m]
    if rel.startswith('data/') and ext == '.tsv':
        head = t.split('\n', 1)[0].rstrip('\r').split('\t')
        out += [f'{rel}: column {c}' for c in ('texto', 'traducao', 'msgid', 'msgstr', 'text', 'translation') if c in head]
    return out


def files():
    published, _ = git_files(ROOT)
    if published is not None:
        for rel in published:
            if (ROOT / rel).is_file():
                yield ROOT / rel, rel
        return
    patterns = ignored_patterns()
    for f in ROOT.rglob('*'):
        rel = f.relative_to(ROOT).as_posix()
        if f.is_file() and not rel.startswith('.git/') and '__pycache__' not in rel and not is_ignored(rel, patterns):
            yield f, rel


@unittest.skipUnless(IS_PUBLIC, 'runs inside the public repository only')
class Publication(unittest.TestCase):
    def test_gitignore_blocks_game_files(self):
        """Every forbidden extension and the tools' output folders are ignored by git."""
        patterns = ignored_patterns()
        falta = [e for e in sorted(FORBIDDEN_EXT | {'.bin', '.png'}) if not is_ignored(f'x/a{e}', patterns)]
        falta += [d for d in ('extraido', 'saida') if not is_ignored(f'{d}/a.txt', patterns)]
        self.assertEqual(falta, [])

    def test_no_game_files(self):
        bad = [rel for f, rel in files() if f.suffix.lower() in FORBIDDEN_EXT
               or (f.suffix.lower() in IMAGE_EXT and not rel.startswith('docs/img/'))
               or (f.suffix.lower() == '.bin') or f.stat().st_size > 5_000_000]
        self.assertEqual(bad, [])

    def test_no_source_language_text(self):
        bad = [rel for f, rel in files() if f.suffix in TEXT_EXT and rel not in JP_ALLOWED
               and not rel.startswith('tools/textdoc/') and JP.search(f.read_text(encoding='utf-8', errors='ignore'))]
        self.assertEqual(bad, [])

    def test_no_local_paths_or_emails(self):
        bad = []
        for f, rel in files():
            if f.suffix in TEXT_EXT:
                t = f.read_text(encoding='utf-8', errors='ignore')
                for rx in (LOCAL, EMAIL):
                    m = rx.search(t)
                    if m and rel != 'tools/testes/test_repository.py':
                        bad.append(f'{rel}: {m.group(0)}')
        self.assertEqual(bad, [])

    def test_git_index(self):
        """The bytes the next commit takes, not only the disk; and nothing tracked against .gitignore."""
        published, forced = git_files(ROOT)
        if published is None:
            self.skipTest('not a git clone')
        self.assertEqual(forced, [])
        self.assertEqual([p for rel, data in index_blobs(ROOT).items() for p in content_problems(rel, data)], [])

    def test_content(self):
        self.assertEqual([p for f, rel in files() for p in content_problems(rel, f.read_bytes())], [])

    def test_markdown_links(self):
        bad = []
        for f, rel in files():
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

    def test_staged_content_and_forced_files_are_seen(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)

            def git(*a):
                subprocess.run(['git', '-C', str(t), '-c', 'core.autocrlf=false', *a], check=True, capture_output=True)
            git('init', '-q')
            (t / '.gitignore').write_text('*.po\nsaida/\n', encoding='utf-8')
            (t / 'data').mkdir()
            (t / 'data/a.tsv').write_text('key\ttexto\n1\t\u3053\u3093\n', encoding='utf-8')
            (t / 'x.po').write_text('x', encoding='utf-8')
            git('add', '.gitignore', 'data/a.tsv')
            git('add', '-f', 'x.po')
            (t / 'data/a.tsv').write_text('key\n1\n', encoding='utf-8')          # clean on disk only
            (t / 'saida').mkdir()
            (t / 'saida/b.txt').write_text('private', encoding='utf-8')          # ignored: not published
            published, forced = git_files(t)
            self.assertEqual(published, ['.gitignore', 'data/a.tsv', 'x.po'])
            self.assertEqual(forced, ['x.po'])
            found = [p for rel, d in index_blobs(t).items() for p in content_problems(rel, d)]
            self.assertIn('data/a.tsv: source-language text', found)
            self.assertIn('data/a.tsv: column texto', found)
            self.assertIn('x.po: forbidden file type', found)
            self.assertEqual(content_problems('data/a.tsv', (t / 'data/a.tsv').read_bytes()), [])

    def test_content_rules(self):
        self.assertTrue(content_problems('docs/a.md', b'see C:\\Users\\someone\\x'))
        self.assertTrue(content_problems('docs/a.md', b'write to someone@example.org'))
        self.assertEqual(content_problems('docs/a.md', b'D:\\dumps\\mm3.nds and plain text'), [])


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
