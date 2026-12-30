# Text in images, fonts and audio

A byte scan cannot find text that is **drawn in pixels**. This page lists every image with text, and describes the fonts a translation has to extend.

## Images with text

All **10,877 images** were decoded and inspected visually, through contact sheets (`tools/09_folhas_de_contato.py`):

- 10,706 3D textures (`.TEX`, Nitro texture formats: palette 4/16/256 colours, A3I5, A5I3, 4×4 compressed);
- 48 tile sets (`NCGR`) and 2 bitmaps (`NCBR`) with their 121 screens (`NSCR`) and palettes (`NCLR`), drawn on the 2D layers.

441 images have text. The list (package, file, class and the screen where it appears) is [`data/texturas_com_texto.tsv`](../data/texturas_com_texto.tsv). The words themselves are not published; open the image from your own copy. The screen names come from looking at the images and their file names, not from playing.

| Class | Images | Meaning |
|---|---:|---|
| `jp_texto` | 217 | Japanese to translate |
| `outro_idioma` | 117 | English or Latin letters (`OPEN`, `EXIT`, `BET`, shop and road signs…). Translate only if you want them localized. |
| `numeros` | 94 | Digits, playing cards, room and gate numbers |
| `logo` | 13 | Publisher/developer logos and the game logo |

The other images were checked and have no text to translate: portraits, maps, effects, icons.

### Where the Japanese in images is

| Area | Images | What |
|---|---:|---|
| `Menu/pack_data.pak` | 98 | <ul><li>**28 WANTED posters**, each with the monster's name drawn on it;</li><li>field menu (`024_ICON05`), action menu and battle commands;</li><li>weapon types, ranges, attributes, traits, damage states;</li><li>shop, rental, service and crafting labels, stamps;</li><li>duel and versus-record titles;</li><li>terminal screens (weather control, navigation, production system, control panel).</li></ul> |
| `SubMenu/pack_data.pak` | 65 | <ul><li>Status and equipment screens (38) and the tile sets they share;</li><li>WANTED records (7), doll screens, naming screen;</li><li>duel, versus and minigame rules; buttons.</li></ul> |
| `SubMenu/Town/pack_data.pak` | 13 | **2D screens:** 12 town maps with the town name and facility marks, and the title menu |
| `SubMenu/Status4/pack_data.pak` | 1 | Battle status bar (one kana label) |
| `Mini/**` | 16 | Blackjack (8: payout table and buttons), slot machine (1: payout table), tank minigame (7: title letters) |
| `Battle/effect/tex` | 7 | Lettering shown as a battle effect (out of ammo, called by someone) |
| `SubMap/tex` | 3 | A no-entry sign, a shop sign, framed calligraphy |
| `Tank/tex`, `Tank/tex13` | 14 | Vehicle paints with the logos of two other games (tie-ins). Normally left as they are |

**2D screens** (`NCGR` + `NSCR`) are tiled. **Textures** keep their size and format. `tools/17_graficos.py` exports them to PNG and rebuilds the game files from edited PNGs, including 4×4 compressed textures and screens that need new tiles: see [GRAPHICS.md](GRAPHICS.md).

**Four screens without a known tile set** (`HT_NAME`, `O_NAME`, `T_NAME`, `I_NAMETANK` in `SubMenu/pack_data.pak`): no tile set of the package gives a coherent picture, so nobody can say whether they show text. They look like leftovers (hypothesis).

## Fonts

There are four `NFTR` fonts, all with **UTF-16** character maps and **the same 7,111 characters**: ASCII, a few signs (`§ ¨ ° ± ´ ¶ × ÷`), Greek, Cyrillic, kana, kanji and full-width forms.

| Font | Cell | Bits per pixel | Used for |
|---|---|---:|---|
| `LC12.NFTR` (NitroFS root) | 12×11 | 1 | the general text: dialogue, messages, menus (seen in game) |
| `debug_LC_10.NFTR` (NitroFS root) | 9×9 | 1 | debug screens (hypothesis: its name) |
| `006_ITEM.NFTR` (`pack_data.pak`) | 13×14 | 2 | the menu of the title screen and the lists of equipment, skills, items, shops, vehicles and WANTED enemies (seen in game) |
| `017_WTD16.NFTR` (`pack_data.pak`) | 16×16 | 2 | the WANTED names (seen in game) |

Since the four fonts hold the same characters, the original text gives no hint about which one draws what. The table comes from seeing the game; other screens may exist.

- **None of them has accented Latin letters** (`á é ç ã ñ ü`…). A translation into a European language must add glyphs. Two options:
  - extend the character map: add a map entry and a glyph in the `CGLP` block, plus its width in `CWDH` (`tools/15_montar_rom.py --glyphs`, [REINSERTION.md](REINSERTION.md) §5);
  - reuse code points of glyphs the translation will not need (kanji) and convert the text to those code points when inserting it.
- Add the new glyphs to **all four** fonts unless you know that a screen does not use one.
- The half-width ASCII glyphs are proportional (per-glyph widths in `CWDH`), so Latin text fits more characters than the full-width budgets in [CONTROL_CODES.md](CONTROL_CODES.md#size-budgets).

## Audio and video

The only sound file is `mm3sound.sdat`: sequenced music and sound effects, plus 8 streamed tracks whose names in the sound list of the executable are event sound effects. None was listened to, so "no spoken lines" is *estimated*. There are no video files.
