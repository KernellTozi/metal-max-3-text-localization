# Data dictionary

The tools were written by a Brazilian team, so file, column and category names are in Portuguese. This page translates them.

## Files in `data/`

| File | Contents |
|---|---|
| `mapa_de_textos.tsv` | **Text map**: one row per text, **without the text** (columns below). 25,913 rows. |
| `inventario_arquivos.tsv` | **File inventory**: all 15,181 files read, with size, SHA-1, signature, compression and raw-scan counts (`chars_utf8`, `chars_utf16`, `chars_sjis`). |
| `cobertura.tsv` | **Coverage**: for each file, Japanese characters found by the raw scan (`achado`) vs. exported by the readers (`exportado`), the difference (`faltando`) and the verdict (`situacao`: `ok`, or `ruido_revisado` = reviewed, binary noise). |
| `codigos_controle.tsv` | **Control-code census**: code, family, occurrences, entries, categories, example references. |
| `medidas.json` | **Measurements**: max/mode/p99 of lines per page and characters per line, per category. |
| `resumo.json` | **Summary** of the export (files read, records per category, failures). |
| `volumes.json` | Japanese characters and records per category (source of the chart in the README). |
| `nomes_por_codigo.tsv` | **Names by code**: for each `$nnN`, `$ncN`, `$niN`, `$neN`, `$nwN`, `$ntN`, the file and key of its string (columns below). |
| `texturas_com_texto.tsv` | **Images with text**: package (`pak`), file (`membro`), class (`classe`), screen (`screen`). |

## Columns of `mapa_de_textos.tsv`

| Column | Meaning |
|---|---|
| `categoria` | category (table below) |
| `origem` | origin: `rom` (loose NitroFS files and executables), `pak` (package members) |
| `arquivo` | file path. For `pak`, `<package path>/<member index>_<member name>`; for executables, `sys/arm9.bin`, `sys/overlay9/overlay9_000N.bin` |
| `chave` | key (see below) |
| `deslocamento` | byte offset of the text in the (decompressed) file |
| `vale_no_jogo` | "counts in game": always `sim` (yes) here, since there is no update that replaces files |
| `bytes_utf8` | size of the text in UTF-8 bytes |
| `paginas` | pages (NUL-separated parts) |
| `linhas_max` | most lines in one page |
| `codigos` | control codes used (arguments shortened to `(…)`) |
| `rotulo_script` | script label whose CRC32 is the dialogue ID, read from the file (dialogue only) |
| `sha1_texto` | first 12 hex digits of the SHA-1 of the text after unescaping, to check your copy without publishing the text |

In your own export (`saida/textos_origem/*.tsv`) there are also:

- `texto`: the text. Escapes: `\n`, `\0` (NUL), `\t`, `\r`, `\\`.
- `info`: JSON with extra data.

| `info` field | Where | Meaning |
|---|---|---|
| `grupo`, `pagina`, `ordem_tcrc` | dialogue | byte offset of the text group, page inside it, position of the key in `TCRC` |
| `rotulo` | dialogue | script label, from the `LABL` section of the file |
| `referencia` | executable | `sem_ponteiro_direto`: no direct pointer found (reached as base + offset, or no reference found); see [EXECUTABLE_STRINGS.md](EXECUTABLE_STRINGS.md) |
| `suspeito` | executable | pointed to, but may be data (one character, or mixed with ASCII); refused unless `--allow-suspicious` |
| `revisado_a_mao` | executable | accepted by hand (`projeto.EXE_ACEITAR`, `EXE_ACEITAR_SJIS`): the shape filters do not see it, or would flag it as suspicious (`EXE_CONFIRMADOS`) |
| `sem_japones` | executable | already in Latin letters, digits or signs in the original (`HP`, `OK`): translate it only if your language needs it |
| `mesmo_texto_que` | any | other keys with the same text (none in this game) |
| `npcs` | speaker and window names | NPC labels from `NPCT` that use this name |
| `indice` | `.NAM`, `.SET` | index of the string in the file |
| `registro`, `campos`, `tipo` | credits | record number, fields that point to this string, record type |
| `codificacao` | executable | `utf-16le` or `shift_jis` |
| `idioma`, `capacidade_caracteres` | banner | language slot, size limit |
| `desenvolvimento` | executable | Shift-JIS development text (sound test, script errors) |
| `revisado_a_mao` | executable | string accepted after looking at the bytes (the automatic filter refuses it) |
| `funcao` | scripts | the script function that holds the literal |
| `depuracao`, `compressao`, `linha` | scripts | debug string (`true`/`false`), container the file came from, line number in source files |

### Keys (`chave`)

| Format | Key | Example |
|---|---|---|
| `.MSG` dialogue | `<CRC32 of the label>:p<page>` | `71A13206:p0` |
| `.MSG` `NAME` | `NAME@<byte offset>` | `NAME@2` |
| `.NAM` | `c<offset in characters>` | `c3552` |
| `.SET` | entry index | `1` |
| `STAFF_LIST.ARR` | `record.field` | `12.0` |
| Executable | RAM address | `0x020FEC92` |
| Banner | `titulo_<language in Portuguese>` | `titulo_japones`, `titulo_ingles` |
| Compiled script | `L<n>`: index of the string literal in the file | `L56` |
| Script source, `.TXT`, `.BAT` | line number | `3` |
| `MAP_INFOA.NAM` | `b<offset in bytes>` (ASCII pool) | `b1` |

## Columns of `nomes_por_codigo.tsv`

| Column | Meaning |
|---|---|
| `code`, `status` | the code (`$nn12`); `text` = its string is in the export, `empty` = the entry is an empty string, `not_exported` = a placeholder that holds only its own number |
| `uses_in_texts` | how many times the original texts use it |
| `file`, `key` | where its string is (same keys as `mapa_de_textos.tsv`, with the origin in front of the file) |
| `table` | where the game reads the number: file, offset, and the record when there is one in between |
| `buffer_characters` | longest name that the code inserts whole (empty = no limit found in the routine) |

## Categories

| `categoria` | English | Rows |
|---|---|---:|
| `dialogos` | dialogue (`.MSG` pages) | 16,632 |
| `nomes_falantes` | speaker and window names (`.MSG` `NAME` section) | 335 |
| `mensagens_sistema` | system, battle, shop and WANTED messages (`.NAM`) | 1,829 |
| `tabelas` | name lists (`.NAM`) | 2,412 |
| `descricoes` | descriptions and adventure guide (`.SET`, `GUIDE_*.NAM`) | 1,543 |
| `creditos` | staff credits | 497 |
| `executavel` | executable strings | 1,295 |
| `menu_interface` | DS menu title (banner) | 6 |
| `scripts` | script literals (`.NUT`) | 686 |
| `listas_internas` | internal map ID list (`MAP_INFOA.NAM`) | 390 |
| `texto_simples` | development notes (`.TXT`, `.BAT`) | 288 |
| `varredura_candidatos` | raw-scan fragments in files with no reader. Only in your own export, not in the map; all were reviewed and are noise. | 493 |

## Leftover classes (tool `06`)

| `visibilidade` | Meaning |
|---|---|
| `visivel` | visible in game |
| `provavel` | probably visible: confirm in game |
| `interno` | internal: debug, development list, sample code or binary noise |
