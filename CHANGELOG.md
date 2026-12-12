# Changelog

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
