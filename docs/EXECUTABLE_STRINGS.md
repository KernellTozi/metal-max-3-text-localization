# Strings in the executables: references and relocation

The game program has 1,295 strings outside the data files:

| Program file | Strings | Encoding |
|---|---:|---|
| ARM9 (main executable, BLZ-compressed) | 638 | UTF-16LE: character and place names, menus, messages |
| ARM9 | 648 | Shift-JIS: sound test list, script interpreter errors, debug, kinds of shops |
| ARM9 overlays 1, 2, 3 (all load at `0x022802E0`) | 2 + 6 + 1 | UTF-16LE: minigame messages |

They are exported by `tools/02_exportar.py` (category `executavel`). `tools/05_verificacao_profunda.py` tells how
the code reaches each one. `kit/exepack.py` lets a translation make a string **longer** in some cases.

## 1. How a string is reached

`kit/exerefs.py` indexes the whole program: the ARM9 plus every overlay. For a string starting at address *A*, it
looks for:

| Kind | What it is | Counted as a pointer the tools may rewrite |
|---|---|---|
| `direct` | an aligned 32-bit word equal to *A*: tables of string pointers and literal pools loaded with `LDR` (ARM or Thumb) | yes |
| `adr_arm` | an ARM `ADD/SUB Rd, PC, #imm` that computes *A* | no |
| `direct_unaligned` | the 32-bit value *A* at an odd position | no |
| `adr_thumb` | a Thumb `ADR Rd, #imm` that computes *A* | no |
| `table_base` | a `direct` reference that the code also uses to read **past the end** of the string (`LDR Rx, =A`, then `LDR Ry, [Rx, #n]`): the compiler reused the address of a string as the base of the table after it | no |
| `code_word` | an aligned word equal to *A* inside the code that no `LDR` loads: most likely two instructions | no |
| `inside_block` | no reference to *A*; the first string of its contiguous block is referenced: base + offset, or a fixed-size record | no |
| `none` | nothing found | no |

Result on the Japanese ROM (step 05): **1,271 `direct`, 4 `inside_block`, 20 `none`.** 1 of the 1,271 strings also
has another kind of reference (step 05 column `todos_os_tipos`); it is never moved. The 24 strings without a direct
reference carry `info.referencia = sem_ponteiro_direto` in the export.

A string that has no pointer the tools can find **is not proven unused**. It can be reached by an address computed
at run time. Those strings are kept where they are.

`table_base` and `code_word` are new in 1.1.0 and need to know where the code of a file ends (`codigo_ate` in
`projeto.EXECUTAVEIS`, known for the ARM9: its data starts at `0x020E2800`). *Metal Max 2: Reloaded* has one of each; none was
found here.

### Texts that no filter of shape can find

The reader looks for strings that look like Japanese. Labels such as `HP` or `OK`, and a text of one kanji, do not. Since 1.1.0
step 05 also goes the other way: from every pointer of the program to what it points to. What decodes as text and is not in
the export goes to `saida/verificacao/apontados_fora_da_exportacao.tsv`, for a person to review. The 27 texts it
found are now exported through the reviewed lists `projeto.EXE_ACEITAR` and `EXE_ACEITAR_SJIS`, marked `revisado_a_mao`
and, when they have no Japanese, `sem_japones`.

### The character and place names

The names that dialogue inserts with `$nnN` and `$ncN` are ARM9 strings, reached through two tables of pointers
(331 at `0x02104DBC`, 71 at `0x02104974`; step 11 lists them). They are ordinary `direct` strings, so they follow the
rules below: same length or shorter in place, longer with `--allow-exe-repack` when their run allows it.

## 2. Writing a translation

| Case | What happens | Status |
|---|---|---|
| The new string fits the bytes of the old one | written in place; the rest is filled with zero bytes; nothing else moves | proven (step 16, every string) |
| It is longer, without `--allow-exe-repack` | refused by steps 14 and 15 | — |
| It is longer, with `--allow-exe-repack` | its **run** (the strings stored one after the other around it) is laid out again in the same bytes, and every `direct` pointer to a moved string is rewritten, in every file of the program | proven by test, see §3; in-game effect **pending** |

Before anything is written, every string of a run that holds a change is checked against the bytes really in the
file: the address is inside the file, the bytes there are the exported text in its own encoding, the terminator
follows, a UTF-16 string starts on an even address, and no other exported string overlaps it. A record that does
not match (an export of another ROM version, a wrong offset) stops the build. Each string is written in its own
encoding: a run that mixes UTF-16 and Shift-JIS can change in place, but is never laid out again.

The run keeps its start and end. Strings stay in their original order. Alignment is 4 when every string of the
run started on a multiple of 4, otherwise 2 for UTF-16 and 1 for Shift-JIS. If the run does not have room, the tool
says how many bytes are needed and how many are available: shorten other strings of the same run.

A run is **never** laid out again when:

1. one of its strings is reached by anything other than a `direct` pointer (`adr_*`, unaligned, `inside_block`,
   `none`), **also when it has a `direct` pointer as well**: only direct pointers can be rewritten
   (`Program.kinds()` lists every kind). A reference whose holder lies inside the bytes of an exported string is
   ignored: those bytes are text, and any halfword `0xA0xx`–`0xA7xx` of a text decodes as a Thumb `ADR`;
2. a pointer points into the middle of a string of the run;
3. one of its strings is flagged suspicious (`info.suspeito`: one character, or mixed with ASCII letters; may be
   data). 9 one-letter words were checked by hand and are no longer flagged since 1.1.1 (`projeto.EXE_CONFIRMADOS`);
4. one of its strings has a `table_base` or `code_word` reference (above), or a pointer in the secure area (the first
   `0x4000` bytes of the ARM9, encrypted in the cartridge and covered by a header checksum: never rewritten);
5. it is in an overlay and a pointer to it is in another overlay. All overlays load at the same address, so that
   pointer may belong to a different overlay;
6. there are non-zero bytes between its strings, or it mixes encodings;
7. a pointer word that would be rewritten lies inside the text of **any** exported string (text that looks like an
   address), or inside bytes that the same build writes for another reason: another run, a string changed in place;
8. a run, a string or a pointer word crosses a table of numbers that the tools know: the offset tables of the `.NAM`
   pools, which the same build may update, and the tables and buffer sizes of the name codes. The two tables of
   pointers to names (`$nn`, `$nc`) may be rewritten, because they hold real pointers.

All of this is checked before the first byte is written (`Ledger` in `kit/exepack.py`). Afterwards every byte outside
the allowed ranges is compared with the original, and each moved string is read again through each of its pointers.

A string changed **in place** whose middle is the target of a pointer is written, with a warning of step 14: nothing
moves, but if two strings share their end, the other one changes too. The only case in a UTF-16 string of the ARM9
(`0x021002C4`) looks like a pair of numbers that happens to be an address (hypothesis).

Not done by the toolkit:

- moving a string to free space elsewhere. A played translation did it in the area of the sound test of the development menu,
  which the player never opens: [IN_GAME_LIMITS.md](IN_GAME_LIMITS.md) §5;
- using the zero bytes after a run: in this game some of them belong to the next data object;
- making the ARM9 bigger. The ARM9 must still compress to its original size with BLZ; the overlays follow it in
  memory.


### The risk that remains

A 32-bit data word can equal a string address by coincidence: a number, a colour, a pair of halfwords. Such a word
would be rewritten too. The tools reduce the risk (only aligned words, only runs with no
other kind of reference), but cannot remove it. Every relocated string must be seen in game.

## 3. Evidence

On the Japanese ROM, part C of `tools/16_ida_e_volta.py` does the following:

1. In every run of at least two strings that has no blocker, it makes the **first string that can grow longer** and the others
   shorter.
2. It rebuilds the program and recompresses the ARM9 with BLZ.
3. It follows every pointer and checks every byte.

| Result | Value |
|---|---:|
| Runs laid out again | 46 (460 strings) |
| Pointers rewritten (strings that moved) | 425 |
| Pointers followed after the rebuild that reach the expected text | 491 of 491 |
| Bytes changed outside the rewritten runs and pointer words | 0 |
| Runs refused by a blocker | 24 |
| Runs where the test's own longer text did not fit | 10 |
| ROM rebuilt (ARM9 BLZ into its original size), files read back identical | yes |

Synthetic tests: `tools/testes/test_exepack.py` (fits in place, needs the flag, run laid out again, no room, pointer
into the middle, suspicious string, no pointer, text that looks like a pointer, protected tables, a run and a string
in place in one build, the final comparison), `tools/testes/test_consolidation.py` (a direct pointer plus an
ARM `ADR` to the same string, Thumb look-alikes inside text, mixed encodings, original bytes, terminator, alignment,
overlap, characters that the encoding cannot hold) and `tools/testes/test_readers.py` (strings that follow a field or
an ASCII name, full-width text).

**In game:** a complete translation with relocated strings was played, and no wrong pointer was found in this game. See every screen
with a relocated string anyway.
