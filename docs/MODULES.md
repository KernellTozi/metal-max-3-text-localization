# Using the modules on their own

Every module of `tools/kit/` and `tools/textdoc/` can be imported without the rest of the pipeline. None of them
reads `projeto.py`, the extraction or `saida/`: they take bytes and text, and give bytes and text back. Use only
what you need, from your own scripts or your own tool chain.

```python
import sys; sys.path.insert(0, 'tools')          # from the root of this repository
```

Every `python` example below is synthetic and runs as is: `tools/testes/test_docs_examples.py` executes each
one. The synthetic file builders come from the tests (`tools/testes/test_kit.py`). With the real game,
you would read the bytes of an extracted file instead.

Reliability words: see [TOOLS_MAP.md](TOOLS_MAP.md#tools-map-what-each-tool-needs-makes-and-depends-on).

| Module | What it does | Reliability |
|---|---|---|
| `kit/textfmt.py` | read and rebuild every text container: `.MSG`, `.NAM`, `.SET`, `STAFF_LIST.ARR`, `.NUT`, banner | validated |
| `kit/translation.py` | read `.po`/`.tsv`, check them against the export, plan the changes of a whole build | validated |
| `kit/codes.py` | parse and compare the control codes of a text | validated |
| `kit/widths.py` | line widths in pixels with the game fonts | validated · spacing rules seen in game · estimates for substitutions |
| `kit/lz.py` | LZ11, `NCPS`, BLZ of an exact size, RLE compressors | validated |
| `kit/pak.py` | read and rebuild `.pak` packages | validated |
| `kit/nftr.py` | read fonts, add glyphs | validated · glyphs are drawn by hand |
| `kit/gfx.py`, `kit/png.py` | textures and 2D screens to pixels and back; PNG | validated · pending (video memory) |
| `kit/patch.py` | BPS and VCDIFF (xdelta) make/apply | validated (second decoder in tests, `xdelta3` in CI) |
| `kit/exerefs.py` | every kind of reference from code to a string address | validated (search) · hypothesis (base + offset) |
| `kit/exepack.py` | replace executable strings in place, repack a run and move its pointers | validated · experimental in game |
| `kit/audit.py` | what may be published: files, git index and untracked files checked with one set of rules | validated |
| `kit/rombuild.py` | rebuild a DS ROM from replaced files (ARM9 BLZ, overlays, PAK members), placing files that grow | validated |
| `kit/namecodes.py` | what `$nn12`, `$nc3`, `$ni5`… stand for, from the tables of the ARM9 | validated (tables) |
| `textdoc/` | generic helpers: raw scans, records TSV, compression readers, pointers, `.pot` writer | validated |

## Control codes: `kit/codes.py`

```python
from kit import codes
print(codes.compare('$_0 got $?s(a,b)!@w30$WW', '$_0 received $?s(x,y)!@w30$WW'))   # [] = same structure
print(codes.compare('$?s($_0,$_1)', '$?s($_1,$_0)'))      # a problem: the branches swapped their variables
print(codes.compare('$nn003 is here', '$nn3 esta aqui'))   # [] = the game reads the number, zeros do not matter
print(codes.visible_text('$WQ$_0 hello$WZ'))               # ' hello'
```

`compare(original, translation)` returns a list of problems (empty = safe). The module also knows the conditional
codes `$?s(…)`, `$?m(…)`, `$?r(…)` of related games; no text of this game uses them, so do not add them to a translation. Rules: [CONTROL_CODES.md](CONTROL_CODES.md).

## Line widths: `kit/widths.py`

```python
from kit import widths
six_px = lambda s: 6 * len(s)                        # with the game: lambda s: font.width(s, gap=1, space=6)
for page, line, text, substitutions in widths.lines('First line\nSecond $?s(one,three)', six_px):
    print(page, line, text, substitutions)           # a condition counts with its widest branch
```

`font = widths.Font(nftr_bytes)`; `gap` and `space` are the spacing of the program, which the font does not know
([IN_GAME_LIMITS.md](IN_GAME_LIMITS.md) §2).
`widths.Checker(fonts, rules, records)` measures the widest original line of each group and checks a translation
against it (used by step 14).

## Translations from any tool: `kit/translation.py`

```python
import tempfile
from pathlib import Path
from kit import translation
d = Path(tempfile.mkdtemp())
(d / 'mine.tsv').write_text('origin\tfile\tkey\ttranslation\nrom\tfoo.MSG\t0x1234:p0\tHello\n', encoding='utf-8')
entries, sources = translation.read_translations(d)  # .po and .tsv, any folder layout
print(entries)                                       # [(origin, file, key, original or None, translation)]
print(sources)                                       # ROM SHA-256 named by each file, or None = not verifiable
```

Optional provenance for a TSV: a `source_sha256` column, or a side file `<name>.tsv.source.json` with
`{"rom_sha256": "...", "export_sha256": "..."}`. Neither is required.

## Text containers: `kit/textfmt.py`

```python
from kit import textfmt
from testes.test_kit import make_msg                 # synthetic .MSG builder
msg = make_msg([(0x1234, ['Hello', 'World'])])       # LABL (labels), TCRC (their CRC32) and TEXT
print(textfmt.msg_strings(msg))                      # {'00001234:p0': 'Hello', '00001234:p1': 'World'}
new, report = textfmt.msg_rebuild(msg, {'00001234:p1': 'Everyone'})
print(textfmt.msg_strings(new), report)
print(textfmt.kind('pak/xls/npc/T01.pak/000_T01.MSG'))   # which reader/writer a path uses: 'msg'
```

Every format has `<format>_strings(bytes)` and `<format>_rebuild(bytes, {key: text})`; a rebuild with no change
gives the same bytes. `.NAM` pools also need the reference fields (step 13) to move strings safely.

## Compression: `kit/lz.py` and `textdoc/compressao.py`

```python
from kit import lz
from textdoc import compressao
data = b'abcabcabcabc' * 20
packed = lz.compress_lz11(data)
print(compressao.lz11(packed) == data)               # decompressors are in textdoc.compressao
print(compressao.ncps(lz.pack_ncps(b'hello')))       # the game's NCPS wrapper (header + LZ11)
```

`compress_blz_exact(image, total, min_raw)` rebuilds the ARM9 into its original stored size.

## Packages: `kit/pak.py`

```python
from kit import pak
from testes.test_kit import Pak                      # synthetic .pak builder
package = Pak().make([b'A' * 40, b'', b'C' * 7])
new = pak.rebuild(package, {1: b'new member'})       # {member index: new bytes}
print([m['size'] for m in pak.members(new)])         # [40, 10, 7]
```

## Fonts: `kit/nftr.py`

```python
from kit import nftr
from testes.test_kit import Font                     # synthetic 4x4 font with 'A' and 'e'
font = Font().make_font()
z = dict(rows=['1111', '..1.', '.1..', '1111'], left=0, width=4, advance=5)
font2 = nftr.add_glyphs(font, {'Z': z})
print(ord('Z') in nftr.reachable(font2), nftr.advance(font2, ord('Z')))   # True 5
```

## Name codes: `kit/namecodes.py`

```python
from kit import namecodes
print(namecodes.LIMITS)                                # {'ne': 11, 'nw': 11, 'nt': 15}: characters that fit the buffer
r = namecodes.name_limits({'rom': 'missing', 'pak': 'missing'}, {})
print(r.status, '-', r.reason)                         # unavailable: nothing was verified
print(namecodes.limit_message('A very long name', (11, '$ne1')))
```

`namecodes.resolve({'rom': folder, 'pak': folder})` reads the tables of your extraction and returns the file and key
behind every code ([CONTROL_CODES.md](CONTROL_CODES.md#names-by-number)). It first checks that the code of your ARM9
really refers to those tables, and raises `NameTableError` (`status`: `unavailable`, `incompatible`, `corrupt`) when it
does not. `name_limits` gives the same answer as a status: only `checked` means that the limits are complete.

## Patches: `kit/patch.py`

```python
from kit import patch
src, dst = b'hello world' * 100, b'hello there' * 100
print(patch.apply_bps(src, patch.make_bps(src, dst)) == dst)
print(patch.apply_vcdiff(src, patch.make_vcdiff(src, dst)) == dst)   # .xdelta files (RFC 3284)
```

## Executable strings: `kit/exerefs.py` and `kit/exepack.py`

```python
import struct
from kit.exerefs import Program
from kit import exepack
BASE, KEY = 0x02000000, 'rom/sys/arm9.bin'
data, recs, pos = bytearray(0x400), {}, 0x400
for n, s in enumerate(['Attack', 'Defend']):           # two UTF-16 strings and a pointer table at 0x100
    recs[f'0x{BASE + pos:08X}'] = dict(texto=s, deslocamento=pos, info={'codificacao': 'utf-16le'})
    struct.pack_into('<I', data, 0x100 + 4 * n, BASE + pos)
    data += s.encode('utf-16-le') + b'\0\0'
    pos = len(data) + (-len(data) % 4)
    data += b'\0' * (pos - len(data))
data += b'\0' * 16
print(Program([(KEY, bytes(data), BASE)]).kinds(BASE + 0x400))     # every kind of reference to the first string
files, report, pointers = exepack.repack_program({KEY: bytes(data)}, {KEY: BASE}, {KEY: recs},
                                                 {KEY: {list(recs)[0]: 'Attack!!', list(recs)[1]: 'Def'}})
print(report, pointers)                               # the run was laid out again; 1 pointer moved
```

Before writing, `exepack` checks every string of the run against the bytes really found (address, original
bytes, encoding, terminator, alignment, overlap), and refuses to move a string that any reference other than a
direct pointer reaches. `protected=[(file, start, end, what, pointers_allowed)]` names places that must not be written
(`kit/translation.py` `exe_guard` lists those of this game). Limits: [EXECUTABLE_STRINGS.md](EXECUTABLE_STRINGS.md).

## ROM rebuild: `kit/rombuild.py`

```text
from kit.rombuild import Build
build = Build(Path('your.nds').read_bytes())
build.put('pak/xls/npc/T01.pak/000_T01.MSG', new_msg_bytes)   # paths as in the extraction (step 00)
new_rom = build.result()                                      # verified: nothing else in the ROM changes
```

When a file grows, `Build` writes it after the used area. If that would pass the size of the original ROM, it also
reuses the room of the files that moved (`place_files`):

```python
from kit.rombuild import place_files
sizes = {1: 0x300, 2: 0x380}                           # file id -> new size
print(place_files(sizes, 0x1480, 0x8000, []))          # room at the end: one after the other
print(place_files(sizes, 0x1480, 0x1800, [(0x400, 0xC00)]))      # nearly full: the freed room is used
```

`tools/testes/test_patches.py` builds a small synthetic ROM; `tools/16_ida_e_volta.py` shows a complete use.

## Generic helpers: `textdoc/`

```python
from textdoc import varredura, registros
print(varredura.utf16('\u3053\u3093\u306b\u3061\u306f'.encode('utf-16-le')))   # [(offset, text)] of a raw scan
print(registros.esc('a\nb\0c'), registros.desesc('a\\nb\\0c') == 'a\nb\0c')     # escapes of every TSV
```

`textdoc` is game-independent (it came from a generic text-extraction method): scans in UTF-8, UTF-16,
Shift-JIS, EUC and custom tables, LZ10/LZ11/BLZ/Yaz0 readers, pointer-table search, record TSVs and `.pot`
writing.
