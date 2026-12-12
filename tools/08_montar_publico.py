"""Passo 8: monta a parte publicável (sem o texto do jogo) e o pacote de texto (local).

- repositorio/data/mapa_de_textos.tsv : uma linha por texto SEM o texto (bytes, páginas, linhas, códigos com
  argumentos abreviados, hash do texto) — serve para o tradutor conferir a própria extração.
- repositorio/data/: cobertura, medidas, censo de códigos (argumentos abreviados), inventário sem amostra.
- repositorio/tools/: cópia das ferramentas.
- <JOGO>_texto_original/: o texto em si (TSV + .pot). NÃO publicar sem decisão explícita do dono do projeto.
Ao fim, CONFERE que nenhum arquivo de dados públicos tem caracteres do idioma de origem (lição do MM4: argumentos
de códigos e observações carregavam japonês sem ninguém perceber).
Uso: python -X utf8 -B ferramentas/08_montar_publico.py
Ferramenta do MANTENEDOR (precisa das saídas locais e do projeto privado): no repositório público ela não é
necessária. Sai com código 1 se achar qualquer conteúdo proibido — nesse caso NÃO publique.
"""
from pathlib import Path
import collections
import hashlib
import json
import re
import shutil
import sys
from comum import P, SAIDA, RAIZ, FERR
from kit import audit as A
from textdoc import registros as R
from textdoc.alfabetos import PERFIS

PUB = RAIZ / 'repositorio'
TXT = RAIZ / (RAIZ.name.replace('_TEXTOS', '') + '_texto_original')
ABREVIA = re.compile(r'\(.*\)$')


def sincronizar(de, para, manter=()) -> list:
    """Copia a pasta por cima e devolve o que existe só no destino (sobras). Nada é apagado automaticamente."""
    novos = {f.relative_to(de).as_posix() for f in de.rglob('*') if f.is_file() and '__pycache__' not in f.parts}
    for rel in sorted(novos):
        (para / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(de / rel, para / rel)
    velhos = {f.relative_to(para).as_posix() for f in para.rglob('*') if f.is_file() and '__pycache__' not in f.parts}
    return [str(para / x) for x in sorted(velhos - novos - set(manter))]


def copiar_json(de, para):
    """Copia um relatório sem as pastas do seu disco (_provenance.source.folders)."""
    d = json.loads(de.read_text(encoding='utf-8'))
    if isinstance(d, dict):
        d.get('_provenance', {}).get('source', {}).pop('folders', None)
    para.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')


def main():
    rx = re.compile(P.REGEX_CODIGOS)
    forte = PERFIS[P.PERFIL]['forte']
    dados = PUB / 'data'
    mapa = []
    for l in R.ler(SAIDA / 'textos_origem/todos.tsv'):
        if l['categoria'] == 'varredura_candidatos':
            continue
        t = l['texto']
        mapa.append(dict(categoria=l['categoria'], origem=l['origem'], arquivo=l['arquivo'], chave=l['chave'],
                         deslocamento=l['deslocamento'], vale_no_jogo=l['vale_no_jogo'], bytes_utf8=len(t.encode()),
                         paginas=t.count('\0') + 1, linhas_max=max(p.count('\n') + 1 for p in t.split('\0')),
                         codigos=' '.join(forte.sub('…', ABREVIA.sub('(…)', c)) for c in rx.findall(t)),
                         rotulo_script=forte.sub('…', str(l['info'].get('rotulo', ''))), sha1_texto=hashlib.sha1(t.encode()).hexdigest()[:12]))
    R.gravar(dados / 'mapa_de_textos.tsv', mapa, campos=list(mapa[0]))
    for n in ('cobertura.tsv', 'medidas.json', 'resumo.json'):
        if (SAIDA / 'textos_origem' / n).exists():
            (copiar_json if n.endswith('.json') else shutil.copy2)(SAIDA / 'textos_origem' / n, dados / n)
    cods = list(R.ler(SAIDA / 'textos_origem/codigos_controle.tsv', desescapar=False)) if (SAIDA / 'textos_origem/codigos_controle.tsv').exists() else []
    ag = collections.OrderedDict()
    for c in cods:
        k = forte.sub('…', ABREVIA.sub('(…)', c['codigo']))
        a = ag.setdefault(k, dict(c, codigo=k, ocorrencias=0, registros=0))
        a['ocorrencias'] += int(c['ocorrencias']); a['registros'] += int(c['registros'])
    if ag:
        R.gravar(dados / 'codigos_controle.tsv', list(ag.values()), campos=list(next(iter(ag.values()))))
    inv = SAIDA / 'inventario/arquivos.tsv'
    if inv.exists():
        linhas = [{k: v for k, v in l.items() if k != 'amostra'} for l in R.ler(inv, desescapar=False)]
        R.gravar(dados / 'inventario_arquivos.tsv', linhas, campos=list(linhas[0]))
    if (SAIDA / 'volumes.json').exists():
        copiar_json(SAIDA / 'volumes.json', dados / 'volumes.json')
    for extra in getattr(P, 'DADOS_PUBLICOS_EXTRAS', ()):
        # tabelas já sem texto do jogo geradas por ferramentas do projeto (ex.: texturas com texto)
        if (RAIZ / extra).exists():
            shutil.copy2(RAIZ / extra, dados / Path(extra).name)
    dst = PUB / 'tools'
    sobras = sincronizar(FERR, dst, {'projeto.py', 'leitores.py'})
    for n in ('projeto.py', 'leitores.py'):
        # caminhos locais (pastas do jogo no seu disco) não vão para o público
        txt = (RAIZ / n).read_text(encoding='utf-8')
        txt = re.sub(r"r?'[A-Za-z]:[\\/][^'\n]*'", "r'<your extracted folder>'", txt)
        # as regras de publicação do mantenedor não vão para o público (citariam o que proíbem)
        txt = re.sub(r'(?m)^# Público:.*\n', '', txt)
        txt = re.sub(r'(?ms)^(TROCAS_PUBLICO|PROIBIDO_PUBLICO) = .*?(?=^[A-Z_#]|\Z)', r'\1 = ()\n', txt)
        (dst / n).write_text(txt, encoding='utf-8', newline='\n')
    # trocas de texto pedidas pelo projeto (ex.: não citar grupos de terceiros no público)
    for f in dst.rglob('*.py'):
        t = f.read_text(encoding='utf-8')
        t2 = t
        for de, para in getattr(P, 'TROCAS_PUBLICO', ()):
            t2 = re.sub(de, para, t2)
        if t2 != t:
            f.write_text(t2, encoding='utf-8', newline='\n')
    # pacote do texto original (local)
    locais = sincronizar(SAIDA / 'textos_origem', TXT / 'texts')
    if (SAIDA / 'locale').exists():
        locais += sincronizar(SAIDA / 'locale', TXT / 'locale')
    for x in locais:
        print('sobra no pacote local (versão anterior):', x)
    # conferência final: as MESMAS regras do teste público (kit/audit.py), mais os termos proibidos do projeto
    r = A.audit(PUB, [re.compile(x, re.I) for x in getattr(P, 'PROIBIDO_PUBLICO', ())])
    ruins = r['problems'] + [f'{x}: sobra de uma versão anterior (apague à mão se não for sua)' for x in sobras]
    print('estado do repositório:', r['state'])
    print('mapa:', len(mapa), 'linhas; pacote de texto em', TXT)
    if ruins:
        print('CONFERÊNCIA FALHOU — não publique. Problemas:')
        for r in ruins:
            print('  ', r)
        sys.exit(1)
    print('CONFERÊNCIA: ok, nenhum texto do jogo, caminho local ou arquivo proibido no público')


if __name__ == '__main__':
    main()
