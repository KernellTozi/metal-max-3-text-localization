# Tools for translators and AI-assisted translation

Everything here reads your `.po` / `.tsv` files and the export of step 02. Nothing writes the ROM. The outputs
contain game text: keep them private.

## One entry point

`tools/mm3.py` runs every step by name. The numbered scripts still work on their own, with the same arguments.

```powershell
python -X utf8 -B tools/mm3.py help                       # list of commands
python -X utf8 -B tools/mm3.py extract "D:\dumps\mm3.nds"
python -X utf8 -B tools/mm3.py pipeline                   # export -> names -> pot -> audit -> refs (after extract)
python -X utf8 -B tools/mm3.py validate D:\my_translation --rom="D:\dumps\mm3.nds"
python -X utf8 -B tools/mm3.py build D:\my_translation --rom="D:\dumps\mm3.nds" --out=D:\build\mm3_xx.nds --bps
```

## Step 18 commands

| Command | Output (in `saida/traducao/` unless `--out=`) | What for |
|---|---|---|
| `progress <folder>` | `progresso.tsv` | per category: total, done, fuzzy, pending, identical to the original |
| `repeats <folder>` | `repeticoes.tsv` | the same original translated in different ways, and untranslated copies of a translated text |
| `glossary-export [<folder>] --out=g.tsv` | glossary template | short names from the name tables (items, enemies, classes, skills, vehicles, colours, WANTED) and the character and place names of the ARM9, with your current translation |
| `glossary-check <folder> --glossary=g.tsv` | `glossario_inconsistencias.tsv` | entries whose original has a glossary term but whose translation lacks its target; exit code 1 if any |
| `jsonl [<folder>] --out=x.jsonl [--category=dialogos]` | one JSON object per entry | context for people or AI tools |
| `group [<folder>] --by=map\|speaker\|event --out=<dir>` | one TSV per group | dialogue grouped for review |

Batch validation of a whole folder is step 14 (`mm3.py validate`), which checks every file of the folder at once.

## Context given to each entry (`jsonl`, `group`)

| Field | Source | Status |
|---|---|---|
| `id`, `origem`, `arquivo`, `chave` | the export | exact |
| `category`, `original`, `translation`, `fuzzy` | export and your `.po` | exact |
| `map` | name of the `.MSG` (`060_T01.MSG` → `T01`) | exact |
| `page`, `group`, `previous_key`, `next_key` | the `.MSG` structure | exact |
| `codes` | control codes and substitutions present | exact |
| `font`, `max_line_px` | the font that draws the text and the widest original line of its group, in pixels | see [REINSERTION.md](REINSERTION.md) §2 |
| `label` | the script label of a dialogue ID, read from the file | exact |
| `speaker_npc`, `speaker_name`, `speaker_source` | the NPC of the same `.MSG` whose label starts the line's label, and that NPC's place or speaker name | **inferred** |
| `event` | the label without its last `_` part | inferred |

### Script labels

A dialogue ID is the CRC32 of an ASCII script label, and every `.MSG` file carries the labels of its own texts
([FILE_FORMATS.md](FILE_FORMATS.md#3-dialogue-msg-ler_msg)). All 16,632 pages have their exact label. Labels are useful
as context (place, NPC, kind of line), never as keys.

### Speakers

Two sources, of different strength:

- **The line itself.** 4,447 pages start with a name code (`$nn012`) and an opening quote mark: that is the speaker. Step 11
  says which name the number is.
- **The label (inferred).** The `NPCT` table of a `.MSG` lists NPCs (label and name). A line is linked to an NPC when
  the line's label starts with the NPC's label. Result: 4,764 of 16,632 dialogue pages have an inferred NPC, 1,455 of
  them with a name. Lines without a matching NPC are left empty, not guessed.
