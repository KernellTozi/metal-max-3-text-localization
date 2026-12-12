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
| Executable strings longer than their slot | partial | inside their run, with direct pointers only ([EXECUTABLE_STRINGS.md](docs/EXECUTABLE_STRINGS.md)); moving strings to new space needs the memory map |
| Line widths in pixels | partial | per font and per group, against the widest original line; real window sizes are not mapped |
| Which font draws which screen | open | all four fonts hold the same characters, so the data cannot tell |
| `.NAM` reference tables | partial | 4,770 of 4,808 strings |
| Font glyphs | partial | adding works and is checked; glyphs must be drawn by hand |
| Tools for translators | done | step 18 and `tools/mm3.py` ([TRANSLATOR_TOOLS.md](docs/TRANSLATOR_TOOLS.md)) |
| Name buffers in memory | partial | the copies made by `$ne`, `$nw` and `$nt` are known; menus and battle are not |
| Which script literals and table strings players actually see | open | needs in-game checks |
| A translated build played from start to end | open | the only real proof |
