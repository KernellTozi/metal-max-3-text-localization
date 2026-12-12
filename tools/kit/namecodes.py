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

Buffers (sizes in BYTES; the text is UTF-16LE, so a character takes 2, or 4 outside the BMP). CONFIRMED in the code:
- `$neN` and `$nwN`: the u32 at 0xFAB20 (24) is the size of the copy; the routine always writes the NUL in the last
  two bytes, so a longer name is CUT to 11 UTF-16 units;
- `$ntN`: at most 32 bytes are copied (`cmp r5, #0x20` at 0x76674) and no NUL is added: up to 15 units + NUL fit. A
  longer title reaches the text without its end mark: what is shown after it is not predictable.
Where the game reads a table directly the whole name is shown.

None of this is true of another version of the ARM9, so the tables are used only after `check_layout` finds, at fixed
places of the code, the addresses and the sizes written above. Outcomes (`NameTableError.status`, `NameLimits.status`):
checked      the code refers to these tables and every entry leads to a valid string start
unavailable  a file is missing from the extraction: nothing was verified
incompatible the code does not refer to these tables (another version of the ARM9): nothing was verified
corrupt      the code matches, but an entry of a table leads outside its file or to something that is not a string
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

from kit import lz

ARM9 = 'rom/sys/arm9.bin'
BASE = 0x02000000
DATA = 'pak/xls/data/pack_data.pak/'
POINTERS = {'nn': (0x104DBC, 331), 'nc': (0x104974, 71)}
RECORDS = {'ni': (0xE5E70, 100, '018_ITEMLIST.ARR', 12, '019_ITEMLIST.NAM'),
           'ne': (0xE5C34, 15, '008_ENE_MONSTER.ARR', 0x6C, '009_ENE_MONSTER.NAM')}
OFFSETS = {'nw': (0xE65F4, 32, 16, '049_WANTED_DATA.NAM'), 'nt': (0xE5C74, 41, 2, '046_SYSWORD_TOORINA.NAM')}
BUFFERS = {'ne': 24, 'nw': 24, 'nt': 32}                              # bytes, with the NUL
LIMITS = {k: v // 2 - 1 for k, v in BUFFERS.items()}                  # UTF-16 units that fit, without the NUL
NO_TERMINATOR = ('nt',)                                               # a longer name loses its NUL in the copy
# (ARM9 offset, struct format, value expected, what it is): the evidence that the tables above belong to this ARM9
LAYOUT = (
    (0x25ED4, '<I', BASE + 0x104DBC, '$nn table address'),
    (0x25EDC, '<I', BASE + 0x104974, '$nc table address'),
    (0x25EF8, '<I', BASE + 0xE5E70, '$ni table address'),
    (0x25F08, '<I', BASE + 0xE5C34, '$ne table address'),
    (0x25EE0, '<I', BASE + 0xE65F4, '$nw table address'),
    (0x766A0, '<I', BASE + 0xE5C74, '$nt table address'),
    (0x25EF4, '<I', BASE + 0xFAB20, 'address of the $ne/$nw buffer size'),
    (0xFAB20, '<I', BUFFERS['ne'], '$ne/$nw buffer size'),
    (0x76674, '<H', 0x2D00 | BUFFERS['nt'], '$nt buffer size (cmp r5, #size)'),
)


class NameTableError(ValueError):
    """Why the name tables could not be used: status = unavailable | incompatible | corrupt."""
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


@dataclass
class NameLimits:
    """status 'checked': `limits` is complete ({} = no exported name has a limit). Any other status: NOTHING was
    verified, and the empty `limits` does not mean that there is no limit."""
    status: str
    reason: str = ''
    limits: dict = field(default_factory=dict)                        # {(file, key): (UTF-16 units, code)}


def _read(fs, key):
    origem, rel = key.split('/', 1)
    try:
        d = (Path(fs[origem]) / rel).read_bytes()
    except (OSError, KeyError) as e:
        raise NameTableError('unavailable', f'{key}: not in the extraction ({type(e).__name__})')
    try:
        return lz.unpack_ncps(d) if d[:4] == b'NCPS' else d
    except (ValueError, IndexError, struct.error) as e:
        raise NameTableError('corrupt', f'{key}: cannot be decompressed ({e})')


def check_layout(arm9: bytes) -> None:
    """Raises NameTableError('incompatible') unless the code refers to the tables of this module. No hash of the whole
    ROM is asked for: a copy with other padding, or a translated one with the same code, is fine."""
    for at, fmt, want, what in LAYOUT:
        got = struct.unpack_from(fmt, arm9, at)[0] if at + struct.calcsize(fmt) <= len(arm9) else None
        if got != want:
            raise NameTableError('incompatible', f'{ARM9}@0x{at:X}: {what} is '
                                                 f'{"outside the file" if got is None else hex(got)}, not {want:#x} '
                                                 f'(another version of the ARM9?)')


def protected(arm9: bytes) -> list:
    """[(file, start, end, what, True = u32 pointers)] of the tables above and of the values they depend on, for
    kit/exepack.py. [] when this is another version of the ARM9 (the places would mean nothing)."""
    try:
        check_layout(arm9)
    except NameTableError:
        return []
    out = [(ARM9, at, at + 4 * n, f'${k} name table', True) for k, (at, n) in POINTERS.items()]
    out += [(ARM9, at, at + 2 * n, f'${k} number table', False) for k, (at, n, *_) in RECORDS.items()]
    out += [(ARM9, at + step * i, at + step * i + 2, f'${k} offset table', False)
            for k, (at, n, step, _) in OFFSETS.items() for i in range(n)]
    return out + [(ARM9, at, at + struct.calcsize(fmt), what, False) for at, fmt, _, what in LAYOUT]


def _string_at(data: bytes, o: int, where: str, pool: bool) -> None:
    """o must be the start of a NUL-terminated UTF-16LE string. In a pool (.NAM) the two bytes before it must be the NUL
    of the string before; in the ARM9 the first string of a run may follow other data."""
    if o % 2:
        raise NameTableError('corrupt', f'{where}: odd offset 0x{o:X}')
    if not 0 <= o <= len(data) - 2:
        raise NameTableError('corrupt', f'{where}: 0x{o:X} is outside the file ({len(data)} bytes)')
    if pool and o and data[o - 2:o] != b'\0\0':
        raise NameTableError('corrupt', f'{where}: 0x{o:X} is in the middle of a string')
    e = o
    while data[e:e + 2] != b'\0\0':
        e += 2
        if e + 2 > len(data):
            raise NameTableError('corrupt', f'{where}: no terminator after 0x{o:X}')


def resolve(fs) -> list[dict]:
    """[{code, number, file, key, table}] for every entry of every table (key = the key of step 02). Raises
    NameTableError when the tables are missing, belong to another version, or lead to something that is not a string."""
    arm9 = _read(fs, ARM9)
    check_layout(arm9)
    out = []
    for name, (at, n) in POINTERS.items():
        for i in range(n):
            v = struct.unpack_from('<I', arm9, at + 4 * i)[0]
            if not BASE <= v < BASE + len(arm9):
                raise NameTableError('corrupt', f'${name}{i}: 0x{v:08X} is not an address of the ARM9')
            _string_at(arm9, v - BASE, f'${name}{i}', False)
            out.append(dict(code=f'${name}{i}', number=i, file=ARM9, key=f'0x{v:08X}', table=f'{ARM9}@0x{at + 4 * i:X}'))
    for name, (at, n, arr, size, nam) in RECORDS.items():
        a, pool = _read(fs, DATA + arr), _read(fs, DATA + nam)
        for i in range(n):
            rec = struct.unpack_from('<H', arm9, at + 2 * i)[0]
            if (rec + 1) * size > len(a):
                raise NameTableError('corrupt', f'${name}{i}: record {rec} is outside {arr}')
            o = struct.unpack_from('<H', a, rec * size)[0]
            _string_at(pool, o, f'${name}{i} -> {nam}', True)
            out.append(dict(code=f'${name}{i}', number=i, file=DATA + nam, key=f'c{o // 2}',
                            table=f'{ARM9}@0x{at + 2 * i:X} -> {arr} record {rec}'))
    for name, (at, n, step, nam) in OFFSETS.items():
        pool = _read(fs, DATA + nam)
        for i in range(n):
            o = struct.unpack_from('<H', arm9, at + step * i)[0]
            _string_at(pool, o, f'${name}{i} -> {nam}', True)
            out.append(dict(code=f'${name}{i}', number=i, file=DATA + nam, key=f'c{o // 2}',
                            table=f'{ARM9}@0x{at + step * i:X}'))
    return out


def name_limits(fs, records) -> NameLimits:
    """Limits of the exported names that a code copies through a short buffer. Look at `.status` before `.limits`."""
    try:
        rows = resolve(fs)
    except NameTableError as e:
        return NameLimits(e.status, str(e))
    out, lost = {}, []
    for r in rows:
        lim = LIMITS.get(r['code'][1:3])
        if not lim:
            continue
        if r['key'] in records.get(r['file'], {}):
            out[r['file'], r['key']] = (lim, r['code'])
        elif r['file'] not in records:
            lost.append(r['file'])
    if lost:
        return NameLimits('unavailable', f'{lost[0]} is not in the export of step 02', out)
    return NameLimits('checked', '', out)


def limit_message(text: str, limit) -> str | None:
    """Warning for a name that passes its limit = (UTF-16 units, code); None when it fits."""
    n, code = len(text.encode('utf-16-le', 'surrogatepass')) // 2, limit[1]
    if n <= limit[0]:
        return None
    if code[1:3] in NO_TERMINATOR:
        return (f'{n} characters: only {limit[0]} fit the buffer of {code}; a longer name loses its end mark there and '
                f'what is shown after it is not predictable')
    return f'{n} characters: cut to {limit[0]} when a text inserts this name with {code} (buffer size of the game code)'
