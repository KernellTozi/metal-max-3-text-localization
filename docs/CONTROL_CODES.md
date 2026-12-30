# Control codes

Text in *Metal Max 3* carries inline codes for names, numbers, pauses, window behaviour, choices and positions. The full census is in [`data/codigos_controle.tsv`](../data/codigos_controle.tsv): 403 distinct forms and 12,188 occurrences. For each form it lists the occurrences, the entries that use it, the categories and example references.

**Rule of thumb:** copy every code exactly, with its case, digits and brackets. Translate only the text *inside* the brackets of `$WS…(…)`.

Two kinds of evidence are used below. **Code**: read in the program of the Japanese ROM (the text routine of the ARM9). **Data**: inferred from the context of all occurrences. What a played translation showed is in [IN_GAME_LIMITS.md](IN_GAME_LIMITS.md).

## Names by number

Dialogue almost never spells a name. It carries a code with a number, and the game looks the name up (code; the routine is at `0x02025B68`):

| Code | Occurrences | Numbers used | Inserts | Where the name is translated |
|---|---:|---:|---|---|
| `$nnN` | 6,734 | 158 | a character | ARM9 strings, through a table of 331 pointers at `0x02104DBC` |
| `$ncN` | 431 | 40 | a town or place | ARM9 strings, 71 pointers at `0x02104974` |
| `$niN` | 356 | 83 | an item | `ITEMLIST.NAM`, 100 item numbers at `0x020E5E70` |
| `$neN` | 53 | 7 | an enemy | `ENE_MONSTER.NAM`, 15 enemy numbers at `0x020E5C34` |
| `$nwN` | 158 | 16 | a WANTED enemy | `WANTED_DATA.NAM`, 32 records at `0x020E65F4` |
| `$ntN`, `$nt` | 9 + 14 | 1 | the protagonist's title (`$nt0`) | `SYSWORD_TOORINA.NAM`, 41 entries at `0x020E5C74` |

[`data/nomes_por_codigo.tsv`](../data/nomes_por_codigo.tsv) (step 11) resolves every number to the file and key of its string, with how often the texts use it. Make your own list with the names:

```powershell
python -X utf8 -B tools/mm3.py names
```

What to know:

- **The digits are one decimal number.** The game reads every digit that follows: `$nn003`, `$nn03` and `$nn3` are the same code (the original mixes these forms), and step 14 accepts any of them. Do not put a half-width digit right after a code: it would join the number. Full-width digits are safe.
- **`$ne` and `$nw` cut long names.** They go through a 24-byte buffer: 11 UTF-16 units (one for each ordinary character) and the end mark. A longer name shows whole in the lists that read the table directly, but a dialogue that inserts it shows only the first 11 characters. `$nt` copies at most 32 bytes (15 units and the end mark) and adds no end mark of its own: a longer title would be shown with whatever follows it in memory. Step 14 warns about each name that passes these limits, and says so when it could not check them (files missing, another version of the ARM9, damaged tables) (`$nn`, `$nc` and `$ni` have no such limit in the routine).
- **Many lines start with their speaker**: `$nn012` and an opening quote mark (4,447 pages). Others start with `$_0` (the slot filled with the name of the person who talks). Whether you keep the quotation marks is a style choice; the code must stay.
- Entries 61–70 of the place table and 228–231, 328–330 of the character table hold only their own number: placeholders.

## Other substitutions (a value is inserted)

| Code | Occurrences | Inserts | Evidence |
|---|---:|---|---|
| `$_0` … `$_6`, `$_9` | 605 | Generic slots filled by the script: a name, an item, a price, a number. `$_0` is the most common (308), often as the speaker name | data |
| `$_I` | 304 | An item name | data |
| `$_K` | 59 | A count or quantity | data |
| `$_M` | 79 | An amount of money (followed by the currency sign) | data |
| `$_N` | 247 | A vehicle or character name in system messages | data |
| `$np` | 488 | The protagonist's name in dialogue; the acting member in system messages | code + data |
| `$np0` … `$np3` | 91 | The name of party member N | code |
| `$nm` | 2 | Read from the same table of party names | code |
| `$nu` | 8 | A made-up name of up to 7 characters (one event) | hypothesis |
| `$nk` | 0 | Vehicle type. The program handles it (15 names); no text uses it | code |
| `$BN` | 554 | Battle: the name of the acting unit | data |
| `$BI` | 15 | Battle: the item used | data |
| `$BD` | 7 | Battle: the damage number | data |
| `%d`, `%2d`, `%3d`, `%s` | — | C printf formats in executable strings. Keep them in the same order, each one in the same option or branch. | data |

**Grammar warning:** a substituted name or number cannot carry gender or plural information by itself. Write sentences that work for any value. The conditional words of other games of the series (`$?s`, `$?m`, `$?r`) **do not occur** in this one, and nothing shows that the program supports them: do not add them.

**One broken code in the original:** `070_T06_SHOP01.MSG`, key `B12ACCD0:p0`, has `$_` with no letter after it. The same line
in the other shops has `$_I` (the item), so it looks like a typing mistake (hypothesis). Keep `$_` or leave it out; do not
put an ASCII digit or capital letter right after it.

## Choices

| Code | Occurrences | Meaning |
|---|---:|---|
| `$WSB(yes,no)` | 18 | Two-option question; the arguments are the visible options |
| `$WSA(a,b,c…)` | 1 | List of options |
| `$WSA1(…)` | 1 | Variant of `$WSA` |

**The arguments are the menu options the player sees.** Translate them, keep the commas, and keep them short: they share the width of the choice window. Choices inside dialogue are not written this way: their options are separate texts.

## Window and page control

| Code | Occurrences | Meaning (data) |
|---|---:|---|
| `$WW` | 552 | Wait for a button press |
| `$WP` | 351 | End of a page or paragraph (new page in the same window) |
| `$WZ` | 104 | Close the window |
| `$WC` | 66 | Use the notice/result window |
| `$WQ` | 28 | Use the question window |
| `$WT` | 24 | Use the "enemy appears" window |
| `$WO` | 4 | Selection or number-entry window variant |
| `@wN` | 581 | Pause (5 different lengths; the unit is not confirmed) |
| NUL (`\0` in the export) | — | Page break inside a dialogue group |

## Screen position (executable only)

| Code | Occurrences | Meaning |
|---|---:|---|
| `@xNNN` | 28 | Step **back**: move the drawing position NNN pixels to the left (3 ASCII digits) |
| `@yNNN` | 53 | Move the drawing position to row NNN |

These are used in the options and customization screens to place labels and values in columns. `@xNNN` is **not** a column: it goes back from the end of the text already drawn, so the number depends on the width of the words before it. Work it out again for each translated line (step 14 reminds you). Until 1.0.1 this page called it a column; the program and a played translation show otherwise. The digits after the code are always three; a full-width digit right after them is text.

## Size budgets

From [`data/medidas.json`](../data/medidas.json). A full-width character is one unit; half-width letters are narrower in the proportional fonts, so Latin text usually fits more characters in the same width.

| Category | Lines per page (p99) | Characters per line (p99) | Max seen |
|---|---:|---:|---:|
| Dialogue | 3 | 16 | 22 |
| System messages | 7 | 28 | 36 |
| Descriptions | 6 | 18 | 20 |
| Name lists | 3 | 19 | 49 |
| Executable | 5 | 30 | 108 |
| Credits | 1 | 26 | 29 |
| Speaker and window names | 1 | 11 | 12 |

The characters of a line count the codes too (a `$nn012` counts as six), so these are upper bounds. Step 14 measures pixels and leaves the codes out.
