# Known issues and limits

## How claims are classified

| Word | Meaning |
|---|---|
| **proven** | seen in every file, or shown by a test whose result is recorded here |
| **estimated** | reviewed by sampling or by format, not item by item |
| **internal** | text that exists in the data but is not meant for players (debug, keys, notes) |
| **potentially visible** | text that may reach the screen; nobody has checked where or whether it does |
| **gameplay-confirmed** | seen on screen in a build made with these tools |
| **hypothesis** | a reasoned guess |
| **pending** | needs a check in game or in the code |

**One complete translation (Japanese to Brazilian Portuguese) was built with these tools and played by its translator.** It also
changes the program, which the toolkit does not do. What was seen on screen is marked *seen* in
[IN_GAME_LIMITS.md](IN_GAME_LIMITS.md); everything else here is as confirmed as its own line says. Playing one translation does not prove every screen, nor
another language.

How each tool and module is rated (validated, reviewed, experimental, maintainer): [TOOLS_MAP.md](TOOLS_MAP.md) and
[MODULES.md](MODULES.md). Validation levels of a translation (text, structural, dry run, build, patches verified;
gameplay is never automated) are written by step 14 in `saida/validacao/resumo.json` (`level`, `checks`,
`not_checked`). A level is listed only when all its checks ran and found no error: what was skipped or could not run is
named, never assumed. A check without the original ROM does not show that the build works.

## Coverage of the text

| Claim | Class |
|---|---|
| 25,913 texts exported. Each is read back at its offset with the same bytes. | proven (step 12) |
| 163 files are fully covered by the exported byte ranges | proven (step 12) |
| 46 binary files (collision, palette, animation data, conversion tables…) have byte pairs that only look like kanji | estimated (reviewed by format); 24 short spans of the ARM9 and overlay 2 reviewed one by one |
| 493 raw-scan candidates kept apart | estimated noise (reviewed) |
| Development notes (288), sample scripts (562), debug literals (105), the internal map-ID list (390) | internal |
| The other 19 script literals (`.NUT`) | potentially visible; pending |
| Shift-JIS strings of the ARM9 (648) | internal as far as the data shows (sound test, script errors, debug); the kinds of shops among them are potentially visible |
| Executable strings without a direct pointer (24: 4 reached as base + offset, 20 with no reference found) | potentially visible; pending |
| Executable string with a direct pointer and another kind of reference (1) | proven (step 05); never relocated |
| Executable strings flagged suspicious (14: one character, or mixed with ASCII) | hypothesis: some are labels, some are data. 9 words of one letter that the game does show are no longer in this list since 1.1.1; refused unless `--allow-suspicious` |
| Text drawn in images: 441 images with text (217 Japanese) | proven by visual review of all 10,877 images, except the pairing of 4 screens (below) |

A byte scan has blind spots, and the first version of the export had two: strings that follow a data field with no
NUL in between, and texts made only of full-width letters and digits. Both were found by comparing the result with
other evidence, not by the scan itself, and are now covered by tests. The opposite also happened: version 1.0.0
listed 15 strings that were not text (14 pieces of machine code that read as two or three Shift-JIS characters, and one
ASCII name read as UTF-16). 1.0.1 removed them. 1.1.0 adds 27 texts that were
still missing: labels already in Latin letters or signs in the original, a text of one kanji, and Shift-JIS texts that the shape
filter refused. Step 05 now follows every pointer of the program and lists pointed text that is not in the export. Either kind may exist elsewhere. If you find a text that
is not in [`data/mapa_de_textos.tsv`](../data/mapa_de_textos.tsv), please report it.

## What a translation can and cannot do today

| # | Limit | Class | Effect | Way around |
|---|---|---|---|---|
| 1 | The ROM is nearly full: about 875 KiB free of 64 MiB | proven | A build whose files grow more than that passes the size of the original chip. The toolkit places moved files in the room they free, and the report of step 15 says `larger_than_the_original_chip: true` when that is not enough. A bigger ROM declares a 128 MiB chip in its header; whether a given flash cart accepts it is pending | Fewer or smaller new files |
| 2 | `$ne` and `$nw` copy names through a 24-byte buffer, `$nt` through a 32-byte one | proven in the code; effect pending in game | Enemy and WANTED names longer than 11 characters (UTF-16 units) are cut where dialogue inserts them. A title longer than 15 loses its end mark in the copy: what follows it on screen is not predictable | Short names; step 14 warns, and says so when it could not check |
| 3 | Executable strings longer than their slot | tool limit | Allowed only with `--allow-exe-repack`, only inside their run, only when every string of the run is reached by direct pointers and by no other kind of reference. Blocked runs: see [EXECUTABLE_STRINGS.md](EXECUTABLE_STRINGS.md) | Shorter wording |
| 4 | A data word equal to a string address is rewritten with the real pointers | proven in *Metal Max 2: Reloaded* (same engine), risk here | Possible corruption, only when strings are relocated. A string address that is also the base of a table and a word of the code area that no instruction loads are refused since 1.1.0 (none was found in this game). Words inside known tables, inside texts or inside bytes changed by the same build are refused | Check every screen with relocated strings |
| 5 | Fonts have no accented Latin letters | proven | Refused by step 14 until glyphs are added | `--glyphs` ([REINSERTION.md](REINSERTION.md) §5); glyphs are drawn by hand |
| 6 | Which font draws which text | seen: `ITEM` draws the title menu and most lists, `WTD16` the WANTED names. The list may not be complete | All four fonts hold the same characters, so the data cannot tell. Step 14 measures with `LC12`, and treats `WTD16` and `ITEM` as warnings | Add new glyphs to all four fonts |
| 7 | Script literals (`.NUT`) are Shift-JIS | proven | No accented Latin letters there | Nearly all are debug or samples |
| 8 | Line widths: the speech window is measured (233 px); the other groups are checked against their widest original line, not each real window | tool limit | A line can pass the check and still overflow a narrow window. Substitutions (`$_0`, `$nn12`, `%s`…) are estimated (`LARGURA_SUBSTITUICAO` characters of the widest glyph) | Emulator test |
| 9 | Other limits of the program (names in menus and battle, 60 characters per page of dialogue, descriptions, notices, names of the party) are known but not checked by step 14 | proven in the code, seen | Text is cut, or overwrites the next field | [IN_GAME_LIMITS.md](IN_GAME_LIMITS.md) §1 |
| 10 | 37 `.NAM` strings have no known reference table | proven (step 13) | They change only in place (same length or shorter) | [REINSERTION.md](REINSERTION.md) §4 |
| 11 | The two tile sets shared by the menu screens are full (a screen addresses 1,024 tiles at most) | proven | New tiles are refused there | Edit the tile set itself ([GRAPHICS.md](GRAPHICS.md#screens-and-tile-sets)) |
| 12 | 3 screens that mix several extended palettes cannot be exported as screens | tool limit | 2 of them have Japanese text | Edit their tile set as a sheet |
| 13 | Larger tile sets from step 17 are not checked against video memory | pending | A screen may show garbage if too many tiles are added | Few new tiles; emulator test |
| 14 | An ASCII `%` in a text may be read as a printf format | seen in *Metal Max 2: Reloaded*; hypothesis here | The game could stop | Step 14 warns; write U+FF05 |

## Data and formats

- **Another dump.** The ROM used here is not byte-identical to the dump listed by public databases
  ([SOURCES.md](SOURCES.md)). The tools do not require our hash: they read any dump with the same structure. Keys
  and offsets should match, but only a comparison with `data/` (the `sha1` columns) proves it for yours. **No other dump
  of the Japanese version was tested** (pending).
- **What depends on fixed addresses** is checked on its own, not through the hash of the ROM:
  - the name tables and buffer sizes of `kit/namecodes.py`: used only when the code of the ARM9 refers to exactly those
    places; otherwise step 14 says `name_limits: not run: incompatible`, and step 11 stops;
  - the load addresses of the ARM9 and the overlays in `projeto.py`: compared with the header of the ROM given;
  - the offsets reviewed by hand (noise in the executables): used only where the 8 bytes reviewed are still there.
- **`.NAM` references** (proven by data, step 13):
  - 25 tables reach 4,771 of 4,808 strings. Two boundaries between neighbouring tables (the first two class names and the first
    skill) are decided by hand in `projeto.NAM_AJUSTES`, and proved again on the bytes of your ROM each time.
  - Other references may exist in code (hypothesis). That is why a longer string is appended and its old slot is
    kept: a missed reference still shows the original text instead of garbage.
  - *Pending:* check item, enemy and message names in game.
- **Fixed-width pools** (`SYSWORD_SUBABILITYNAME`, 24 strings of equal length): a reference would be index × width
  (computed); written in place only.
- **Zero bytes after executable strings** can be the start of the next data object. Nothing is ever written there.
- **Speakers of dialogue lines:** exact when the line starts with a name code; the speaker guessed from the label
  (step 18) is a hypothesis per line, for 4,764 of 16,632 pages.
- **Four 2D screens without a known tile set** (`HT_NAME`, `O_NAME`, `T_NAME`, `I_NAMETANK` in
  `SubMenu/pack_data.pak`): no tile set of the package gives a coherent picture. They look unused (hypothesis).
- **`$nu`** gives a made-up name (hypothesis, read in the code, not seen in game).

## Rebuild

- **ARM9 recompression** (proven by test): the image must still compress into its original size.
  - In-place edits and relocation inside runs keep it compressible enough.
  - An error is raised otherwise.
- **Result is a trimmed ROM** when files grow: the padding after the used area is dropped. Emulators and flash carts
  accept this (hypothesis, common practice).
- **Patches** (proven by test): `.bps` and `.xdelta` are applied to the original during the build and must give the
  new ROM.
  - The synthetic tests also decode both with a second, separately written decoder.
  - The Linux CI job applies the VCDIFF test patches with the xdelta3 program (`xdelta3 -d`); see the badge and the
    Actions page for its result. An empty target file is left out, because xdelta3 refuses to write one.
  - Even a small translation gives a patch of about 0.8 MB: the compressed ARM9 changes from end to end.
- **Secure-area checksum** (header `0x6C`): untouched. The ARM9 is rebuilt without changing its first 0x4000
  bytes, and changing those bytes is refused.

## Inputs and reports

- **Mixed extractions** (proven by test): step 14 checks the manifest of every source folder, not only the first,
  and lists files present in the extracted folders that the manifest does not know (left by an older extraction)
  or that are missing. Step 00 refuses to extract into a folder that already holds an extraction. Nothing is
  deleted for you.
- **Graphics from step 17** are checked against the file in the ROM given with `--rom` (SHA-256), not only
  against the extracted folder.
- **TSV provenance is optional**: a plain TSV from any tool still works; step 14 says "provenance not
  verifiable" (warning), leaves the `structural` level out, and still compares the optional `original` column.
- **Reports**: step 14 removes its old reports when it starts; if it stops on an unexpected error, `resumo.json`
  says `status: failed` and why. Step 15 delivers all or nothing: the report is moved last, and a failed move
  removes the outputs that this run had already moved.
