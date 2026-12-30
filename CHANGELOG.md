# Changelog

## 1.1.1 — 2026-12-30 — one-letter words, secure area

Found by the round trip of the other game, right after 1.1.0. No key changed.

### Fixed

- **Nine words of one letter** (man, woman, father, dog, drink, two sizes and others) were flagged as possible data, and
  step 14 refused their translation. They are words of the game, checked by hand (`projeto.EXE_CONFIRMADOS`), and the strings next to
  them can now be relocated.
- **A pointer in the secure area** (the first 0x4000 bytes of the ARM9) cannot be rewritten: such a run is now refused with that
  reason, instead of failing at the end of the build. One run of this game has one (`0x021007A8`).

### Tests

- 2 new synthetic tests (163 in all). Step 16 grows the first string of a run that can grow: runs that start with a one-letter word
  are now tested too. The full round trip was run again: 0 failures.

## 1.1.0 — 2026-12-30 — what a complete translation taught us

A complete translation (Japanese to Brazilian Portuguese,
[published as patches](https://github.com/KernellTozi/metal-max-3-pt-br)) was built with this toolkit and played. This
version brings back every correction that it needed: texts left out, wrong explanations, limits of the program and
defects of the tools. No key of 1.0.1 changed: a translation made with it still loads.

### New

- **[docs/IN_GAME_LIMITS.md](docs/IN_GAME_LIMITS.md)**: the limits of the program, with addresses and how each one is known. 60
  characters per page of dialogue, names cut at 11, descriptions at 61, notices at 42; the names of the party that
  write over the next field of the save when they are too long; spacing of each kind of text; the usable width of the
  speech window; what must not be done to the fonts; an area of the program that can be reused; a defect of the
  original battle; texts that nobody sees.
- **27 executable strings** that were left out: labels already in Latin letters or signs in the original (`HP`, `OK`…), a
  text of one kanji, and Shift-JIS texts that the shape filter refused. 25,913 texts, 1,295 in the executables.
- **Step 05 follows the pointers in the other direction** and lists pointed text that is not in the export
  (`apontados_fora_da_exportacao.tsv`).
- New warnings in step 14: `@xNNN` to be worked out again, ASCII `%`.

### Fixed

- **`@xNNN` was explained wrong.** It is not a column: it steps back NNN pixels from the end of the text already drawn. A
  translation has to change the number, and step 14 refused that. It is now a warning.
- **Widths** (`kit/widths.py`): the program adds 1 pixel after every character and gives the space 6 pixels in the speech
  window. Both were ignored, so a line of 35 letters came out about 35 pixels too short. The speech window (233 pixels) is
  now a limit of its own.
- **`SYSMSG_MESSAGE.NAM` could not grow past 64 KB of offsets**, because a disputed field kept it from being repacked. The
  boundaries of the class names and of the skills are now decided (step 13), and a complete translation fits. 4,771 of
  4,808 strings reached.
- **Images** (step 17, `kit/gfx.py`): a compressed texture whose compressed and original sizes are equal was read as if it were
  not compressed. 42 textures of this game were exported as garbage. An indexed PNG is now imported by index, not by
  colour: two palette entries of the same colour are no longer mixed.
- **Executable strings** (`kit/exerefs.py`, `kit/exepack.py`): two new kinds of reference, `table_base` and `code_word`, stop a
  relocation that would break the program. Neither was found in this game; both exist in *Metal Max 2: Reloaded*.
- **ROM larger than 64 MiB** (`kit/rombuild.py`): the final check stopped the build because of the padding after the old end. That
  area is now checked for what it is: only files of the ROM or `0xFF`.
- **The `ITEM` and `WTD16` fonts** are no longer a guess: what each one draws was seen in game.

### Tests

- 17 new synthetic tests, one or more per correction (`test_corrections.py`; 161 in all).
- The texts, images and fonts of that translation were built again with this version: 21,403 texts, 67,069,332 bytes: it
  fits the original chip.
- The full round trip: 0 failures ([docs/TESTING.md](docs/TESTING.md)).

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
