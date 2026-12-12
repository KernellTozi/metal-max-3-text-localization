# Changelog

## 1.0.1 — 2026-12-11

Corrections only. Keys and offsets of the texts did not change.

### Text

- **15 strings removed: they were not text.** 14 were machine code that reads as two or three Shift-JIS characters, one
  was an ASCII name read as UTF-16. If you translated one of them, step 14 now says `unknown file/key`. Totals: 25,886
  texts, 1,268 in the executable.
- A pointer that falls in the middle of a longer text no longer starts a second, cut copy of it.

### Toolkit

- **Validation levels say only what was done.** Step 14 listed `text` and `structural` even without the extraction or with
  `--no-fonts`. Now a level needs all its checks to run without errors, `checks` tells the state of each one, and step 15
  copies that result instead of assuming it. The text can still be checked without the ROM, and now also without the
  extracted folders.
- **Name limits are never silently skipped.** When the tables behind `$ne`, `$nw` and `$nt` cannot be read, step 14 gives
  the reason (`unavailable`, `incompatible`, `corrupt`) instead of finding no limit. The tables are used only if the code
  of the ARM9 refers to them, and each entry must lead to the start of a string. Limits count UTF-16 units. The warning for
  `$nt` is corrected: a title that is too long is not cut, it loses its end mark.
- **printf formats and unknown codes keep their branch.** `%s` moved from one option of a choice or condition to another was
  accepted; so was an unknown code of the original that was doubled or moved to another page.
- **Relocation of executable strings** (`--allow-exe-repack`, still optional and experimental) refuses a pointer word that
  lies in a text, in a known table or in bytes written by the same build, and compares the whole program at the end.
- Load addresses in `projeto.py` are compared with the ROM; offsets reviewed by hand are used only where the same bytes
  are found.
- Files that grow: data after the used area that is not padding is counted when the room of the ROM is computed.
- **One publication audit** (`tools/kit/audit.py`) for the tests and for step 08: disk, untracked files and git index;
  binary files with a text name and credentials are refused too. Step 08 no longer deletes old folders: it lists what
  is left over.

### Tests

- 144 synthetic tests (126 in 1.0.0). 18 of the new ones do not pass on 1.0.0 (some because they call functions that did not exist).
- Round trip on the original ROM: 24,623 strings pseudo-translated, 0 wrong; 50 runs relocated, 484 pointers followed.

### Documentation

- [docs/SOURCES.md](docs/SOURCES.md): what explains, and what does not, the difference between our dump and the public
  hashes. No other dump was available, so compatibility with one is still not proven.

## 1.0.0 — 2026-12-11

First public version.

### Text

- 25,901 texts in 165 files, each with a stable key and its offset; coverage proof by counts (step 02) and by byte ranges
  (step 12).
- Exact script label for all 16,632 dialogue pages, read from the `LABL` section of the `.MSG` files.
- Names by number (`$nn12`, `$nc3`, `$ni5`, `$ne2`, `$nw7`, `$nt0`): which string each one is, and how long it may be
  (step 11).
- Executable strings that a plain NUL-to-NUL search misses: those that follow a data field or an ASCII name, and those
  made only of full-width letters and digits.
- Control-code census, size budgets, inventory of the 15,181 files, list of the 441 images with text (10,877 inspected).

### Toolkit

- `.po`/TSV import with checks of control codes, fonts, widths and name lengths (step 14); writers for every text
  format, the packages, the executables and the ROM; `.bps` and `.xdelta` patches (step 15).
- Files that grow reuse the room of the files that moved, because the original ROM is almost full.
- Longer executable strings inside their run, with their pointers (`--allow-exe-repack`).
- Images to PNG and back: `.TEX`, `NCGR`, `NCBR`, `NSCR`, `NCLR` (step 17).
- Tools for translators: progress, repeated texts, glossary, context, grouping (step 18).
- Round trip on the original ROM (step 16): 24,638 strings pseudo-translated, 0 wrong.

### Tests

- 126 synthetic tests; GitHub Actions on Windows and Linux, Python 3.11 and 3.13.
- Nothing is gameplay-confirmed yet: [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md).
