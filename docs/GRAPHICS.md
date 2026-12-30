# Graphics: export, edit and rebuild images (step 17)

`tools/17_graficos.py` turns the game's images into PNG files, and turns edited PNG files back into game files.
The rebuilt files go into the ROM with `tools/15_montar_rom.py --files=<folder>`. It uses only the Python standard
library.

> The exported and edited images are the game's artwork. Keep them private: never commit or publish them.
> Distribute only the patch.

## 1. Workflow

```powershell
# 1. export: one image, a glob, or the whole list of images with text
python -X utf8 -B tools/17_graficos.py export "pak/Menu/pack_data.pak/024_ICON05.TEX" --to=D:\gfx\orig
python -X utf8 -B tools/17_graficos.py export --list=data/texturas_com_texto.tsv --to=D:\gfx\orig

# 2. copy the folder, then edit the PNGs (any editor that keeps the size; indexed PNGs keep their palette)
# 3. import: rebuild every file whose PNG (or .pal) changed, into a NEW folder
python -X utf8 -B tools/17_graficos.py import D:\gfx\edited --to=D:\gfx\files [--nearest]
python -X utf8 -B tools/17_graficos.py check  D:\gfx\edited      # same checks, writes nothing

# 4. build with the text translation (or with an empty translation folder)
python -X utf8 -B tools/14_validar_traducao.py D:\my_translation --rom="D:\dumps\mm3.nds" --files=D:\gfx\files
python -X utf8 -B tools/15_montar_rom.py D:\my_translation --rom="D:\dumps\mm3.nds" --files=D:\gfx\files --out=D:\build\mm3_xx.nds --bps
```

What `export` writes for each image:

| File | Content |
|---|---|
| `<key>.png` | the image. Palette formats are **indexed** PNGs that carry the game palette, so colour indexes survive editing. Other formats are RGBA. |
| `<key>.json` | what the image is, where it came from (SHA-256 of the file and of the ROM), its format and size, and for screens which tile set (`ncgr`) and palette (`nclr`) were used |
| `<key>.pal` | the palette (JASC-PAL). Edit it to change colours without touching pixels. |

`import` refuses to start when:

- the destination folder is not empty;
- a sidecar `.json` does not match the extracted file it came from (another ROM or another version);
- any image has a problem.

When it refuses, nothing is written. On success it writes the rebuilt files, `files_manifest.json` (original and new
SHA-256 of every file) and `graphics_report.json`. Steps 14 and 15 use that manifest to check that each rebuilt file
replaces exactly the original it was made from.

## 2. Formats

| Format | Read | Write | How it is written |
|---|---|---|---|
| `.TEX` palette 4 / 16 / 256 colours (formats 2, 3, 4) | yes | yes | the indexes of the PNG are used as they are while its palette is still the one of the game: two palette entries of the same colour (a transparent black and an opaque one) stay apart. If the editor reordered the palette or saved RGBA, pixels are matched by colour. With `--nearest`, a colour that is not in the palette becomes the closest palette colour; without it, such a colour is an error. |
| `.TEX` A3I5 / A5I3 (formats 1, 6) | yes | yes | palette index plus alpha level, both from the RGBA PNG |
| `.TEX` 4×4 compressed (format 5) | yes | yes | every 4×4 block is encoded again. Unchanged blocks keep their stored bytes; changed blocks pick palette entries and one of the four block modes, then are checked by decoding them. |
| `.TEX` direct colour (format 7) | yes | yes | RGB555 + alpha bit |
| `.TEX` chunks stored raw, LZ11 or RLE | yes | yes | recompressed with the same method |
| `NCLR` palettes | yes | yes | from `.pal` |
| `NCGR` tile sets, `NCBR` bitmaps (4 bpp and 8 bpp, tiled or linear) | yes | yes | from their own sheet (same number of tiles), or from the screens that use them (new tiles are appended) |
| `NSCR` screens (text type and affine 8-bit type) | yes | yes | changed 8×8 cells reuse an existing tile (also flipped, also with another palette bank where the format allows) or get a new tile |
| 8 bpp screens that mix several extended palettes (3: `035_H_ST_BOUGU_B3`, `037_H_ST_BUKI_B3`, `055_I3_FACE_28`) | — | — | refused with a message; their tile set can still be exported and edited as a sheet |
| `NCER` / `NANR` (cells, animations) | — | — | the game has no `NCER` files |

Rules that never change:

- the size of an image never changes, and its format never changes;
- pixels that were not edited keep their stored values, even where two stored values give the same colour;
- every rebuilt file is decoded again and compared with the PNG before it is written.

### Screens and tile sets

- **The menu screens share two big tile sets.** 28 of the listed screens use `SubMenu/pack_data.pak/003_BASE.NCGR` (1,056
  tiles) and 20 use `005_BASE1.NCGR`. A screen can address 1,024 tiles at most, so a **new** tile cannot be added to a
  full set: the import stops with `more than 1024 tiles needed`. Edit the tile set itself instead: export
  `003_BASE.NCGR` (it is in the list too), redraw the letters on the sheet, and every screen that uses those tiles
  changes with it.
- Edit either the sheet or its screens, not both in one import: the tool refuses the mix.

- Several screens can share one tile set, so they are rebuilt **together**: every screen of the same `NCGR`.
- A new tile is appended at the end of the tile set. This is refused when any screen of that set uses tile numbers
  past the end of the set: the next tile set follows in video memory, and an appended tile would land on it.
- *Not verified:* whether a larger tile set still fits the video memory the game reserves for it. Keep the number of
  new tiles small and check the screen in an emulator.

## 3. Evidence

All results below are on the Japanese ROM (BM9J), with the tools of this version.

| Check | Result | Status |
|---|---|---|
| Every `.TEX` parsed and rebuilt with no change gives the same bytes | 10,706 / 10,706 | proven (test) |
| Decoder compared with the decoder of step 09 (separate code) | 600 sampled textures: same pixels | proven (test) |
| Every `NCGR`, `NCBR`, `NCLR` and `NSCR` rebuilt with no change gives the same bytes | 48 / 48, 2 / 2, 51 / 51, 121 / 121 | proven (test) |
| Screens drawn the same as the step 09 decoder, and imported with no change | 118 / 121 (the other 3 are the refused kind above) | proven (test) |
| Screens with an edited cell | 99 of 118 rebuilt exactly; 18 refused (more than 1,024 tiles), 1 refused (colours of several banks in one cell) | proven (test) |
| Every texture with text, mirrored, rebuilt, decoded | 347 / 350 identical to the edited image; 3 refused: a 4×4 block needs `--nearest`. Format 1: 39, 2: 19, 3: 62, 4: 81, 5: 141, 6: 5 | proven (test) |
| `export --list` of the 441 images with text, then `import` with nothing edited | 439 exported (2 of the refused kind); 0 files rebuilt | proven (test) |
| `export` → edit (a texture of each format 1–6, 3 tile sheets, 2 screens) → `import` → `15 --files` → ROM unpacked again | the 11 rebuilt files are identical in the new ROM; both patches give that ROM | proven (test) |
| An edited image looks right in game | — | **pending** (gameplay) |

Synthetic tests: `tools/testes/test_graphics.py` (every `.TEX` format, LZ11/RLE chunks, PNG reader and writer,
screens with flips and appended tiles, refusal past the end of the set, extended palettes, linear bitmaps, tile sheet,
palette, and the whole export → edit → import command on a made-up package).

## 4. Where the text images are

The list of the 441 images with text (217 Japanese, 117 English or Latin letters, 94 numbers, 13 logos) is
[`data/texturas_com_texto.tsv`](../data/texturas_com_texto.tsv), with a short description of each screen.
[TEXT_IN_IMAGES.md](TEXT_IN_IMAGES.md) groups them by area. The areas most translators need are:

- **battle commands and the field menu:** `Menu/pack_data.pak` (`024_ICON05` and the label plates);
- **status, equipment and shop screens:** the two shared tile sets in `SubMenu/pack_data.pak` (above);
- **town maps and the title menu:** the 2D screens in `SubMenu/Town/pack_data.pak`;
- **WANTED posters:** 28 textures in `Menu/pack_data.pak`, each with the monster's name drawn on it. Keep them in step
  with the names in `WANTED_DATA.NAM`;
- **minigames:** `Mini/BJ`, `Mini/SLOT`, `Mini/TANK`.
