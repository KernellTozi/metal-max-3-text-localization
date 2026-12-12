"""Publication audit: the ONE set of rules for what may be published in this repository. Used by the tests
(testes/test_repository.py, which the CI runs) and by the maintainer's step 08. Nothing is ever deleted or changed.

audit(root) looks at everything that git would publish, each thing in its own state:
- tracked       files of the index, as they are on the disk;
- staged        the CONTENT of the index (what the next commit takes: it can differ from the disk);
- untracked     files on the disk that .gitignore does not block (`git add .` would take them);
- forced        files in the index that .gitignore names (they would still be published);
- ignored       only counted: the user's own work (extraido/, saida/, ROMs, .po...), never published by git.
Outside a git clone every file of the folder counts, except those that .gitignore names.
Not covered: commits made earlier and not pushed yet (look at `git log -p` if something wrong was ever committed).

Rules (content_problems): no game files, ROMs, patches, translations, saves, backups or extracted images (by extension,
and by content: a file that is not UTF-8 text is refused unless it is an image of docs/img/); nothing larger than 5 MB;
no source-language (Japanese) characters, except in the files that hold character ranges; no local absolute path, no
e-mail address, no credential; no text column in the tables of data/.
Run it alone:  python -X utf8 -B tools/kit/audit.py [folder]
"""
from __future__ import annotations

import fnmatch
import re
import shutil
import subprocess
import sys
from pathlib import Path

FORBIDDEN_EXT = {'.nds', '.srl', '.pak', '.nftr', '.nut', '.msg', '.nam', '.set', '.arr', '.ncgr', '.ncbr', '.nclr', '.nscr', '.sdat',
                 '.tex', '.po', '.pot', '.mo', '.bps', '.ips', '.xdelta', '.vcdiff', '.bak', '.tmp', '.sav', '.dsv', '.bin',
                 '.zip', '.7z', '.rar', '.gz'}
IMAGE_EXT = {'.png', '.bmp', '.gif', '.jpg', '.jpeg'}
MAX_SIZE = 5_000_000
JP = re.compile(r'[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uff66-\uff9f]')
JP_ALLOWED = ('tools/leitores.py', 'tools/05_verificacao_profunda.py', 'tools/textdoc/')     # character ranges, no text
LOCAL = re.compile(r'(?<![A-Za-z])[A-Z]:\\Users\\|(?<![A-Za-z])C:[\\/][A-Za-z]|/home/[a-z][^/\s]*/|/Users/[A-Za-z][^/\s]*/')
EMAIL = re.compile(r'[\w.+-]+@(?!users\.noreply\.github\.com)[\w-]+\.[\w.]+')
SECRET = re.compile(r'\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}|\bAKIA[0-9A-Z]{16}\b|\bsk-[A-Za-z0-9_-]{24,}|'
                    r'-----BEGIN [A-Z ]*PRIVATE KEY-----')
RULE_EXAMPLES = ('tools/testes/test_repository.py',)             # holds fake paths and addresses to test the rules
TEXT_COLUMNS = ('texto', 'traducao', 'msgid', 'msgstr', 'text', 'translation')


def content_problems(rel: str, data: bytes, extra=()) -> list:
    """Reasons why this content must not be published. extra = [compiled pattern] of the maintainer."""
    ext = Path(rel).suffix.lower()
    image = ext in IMAGE_EXT and rel.startswith('docs/img/')
    if ext in FORBIDDEN_EXT or (ext in IMAGE_EXT and not image):
        return [f'{rel}: forbidden file type']
    if len(data) > MAX_SIZE:
        return [f'{rel}: larger than 5 MB']
    if image:
        return []
    try:
        t = data.decode('utf-8')
    except UnicodeDecodeError:
        return [f'{rel}: not a text file (a game file with another name?)']
    if '\0' in t:
        return [f'{rel}: not a text file (a game file with another name?)']
    out = []
    if not rel.startswith(JP_ALLOWED) and JP.search(t):
        out.append(f'{rel}: source-language text')
    if rel not in RULE_EXAMPLES:
        out += [f'{rel}: {m.group(0)}' for m in (LOCAL.search(t), EMAIL.search(t)) if m]
        out += [f'{rel}: looks like a credential'] if SECRET.search(t) else []
    out += [f'{rel}: {rx.pattern}' for rx in extra if rx.search(t)]
    if rel.startswith('data/') and ext == '.tsv':
        head = t.split('\n', 1)[0].rstrip('\r').split('\t')
        out += [f'{rel}: column {c}' for c in TEXT_COLUMNS if c in head]
    return out


def ignored_patterns(root) -> list:
    """Patterns of the .gitignore (directory patterns end with '/'; '!' negations are not used here)."""
    gi = Path(root) / '.gitignore'
    if not gi.is_file():
        return []
    return [x.strip() for x in gi.read_text(encoding='utf-8').splitlines() if x.strip() and not x.startswith(('#', '!'))]


def is_ignored(rel: str, patterns) -> bool:
    """True when git would not take this path (used only outside a clone)."""
    parts = rel.split('/')
    for pat in patterns:
        if pat.endswith('/'):
            if any(fnmatch.fnmatchcase(c, pat[:-1].lstrip('/')) for c in parts[:-1]):
                return True
        elif fnmatch.fnmatchcase(parts[-1], pat) or fnmatch.fnmatchcase(rel, pat.lstrip('/')):
            return True
    return False


def is_clone(root) -> bool:
    return (Path(root) / '.git').exists() and bool(shutil.which('git'))


def _git(root, *a, stdin=None) -> bytes:
    return subprocess.run(['git', '-C', str(root), '-c', 'core.quotepath=off', *a], capture_output=True, check=True,
                          input=stdin).stdout


def git_state(root) -> dict:
    """{tracked, untracked, forced, ignored, changed}: lists of paths. changed = index and disk differ."""
    def ls(*a):
        return sorted({x for x in _git(root, 'ls-files', '-z', *a).decode('utf-8').split('\0') if x})
    return dict(tracked=ls('--cached'), untracked=ls('--others', '--exclude-standard'),
                forced=ls('--cached', '-i', '--exclude-standard'), ignored=ls('--others', '-i', '--exclude-standard'),
                changed=ls('--modified'))


def index_blobs(root) -> dict:
    """{path: bytes} of every file in the git INDEX (what the next commit takes), which may differ from the disk."""
    entries = []
    for x in _git(root, 'ls-files', '-s', '-z').decode('utf-8').split('\0'):
        if x:
            info, path = x.split('\t', 1)
            mode, blob, _stage = info.split()
            if mode != '160000':
                entries.append((path, blob))
    if not entries:
        return {}
    raw = _git(root, 'cat-file', '--batch', stdin=''.join(f'{b}\n' for _, b in entries).encode())
    out, pos = {}, 0
    for path, _ in entries:
        end = raw.index(b'\n', pos)
        size = int(raw[pos:end].split()[2])
        out[path] = raw[end + 1:end + 1 + size]
        pos = end + 2 + size
    return out


def published_files(root) -> list:
    """Paths on the disk that git would publish (or, outside a clone, that .gitignore does not name)."""
    root = Path(root)
    if is_clone(root):
        st = git_state(root)
        return [x for x in sorted({*st['tracked'], *st['untracked']}) if (root / x).is_file()]
    pats = ignored_patterns(root)
    rels = (f.relative_to(root).as_posix() for f in sorted(root.rglob('*')) if f.is_file())
    return [r for r in rels if not r.startswith('.git/') and '__pycache__' not in r and not is_ignored(r, pats)]


def audit(root, extra=()) -> dict:
    """{problems: [...], state: {name: number of files}}. A problem says in which state the content was found."""
    root, extra = Path(root), list(extra)
    files = published_files(root)
    disk = {rel: content_problems(rel, (root / rel).read_bytes(), extra) for rel in files}
    if not is_clone(root):
        return dict(problems=[p for x in disk.values() for p in x], state=dict(files=len(files)))
    st = git_state(root)
    tracked = set(st['tracked'])
    out = [f'{p} [{"tracked" if rel in tracked else "untracked, not ignored"}]' for rel, x in disk.items() for p in x]
    out += [f'{rel}: in the index although .gitignore names it [forced]' for rel in st['forced']]
    for rel, data in index_blobs(root).items():
        out += [f'{p} [staged]' for p in content_problems(rel, data, extra) if p not in disk.get(rel, ())]
    return dict(problems=out, state={k: len(v) for k, v in st.items()})


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
    r = audit(root)
    print(r['state'])
    print('\n'.join(r['problems']) or 'audit: ok')
    sys.exit(1 if r['problems'] else 0)


if __name__ == '__main__':
    main()
