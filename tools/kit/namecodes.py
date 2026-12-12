"""Names inserted by control codes: which string `$nn12`, `$nc3`, `$ni5`... stands for.

The text routine of the ARM9 reads every decimal digit after the two letters as ONE number N (`$nn003` = `$nn3`) and
looks it up in a table of the executable. CONFIRMED in the code of the Japanese ROM (routine at 0x02025B68):

| code   | table (ARM9 image offset)                          | leads to                                             |
|--------|----------------------------------------------------|------------------------------------------------------|
| `$nnN` | u32 pointers at 0x104DBC                            | character names, in the ARM9                         |
| `$ncN` | u32 pointers at 0x104974                            | place names, in the ARM9                             |
| `$niN` | u16 item numbers at 0xE5E70 -> ITEMLIST.ARR record  | 019_ITEMLIST.NAM (field +0, byte offset)             |
| `$neN` | u16 enemy numbers at 0xE5C34 -> ENE_MONSTER.ARR     | 009_ENE_MONSTER.NAM (field +0, byte offset)          |
| `$nwN` | u16 byte offsets at 0xE65F4, one every 16 bytes     | 049_WANTED_DATA.NAM                                  |
| `$ntN` | u16 byte offsets at 0xE5C74                         | 046_SYSWORD_TOORINA.NAM (999 = the title in use)     |

`$npN` / `$nmN` read names kept in RAM (party members, named by the player) and `$nu` makes up a short text: they have
no string of their own.

Buffers: `$neN` and `$nwN` go through a 24-byte copy (11 characters + NUL) and `$ntN` through a 32-byte one. A longer
name is shown whole where the game reads the table directly, but CUT where a text inserts it with the code.
"""
from __future__ import annotations

import struct
from pathlib import Path

from kit import lz

ARM9 = 'rom/sys/arm9.bin'
BASE = 0x02000000
DATA = 'pak/xls/data/pack_data.pak/'
POINTERS = {'nn': (0x104DBC, 331), 'nc': (0x104974, 71)}
RECORDS = {'ni': (0xE5E70, 100, '018_ITEMLIST.ARR', 12, '019_ITEMLIST.NAM'),
           'ne': (0xE5C34, 15, '008_ENE_MONSTER.ARR', 0x6C, '009_ENE_MONSTER.NAM')}
OFFSETS = {'nw': (0xE65F4, 32, 16, '049_WANTED_DATA.NAM'), 'nt': (0xE5C74, 41, 2, '046_SYSWORD_TOORINA.NAM')}
LIMITS = {'ne': 11, 'nw': 11, 'nt': 15}            # characters that fit the copy buffer, without the NUL


def _read(fs, key):
    origem, rel = key.split('/', 1)
    d = (Path(fs[origem]) / rel).read_bytes()
    return lz.unpack_ncps(d) if d[:4] == b'NCPS' else d


def resolve(fs) -> list[dict]:
    """[{code, number, file, key, table}] for every entry of every table (key = the key of step 02)."""
    arm9 = _read(fs, ARM9)
    out = []
    for name, (at, n) in POINTERS.items():
        for i in range(n):
            v = struct.unpack_from('<I', arm9, at + 4 * i)[0]
            if not BASE <= v < BASE + len(arm9):
                raise ValueError(f'$%s%d: 0x%08X is not an address of the ARM9 (other ROM version?)' % (name, i, v))
            out.append(dict(code=f'${name}{i}', number=i, file=ARM9, key=f'0x{v:08X}', table=f'{ARM9}@0x{at + 4 * i:X}'))
    for name, (at, n, arr, size, nam) in RECORDS.items():
        a = _read(fs, DATA + arr)
        for i in range(n):
            rec = struct.unpack_from('<H', arm9, at + 2 * i)[0]
            if (rec + 1) * size > len(a):
                raise ValueError(f'${name}{i}: record {rec} is outside {arr} (other ROM version?)')
            o = struct.unpack_from('<H', a, rec * size)[0]
            out.append(dict(code=f'${name}{i}', number=i, file=DATA + nam, key=f'c{o // 2}',
                            table=f'{ARM9}@0x{at + 2 * i:X} -> {arr} record {rec}'))
    for name, (at, n, step, nam) in OFFSETS.items():
        for i in range(n):
            o = struct.unpack_from('<H', arm9, at + step * i)[0]
            out.append(dict(code=f'${name}{i}', number=i, file=DATA + nam, key=f'c{o // 2}',
                            table=f'{ARM9}@0x{at + step * i:X}'))
    return out


def name_limits(fs, records) -> dict:
    """{(file, key): (characters, code)} of the exported names that a code copies through a short buffer. {} when the
    game files are not there (a text-only check)."""
    try:
        rows = resolve(fs)
    except (OSError, KeyError, struct.error, ValueError):
        return {}
    out = {}
    for r in rows:
        lim = LIMITS.get(r['code'][1:3])
        if lim and r['key'] in records.get(r['file'], {}):
            out[r['file'], r['key']] = (lim, r['code'])
    return out
