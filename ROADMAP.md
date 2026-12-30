# Roadmap

Ordered by how much each item blocks a translation. Status words: done, partial, open.

| Item | Status | Notes |
|---|---|---|
| Text extraction with coverage proof (counts and byte ranges) | done | steps 00–02, 05, 12 |
| `.pot` export, `.po`/TSV import and checks | done | steps 03, 14; TSV from spreadsheets (UTF-8/UTF-16, quoted cells) |
| Structural check of control codes | done | `kit/codes.py`: windows, pages, choices, nested conditions, substitutions, printf |
| Names by number (`$nn12` → string) | done | step 11, from the tables in the ARM9 |
| Provenance from the ROM to the patch | done | SHA-256 in every report; mismatches refused by step 14 |
| Rebuild of every text format, PAK, NCPS, ARM9/overlays, ROM, patches | done | steps 15, 16; [REINSERTION.md](docs/REINSERTION.md) |
| Pictures with text (`.TEX`, `NCGR`/`NCBR`/`NSCR`/`NCLR`) | done | step 17 ([GRAPHICS.md](docs/GRAPHICS.md)); video-memory limits of larger tile sets are not checked; tile set of 4 unused-looking screens unknown |
| Executable strings longer than their slot | partial | inside their run, with direct pointers only ([EXECUTABLE_STRINGS.md](docs/EXECUTABLE_STRINGS.md)); an area that a translation can reuse is known ([IN_GAME_LIMITS.md](docs/IN_GAME_LIMITS.md) §5), the toolkit does not use it by itself |
| Line widths in pixels | partial | per font and per group, with the spacing of the program; the speech window is measured, the others use the widest original line |
| Which font draws which screen | partial | seen in game: `ITEM` in the title menu and most lists, `WTD16` in the WANTED names; a complete list is missing |
| `.NAM` reference tables | partial | 4,771 of 4,808 strings |
| Font glyphs | partial | adding works and is checked; glyphs must be drawn by hand |
| Tools for translators | done | step 18 and `tools/mm3.py` ([TRANSLATOR_TOOLS.md](docs/TRANSLATOR_TOOLS.md)) |
| Name buffers in memory | partial | step 14 checks the copies made by `$ne`, `$nw` and `$nt`; the other sizes found are in [IN_GAME_LIMITS.md](docs/IN_GAME_LIMITS.md) |
| Which script literals and table strings players actually see | open | needs in-game checks |
| A translated build played | partial | a complete translation was built and played by its translator; not proven screen by screen |
