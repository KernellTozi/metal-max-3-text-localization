# Translation guide

A practical path from the Japanese game to a translated build.

## 0. What you need

- Your own dump of the Japanese game; see [SOURCES.md](SOURCES.md).
- Python 3.11+ (standard library only; Pillow only for contact sheets).
- A gettext editor (Poedit, Weblate, Lokalize…) or a spreadsheet, an image editor that keeps indexed palettes, a DS emulator.

## 1. Extract everything

```powershell
python -X utf8 -B tools/00_extrair_rom.py "D:\path\your_dump.nds"
python -X utf8 -B tools/01_inventario.py
python -X utf8 -B tools/02_exportar.py
python -X utf8 -B tools/11_nomes_por_codigo.py
python -X utf8 -B tools/03_gerar_pot.py
python -X utf8 -B tools/13_referencias_nam.py
python -X utf8 -B tools/04_codigos_e_medidas.py
```

`saida/textos_origem/` gets one TSV per category, and `saida/locale/ja_JP/` gets one `.pot` per game file.

## 2. Decide what to translate (and in which order)

| Priority | Category (`categoria`) | Entries | Notes |
|---|---|---:|---|
| 1 | Name lists (`tabelas`) | 2,412 | Items, enemies, skills, vehicles, classes, titles, paints. Dialogue inserts many of them by number, so fix them first. |
| 1 | **Executable strings** (`executavel`) | 647 UTF-16 | **Character and place names**, options, save/load, naming screen, shops, minigames. Limited room (§5). The other 648 are Shift-JIS, nearly all development text: leave those (a few shop names are not: `revisado_a_mao`). |
| 1 | Dialogue (`dialogos`) | 16,632 pages | 65 `.MSG` files |
| 1 | System, battle, shop and WANTED messages (`mensagens_sistema`) | 1,829 | Shown constantly; heavy use of `$BN`, `$_I`, `$WW`. |
| 1 | **Text in images** | 217 images | Menus, battle commands, town maps, title menu, WANTED posters: [TEXT_IN_IMAGES.md](TEXT_IN_IMAGES.md) |
| 2 | Descriptions and adventure guide (`descricoes`) | 1,543 | Item and skill help; the guide. |
| 2 | Speaker and window names (`nomes_falantes`) | 335 | `NAME` section of the `.MSG` files. |
| 2 | Staff credits (`creditos`) | 497 | Mostly names; translate the job titles. |
| 2 | DS menu title (`menu_interface`) | 6 | one per language slot |
| — | Script literals (`scripts`) | 686 | **Leave them.** Samples and debug text, except 19 whose use is not known. |
| — | Internal map IDs (`listas_internas`), development notes (`texto_simples`) | 678 | Not shown in game |

## 3. Translate

There is one `.po` per `.pot`:

- `msgctxt` = key (`71A13206:p0`, `c3552`, `0x020FEC92`…);
- `msgid` = Japanese;
- `{END TEXTBOX}\n` = NUL page break: keep the count;
- `<!empty>` = empty entry.

The comment lines (`#.`) give the category, byte offset, script label (`rotulo`) and other notes.

Rules for the codes are in [CONTROL_CODES.md](CONTROL_CODES.md). In short:

- copy every `$…` and `@…` code;
- **names by number**: `$nn012` at the start of a line is the speaker. Keep `saida/nomes_por_codigo/nomes_por_codigo.tsv`
  open: it says who each number is. The name is translated once, in its own table;
- keep enemy and WANTED names within 11 characters and titles within 15, or a dialogue that inserts them cuts them;
- translate the arguments of `$WSA(…)`/`$WSB(…)` (they are menu options);
- stay within 3 lines per dialogue page, 233 pixels per line and **60 characters per page**, with the codes and inserted names:
  beyond that the game cuts the page in two and loses a character;
- write `％` (full width), not `%`, unless the original has it;
- work out the number of every `@xNNN` again: it steps back from the end of your words.

Read [IN_GAME_LIMITS.md](IN_GAME_LIMITS.md) **before** choosing names: an item, enemy or skill name of more than 11
characters is cut unless the program is changed.

The script label of a dialogue line usually tells the place, the NPC and the order of the line. `tools/18_traducao.py` groups lines by map, speaker or event and exports every entry with its context as JSON lines: see [TRANSLATOR_TOOLS.md](TRANSLATOR_TOOLS.md).

## 4. Fonts

The game fonts have no accented Latin letters. See [TEXT_IN_IMAGES.md → Fonts](TEXT_IN_IMAGES.md#fonts) for what is there and the two ways to add glyphs. Add them to the four fonts. Step 14 checks each text against the fonts and measures every line in pixels ([REINSERTION.md](REINSERTION.md) §2).

## 5. Rebuild the files

`tools/14_validar_traducao.py` checks your `.po` files and `tools/15_montar_rom.py` builds the ROM and a patch.
How each format is written, the font-glyph file and the limits: [REINSERTION.md](REINSERTION.md). Images:
[GRAPHICS.md](GRAPHICS.md). Executable strings that need more room (often the character and place names):
[EXECUTABLE_STRINGS.md](EXECUTABLE_STRINGS.md).

## 6. Check what is still untranslated

Unpack your translated ROM into another folder, then export it and compare:

```powershell
python -X utf8 -B tools/00_extrair_rom.py "D:\my_build\translated.nds" D:\my_build\extraido
python -X utf8 -B tools/02_exportar.py rom=D:\my_build\extraido\rom pak=D:\my_build\extraido\pak --saida textos_mybuild
python -X utf8 -B tools/06_residuos.py textos_mybuild
python -X utf8 -B tools/07_volumes.py textos_mybuild "My language"
```

`06` classifies every Japanese leftover as **visible**, **probably visible** or **internal**. Then go through [`data/texturas_com_texto.tsv`](../data/texturas_com_texto.tsv) for the images: no tool can see those.

## 7. Easy to miss

- **Character and place names** are in the executable, not in a data file.
- **Choice arguments** (`$WSB(…)`) are text.
- **WANTED posters** are 28 pictures with the monster's name drawn on each one; the same name is also a string in `WANTED_DATA.NAM`.
- **Battle commands, the field menu and the town maps** are pictures.
- **Speaker and window names** also live in the `NAME` section of the `.MSG` files.
- **Labels in full-width letters and digits** (no kana, no kanji) are text too: a search for Japanese letters misses them.
