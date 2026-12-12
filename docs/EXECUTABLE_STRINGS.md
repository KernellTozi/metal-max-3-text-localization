# Strings in the executables: references and relocation

The game program has 1,268 strings outside the data files:

| Program file | Strings | Encoding |
|---|---:|---|
| ARM9 (main executable, BLZ-compressed) | 628 | UTF-16LE: character and place names, menus, messages |
| ARM9 | 634 | Shift-JIS: sound test list, script interpreter errors, debug, kinds of shops |
| ARM9 overlays 1, 2, 3 (all load at `0x022802E0`) | 1 + 4 + 1 | UTF-16LE: minigame messages |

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
| `inside_block` | no reference to *A*; the first string of its contiguous block is referenced: base + offset, or a fixed-size record | no |
| `none` | nothing found | no |

Result on the Japanese ROM (step 05): **1,244 `direct`, 3 `inside_block`, 21 `none`.** 1 of the 1,244 strings also
has another kind of reference (step 05 column `todos_os_tipos`); it is never moved. The 24 strings without a direct
reference carry `info.referencia = sem_ponteiro_direto` in the export.

A string that has no pointer the tools can find **is not proven unused**. It can be reached by an address computed
at run time. Those strings are kept where they are.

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
   data);
4. it is in an overlay and a pointer to it is in another overlay. All overlays load at the same address, so that
   pointer may belong to a different overlay;
5. there are non-zero bytes between its strings, or it mixes encodings;
6. a pointer word that would be rewritten lies inside the text of **any** exported string (text that looks like an
   address), or inside bytes that the same build writes for another reason: another run, a string changed in place;
7. a run, a string or a pointer word crosses a table of numbers that the tools know: the offset tables of the `.NAM`
   pools, which the same build may update, and the tables and buffer sizes of the name codes. The two tables of
   pointers to names (`$nn`, `$nc`) may be rewritten, because they hold real pointers.

All of this is checked before the first byte is written (`Ledger` in `kit/exepack.py`). Afterwards every byte outside
the allowed ranges is compared with the original, and each moved string is read again through each of its pointers.

A string changed **in place** whose middle is the target of a pointer is written, with a warning of step 14: nothing
moves, but if two strings share their end, the other one changes too. The only case in a UTF-16 string of the ARM9
(`0x021002C4`) looks like a pair of numbers that happens to be an address (hypothesis).

Not done on purpose:

- moving a string to free space elsewhere;
- using the zero bytes after a run: in this game some of them belong to the next data object;
- making the ARM9 bigger. The ARM9 must still compress to its original size with BLZ; the overlays follow it in
  memory.

Each of those needs knowledge of the memory map that data alone cannot give.

### The risk that remains

A 32-bit data word can equal a string address by coincidence: a number, a colour, a pair of halfwords. Such a word
would be rewritten too. The tools reduce the risk (only aligned words, only runs with no
other kind of reference), but cannot remove it. Every relocated string must be seen in game.

## 3. Evidence

On the Japanese ROM, part C of `tools/16_ida_e_volta.py` does the following:

1. In every run of at least two strings that has no blocker, it makes the **first string longer** and the others
   shorter.
2. It rebuilds the program and recompresses the ARM9 with BLZ.
3. It follows every pointer and checks every byte.

| Result | Value |
|---|---:|
| Runs laid out again | 50 (454 strings) |
| Pointers rewritten (strings that moved) | 409 |
| Pointers followed after the rebuild that reach the expected text | 484 of 484 |
| Bytes changed outside the rewritten runs and pointer words | 0 |
| Runs refused by a blocker | 26 |
| Runs where the test's own longer text did not fit | 10 |
| ROM rebuilt (ARM9 BLZ into its original size), files read back identical | yes |

Synthetic tests: `tools/testes/test_exepack.py` (fits in place, needs the flag, run laid out again, no room, pointer
into the middle, suspicious string, no pointer, text that looks like a pointer, protected tables, a run and a string
in place in one build, the final comparison), `tools/testes/test_consolidation.py` (a direct pointer plus an
ARM `ADR` to the same string, Thumb look-alikes inside text, mixed encodings, original bytes, terminator, alignment,
overlap, characters that the encoding cannot hold) and `tools/testes/test_readers.py` (strings that follow a field or
an ASCII name, full-width text).

**Pending (gameplay):** whether the screens that show relocated strings display them, and whether any rewritten
word was data rather than a pointer.
