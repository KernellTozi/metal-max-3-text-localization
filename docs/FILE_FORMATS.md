# File formats that hold text — Metal Max 3 (Nintendo DS)

Every format below was verified byte by byte against the original Japanese game: every file of each type goes through its reader without error.
Numbers are **little-endian**. Unless stated otherwise, text is **UTF-16LE** and each string ends with a 16-bit NUL.
Offsets are always in **bytes**.

The readers live in [`tools/leitores.py`](../tools/leitores.py) (text formats) and [`tools/mm3doc/nds.py`](../tools/mm3doc/nds.py) (ROM and packages). Each section names the function.

Quick map of where each kind of text lives:

| What the player sees | File(s) | Section |
|---|---|---|
| Dialogue, NPC lines, event text | `xls/npc/pack_data.pak/*.MSG` | [3](#3-dialogue-msg-ler_msg) |
| Speaker or window name | `NAME` section of the `.MSG` | [3](#3-dialogue-msg-ler_msg) |
| Character and place names (`$nnN`, `$ncN`) | ARM9 | [7](#7-executables-ler_executavel) |
| Item, enemy, skill, vehicle, class, title, paint names; system, battle, shop, WANTED messages; adventure guide | `xls/data/pack_data.pak/*.NAM` | [4](#4-string-pools-nam-ler_nam) |
| Item, trait and skill descriptions | `xls/pack_data.pak/SETUMEI_*.SET` | [5](#5-description-tables-set-ler_setu) |
| Staff credits | `STAFF_LIST.ARR` | [6](#6-staff-credits-staff_listarr-ler_staff) |
| Options, save/load, naming screen, shops, minigames | ARM9, overlays | [7](#7-executables-ler_executavel) |
| DS menu title | banner | [8](#8-banner-ler_banner) |
| Script literals (flags, debug) | `Script/**/*.NUT` | [9](#9-scripts-nut-ler_nut) |
| Words drawn in pictures | `.TEX`, `NCGR`/`NSCR` | [TEXT_IN_IMAGES.md](TEXT_IN_IMAGES.md) |

---

## 1. ROM, executables and overlays (`tools/00_extrair_rom.py`, `nds.Rom`)

Standard Nintendo DS layout: header, FNT/FAT file system (NitroFS, 183 files), ARM9, ARM7, overlay table (32 bytes per entry).

- **ARM9** loads at `0x02000000`. It is **BLZ-compressed** (backward LZ): 859,976 bytes stored, 1,146,840 in memory. Its module parameters sit at ARM9 offset `0xB88` (autoload list, `compressed_static_end` at `+0x14`, then the magic `0xDEC00621`, `0x2106C0DE`). The first `0x4000` bytes (secure area) are stored raw.
- **Overlays:** 4 ARM9 overlays, **all loaded at `0x022802E0`** (they share one RAM area and are never loaded together). Bit 24 of the size/flags word marks BLZ compression.
- **No child program:** unlike other games of the series, this ROM holds no Download Play program.
- **Loose NitroFS files:** the fonts `LC12.NFTR` and `debug_LC_10.NFTR`, the palette `FontColor.NCLR`, the sound archive `mm3sound.sdat` and `dummy.txt`. Everything else sits inside 174 `pack_data.pak` packages.
- **Room:** the used area ends at `0x3F2503B` of 64 MiB, so about 875 KiB are free. See [REINSERTION.md](REINSERTION.md#3-how-each-format-is-written).

## 2. Packages: `pack_data.pak` (`nds.pak_membros`, `nds.pak_nomes`) and the `NCPS` container

There are 174 packages, 138 with members and 36 empty. All header fields are **u16**:

| Offset | Type | Meaning |
|---|---|---|
| 0x00 | u16 | member count N |
| 0x02 | u16 | offset of the member table |
| 0x04 | u16 | offset of the name-fragment pool (ASCII, NUL-terminated) |
| 0x06 | u16 | offset of the name trie |
| table | N × (u32, u32) | member size, member offset (absolute) |

**Member names** are stored in a compressed trie.

- Nodes are written one after another, in the order of their node id.
- Each node is a u16 count followed by that many `(u16 fragment offset in the pool, u16 child id)` pairs.
- An **odd** child id is a leaf: the member index is `(id − 1) / 2`.
- An **even** child id is an inner node; its fragment is a prefix of every name below it.
- A member's name is the concatenation of the fragments on its path.

The extractor writes members as `<index>_<name>` (e.g. `041_SYSMSG_MESSAGE.NAM`).

**`NCPS` container** (175 members: most 2D graphics and the 34 battle animations `.ADB`):

| Offset | Type | Meaning |
|---|---|---|
| 0x00 | char[4] | `NCPS` |
| 0x04 | u32 | decompressed size |
| 0x08 | u32 | 0 (observed) |
| 0x0C | u32 | size of the compressed stream (observed) |
| 0x10 | — | standard LZ11 (or LZ10) stream |

The tools decompress `NCPS` transparently (`textdoc.compressao.ncps`). **Rebuilding:** `kit.lz.pack_ncps` re-wraps with LZ11 (the toolkit always re-wraps; whether the loader accepts a raw member is untested).

## 3. Dialogue: `.MSG` (`ler_msg`)

73 files, one per map (65 of them hold text). A sequence of sections, each `char[4] tag` + `u32 size` + data. Two layouts exist: `LABL TCRC TEXT` (6 files) and `LABL TCRC TEXT NPCT NAME` (67).

| Section | Content |
|---|---|
| `LABL` | the script labels, as a trie (below); the value of each label is the byte offset of its group in `TEXT` |
| `TCRC` | N × (u32 **key**, u32 byte offset into `TEXT`) |
| `TEXT` | UTF-16LE. Each key points to a **group**: one or more pages, each ending with NUL; usually one extra NUL closes the group |
| `NPCT` | 32-byte records: +0 u32 byte offset into `NAME` (0 = none); +4 u32 parameters; +8 char[16] ASCII NPC label; +24 u32 byte offset of a `TEXT` group or 0; +28 u32 `0xFFFFFFFF` in 2,805 of the 3,289 records, 0 in the other 484 |
| `NAME` | UTF-16LE pool: the name of the place or speaker of the NPCs listed in `NPCT` |

**`LABL`** starts with `PaT0` and a u32 node count, then 16-byte nodes, then a pool of ASCII name fragments:

| Node field | Meaning |
|---|---|
| +0 u32 | offset of the name fragment in the pool |
| +4 u32 | byte offset of the first child, from the first node |
| +8 u32 | number of children; bit `0x8000` = this node is a complete label |
| +12 u32 | for a complete label, the byte offset of its group in `TEXT` |

- **`LABL` and `TCRC` are two indexes of the same list.** The key in `TCRC` is the standard CRC32 (zlib) of the label. This holds for every label of the 73 files, so every dialogue page has its exact label (`info.rotulo`): nothing has to be guessed.
- **Key used in the export:** `KEY:pN`, the hexadecimal key plus the page number inside its group (e.g. `71A13206:p0`).
- If several keys pointed to the same group, the export would keep the first and list the others in `info.mesmo_texto_que`.
- **Rebuilding:** rewrite `TEXT`, then move **both** indexes (the label values in `LABL` and the offsets in `TCRC`) and the section sizes. Keep the number of NULs (pages) of each group. Then fix `NPCT` +0 and +24. Writer: `tools/kit/textfmt.py` (`msg_rebuild`), which refuses a file whose two indexes disagree.

## 4. String pools: `.NAM` (`ler_nam`)

A plain pool of UTF-16LE strings, each ending with NUL, without a header. Data tables refer to a string by the **byte** offset where it starts (u16). `tools/13_referencias_nam.py` finds those tables.

- **Key used in the export:** `c<offset in characters>` (e.g. `c3552`; the byte offset is twice that).
- Categories:
  - `SYSMSG_MESSAGE`, `BTL_ACT_MSG`, `BTL_MESSAGE`, `SHOP_SAKABAJOUHOU`, `WANTED_INFO`, `MAP_INFOW` → *system messages*;
  - `GUIDE_*` → *descriptions*;
  - all others → *name lists*: `ITEMLIST` (1,562), `ENE_MONSTER` (396), `SKILL_TABLE`, `SYSWORD_*`, `PAINT_COLORLIST`, `CARINIT_INITDATA`, `PLAYER_INITDATA`, `WANTED_DATA`, `SAKUSEI_BASHO`, `SHOP_RENTALMENU`.
- `MAP_INFOA.NAM` is different: an **ASCII** pool of internal map IDs (exported as `listas_internas`, nothing to translate).
- **Rebuilding:** u16 offsets limit the reachable part of a pool to 64 KiB. `tools/13_referencias_nam.py` maps 25 reference tables (in `.ARR` files and the ARM9) covering 4,771 of the 4,808 non-empty strings; the writer (`nam_rebuild`) keeps strings in place when they fit, appends longer ones and updates every known reference, and repacks the pool if it would pass 64 KiB. Strings with no known table can only change in place. Details: [REINSERTION.md](REINSERTION.md#4-the-nam-pools-and-their-references).

## 5. Description tables: `.SET` (`ler_setu`)

| Offset | Type | Meaning |
|---|---|---|
| 0x00 | char[4] | `SETU` |
| 0x04 | u32 | entry count N |
| 0x08 | N × u32 | absolute byte offset of each string (0 = empty entry) |
| end | — | what follows the strings is kept as it is |

Three files: `SETUMEI_ITEM` (408 texts), `SETUMEI_SUBABILITY` (491), `SETUMEI_TOKUGI` (77).

- **Key:** the entry index (`indice` in the export).
- **Rebuilding:** rewrite the strings and the offset table; no other file points inside a `.SET`.

## 6. Staff credits: `STAFF_LIST.ARR` (`ler_staff`)

u16 record count N; N records of 14 bytes = u16 type + 6 × u16 **absolute byte offsets** into the UTF-16LE pool that follows. Several fields of one record often point to the same string.

- **Key:** `record.field` (e.g. `12.0`).
- **Rebuilding:** u16 offsets limit the file to 64 KiB.

## 7. Executables (`ler_executavel`)

Two kinds of text live in the ARM9 and the overlays:

- **UTF-16LE, NUL-terminated, 2-byte aligned** (635 strings): character and place names, menus, messages. 629 are in the ARM9 and 6 in overlays 1, 2 and 3.
- **Shift-JIS** (634 strings, ARM9): the sound test list, errors of the script interpreter and debug screens (581 carry `info.desenvolvimento`), plus about 35 names of kinds of shops. Development text, as far as the data shows; whether any of it reaches the player is *pending*.

How the reader finds the UTF-16 ones:

1. strings that a pointer reaches and that follow a NUL: the RAM address (`base + offset`) appears as an aligned u32 in the ARM9 or an overlay;
2. strings that a pointer reaches but that **do not follow two NUL bytes**: the string comes right after an ASCII name with a single NUL, or right after a field of a table. A rule that demands a NUL before the text misses them (18 real texts here);
3. strings that no pointer reaches, when their shape is that of a text (`info.referencia = sem_ponteiro_direto`, 24 strings counting both encodings; a Shift-JIS one needs at least 4 Japanese characters in a row, because 2 or 3 also turn up in machine code). Texts made only of **full-width letters and digits** count as text, although they have no kana or kanji.

- **Key:** the RAM address (`0x0210xxxx`).
- Screens with `@xNNN`/`@yNNN` codes (options menu) place each part of the string: `@yNNN` sets the row, `@xNNN` steps back NNN pixels from the end of the text already drawn, so each number has to be worked out again for the translated words.
- **Zero bytes after a string may be data.** In a few places the next object starts right after the NUL. The writer never uses more than the bytes of the original string and its terminator.
- **Rebuilding:** in place by default (the translation must fit the original bytes). With `--allow-exe-repack` a longer string moves inside its run of strings and its direct pointers are rewritten, where that is safe: see [EXECUTABLE_STRINGS.md](EXECUTABLE_STRINGS.md). The ARM9 is recompressed to exactly its original size; overlays the same way, or stored uncompressed with the compression flag cleared.
- 23 strings carry `info.suspeito`: a pointer reaches them, but they may be data (one character, or mixed with ASCII).

## 8. Banner (`ler_banner`)

Banner version 1: 6 titles of 128 UTF-16 characters at `0x240 + 0x100 × i` (Japanese, English, French, German, Italian, Spanish). **Key:** `titulo_<language in Portuguese>` (`titulo_japones`, `titulo_ingles`…).

## 9. Scripts: `.NUT` (`ler_nut`)

Compiled **Squirrel 3** bytecode (`FA FA 'RIQS'`). A string literal is an object `10 00 00 08`, then a u32 length, then the bytes in **Shift-JIS**. **Key:** `L<n>`, the index of the literal in the file.

The export has 686 literals (category `scripts`, treated as internal):

- 562 in `Script/samples/*.NUT`, which are plain Squirrel **source** files (the language's own examples), not game text;
- 105 in debug functions or debug scripts (`info.depuracao = true`);
- 19 others, which may reach the screen (*pending: confirm in game*).

No script literal is used as a lookup key for names: names are found by number ([CONTROL_CODES.md](CONTROL_CODES.md#names-by-number)).

- **Rebuilding:** each literal carries its own u32 length, and Squirrel bytecode refers to literals by index, not by byte offset, so a literal can change length in place (`nut_rebuild`; round trip confirmed, in-game effect pending). It must stay Shift-JIS.

## 10. Other files

- `.TXT` / `.BAT` (288 lines): development notes and file lists in Shift-JIS, not shown in game.
- Fonts (`.NFTR`): see [TEXT_IN_IMAGES.md](TEXT_IN_IMAGES.md#fonts).
- `SJIS2UNICODE.DAT`, `UNICODE2SJIS.DAT`: character conversion tables, not text.
- Collision (`.COL`, `.COP`), palette (`.TCP`), animation (`.ADB`) and model (`.MOG`) data: no text. The raw scan finds kanji-looking byte pairs in some of them; all were reviewed ([`data/cobertura.tsv`](../data/cobertura.tsv), `situacao = ruido_revisado`).
