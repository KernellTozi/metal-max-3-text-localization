# Metal Max 3 — text documentation and localization toolkit (Japanese)

[![tests](https://github.com/KernellTozi/metal-max-3-text-localization/actions/workflows/tests.yml/badge.svg)](https://github.com/KernellTozi/metal-max-3-text-localization/actions/workflows/tests.yml)

A technical map of **the text found** in *Metal Max 3* (Nintendo DS, Kadokawa Games, 2010), extracted byte by byte from the original Japanese game.

It exists to help fans translate the game into **any language**, from the original ROM to a translated ROM and a patch:

```
ROM → extraction → .pot → (your translation) → .po → checks → rebuilt ROM → .bps / .xdelta patch
```

### What this repository is, and is not

- It is a **technical reference** (formats, control codes, limits, where each text lives) and an **optional
  toolkit**. The knowledge in `docs/` is useful even if you never run our code.
- The chain above is **one way** to use it, not a required method. Keep your own prompts, tools, text manager,
  programming language, AI agent or half-finished translation, and take only the parts you need: one step
  ([docs/TOOLS_MAP.md](docs/TOOLS_MAP.md)), one Python module ([docs/MODULES.md](docs/MODULES.md)), or only the
  documentation.
- It does not choose a target language, a translation tool or an AI system for you, and it does not teach
  translation itself. Its job is to spare you from rediscovering how the game works inside.
- Every claim says how strong its evidence is ([docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md)). A complete translation
  made with these tools
  ([Brazilian Portuguese](https://github.com/KernellTozi/metal-max-3-pt-br)) has been built and played; what that
  showed is in [docs/IN_GAME_LIMITS.md](docs/IN_GAME_LIMITS.md).

Everything the readers and scans found is located here: dialogue, speaker and window names, system and battle messages, item, enemy, skill and vehicle names, descriptions, the adventure guide, WANTED information, staff credits, strings inside the executable and its overlays, the DS menu title and the text drawn inside images. Each text has the key that finds it in its file. The docs also cover the file formats, the control codes and the size limits you need to put a translation back.

> **This repository does not contain the game, and it does not contain the game's text.** It holds documentation, tools and a text map (IDs, addresses, sizes, codes, hashes). The tools regenerate the Japanese text from **your own legally obtained copy**.

---

## Contents

| Folder | What is in it |
|---|---|
| [`docs/`](docs/) | [Tools map](docs/TOOLS_MAP.md) · [Using the modules](docs/MODULES.md) · [File formats](docs/FILE_FORMATS.md) · [Control codes](docs/CONTROL_CODES.md) · [Translation guide](docs/TRANSLATION_GUIDE.md) · [Putting a translation back](docs/REINSERTION.md) · [Graphics](docs/GRAPHICS.md) · [Executable strings](docs/EXECUTABLE_STRINGS.md) · [Tools for translators](docs/TRANSLATOR_TOOLS.md) · **[In-game limits](docs/IN_GAME_LIMITS.md)** · [Known issues](docs/KNOWN_ISSUES.md) · [Testing](docs/TESTING.md) · [Text in images](docs/TEXT_IN_IMAGES.md) · [Sources and hashes](docs/SOURCES.md) · [Data dictionary](docs/DATA_DICTIONARY.md) |
| [`tools/`](tools/) | Python tools (standard library; Pillow only for the optional contact sheets). They unpack the ROM, redo the whole extraction, export gettext templates, check a translation, edit images, rebuild the ROM, make patches and check a translated build for leftovers. `tools/mm3.py` runs any step by name. Synthetic self-tests in `tools/testes/`, run by GitHub Actions on Windows and Linux. |
| [`data/`](data/) | The data files, all **without the text**: <ul><li>map of all 25,913 texts (file, key, offset, bytes, pages, codes, script label, hash);</li><li>inventory of the 15,181 files;</li><li>coverage proof;</li><li>control-code census;</li><li>what each name code stands for (file and key);</li><li>size budgets;</li><li>list of images with text.</li></ul> |

### What is *not* included, and how to get it

To respect the rights holders, the Japanese text itself is not published. Running the tools on your own copy (a few minutes) creates it in `saida/`:

| Not included | What it is | Created by |
|---|---|---|
| `saida/textos_origem/todos.tsv` + one TSV per category | Every text, with its key, offset and notes | `tools/02_exportar.py` |
| `saida/locale/ja_JP/**/*.pot` | gettext templates ready for Poedit/Weblate (165 files, 25,913 entries) | `tools/03_gerar_pot.py` |
| Transcriptions of the images with Japanese | The words drawn in each image | listed in [`data/texturas_com_texto.tsv`](data/texturas_com_texto.tsv); transcribe from the image itself (`tools/09_folhas_de_contato.py` draws contact sheets) |

Every row of [`data/mapa_de_textos.tsv`](data/mapa_de_textos.tsv) carries a `sha1_texto` hash. It is the SHA-1 of the unescaped text, first 12 hex digits, so you can confirm that your export matches ours line by line.

The tools and data use Portuguese names (`dialogos`, `chave`, `arquivo`…); [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) translates every one.

## The numbers

![Japanese characters per category](docs/img/original_por_categoria.svg)

| Category | Texts | Characters (no line breaks) | Where |
|---|---:|---:|---|
| Dialogue | 16,632 pages (10,916 IDs, 65 files) | 365,659 | `xls/npc/pack_data.pak/*.MSG` |
| Speaker and window names | 335 | 1,771 | `NAME` section of `.MSG` |
| System, battle, shop and WANTED messages | 1,829 | 35,426 | 6 `xls/data/*.NAM` files |
| Name lists (items, enemies, skills, vehicles, titles…) | 2,412 | 19,535 | 14 `xls/data/*.NAM` files |
| Descriptions and adventure guide | 1,543 | 31,204 | `SETUMEI_*.SET`, `GUIDE_*.NAM` |
| Staff credits | 497 | 5,344 | `STAFF_LIST.ARR` |
| Executable strings | 1,295 | 17,055 | ARM9 (1,286), 3 ARM9 overlays (9). 648 of them are Shift-JIS, nearly all development text |
| DS menu title | 6 | 132 | banner (6 languages) |
| Script literals (flags, debug, sample code) | 686 | 11,957 | `Script/**/*.NUT` (Squirrel 3) |
| Internal map ID list | 390 | 2,727 (ASCII) | `MAP_INFOA.NAM` |
| Development notes | 288 | 6,139 | `.TXT`, `.BAT` |
| Text in images | 217 images with Japanese (+117 with other letters, 94 with numbers, 13 logos) | — | [docs/TEXT_IN_IMAGES.md](docs/TEXT_IN_IMAGES.md) |

- **Total:** 25,913 texts in 165 files (25,523 without the 390 internal map IDs, which are never shown; this is the total that `progress` counts), out of 15,181 files read: the loose NitroFS files and executable parts (header, banner, ARM9, ARM7, overlays) and 15,168 members of the `pack_data.pak` packages.
- **Script labels:** the dialogue ID is the CRC32 of an ASCII script label, and each `.MSG` file **carries its own labels**: all 16,632 dialogue pages have their exact label.
- **Names by number:** character, place, item, enemy and WANTED names appear in dialogue as codes (`$nn12`, `$nc3`…), about 7,700 times. [`data/nomes_por_codigo.tsv`](data/nomes_por_codigo.tsv) says which string each one is.
- **Control codes:** 403 distinct forms (the numbered name codes are most of them), 12,188 occurrences.
- **Window:** 99% of dialogue pages have at most 3 lines of 16 full-width characters.

## How we checked that nothing was left out

1. **Every file** was listed (15,181 files) and scanned byte by byte for UTF-16LE, Shift-JIS and UTF-8. The scan also covers the inside of BLZ (executable and overlays), LZ10/LZ11 and the game's `NCPS` container (175 package members).
2. Every format that holds text has its own reader. Each reader follows the file's structure (IDs, pointers, tables) instead of guessing.
3. For every file, the Japanese characters found by the raw scan were compared with those exported by the readers ([`data/cobertura.tsv`](data/cobertura.tsv)). Result: **no file has more Japanese characters found by the scan than exported**, outside the binary files reviewed as noise, within what a byte scan can see (text drawn in images is covered by step 6 below; text built at run time from codes is not text in the files).
4. A deeper pass (`tools/05_verificacao_profunda.py`) re-scanned 15,180 files (all but the sound archive) and found 3,324 compressed blocks embedded in other files. It also searched the 5 executables for strings in other encodings. It also follows, since 1.1.0, every pointer of the program to the text it leads to. That last check found 27 texts that the shape filters had missed (short labels such as `HP` and `OK`, a text of one kanji, three shop names in Shift-JIS…); they are now exported. What is left in its report was reviewed: debug formats and machine code.
5. **Coverage by byte ranges** (`tools/12_auditoria_cobertura.py`): character counts alone could match by chance, so every exported record is read back at its offset (25,913 of 25,913 identical), the exported byte ranges are merged, and every Japanese character the raw scan finds outside them must be in a reviewed file or a reviewed span. Result, over the 209 files where the raw scan finds Japanese-looking characters: 163 proven by ranges, 46 reviewed as noise (estimated, by format), 0 unexplained. What is actually **shown** in game (script literals, executable strings without a direct pointer) still depends on playing: see [KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md).
6. Text drawn in images has no bytes to find, so all 10,877 images were inspected visually through contact sheets: 10,706 3D textures (`.TEX`) plus the 2D `NCGR`/`NCBR`/`NSCR` screens ([docs/TEXT_IN_IMAGES.md](docs/TEXT_IN_IMAGES.md)).

## Quick start

Requirements: Python 3.11+ and your own dump of the game (check it against [docs/SOURCES.md](docs/SOURCES.md)). Pillow is needed only for the contact sheets.

```powershell
python -X utf8 -B tools/00_extrair_rom.py "D:\path\your_dump.nds"   # NitroFS, packages, BLZ -> extraido/
python -X utf8 -B tools/01_inventario.py          # inventory and raw scan
python -X utf8 -B tools/02_exportar.py            # all texts -> saida/textos_origem/ (+ coverage proof)
python -X utf8 -B tools/11_nomes_por_codigo.py    # what $nn12, $nc3... stand for
python -X utf8 -B tools/03_gerar_pot.py           # gettext templates -> saida/locale/ja_JP/
python -X utf8 -B tools/04_codigos_e_medidas.py   # control-code census and size budgets
```

`tools/projeto.py` expects the extracted folders in `extraido/` next to the `tools` folder (the default output of `00_extrair_rom.py`). Then follow the [translation guide](docs/TRANSLATION_GUIDE.md) and [REINSERTION.md](docs/REINSERTION.md) to build your translation. The short version is in [QUICKSTART.md](QUICKSTART.md).

**Status:** every step from extraction to patch is implemented and technically validated (synthetic tests and a full round trip on the ROM). That includes images and longer executable strings. **No translated build made with these tools has been played yet**: see [KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md) for what is proven and what is still pending.

The same steps by name: `python -X utf8 -B tools/mm3.py help`.

| Script | Purpose |
|---|---|
| `00_extrair_rom.py` | Unpacks the ROM: NitroFS, ARM9/overlays (BLZ), every `pack_data.pak` |
| `01_inventario.py` | Lists every file; raw scan for Japanese text |
| `02_exportar.py` | Exports every text by format and proves coverage. Pass `origin=folder … --saida name` to export a translated build |
| `03_gerar_pot.py` | One `.pot` per game file (`msgctxt` = key, `msgid` = Japanese) |
| `04_codigos_e_medidas.py` | Control-code census and per-category size budgets |
| `05_verificacao_profunda.py` | Deep pass: embedded compressed blocks, other encodings, executable pointers (both ways: how each string is reached, and pointed text that is not in the export) |
| `06_residuos.py` | Lists every Japanese leftover in a translated build, classified by visibility |
| `07_volumes.py` | Text volume per category, with SVG charts (original vs. a translation, if given) |
| `08_montar_publico.py` | Builds this public folder and checks it contains no game text; exits with an error otherwise (maintainers only) |
| `09_folhas_de_contato.py` | Decodes every `.TEX` and `NCGR/NCBR/NSCR/NCLR` image into contact sheets (needs Pillow) |
| `10_classificar_imagens.py` | Builds the images-with-text table from the visual review (maintainers) |
| `11_nomes_por_codigo.py` | Which string each name code (`$nn12`, `$nc3`, `$ni5`, `$ne2`, `$nw7`, `$nt4`) stands for |
| `12_auditoria_cobertura.py` | Coverage proof by byte ranges: every record read back at its offset, every Japanese character outside the export accounted for |
| `13_referencias_nam.py` | Finds the tables that point into the `.NAM` string pools (needed before 14/15) |
| `14_validar_traducao.py` | Checks `.po`/TSV translations and does a full build in memory:<ul><li>provenance;</li><li>control-code structure;</li><li>fonts;</li><li>widths in pixels;</li><li>names cut by a short buffer.</li></ul> |
| `15_montar_rom.py` | Builds the translated ROM and `.bps`/`.xdelta` patches. It stages them, checks them, and never overwrites. |
| `16_ida_e_volta.py` | Round trip on your ROM:<ul><li>identity rebuilds;</li><li>a pseudo-translation of every string, read back;</li><li>executable strings relocated and followed through their pointers.</li></ul> |
| `17_graficos.py` | Exports images to PNG, single or in batch. Rebuilds `.TEX`, `NCGR`, `NCBR`, `NSCR` and `NCLR` from edited PNGs. |
| `18_traducao.py` | For translators:<ul><li>progress;</li><li>repeated texts;</li><li>glossary;</li><li>context as JSON lines;</li><li>dialogue grouped by map, speaker or event.</li></ul> |
| `mm3.py` | One entry point for every step |

## The things translators miss most

1. **Dialogue speaks of people and places by number.** `$nn12` is a character name kept in the ARM9, `$nc3` a place, `$ni5` an item. Translate the name once, in its own table, and keep the code in the line ([CONTROL_CODES.md](docs/CONTROL_CODES.md#names-by-number)). Enemy and WANTED names inserted this way are **cut after 11 characters** by the game code.
2. **Choices are text inside a control code.** `$WSB(…,…)` and `$WSA(…,…,…)` show their arguments as menu options: translate them, keep the commas.
3. **The executable has 1,295 strings.** 647 are UTF-16 (character and place names, options menu, save/load, naming screen, shops, minigames); the other 648 are Shift-JIS development text (sound test list, script errors, kinds of shops), mostly internal.
4. **Many labels are pictures, not text** (edit them with `tools/17_graficos.py`):
   - the battle command list and the field menu;
   - the status, equipment, shop and garage headings;
   - the town names on the 12 town maps;
   - the terminal screens;
   - the minigame titles and tables;
   - the 28 WANTED posters, with the monster's name drawn on each one.
5. **The fonts have no accented Latin letters.** The four `NFTR` fonts hold the same 7,111 characters: ASCII, kana, kanji and full-width forms, plus a few signs. Any European translation needs new glyphs (see the guide).
6. **The program cuts names and texts.** A page of dialogue has room for 60 characters, an item name for 11, a description for 61, a speech line for 233 pixels: [docs/IN_GAME_LIMITS.md](docs/IN_GAME_LIMITS.md) lists every limit found, with addresses.
7. **The ROM is almost full.** About 875 KiB of the 64 MiB chip are free. The toolkit reuses the room of the files it moves, and tells you if a build still grows past the original size.

## License

| Part | License |
|---|---|
| Code and tools (`tools/`, including `tools/kit/`, `tools/textdoc/`, `tools/mm3doc/` and `tools/testes/`) | [MIT](LICENSE) |
| Documentation (`*.md`, `docs/`) and research data (`data/`) | [CC BY 4.0](docs/LICENSE-DOCS.md) |

Copyright (c) 2026 Kernell Tozi and contributors. Credit the effective author of each contribution (see the Git history).

**These licenses cover only the work written for this project.** *Metal Max 3* and everything in it (program, text,
graphics, fonts, music) belong to KADOKAWA and their licensors. Nothing here grants any right over that
property, and nothing here allows sharing ROMs, files extracted from the game, the game's text, or translation files
that contain it. Distribute translations as patches (`.bps`/`.xdelta`), which hold only your changes; whether that is
allowed where you live is your responsibility.

### Third-party components

None are included. The tools use only the Python standard library; Pillow (optional, for contact sheets) is not
bundled. The CI workflow uses GitHub's own `checkout` and `setup-python` actions and installs the `xdelta3` program
from the Linux distribution, only to check the patches. The compressors and patch formats are our own code, written from public format descriptions: Nintendo DS
LZ10/LZ11 and backward LZ (BLZ) as documented by the DS homebrew community, BPS (created by Near), and VCDIFF
(IETF RFC 3284).

## Credits and legal

- Created and maintained by **Kernell Tozi**, with contributors, as an independent fan project.
- **AI assistance:** much of the code, tests and documentation was written with AI coding assistants (Claude Code,
  Codex and ChatGPT), under the maintainer's direction and review. Every result stated here comes from a test or a
  check that was actually run and recorded. Where a claim is a guess, it is marked as one
  ([KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md)).
- *Metal Max* is a trademark of its owner, KADOKAWA. This is a non-commercial fan work with no affiliation with the
  rights holders. No game data, text or assets are distributed here.
