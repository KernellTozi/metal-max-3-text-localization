"""Configuração do jogo. Preencha tudo que estiver marcado com PREENCHER. Os scripts do pipeline leem daqui."""
from pathlib import Path

NOME = 'Metal Max 3 (JP)'
PLATAFORMA = 'NDS'
PERFIL = 'ja'                       # idioma de origem: 'ja', 'zh', 'ko', 'latino'
IDIOMA_ORIGEM_EN = 'Japanese'       # para os gráficos em inglês
IDIOMA_GETTEXT = 'ja_JP'

# Pastas com os arquivos do jogo JÁ EXTRAÍDOS (passo 0, ver PLATAFORMAS.md). Só leitura: nada é escrito nelas.
# A ordem importa: quando o mesmo caminho existe em duas origens, a última vale no jogo (ex.: update sobre base).
# pasta do jogo: projeto.py na raiz, ao lado de ferramentas/; repositório público: projeto.py dentro de tools/
_AQUI = Path(__file__).resolve().parent
_EXT = (_AQUI if (_AQUI / 'ferramentas').exists() else _AQUI.parent) / 'extraido'
FONTES = {
    'rom': str(_EXT / 'rom'),          # NitroFS fora dos PAK + sys/ (cabeçalho, banner, ARM9/ARM7, overlays descomprimidos)
    'pak': str(_EXT / 'pak'),          # membros de todos os PAK (pak/<caminho do pak>/<índice>_<nome>)
}
ORDEM_ORIGENS = list(FONTES)
IGNORAR = ()                        # prefixos de caminho a pular (ex.: 'sound/')

# Onde procurar UTF-16 na varredura (só onde o formato usa; em binários gera milhões de falsos trechos)
# MM3 usa UTF-16LE em quase todo texto (MSG, NAM, SET, ARR, executável). Fica de fora só o que é imagem/modelo/som.
import re as _re
_E_SYS = lambda arquivo: _re.search(r'(^|/)sys/(arm[79]|overlay9/overlay9_\d+)\.bin$', arquivo) is not None  # noqa: E731
_SEM_TEXTO = ('.tex', '.mog', '.ncgr', '.nclr', '.nscr', '.ncer', '.nanr', '.txl', '.plt', '.sdat', '.nftr', '.nbfc', '.nbfp')
# .NUT guarda strings em bytes (Shift-JIS): procurar UTF-16 nele só acha pares de Shift-JIS lidos errado.
UTF16_EM = lambda arquivo: not arquivo.lower().endswith(_SEM_TEXTO + ('.nut', '.txt', '.bat'))  # noqa: E731
PROCURAR_SJIS = True                # jogos antigos de PS1/PS2/DS costumam usar Shift-JIS
# Cobertura em Shift-JIS: scripts, executáveis, textos de desenvolvimento e todos os binários sem imagem/som.
# (executáveis em sys/ ficam de fora: PARTE_COM_TEXTO já converte o Shift-JIS deles para UTF-16)
SJIS_EM = lambda arquivo: not (arquivo.lower().endswith(_SEM_TEXTO) or _E_SYS(arquivo))  # noqa: E731

# Códigos de controle do jogo (regex). Comece amplo e refine olhando saida/textos_origem/codigos_controle.tsv
# Códigos de controle do MM3 (censo em saida/textos_origem/codigos_controle.tsv):
#  $_0..$_9 $_I $_K $_M $_N  variáveis (nome de membro, item, quantidade, dinheiro, inimigo)
#  $nnN nome de personagem, $ncN lugar, $niN item, $neN inimigo, $nwN procurado, $ntN apelido (tabelas: passo 11)
#  $npN $nmN membro do grupo, $nu texto aleatório. O jogo lê todos os dígitos como um número só ($nn003 = $nn3)
#  $BN $BI $BD  batalha (quem age, item, dano)   $WW $WP $WZ $WC $WQ $WT $WO  controle de janela/página
#  $WSA(a,b,c) $WSB(sim,não)  menus de escolha   $?s(m,f) $?m(sing,plural) $?r(a,b) $?rN/D(a,b)  condicionais
#  @wN espera   @k espera tecla   @xNNN @yNNN posição (telas do executável)   %d formato printf
REGEX_CODIGOS = (r'\$\?r(?:[0-9]+/[0-9]+)?\(|\$\?[sm] ?\(|\$WS[AB][0-9]?\(|\$W[A-Z]|\$B[A-Z]|\$_[0-9A-Z]|\$n[a-z][0-9]*'
                 r'|@ ?w[0-9]+|@k|@[xy][0-9]{3}|%(?:[0-9]+\$)?[-+#0 .0-9*]*[diufxXs%]')  # só dígitos ASCII: @x007２ = @x007 + texto

# Cobertura: só a parte de cada arquivo onde o formato guarda texto (None = arquivo inteiro).
def PARTE_COM_TEXTO(arquivo, dados):
    """.MSG: só TEXT e NAME (TCRC e NPCT são tabelas binárias).
    Executáveis (ARM9, ARM7, overlays): só trechos com forma de string — UTF-16 entre NULs alinhados em 2 e
    Shift-JIS entre NULs, decodificáveis do começo ao fim. Código de máquina lido como texto some; string de
    verdade (que sempre termina em NUL) fica. O que sobrar sem leitor é revisado à mão (RUIDO_REVISADO)."""
    a = arquivo.lower()
    if a.endswith('.msg'):
        import struct
        s, i = {}, 0
        while i + 8 <= len(dados):
            tag, tam = struct.unpack_from('<4sI', dados, i)
            s[tag] = dados[i + 8:i + 8 + tam]
            i += 8 + tam
        return s.get(b'TEXT', b'') + bytes(2) + s.get(b'NAME', b'')
    if _E_SYS(arquivo):
        from textdoc.varredura import trechos_com_forma_de_string
        return trechos_com_forma_de_string(dados)
    return None


def REGIOES_COM_TEXTO(arquivo, dados):
    """Passo 12 (auditoria por intervalos): onde, no arquivo ORIGINAL, o formato pode guardar texto.
    Mesmo critério de PARTE_COM_TEXTO, mas com deslocamentos reais. None = arquivo inteiro."""
    a = arquivo.lower()
    if a.endswith('.msg'):
        import struct
        out, i = [], 0
        while i + 8 <= len(dados):
            tag, tam = struct.unpack_from('<4sI', dados, i)
            if tag in (b'TEXT', b'NAME'):
                out.append((i + 8, i + 8 + tam, ['utf-16le']))
            i += 8 + tam
        return out
    if _E_SYS(arquivo):
        from textdoc.varredura import regioes_com_forma_de_string
        return regioes_com_forma_de_string(dados)
    return None


# Ordem das categorias nos .pot e nomes em inglês para gráficos e docs
CATEGORIAS = ['dialogos', 'nomes_falantes', 'mensagens_sistema', 'tabelas', 'descricoes', 'creditos', 'menu_interface', 'executavel',
              'texto_simples', 'scripts', 'varredura_candidatos']
NOMES_EN = {'dialogos': 'Dialogue', 'tabelas': 'Name lists', 'descricoes': 'Descriptions', 'menu_interface': 'Menu labels',
            'executavel': 'Executable strings', 'texto_simples': 'Plain text files', 'nomes_falantes': 'Speaker and window names',
            'mensagens_sistema': 'System and battle messages', 'creditos': 'Staff credits', 'scripts': 'Script literals', 'listas_internas': 'Internal map IDs'}
CATEGORIAS_INTERNAS = ('varredura_candidatos', 'listas_internas', 'scripts')

# Executáveis/overlays: nome do arquivo -> base do endereço virtual e largura dos ponteiros (ver PLATAFORMAS.md)
# ARM9 e overlays (descomprimidos no passo 0), chave 'origem/arquivo'. Todos os overlays carregam no mesmo endereço.
# grupo = programa (o MM3 só tem um: não há ROM interna de Download Play).
# codigo_ate = deslocamento no ARM9 a partir do qual só há dados (kit/exerefs.py: base de tabela, palavra de código).
EXECUTAVEIS = {'rom/sys/arm9.bin': dict(base=0x02000000, largura=4, endian='<', grupo='principal', codigo_ate=0xE2800)}
EXECUTAVEIS.update({f'rom/sys/overlay9/overlay9_{i:04d}.bin': dict(base=0x022802e0, largura=4, endian='<', grupo='principal')
                    for i in range(4)})

# Verificação profunda: extensões/assinaturas de formatos de recurso sem texto (modelos, texturas, áudio, vídeo)
PULAR_PROFUNDO = ('.bcwav', '.bcstm', '.sdat', '.wav', '.ogg', '.adx', '.hca', '.moflex', '.mods', '.pmf', '.bik', '.usm')
ASSINATURAS_RECURSO = (b'CGFX', b'CWAV', b'CSTM', b'RIFF', b'OggS', b'BMD0', b'BTX0', b'BCA0')

# Cobertura (passo 2): arquivos sem leitor cujos candidatos foram conferidos um a um e são só ruído (pixels, áudio…).
# Liste 'arquivo' ou 'origem/arquivo'. No MM4 foram 56 trechos em texturas/vídeos, todos ruído.
RUIDO_REVISADO = (
    # Formatos sem texto: todos os candidatos foram olhados (saida/textos_origem/varredura_candidatos.tsv).
    # COL/COP = colisão e atributos de mapa, TCP = paletas, ADB = animação de batalha, NCBR = gráfico Nitro.
    # Os "textos" são bytes binários lidos como UTF-16/Shift-JIS.
    r're:\.(COL|COP|TCP|ADB|NCBR)$',
    'pak/pack_data.pak/010_SJIS2UNICODE.DAT',     # tabela de conversão Shift-JIS -> Unicode (todos os caracteres)
    'pak/pack_data.pak/013_UNICODE2SJIS.DAT',     # tabela de conversão Unicode -> Shift-JIS
    'pak/pack_data.pak/014_VERSION.DAT',          # relatório 'svn info' em ASCII (sem texto do jogo)
    'pak/xls/data/pack_data.pak/022_MAP_INFOA.NAM',   # pool ASCII de IDs de mapa (lido como UTF-16 vira "kanji")
    'pak/xls/data/pack_data.pak/024_NINGEN_BOUGU.ARR',  # números
    'pak/Battle/enemy/pack_data.pak/094_EZ089.MOG', 'pak/Char/pack_data.pak/470_RT08.TEX',   # modelo 3D, pixels
    'rom/sys/arm7.bin',                           # ARM7 (código do sistema/som/sem fio)
    'rom/sys/banner.bin',                         # 1 trecho vindo do ícone (bitmap); os títulos foram exportados
    'rom/sys/overlay9/overlay9_0002.bin',         # idem (trechos em RUIDO_TRECHOS); os textos reais foram exportados
    'rom/sys/overlay9/overlay9_0003.bin',         # nomes ASCII de arquivos da roleta lidos como UTF-16
)

# Telas 2D: qual NCGR/NCLR cada NSCR (e cada NCGR avulso) usa. O nome só diz a camada (_B0, _B2, _B3), então o par
# foi achado desenhando cada tela com todos os conjuntos do pacote (continuidade nas bordas dos blocos) e conferindo
# a imagem. Sem par coerente achado (telas provavelmente sem uso): HT_NAME, O_NAME, T_NAME e I_NAMETANK. Primeira regra que casar vale; sem regra = nome mais parecido. (regex na pasta/arquivo, NCGR, NCLR)
PARES_2D = [
    (r'^SubMenu/pack_data\.pak/\d+_(DARUMA|GIRL|INU|TUBE).*\.NSCR$', '009_DOLL_BG0.NCGR', '010_DOLL_BG0.NCLR'),
    (r'^SubMenu/pack_data\.pak/\d+_(ARROW_3|CURICON|CURSOR_4)_B2\.NSCR$', '011_DOLL_BG2.NCGR', '012_DOLL_BG2.NCLR'),
    (r'^SubMenu/pack_data\.pak/\d+_(EYE_|ACCE_|ICON_).*\.NSCR$', '013_DOLL_BG3.NCGR', '014_DOLL_BG3.NCLR'),
    (r'^SubMenu/pack_data\.pak/\d+_(H_ST_.*_B3|I3_FACE_28)\.NSCR$', '032_H_ST_B3.NCGR', '033_H_ST_B3.NCLR'),
    (r'^SubMenu/pack_data\.pak/\d+_(H_NAME|I0_NSPACE)\.NSCR$', '026_HT_NAME_B0.NCGR', '004_BASE.NCLR'),
    (r'^SubMenu/pack_data\.pak/\d+_(AI_NUMBER|I2_NAMETANKNO|M_NAME.*)\.NSCR$', '027_HT_NAME_B2.NCGR', '004_BASE.NCLR'),
    (r'^SubMenu/pack_data\.pak/\d+_(I2_.*|M_.*|I_SENREKI.*|[HT]_ST_.*_B2)\.NSCR$', '005_BASE1.NCGR', '004_BASE.NCLR'),
    (r'^SubMenu/pack_data\.pak/\d+_VENDOR.*\.NSCR$', '131_VENDOR1.NCGR', '132_VENDOR1.NCLR'),
    (r'^SubMenu/pack_data\.pak/\d+_(VSRULE.*|I0_BATTLE|I0_DUAL)\.NSCR$', '135_VSRULE.NCGR', '136_VSRULE.NCLR'),
    (r'^SubMenu/pack_data\.pak/\d+_(BASE1|HT_NAME_B[02])\.NCGR$', None, '004_BASE.NCLR'),
    (r'^SubMenu/pack_data\.pak/.*\.NSCR$', '003_BASE.NCGR', '004_BASE.NCLR'),
]

# Passo 12: trechos isolados revisados à mão — bytes de código, tabelas ou nomes ASCII lidos como UTF-16.
# Chave 'origem/arquivo', valor = {deslocamento: CRC-32 dos 8 bytes que foram revisados}. Se os bytes forem outros (outra
# versão do jogo), a revisão não vale e o deslocamento é ignorado (comum.revisados). Três deles (0x112AE2, 0x112BB8, 0x10A41C…)
# são o fim de um nome ASCII colado antes de uma string de verdade, que foi exportada.
RUIDO_TRECHOS = {
    'rom/sys/arm9.bin': {
        0x7BD8: 0xB3C64E95, 0x5EB2A: 0x2868CFEC, 0x6EC00: 0xD3B765E2, 0xE7C00: 0x385E3D0E, 0xFA1D2: 0x26ABC238,
        0xFF090: 0x5BA5750C, 0x107EF8: 0x079F8396, 0x108EFC: 0x8BFE13FC, 0x10A41C: 0xC6F6F966, 0x10B3BC: 0xE5B48F2F,
        0x10DE76: 0xF5376497, 0x1122BC: 0xF1635FE6, 0x112AE2: 0xD9E10BAC, 0x112BB8: 0x0BD00751, 0x1137B6: 0x28633F83,
    },
    'rom/sys/overlay9/overlay9_0002.bin': {
        0x367C: 0xBDB54D8A, 0x3860: 0x01219509, 0x3880: 0x13943AE7, 0x3AC0: 0x64559592, 0x3AE0: 0x4F78C651,
        0x3B00: 0x5663F710, 0x3B20: 0x192261D7, 0x3B40: 0x00395096, 0x3D20: 0xA76F99F7,
    },
}
# "Strings" do executável que, revisadas, são ruído (constantes ou nomes ASCII lidos como UTF-16): não exportar.
EXE_RUIDO = {
    'rom/sys/arm9.bin': {
        0xE55D4: 0x18BD1DFC, 0xE55FC: 0x18BD1DFC, 0xF96E4: 0xED34359B, 0xF9D18: 0xFAB09E6C, 0xFA210: 0xB025383A,
        0xFABF4: 0x9F8F6BBE, 0xFB0FC: 0xD25076F6, 0xFB110: 0x79CD6412, 0xFB128: 0xD2CC6B3B, 0xFB150: 0x241B2218,
        0xFB178: 0x95974ECA, 0xFB180: 0xA6030C48, 0xFC3C0: 0xBF834C43, 0x10A54C: 0x2B982F59, 0x10C6E8: 0x115F2F57,
        0x10D5E0: 0x0D990A8F, 0x112A42: 0x42C3690C, 0x62E3E: 0xF1D86BB2, 0x63A89: 0x5B2CAA05,
    },
}
# Strings reais SEM ponteiro direto que o filtro automático recusa (revisadas à mão).
# Textos de uma letra só que o leitor marcaria como suspeitos (podem ser dados), conferidos: são palavras do jogo.
EXE_CONFIRMADOS = {
    'rom/sys/arm9.bin': (0xFCE08, 0xFCE1C, 0xFCE24, 0x1023A8, 0x1023AC, 0x1033E6, 0x1033F0, 0x1033F4, 0x106048),
}
EXE_ACEITAR = {
    'rom/sys/arm9.bin': (
        0xFCFA0, 0xFD08A, 0x1022A8,
        # Achados na 1.1.0 seguindo os ponteiros (passo 05, apontados_fora_da_exportacao.tsv), todos com ponteiro direto:
        0xFEC88,                                            # contador depois do %d: um só kanji
        0xFCDC2, 0x1023B6, 0x1023C8, 0x103A5C, 0x10B424, 0x10B436,    # moeda, NG, OK, nome de veículo, SP, HP
        0x10B6BC, 0x10B6E6,                                 # sinais e algarismos do teclado da tela de nome
        0xFD4D0,                                            # objeto do mapa, logo depois de um nome de loja em Shift-JIS
        0x111026),                                          # teste de som do menu de desenvolvimento
    'rom/sys/overlay9/overlay9_0001.bin': (0x28D8,),        # aposta da roleta
    'rom/sys/overlay9/overlay9_0002.bin': (0x3D70, 0x3D96),  # preço de uma jogada e conta dos pontos
}
# Idem, em Shift-JIS: três nomes de loja (tabela de 12 em 12 bytes em 0x020E3118) e nove rótulos do teste de som.
EXE_ACEITAR_SJIS = {'rom/sys/arm9.bin': (0xFD4C0, 0xFD645, 0xFD6F0, 0x10DD97, 0x10DE1F, 0x10DE3D, 0x10DE4D, 0x10DE8E, 0x10DEAE,
                                         0x10DEEE, 0x10DF0E, 0x10DF1E, 0x10E264, 0x10E2B0)}

# Campos das tabelas dos .NAM decididos olhando os bytes (passo 13, ajustar): cada um é provado de novo na ROM lida.
_A9, _X = 'rom/sys/arm9.bin', 'pak/xls/data/pack_data.pak/'
NAM_AJUSTES = {
    # os dois primeiros nomes de classe: cinco pontos do código carregam 0x020E5BB0 como base; a tabela vizinha acaba antes
    _X + '042_SYSWORD_JOBNAME.NAM': [('own', _A9, 0xE5BB0, 2, 2)],
    # registro 0 da tabela de técnicas (14 bytes por registro; 13 pontos do código carregam essa base)
    _X + '038_SKILL_TABLE.NAM': [('own', _A9, 0xE6D48, 1, 14)],
}

# Resíduos (passo 6): regras extras do jogo, antes das padrão. (função(registro) -> bool, visibilidade, motivo)
from textdoc.residuos import regra  # noqa: E402
import json as _json  # noqa: E402


def _info(campo, valor=True):
    def ler(r):
        i = r.get('info') or {}
        return (i if isinstance(i, dict) else _json.loads(i)).get(campo) == valor   # dict (lido) ou texto JSON
    return ler


# Literais de script (.NUT): só o que foi investigado sai como interno; o resto fica 'provavel' (confirmar no jogo).
REGRAS_RESIDUO = [
    (lambda r: r['categoria'] == 'scripts' and 'samples/' in r['arquivo'], 'interno', 'código-fonte de exemplo do Squirrel'),
    (lambda r: r['categoria'] == 'scripts' and _info('depuracao')(r), 'interno',
     'depuração: função Debug/SelectD, print com \\n, arquivo de teste ou ★'),
    (lambda r: r['categoria'] == 'scripts', 'provavel', 'literal de script fora de função de depuração: confirmar no jogo'),
    (regra('categoria', r'^texto_simples$'), 'interno', 'nota de desenvolvimento (.TXT/.BAT)'),
]

# Fase 6: tabelas sem texto do jogo que também vão para repositorio/data/
DADOS_PUBLICOS_EXTRAS = ('saida/imagens/texturas_com_texto.tsv', 'saida/nomes_por_codigo/nomes_por_codigo.tsv')
# Arquivos públicos que podem ter caracteres japoneses sem ser texto do jogo (faixas de regex, comentário técnico)
PUBLICO_PODE_TER_ORIGEM = ('tools/leitores.py', 'tools/05_verificacao_profunda.py')
TROCAS_PUBLICO = ()
PROIBIDO_PUBLICO = ()
# ------------------------------------------------------------------ fonts and widths (step 14)
# The four fonts of the game (docs/TEXT_IN_IMAGES.md, Fonts). All hold the same 7,111 characters, so every original
# text can be drawn by any of them; none has accented Latin letters. Which screens use each one:
# - LC12.NFTR (12x11, 1 bpp): the general text font by its size and position in the font table (HYPOTHESIS).
# - 017_WTD16.NFTR (16x16, 2 bpp): the executable names it next to the WANTED poster textures, but the 28 posters have their
#   names drawn as pictures; which texts use this font is not known (HYPOTHESIS: large titles, WANTED names).
# - 006_ITEM.NFTR (13x14, 2 bpp): named "Item" in the executable's font table; its screens are not known (HYPOTHESIS).
# - debug_LC_10.NFTR (9x9, 1 bpp): named by the debug menus (HYPOTHESIS: debug only).
ARQUIVOS_DE_FONTE = ('rom/LC12.NFTR', 'rom/debug_LC_10.NFTR', 'pak/pack_data.pak/006_ITEM.NFTR',
                     'pak/pack_data.pak/017_WTD16.NFTR')


def _wanted(f, rec):
    return f.endswith('049_WANTED_DATA.NAM')


def _jogo(f, rec):
    return rec['categoria'] not in ('scripts', 'texto_simples')


# (font file name, predicate(file, record), level when a character is missing, reason)
FONTES_DO_TEXTO = [
    ('LC12.NFTR', _jogo, 'error', 'general text font'),
    ('017_WTD16.NFTR', _wanted, 'warning', 'large title font: screens not identified, may draw the WANTED names'),
    ('006_ITEM.NFTR', _jogo, 'warning', '"Item" font: screens not identified, may draw this text'),
]

# Width groups (step 14, kit/widths.py): the widest ORIGINAL line of each group is the reference limit.
# 5th element = how the program draws the group (docs/IN_GAME_LIMITS.md): 1 pixel after every character of LC12; the speech
# and message windows move 6 pixels for an ASCII space whatever the font says (0x0205D3BC, 0x0206F82E, 0x0206FB40,
# 0x0206FDB2, 0x0207003C) and show 233 pixels of text (measured on screen: 18 kanji of 13 pixels fill it).
_LC = dict(gap=1)
_FALA = dict(gap=1, space=6, window=233)
LARGURAS = [
    (lambda f, r: 'WANTED names', _wanted, '017_WTD16.NFTR', 'warning'),        # font not confirmed
    (lambda f, r: f'table {f.rsplit("/", 1)[-1]}', lambda f, r: r['categoria'] == 'tabelas', 'LC12.NFTR', 'error', _LC),
    (lambda f, r: f'executable {f.rsplit("/", 1)[-1]}', lambda f, r: r['categoria'] == 'executavel', 'LC12.NFTR', 'error', _LC),
    ('dialogos', lambda f, r: r['categoria'] == 'dialogos', 'LC12.NFTR', 'error', _FALA),
    ('mensagens_sistema', lambda f, r: r['categoria'] == 'mensagens_sistema', 'LC12.NFTR', 'error', _FALA),
    (lambda f, r: r['categoria'], _jogo, 'LC12.NFTR', 'error', _LC),
]
# Estimated width of one substitution ($_0, $np, %s…) in characters of the widest glyph (an ESTIMATE).
LARGURA_SUBSTITUICAO = 6
