# In-game limits: what fits, and what breaks

The files of the game accept long texts; the **program** does not always. This page lists the sizes, spacings and traps
found while a complete translation (Japanese to Brazilian Portuguese) was built with this toolkit and played. All
addresses are in the ARM9 of the Japanese ROM (load address `0x02000000`).

How each line is known:

- **code**: read in the program;
- **seen**: seen on screen or as a crash by a person playing that translation;
- **measured**: computed from the program and the fonts, or measured on a screenshot;
- **MM2R**: seen in *Metal Max 2: Reloaded*, which uses a later version of the same engine; not tested here.

The toolkit writes texts, fonts and images. It does **not** change the code: where this page gives the address of a
limit, raising it is a change to the program that you make and test yourself. Step 14 knows the drawing rules of §2, the
width of the speech window and the limits of `$ne`, `$nw` and `$nt`; everything else here has to be checked by you.

## 1. Names copied into fixed rows of memory

The program copies names from the `.NAM` pools into small tables of rows, one table per kind of name. A row holds
4 bytes of header, the characters and an end mark; a longer name is cut.

| Names | Table in memory | Rows | Bytes per row | Characters that fit | Largest row tried in the translation |
|---|---|---:|---:|---:|---|
| Items (`ITEMLIST`) | `0x0219F094` | 10 | `0x1C` | 11 | `0x3C`: 27 characters |
| Enemies (`ENE_MONSTER`) | `0x0219F250` | 10 | `0x1C` | 11 | `0x3C`: 27 characters |
| Battle texts (`BTL_ACT_MSG`) | `0x0219F40C` | 10 | `0x44` | 31 | `0x78`: 57 characters |
| Places (`MAP_INFOW`) | `0x0219ED3C` | 3 | `0x1C` | 11 | `0x58` |
| Skills (`SKILL_TABLE`) | `0x0219EE34` | 5 | `0x1C` | 11 | `0x30`: 21 characters |
| WANTED enemies (`WANTED_DATA`) | `0x0219EF64` | 5 | `0x1C` | 11 | `0x30`: 21 characters |

(code; the enlarged rows were seen working.) The tables lie one after the other, so a larger row needs the table moved to
free memory, with every literal that holds its address and every `movs rX, #size` changed. Two traps:

- **Places.** The code reads the path of the map file at *table + `0x54`* (the pointer comes from the literal at
  `0x020DD8E0`). A table moved without that word makes the game open garbage and stop (MM2R).
- **Skills and WANTED names.** They share code, and the open file is kept right after the rows (path at `+0xF0`, file at
  `+0xF4` when the rows have `0x30` bytes). `0x30` is the most that one instruction can still reach.

Other places that cut text:

| Text | Limit | Where | What happens beyond it | Known by |
|---|---|---|---|---|
| **Dialogue, per page** | **60 characters**, codes and inserted names included | copy: `0x0206F668`, `0x0206F880`, `0x0206F96C`, `0x0206FB8A`, `0x0206FCC0`, `0x0206FDFE`, `0x0206FF48`, `0x02070088`; with names: `0x0206F694`, `0x0206F9CA`, `0x0206FD0E`, `0x0206FF98` | one character disappears and the rest opens another box | code, seen |
| Item and skill descriptions | 61 characters | `0x0207506E` | cut. The destinations already have room for 122 | code, seen |
| Titles (`SYSWORD_TOORINA`) in dialogue | 15 characters | `0x02076674`, `0x02076678` | see `$nt` in [CONTROL_CODES.md](CONTROL_CODES.md#names-by-number) | code |
| Titles on the hunter's screen | 10 characters | `0x020557A4` | cut | code, seen |
| Battle notices (`BTL_MESSAGE`) | 42 characters, names included | `0x0208722A`, `0x02087272`; queue of 30 rows of 42 at `0x021A6ABC` | cut | code, seen |
| Values of `$_0`–`$_9`, `$_I`, `$_K`, `$_M`, `$_N` | 31 characters each | 14 rows of 32 at `0x02128350`, written by `0x02025A28` | no check: a longer value runs into the next one | code |
| Window names (shop titles) | 15 characters | — | cut | seen |
| Class names (`SYSWORD_JOBNAME`) | 15 characters | — | not tried beyond it | code |
| `PAINT_COLORLIST`, `GUIDE_GAIYOU`, `SYSWORD_KOUKANDO` | 31 characters | — | not tried beyond it | code |
| Lines of the adventure guide (`GUIDE_SHOUSAI`) | 255 characters per entry | — | not tried beyond it | code |
| Names typed by the player | 5 characters (character), 7 (vehicle) | save data | cannot grow without changing the save | code |

**Names that the program gives to the party.** Some executable strings are copied, without any check, into fields of the
save data (`0x0203C1A0`): what passes the size writes over the next field. The name of the hero at `0x0210390C` has
room for **5** characters. With 7, the end of the name fell on the class, and the hero had 309 of strength at level 3
(seen).

| String | Characters |
|---|---:|
| `0x0210390C` (hero) | 5 |
| `0x0210604C` | 5 |
| `0x02106048` | 2 |
| `0x0210603C`, `0x020FEF0C` | 7 |
| `0x020FED04`, `0x020FED0E`, `0x020FED18`, `0x020FED24`, `0x020FED30`, `0x020FED38`, `0x020FED44`, `0x020FED50`, `0x020FED5C`, `0x020FED68`, `0x020FED72` | 6 |

The first names of `PLAYER_INITDATA` (5) and `CARINIT_INITDATA` (7) go to the same kind of field.

## 2. How the program spaces letters

The font widths alone do not give the width of a line:

| Where | Between letters | ASCII space | Address | Known by |
|---|---|---|---|---|
| Dialogue, menus and messages (`LC12`) | **+1 pixel** after every character | from the font | — | code, seen |
| Speech window and scene texts | +1 pixel | a fixed **6 pixels**, whatever the font says | `0x0205D3BC`, `0x0206F82E`, `0x0206FB40`, `0x0206FDB2`, `0x0207003C` | code, seen |
| Labels drawn as sprites | 0 | from the font | `0x0206AA60`, `0x0206AAAA`, `0x0206AB6C`, `0x0206ABC2`, `0x0206D7D0`, `0x020D3B4C`, `0x020D3B80`, `0x020D3D28`, `0x020D3E24`, `0x020D473C`, `0x020D477E` | code, seen |
| Lists drawn with the `ITEM` font | **−1 pixel** | from the font | `0x02059032`; labels `0x0206AB06`, `0x0206D7B0` | code, seen |
| Quest list | 0 | from the font | `0x0206DC3A` | code, seen |

Latin letters with 0 or −1 pixels between them touch each other: those instructions are the ones to change.

| Window | Usable width | Known by |
|---|---:|---|
| Speech window | 233 px: 18 full-width characters fill it. In the finished translation (21,403 texts) only one line of a battle message passes it, by one pixel | measured, seen |
| Skill name in lists | 118 px | measured, seen |
| Choice box of the menus (`0x02058B38`) | its left edge is computed for a 38-pixel text: wider options leave the frame. 64 px were seen working after a change | code, seen |

- Numbers that the program builds for `$_N` come out in **full-width digits** (character + `0xFEE0`, literal at
  `0x02025AE0`).
- When the choice window closes it does not erase the last column of its text (`0x0205C7B0`).

## 3. Codes and characters that behave differently from what they look like

- **`@xNNN` steps back.** It moves the drawing position **NNN pixels to the left** of where the text already drawn ends; it
  is not a column (code, seen). Every translated line with `@x` needs its own numbers, worked out from the width of the words
  before it.
- **`%` in a text.** In MM2R a help text with an ASCII `%` followed by a letter stopped the game: the text goes through
  `printf`. It was not tested which texts of this game do the same (hypothesis), but no original text outside the program and
  the scripts has an ASCII `%`; they use the full-width sign `％` (U+FF05). Do the same. Step 14 warns.
- **An empty name.** `$_1` is empty for somebody who has not said their name yet. The original has only an opening quotation
  mark after it, but a style like `Name: text` shows a lonely `: ` (seen; the variables are written by the routine at
  `0x02025944`).
- **Equal enemies** get a letter glued to their name (`$BN`, routine at `0x020931BC`, letters table from the literal
  `0x02107CD0`), with no space.

## 4. Fonts

- **Never move ASCII or kana of `LC12` to other glyph numbers.** In MM2R the game reserves memory for those ranges as
  *last glyph number − first glyph number*: one character pointing to a new glyph at the end of the font gives a black
  screen. Adding characters is safe, and so is changing the drawing or the width of a glyph in its place. `--glyphs` only adds.
- **`006_ITEM`** draws the menu of the title screen and the lists of equipment, skills, items, shops, vehicles and WANTED
  enemies (seen). **`017_WTD16`** draws the WANTED names (seen). Add your new characters to both.
- The keyboard of the naming screen is a table at `0x020F14A4`; the labels of its keys are listed at `0x020F3E3C`.

## 5. Room in the program and in the ROM

- **Sound test.** `0x0210DD88`–`0x021116FC` holds only the names shown by the sound test of the development menu (routine
  `0x020CCE78`, pointer tables from `0x02111738`). The translation reused this area for longer texts and enlarged tables
  (code, seen).
- The ARM9 must still compress into its original size. With all the changes above it did (test).
- About 875 KiB of the 64 MiB chip are free. The complete translation (texts and fonts) fits: 67,069,332 bytes, 39,532 less than
  the original chip (test). Redrawn images can pass it.

## 6. A defect of the original game

The battle copies its objects, on every frame, into a list of 134 entries at `0x02121ADC` (routine `0x020248B4`) and does not
check whether the list is full. Large attacks with
every text on screen can fill it, and the game stops. In the memory of a stopped game there were 136 objects, 110 of
them projectiles. It is not caused by a translation, but one that adds objects to the battle screen reaches it sooner
(seen).

## 7. Texts that nobody will see

These are in the export because the files hold them. As far as the program and the scripts show, the player cannot
reach them (code; estimated for the whole list):

- the sound test (§5), the script interpreter errors (`0x020FBAF9`–`0x020FC3A0`, `0x0210D77E`–`0x0210DC77`), the debug errors
  at `0x020FF2E0`–`0x020FFBF2`, the development menu at `0x02100354`–`0x02100560`, the communication test at
  `0x02113807`–`0x021138B9`;
- `SAKUSEI_BASHO`, `SYSWORD_SUBABILITYNAME` and `SYSWORD_SUBCLASSNAME`: no program or script opens these files. The table at
  `0x020E614C`, which looks like a list of `SAKUSEI_BASHO`, only draws the number of a place;
- `SETUMEI_SUBABILITY.SET`: numbered placeholders of a system that this game does not have;
- in `MAP_INFOW`, the debug map and six plain names of terrain that none of the 363 maps uses;
- in `BTL_ACT_MSG`, the entries with no `$` code: internal labels of the actions. The message shown is the next entry;
- the test party of `PLAYER_INITDATA` and nine names of furniture that nothing in the program refers to.

If you find one of them on screen, please report it.
