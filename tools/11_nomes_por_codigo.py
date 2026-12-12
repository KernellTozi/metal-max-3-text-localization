"""Step 11: what each name code stands for ($nn12, $nc3, $ni5, $ne2, $nw7, $nt4): code -> table -> file and key of the
string (kit/namecodes.py). A translator sees `$nn12` in a line; this table says where that name is translated.

Output: saida/nomes_por_codigo/nomes_por_codigo.tsv (no game text: code, table, file, key, status, uses in the texts,
characters that fit the copy buffer) and resumo.json.
status: text = the string is in the export; empty = the entry points to an empty string; not_exported = a string that
is not in the export (symbols only).
Usage: python -X utf8 -B tools/11_nomes_por_codigo.py   (needs step 02)
"""
import collections
import re

from comum import SAIDA, fontes, gravar_json, proveniencia
from kit import namecodes as N, translation as T
from textdoc import registros as R


def main():
    fs = fontes()
    records = T.load_records(SAIDA / 'textos_origem/todos.tsv')
    uses = collections.Counter()
    for recs in records.values():
        for r in recs.values():
            for a, n in re.findall(r'\$(n[a-z])([0-9]+)', r['texto']):
                uses[f'${a}{int(n)}'] += 1
    rows, res = [], {}
    for r in N.resolve(fs):
        data = N._read(fs, r['file'])
        o = int(r['key'], 16) - N.BASE if r['key'].startswith('0x') else int(r['key'][1:]) * 2
        status = ('text' if r['key'] in records.get(r['file'], {}) else
                  'empty' if data[o:o + 2] == b'\0\0' else 'not_exported')
        kind = r['code'][1:3]
        rows.append(dict(code=r['code'], status=status, uses_in_texts=uses.pop(r['code'], 0), file=r['file'],
                         key=r['key'], table=r['table'], buffer_characters=N.LIMITS.get(kind, '')))
        c = res.setdefault(f'${kind}', collections.Counter())
        c['entries'] += 1
        c[status] += 1
        c['used_codes'] += bool(rows[-1]['uses_in_texts'])
        c['uses'] += rows[-1]['uses_in_texts']
    out = SAIDA / 'nomes_por_codigo'
    out.mkdir(parents=True, exist_ok=True)
    R.gravar(out / 'nomes_por_codigo.tsv', rows, campos=list(rows[0]))
    info = dict(codes={k: dict(v) for k, v in res.items()},
                codes_outside_the_tables={k: v for k, v in sorted(uses.items())})
    gravar_json(out / 'resumo.json', info, proveniencia(fs))
    for k, v in info['codes'].items():
        print(k, v)
    print('used in the texts but not in a table:', info['codes_outside_the_tables'])


if __name__ == '__main__':
    main()
