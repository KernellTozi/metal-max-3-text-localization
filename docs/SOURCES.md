# Sources and provenance

The documentation was taken **only from the original Japanese game**, opened read-only. No game file was modified, and no other version, patch or translation was used.

Check your copy against these hashes before comparing results: with another version or a modified dump, IDs and addresses change.

| Source | Identification |
|---|---|
| Japanese cartridge dump (`.nds`, 67,108,864 bytes) | title `METALMAX3`, game code `BM9J`. sha256 `a22662355b6437727de54cb9ffb06284b5b9eea9e62a9e7b99806440de062ff5`, md5 `b433577503904f212809e8a38c703ca1`, CRC32 `0FC508B3` |

**This dump is not the one listed by public databases.** Public lists give CRC32 `03440034`, md5
`36cdcc2a5319144e149420d30b91fdf1` and sha1 `320901ad2778842e40a2c0c7871bb6bd2804cd75` for the game. A different hash does
not make either copy wrong. We did not have that file, so the comparison is **pending**; what our copy shows by itself:

| Finding in our copy | Class |
|---|---|
| The header checksum (`0x15E`) and the logo checksum are right; the used area ends at `0x3F2503B` and the rest is filled with `FF` | proven |
| The secure area (first 0x800 bytes of the ARM9) is in readable form: it starts with the usual mark `FF DE FF E7`, and its checksum in the header (`0x6C`: `7E94`) is not the one of the bytes present (`BFC3`) | proven |
| Header bytes `0x200`–`0x3FFF` are all zero, although the header flags (`0x1BF` = `60`) are those of a cartridge with signature data in that area | proven (the bytes); hypothesis (that data was there and the dumping tool dropped it) |
| Filling the end of the ROM, or also the gaps between files, with `00` or `FF` does not give the public hashes | proven |
| A copy with the original secure area or with that header data has another hash, and the same texts, files and addresses | hypothesis: it would explain the difference; nobody compared two dumps here |

None of those areas is read by the tools, except the ARM9 itself, whose first 0x4000 bytes are never changed. Nothing here
encrypts or decrypts a ROM. If your copy has another hash and you compare it, please open an issue with the result.

The tools do not check the hash: they read any dump with the same structure. One rule remains: use **one** ROM from
extraction to build, because step 14 compares the SHA-256 of every input (`--allow-other-source` accepts a
difference that you have checked). To know whether your files are the same as ours, compare the `sha1` of each file in
[`data/inventario_arquivos.tsv`](../data/inventario_arquivos.tsv) with your own `saida/inventario/arquivos.tsv`.

Inner hashes, to check that your extraction matches:

| Part | sha256 |
|---|---|
| ARM9 (compressed, 859,976 bytes; 1,146,840 decompressed) | `f271878272f1da5143e5e3782328aebbe3b3cbc0a82ea436759e04d42af9671f` |
| ARM7 (145,160 bytes) | `fafd6aa620d38c8391d841f3e892dc849d9ed60fcf4e2a36ab7582a050daa26e` |
| Banner | `1fc82fcf0b6f51ec1e6aa25820a902bd6c6ea7a405a4c8b51fa62a850fdf0fc0` |

## What was read

| Part | Contents | Read |
|---|---|---|
| NitroFS | 183 entries: 174 `pack_data.pak` packages, 4 overlays, 5 loose files | all |
| Package members | 15,168 files (models, textures, 2D graphics, scripts, data tables, text) | all |
| Executables | ARM9, ARM7, 4 ARM9 overlays | all (ARM7 has no text) |
| Sound | `mm3sound.sdat` | listed; no text |

In total, 15,181 files were read. Origins in the data files:

- `rom` = loose NitroFS files and the executables;
- `pak` = package members.

## Tools and versions

- Python 3.13, standard library only (Pillow only for the optional contact sheets). No third-party program was run.
- The ROM, package, BLZ and `NCPS` readers are in [`tools/mm3doc/nds.py`](../tools/mm3doc/nds.py) and [`tools/textdoc/compressao.py`](../tools/textdoc/compressao.py). They were written for this work.
- `tools/textdoc/` is a generic text-documentation core (scan, records, gettext, leftovers, charts). It is shared with similar projects for other games.
