"""As regras sem estado do app: o formato das gravações, dos fluxos, dos blocos, das variáveis, das condições e da organização,
e como validá-los, lê-los, escrevê-los e transformá-los. O estado fica na App, na Execucao e na Agenda."""

import json
import math
import os
import re
from contextlib import suppress
from datetime import date
from decimal import Decimal, localcontext
from operator import contains, eq, ge, gt, le, lt, ne
from pathlib import Path

from clicker_bot import agendamentos, ai
from clicker_bot.contas import motivo_da_conta, TAMANHO_DA_CONTA
from clicker_bot.transcricao import PRAZO
from clicker_bot.numeros import como_decimal, escrever_numero, EXATO, FORMATOS, ler_numero, LIMITE_COM_FORMATO, motivo_do_milhao


CAMPOS = {
    "movimento": {"x": int, "y": int},
    "botao": {"botao": str, "pressionar": bool, "x": int, "y": int},
    "rolagem": {"dx": int, "dy": int, "x": int, "y": int},
    "tecla": {"vk": int, "scan": int, "estendida": bool, "pressionar": bool},
}
BOTOES = {"left", "right", "middle", "x1", "x2"}
MODIFICADORES = {0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}  # Shift, Ctrl e Alt
ATALHOS = {
    "gravar": {"nome": "Ctrl+F9", "vk": 0x78, "modificadores": ["ctrl"]},
    "executar": {"nome": "F9", "vk": 0x78, "modificadores": []},
    "avancar": {"nome": "Ctrl+Shift+F9", "vk": 0x78, "modificadores": ["ctrl", "shift"]},
}
NOMES_DOS_ATALHOS = {"gravar": "gravar", "executar": "executar", "avancar": "avançar"}
# O Avançar vem de uma destas se a inicial já é de um dos dois atalhos que o usuário escolheu.
OPCOES_DO_AVANCAR = [
    {"nome": f"Ctrl+Shift+F{n}", "vk": 0x6F + n, "modificadores": ["ctrl", "shift"]} for n in (9, 10, 11)
]
MODOS = {"escuro", "claro", "sistema"}
TEMA_PADRAO = {"modo": "sistema", "cor": None}
ARQUIVO_ICONES = Path(__file__).parent / "ui" / "icones.json"  # os nomes (ligaduras) da fonte de ícones
ARQUIVO_TERMOS = Path(__file__).parent / "ui" / "icones_pt.json"  # nome do ícone -> palavras em português
ICONES_PADRAO = {"gravacao": "ads_click", "fluxo": "account_tree"}
TIPOS = tuple(ICONES_PADRAO)  # as abas: cada uma tem os próprios itens e as próprias partições
SEM_DADOS = {tipo: {"icone": icone, "particao": None, "posicao": None} for tipo, icone in ICONES_PADRAO.items()}  # item sem entrada no organizacao.json
MANTER = ...  # "não mexer na partição", diferente de None ("nenhuma")
MAX_PARTICAO = 40
CLIQUES = ("left", "right", "middle")  # os botões que a ação de clique aceita
VERSAO_DO_FLUXO = 2  # o `versao` do arquivo do fluxo; sem ele, é o formato antigo (uma lista de gravações)
COM_CONDICOES = ("decisao", "repetir_ate")  # os blocos que decidem por condições
ESTRUTURAS = (*COM_CONDICOES, "ai", "repetir", "fluxo")  # os blocos que decidem, repetem ou entram em outro fluxo: com eles o fluxo não grava ponto de parada
FILAS = ("entao", "senao", *ai.RAMOS, "blocos")  # onde um bloco guarda as filas de dentro: os ramos da decisão e do AI e o corpo do laço
VERSAO_DA_EXPORTACAO = 1  # o `versao` do exportacao.json; a importação recusa outra
EXTENSAO = ".clicker"
FILTRO = "Exportação do Clicker Bot (*.clicker)"  # sem hífen: o pywebview só aceita letras e espaços aqui
MAX_IMPORTACAO = 200 * 1024 * 1024  # o que um .clicker pode ocupar descompactado
ERROS_DE_LEITURA = (OSError, ValueError, KeyError, TypeError)
TECLAS_QUE_DIGITAM = {0x08, 0x09, 0x0D, 0x20, *range(0x30, 0x3A), *range(0x21, 0x29), 0x2E, *range(0x41, 0x5B), *range(0x60, 0x70), *range(0xBA, 0xE3)}


def ajustes_validos(velocidade, ciclos, tempo=None):
    """Velocidade de 0,2 a 4 em passos de 0,1; ciclos nulo (até parar) ou inteiro de 1 a 99; tempo só no lugar dos ciclos."""
    return (
        type(velocidade) in (int, float)
        and 0.2 <= velocidade <= 4
        and math.isclose(velocidade * 10, round(velocidade * 10), abs_tol=1e-9)
        and (ciclos is None or type(ciclos) is int and 1 <= ciclos <= 99)
        and agendamentos.tempo_valido(tempo)
        and (tempo is None or ciclos is None)
    )


def motivo_do_tempo(tempo, quantidade):
    """Por que o tempo (com a quantidade de ciclos ou repetições escolhida junto) não serve, ou None."""
    if not agendamentos.tempo_valido(tempo):
        return agendamentos.MOTIVO_DO_TEMPO
    if tempo is not None and quantidade is not None:
        return "Escolha a quantidade ou o tempo, nunca os dois."


def com_tempo(tempo):
    """O campo `tempo` como vai nos arquivos: só existe quando há tempo."""
    return {} if tempo is None else {"tempo": tempo}


def ler(arquivo):
    """Devolve o conteúdo da gravação ou lança um dos ERROS_DE_LEITURA."""
    return conferir_gravacao(json.loads(arquivo.read_text(encoding="utf-8")), arquivo.name)


def conferir_gravacao(dados, nome):
    """Devolve `dados` se são de uma gravação válida ou lança um dos ERROS_DE_LEITURA."""
    largura, altura = dados["resolucao"]
    valida = (
        type(largura) is type(altura) is int
        and (dados.get("escala") is None or type(dados["escala"]) is int and dados["escala"] > 0)
        and 0 <= dados["duracao"] < math.inf
        and ajustes_validos(dados["ajustes"]["velocidade"], dados["ajustes"]["ciclos"], dados["ajustes"].get("tempo"))
        and all(
            0 <= etapa["tempo"] <= dados["duracao"]
            and all(type(etapa[campo]) is tipo for campo, tipo in CAMPOS[etapa["tipo"]].items())
            and etapa.get("botao", "left") in BOTOES
            for etapa in dados["etapas"]
        )
    )
    if not valida:
        raise ValueError(f"gravação inválida: {nome}")
    return dados


def escrever_json(arquivo, dados, novo=False):
    """Grava por um temporário e troca de uma vez: uma falha nunca deixa o arquivo pela metade."""
    temporario = arquivo.with_name(arquivo.name + ".tmp")  # não termina em .json: não é listado
    try:
        with open(temporario, "w", encoding="utf-8") as saida:
            json.dump(dados, saida, indent=1)
            # sem isto, uma queda de energia logo após a troca pode deixar o arquivo cheio de zeros
            saida.flush()
            os.fsync(saida.fileno())
        # no Windows, os.rename recusa um destino que já existe
        (os.rename if novo else os.replace)(temporario, arquivo)
    except OSError:
        with suppress(OSError):
            temporario.unlink()
        raise


def digita(atalho):
    """Tecla que escreve algo sem Ctrl ou Alt: dispararia o atalho a cada texto digitado."""
    return atalho["vk"] in TECLAS_QUE_DIGITAM and not {"ctrl", "alt"} & set(atalho["modificadores"])


def teclas_validas(atalho):
    """A forma de um atalho, que digite ou não: a combinação de uma ação aceita qualquer tecla."""
    return (
        isinstance(atalho, dict)
        and atalho.keys() == {"nome", "vk", "modificadores"}
        and type(atalho["nome"]) is str and 0 < len(atalho["nome"]) <= 40
        and type(atalho["vk"]) is int and 0 < atalho["vk"] < 0xFF
        and type(atalho["modificadores"]) is list
        and all(m in ("ctrl", "alt", "shift") for m in atalho["modificadores"])
    )


def atalho_valido(atalho):
    return teclas_validas(atalho) and not digita(atalho)


def mesmo_atalho(a, b):
    return a["vk"] == b["vk"] and set(a["modificadores"]) == set(b["modificadores"])


def motivo_do_tema(modo, cor):
    """Por que o tema não serve, ou None."""
    if not (isinstance(modo, str) and modo in MODOS):
        return "Escolha o modo: escuro, claro ou sistema."
    if cor is not None and not (isinstance(cor, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", cor)):
        return "Use uma cor no formato #RRGGBB."


def tema_salvo(salvo):
    """O tema lido do config.json; qualquer coisa fora do formato vale como o padrão."""
    if isinstance(salvo, dict) and salvo.keys() == TEMA_PADRAO.keys() and not motivo_do_tema(**salvo):
        return {"modo": salvo["modo"], "cor": salvo["cor"] and salvo["cor"].lower()}
    return TEMA_PADRAO


def ler_fluxo(arquivo):
    """Devolve o conteúdo do fluxo ou lança um dos ERROS_DE_LEITURA. Um fluxo sem gravações é válido."""
    return conferir_fluxo(json.loads(arquivo.read_text(encoding="utf-8")), arquivo.name)


def conferir_fluxo(dados, nome):
    """O fluxo de `dados` no formato novo (é assim que ele é gravado), ou um dos ERROS_DE_LEITURA. O formato antigo, sem
    `versao`, é uma lista de gravações e vira uma fila de blocos de gravação (ADR 0004)."""
    if "versao" in dados:
        if not (type(dados["versao"]) is int and dados["versao"] == VERSAO_DO_FLUXO):
            raise ValueError(f"versão de fluxo desconhecida: {nome}")
        blocos = dados["blocos"]
    else:
        gravacoes = dados["gravacoes"]
        blocos = [{"tipo": "gravacao"} | g for g in gravacoes] if type(gravacoes) is list and all(item_valido(g) for g in gravacoes) else None
    repeticao, tempo, resolucao, variaveis = dados["repeticao"], dados.get("tempo"), dados.get("resolucao"), dados.get("variaveis", [])
    if not (
        (repeticao is None or type(repeticao) is int and 1 <= repeticao <= 99)
        and not motivo_do_tempo(tempo, repeticao)
        and type(blocos) is list
        and all(bloco_valido(b) for b in blocos)
        and (resolucao is None or resolucao_valida(resolucao))
        and (resolucao is not None or not tem_pontos(blocos))  # os pontos só valem na resolução em que foram marcados
        and motivo_das_variaveis(variaveis) is None
        and recusa_dos_usos(blocos, variaveis, lendo=True) is None
    ):
        raise ValueError(f"fluxo inválido: {nome}")
    return dados_do_fluxo(repeticao, blocos, tempo, resolucao, variaveis)


def dados_do_fluxo(repeticao, blocos, tempo=None, resolucao=None, variaveis=None):
    """O fluxo como ele é gravado: `tempo`, `resolucao` e `variaveis` só existem quando têm valor."""
    return {"versao": VERSAO_DO_FLUXO, "repeticao": repeticao, "blocos": blocos} | com_tempo(tempo) | ({"resolucao": resolucao} if resolucao else {}) | com_variaveis(variaveis)


def numero_entre(n, minimo, maximo):
    return type(n) in (int, float) and minimo <= n <= maximo


def coordenada(n):
    return type(n) is int and abs(n) <= 100_000


LIMITE_DE_VARIAVEL = 1_000_000_000
NOME_DE_VARIAVEL = re.compile(r"[^\W\d_]\w*")
USO_DE_VARIAVEL = re.compile(r"\{([^\W\d_]\w*)\}")  # `{nome}` num texto
NOME_DE_PRINT = re.compile(r'[^<>:"/\\|?*\x00-\x1f]{0,99}[^<>:"/\\|?*\x00-\x1f. ]')  # sem o que o Windows não aceita num arquivo, nem ponto ou espaço no fim
TAMANHO_DO_PROCURADO = 200  # caracteres de um texto a achar na tela, já com os valores das variáveis
DATA = re.compile(r"(\d\d)/(\d\d)/(\d\d)")
HORA = re.compile(r"(\d\d):(\d\d):(\d\d)")


def ler_data(texto):
    """`dd/mm/aa` (anos 2000 a 2099) como o número do dia, ou None se não for uma data."""
    if type(texto) is str and (m := DATA.fullmatch(texto)):
        try:
            return date(2000 + int(m[3]), int(m[2]), int(m[1])).toordinal()
        except ValueError:
            pass


PRIMEIRO_DIA, ULTIMO_DIA = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()


def ler_hora(texto):
    """`hh:mm:ss` como os segundos desde a meia-noite, ou None se não for uma hora."""
    if type(texto) is str and (m := HORA.fullmatch(texto)) and int(m[1]) < 24 and int(m[2]) < 60 and int(m[3]) < 60:
        return int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])


CASAS_PADRAO, MAX_CASAS = 2, 5


def casas_de(v):
    return v.get("casas", CASAS_PADRAO)


def _double(casas):
    return (
        lambda n: type(n) in (int, float) and abs(n) <= LIMITE_DE_VARIAVEL and round(n, casas) == n,
        lambda n: f"{n:.{casas}f}".replace(".", ","),
        f"números com até {casas} casas decimais, de até 1 bilhão",
        lambda n: n,
    )


# tipo da variável -> (confere um valor desse tipo, como ele sai no texto, o que o painel diz de um valor ruim, valor salvo -> valor de trabalho).
# Um tipo novo entra aqui.
TIPOS_DE_VARIAVEL = {
    "int": (lambda n: type(n) is int and abs(n) <= LIMITE_DE_VARIAVEL, lambda n: f"{n:f}" if type(n) is Decimal else str(n), "números inteiros, de até 1 bilhão", lambda n: n),
    "double": _double(CASAS_PADRAO),
    "string": (lambda t: type(t) is str and len(t) <= 1000, str, "um texto de até 1000 caracteres", lambda t: t),
    "date": (lambda t: ler_data(t) is not None, lambda n: date.fromordinal(n).strftime("%d/%m/%y"), "datas no formato dd/mm/aa, como 31/01/26", ler_data),
    "time": (lambda t: ler_hora(t) is not None, lambda n: f"{n // 3600:02}:{n % 3600 // 60:02}:{n % 60:02}", "horas no formato hh:mm:ss, como 23:59:59", ler_hora),
}
AGORA = {"date": ("hoje", "%d/%m/%y"), "time": ("agora", "%H:%M:%S")}  # a palavra que vale o relógio do dispositivo na execução (só no valor e no inicial)
UNIDADES = {"segundos": 1, "minutos": 60, "horas": 3600}
CAMPOS_DE_VALOR = ("valor", "inicial", "limite", "minimo", "maximo")
# regra -> os campos dela (além de nome, tipo e regra)
REGRAS_DE_VARIAVEL = {
    "fixo": {"valor"},
    "progressivo": {"inicial", "passo", "limite"},
    "regressivo": {"inicial", "passo", "limite"},
    "aleatorio": {"minimo", "maximo"},
    "lista": {"itens"},  # os arrays: `tipo` é o dos itens; a junção guarda os nomes dos arrays que junta
    "juncao": {"arrays"},
    "percorrer": {"array", "ordem"},  # a variável comum que percorre um array do mesmo tipo
}
ARRAYS = ("lista", "juncao")
ORDENS = ("progressivo", "regressivo", "aleatorio")
LIMITE_DE_ITENS = 1000
OPERADORES = {"=": eq, "≠": ne, "<": lt, ">": gt, "≤": le, "≥": ge, "contém": contains}
OPERADORES_DA_STRING = ("=", "≠", "contém")


NUMERICOS = ("int", "double")


def formato_de(v):
    return v.get("formato", "numero") if v["tipo"] in NUMERICOS else "numero"


def _com_formato(v):
    """A variável numérica fora do formato Número: o valor salvo é o texto, o de trabalho é Decimal, até 10³⁶."""
    casas = casas_de(v) if v["tipo"] == "double" else None

    def valido(x):
        valor = ler_numero(x)
        if valor is None or abs(valor) > LIMITE_COM_FORMATO:
            return False
        with localcontext(EXATO):
            return valor == valor.quantize(Decimal(1).scaleb(-(casas or 0)))

    formato = v.get("formato_atual", "numero") if v["formato"] == "auto" else v["formato"]  # o Auto repete o do valor que chegou
    como = f"números com até {casas} casas decimais" if casas is not None else "números inteiros"
    return valido, lambda n: escrever_numero(como_decimal(n), formato, casas), f"{como}, de até 10³⁶, como 1,5M ou 2 × 10^6", ler_numero


def tipo_de(v):
    """A linha de TIPOS_DE_VARIAVEL da variável: com as casas e o formato dela."""
    if formato_de(v) != "numero":
        return _com_formato(v)
    return _double(casas_de(v)) if v["tipo"] == "double" else TIPOS_DE_VARIAVEL[v["tipo"]]


def motivo_do_array(v, outras):
    """Por que o array `v` (lista ou junção) ou a variável que percorre um array não serve, olhando as `outras` variáveis (dicts) do fluxo, ou None."""
    nome, tipo, regra = v["nome"], v["tipo"], v["regra"]
    por_nome = {o["nome"].casefold(): o for o in outras if isinstance(o, dict) and type(o.get("nome")) is str}
    if regra == "lista":
        itens = v["itens"]
        if type(itens) is not list or not 1 <= len(itens) <= LIMITE_DE_ITENS:
            return f"{nome}: o array tem de 1 a {LIMITE_DE_ITENS} itens."
        if tipo in NUMERICOS and (milhao := next(filter(None, map(motivo_do_milhao, itens)), None)):
            return f"{nome}: {milhao}" if formato_de(v) != "numero" else f"{nome}: use {tipo_de(v)[2]}."
        if not all(tipo_de(v)[0](x) for x in itens):
            return f"{nome}: use {tipo_de(v)[2]}."
        return
    nomes = v["arrays"] if regra == "juncao" else [v["array"]]
    if regra == "juncao" and (type(nomes) is not list or len(nomes) < 2):
        return f"{nome}: junte dois ou mais arrays."
    if regra == "percorrer" and v["ordem"] not in ORDENS:
        return "A variável não está no formato esperado."
    pilha, vistos = [x for x in nomes if type(x) is str], set()
    while pilha:  # os arrays de dentro, em qualquer profundidade; juntar um a si mesmo, direta ou indiretamente, não vale
        a = pilha.pop().casefold()
        if a == nome.casefold():
            return f"{nome}: não dá para juntar um array a si mesmo, nem por outro array."
        if a not in vistos:
            vistos.add(a)
            filhos = por_nome.get(a, {}).get("arrays")
            pilha += [x for x in filhos if type(x) is str] if type(filhos) is list else []
    for a in nomes:
        o = por_nome.get(a.casefold()) if type(a) is str else None
        if o is None or o.get("regra") not in ARRAYS:
            return f"{nome}: {a} não é um array do fluxo."
        if o.get("tipo") != tipo:
            return f"{nome}: o array {a} é {o.get('tipo')}, e {nome} é {tipo}."
        if casas_de(o) > casas_de(v):
            return f"{nome}: o array {a} tem {casas_de(o)} casas decimais; dê pelo menos essas casas a {nome}."
    if regra == "percorrer" and tipo in NUMERICOS and formato_de(v) == "numero":
        listas = [itens for a in vistos if type(itens := por_nome.get(a, {}).get("itens")) is list]
        if any(abs(ler_numero(x) or 0) > LIMITE_DE_VARIAVEL for itens in listas for x in itens):  # só o item em texto (outro formato) passa do limite
            return f"{nome}: o array tem um número acima de 1 bilhão, o limite do formato Número; escolha outro formato para {nome}."


def itens_do_array(v, por_nome):
    """Os itens do array `v` em ordem, com as junções abertas (as validadas não têm ciclo)."""
    return v["itens"] if v["regra"] == "lista" else [i for a in v["arrays"] for i in itens_do_array(por_nome[a.casefold()], por_nome)]


def motivo_da_variavel(v, outras=()):
    """Por que a variável não serve (`outras`: as outras do fluxo, só os nomes ou os dicts inteiros; arrays e quem os percorre precisam dos dicts), ou None."""
    if not isinstance(v, dict) or v.get("tipo") not in TIPOS_DE_VARIAVEL or v.get("regra") not in REGRAS_DE_VARIAVEL:
        return "A variável não está no formato esperado."
    unidade = {"unidade"} if v["tipo"] == "time" and v["regra"] in ("progressivo", "regressivo") else set()
    if v.keys() != {"nome", "tipo", "regra"} | REGRAS_DE_VARIAVEL[v["regra"]] | unidade | v.keys() & {"editavel", "casas", "formato"}:
        return "A variável não está no formato esperado."
    nome = v["nome"]
    if type(nome) is not str or len(nome) > 40 or not NOME_DE_VARIAVEL.fullmatch(nome):
        return "O nome da variável começa com uma letra e só tem letras, números e _, até 40 caracteres."
    if "editavel" in v and (v["editavel"] is not True or v["regra"] in ("juncao", "percorrer")):
        return f"{nome}: só a variável fixa, progressiva, regressiva, aleatória ou lista pode ser editável por outro fluxo."
    if nome.casefold() in {str(o["nome"] if isinstance(o, dict) and "nome" in o else o).casefold() for o in outras}:
        return f"Já existe uma variável chamada {nome}."
    tipo = v["tipo"]
    if "casas" in v and (tipo != "double" or type(v["casas"]) is not int or not 0 <= v["casas"] <= MAX_CASAS):
        return f"{nome}: só a double tem casas decimais, de 0 a {MAX_CASAS}."
    if "formato" in v and (tipo not in NUMERICOS or v["formato"] not in FORMATOS):
        return f"{nome}: só a variável numérica tem formato: Número, Letras, Notação científica ou Auto."
    if v["regra"] in ARRAYS + ("percorrer",):
        return motivo_do_array(v, outras)
    valido, _, dizer, ler = tipo_de(v)
    if tipo == "string" and v["regra"] != "fixo":
        return f"{nome}: a variável String só tem a regra fixa."
    palavra = AGORA.get(tipo, ("",))[0]
    valores = {k: x for k, x in v.items() if k in CAMPOS_DE_VALOR and not (k == "limite" and x is None)}
    if formato_de(v) != "numero" and (milhao := next(filter(None, map(motivo_do_milhao, valores.values())), None)):
        return f"{nome}: {milhao}"
    if not all(valido(x) or x == palavra and k in ("valor", "inicial") for k, x in valores.items()):
        return f"{nome}: use {dizer}."
    if "unidade" in v and v["unidade"] not in UNIDADES:
        return f"{nome}: a unidade do passo é segundos, minutos ou horas."
    passo = v.get("passo", 1)
    if "passo" not in v:
        passo = 1
    elif tipo in NUMERICOS and formato_de(v) != "numero":
        passo = ler(passo) if valido(passo) else 0
        if passo <= 0:
            return f"{nome}: o passo precisa ser maior que zero; use {dizer}."
    elif tipo in ("date", "time") and (type(passo) is not int or passo > LIMITE_DE_VARIAVEL) or tipo in NUMERICOS and not valido(passo):
        casas = f", com até {casas_de(v)} casas decimais" if tipo == "double" else ""
        return f"{nome}: o passo precisa ser um número {'inteiro ' if tipo in ('date', 'time') else ''}maior que zero, de até 1 bilhão{casas}."
    if passo <= 0:
        return f"{nome}: o passo precisa ser maior que zero."
    c = {k: ler(x) for k, x in valores.items() if x != palavra}  # com "hoje" ou "agora" não há como comparar antes de executar
    if c.get("limite") is not None and "inicial" in c and (c["limite"] < c["inicial"] if v["regra"] == "progressivo" else c["limite"] > c["inicial"]):
        return f"{nome}: o limite não pode estar antes do valor inicial."
    if v["regra"] == "aleatorio" and c["minimo"] > c["maximo"]:
        return f"{nome}: o mínimo não pode passar do máximo."


def motivo_das_variaveis(variaveis):
    if type(variaveis) is not list:
        return "As variáveis do fluxo não estão no formato esperado."
    for i, v in enumerate(variaveis):
        if motivo := motivo_da_variavel(v, variaveis[:i] + variaveis[i + 1 :]):
            return motivo


VALOR_FIXO_DA_VARIAVEL = {"nome", "tipo", "regra", "editavel", "casas", "formato"}  # o que um valor próprio nunca muda


def motivo_dos_valores(valores, variaveis):
    """Por que os valores próprios `valores` ({variável: {campo: valor}}) de um bloco não servem às `variaveis` do fluxo de dentro, ou None.
    Cada um é juntado à variável e passa pela mesma validação de variável."""
    por_nome = {v["nome"].casefold(): v for v in variaveis}
    for nome, campos in valores.items():
        v = por_nome.get(nome.casefold())
        if v is None:
            return f"{nome}: o fluxo não tem essa variável."
        if not v.get("editavel"):
            return f"{nome}: a variável não é editável por outro fluxo."
        if campos.keys() & VALOR_FIXO_DA_VARIAVEL:
            return f"{nome}: só os valores da regra mudam, não o nome, o tipo, a regra nem a opção de editável."
        if motivo := motivo_da_variavel(v | campos, [o for o in variaveis if o is not v]):
            return motivo


def atualizar_valores(blocos, nome, variaveis, renomeadas, dentro=(), renomeados=None, antes=()):
    """A fila com os valores próprios dos blocos do fluxo `nome` postos em dia com as novas `variaveis` e a nova fila `dentro` dele
    (`renomeadas`: variável antiga -> nova; `renomeados`: o mesmo, dos laços e condições editáveis; `antes`: a fila de antes, para ver a condição
    que trocou entre "igual" e "contém"). Devolve (fila, perdeu): `perdeu` é verdadeiro se algum valor foi descartado."""
    perdeu = False
    troca = {a.casefold(): n.casefold() for a, n in (renomeados or {}).items()}
    modos = {troca.get(n, n): c.get("modo", "igual") for n, c in condicoes_editaveis(antes).items()}
    agora = condicoes_editaveis(dentro)

    def motivo_da_condicao_nova(v):
        if motivo := motivo_das_condicoes(v, dentro):
            return motivo
        [n] = v
        modo = agora[n.casefold()].get("modo", "igual")
        return "trocou entre igual e contém" if modos.get(n.casefold(), modo) != modo else None

    def por_dia(b, campo, trocas, motivo):
        nonlocal perdeu
        troca = {a.casefold(): n for a, n in trocas.items()}
        novos = {n.casefold() for n in troca.values()}
        valores = {}
        for v, c in b[campo].items():
            v = troca.get(v.casefold(), v if v.casefold() not in novos else None)  # o nome que outro tomou não é mais dele
            if v and motivo({v: c}) is None:
                valores[v] = c
        perdeu = perdeu or len(valores) < len(b[campo])
        return {k: x for k, x in b.items() if k != campo} | ({campo: valores} if valores else {})

    def um(b):
        if b["tipo"] == "fluxo" and b["nome"].casefold() == nome.casefold():
            if "valores" in b:
                b = por_dia(b, "valores", renomeadas, lambda v: motivo_dos_valores(v, variaveis))
            if "lacos" in b:
                b = por_dia(b, "lacos", renomeados or {}, lambda v: motivo_dos_lacos(v, dentro))
            if "imagens" in b:
                b = por_dia(b, "imagens", renomeados or {}, motivo_da_condicao_nova)
        return b

    return mapear(blocos, um), perdeu


LACOS = ("repetir", "repetir_ate")
MOTIVO_DO_EDITAVEL = "O nome do editável começa com uma letra e só tem letras, números e _, até 40 caracteres."


def nome_de_editavel_valido(nome):
    return type(nome) is str and len(nome) <= 40 and NOME_DE_VARIAVEL.fullmatch(nome) is not None


def editavel_do_laco_valido(laco):
    """Sem "editavel", ou com um nome válido; o "Repetir até" sem limite não tem número para mudar."""
    return "editavel" not in laco or nome_de_editavel_valido(laco["editavel"]) and (laco["tipo"] == "repetir" or laco.get("limite") is not None)


def com_caminhos(blocos, caminho=()):
    """Cada bloco da fila, em qualquer profundidade, com o caminho dele: (caminho, bloco)."""
    for i, b in enumerate(blocos):
        aqui = [*caminho, i]
        yield aqui, b
        for f in FILAS:
            yield from com_caminhos(b.get(f, ()), [*aqui, f])


def mapear(blocos, mudar):
    """A fila com `mudar` aplicado a cada bloco, em qualquer profundidade; `mudar` recebe o bloco com as filas de dentro já mudadas
    e devolve o bloco novo, ou None para tirá-lo. Toda transformação da fila passa por aqui, e toda leitura por `com_caminhos`."""
    novos = (mudar(b | {f: mapear(b[f], mudar) for f in FILAS if f in b}) for b in blocos)
    return [b for b in novos if b is not None]


def recusa_dos_editaveis(blocos):
    """O segundo editável (laço ou condição) com o nome de outro (sem olhar maiúsculas): {"motivo", "caminho"}, ou None."""
    vistos = set()
    for caminho, b in com_caminhos(blocos):
        donos = ([b] if b["tipo"] in LACOS else []) + (b["condicoes"] if b["tipo"] in COM_CONDICOES else [])
        for nome in (x["editavel"] for x in donos if "editavel" in x):
            if nome.casefold() in vistos:
                return {"motivo": f"Já existe um editável chamado {nome}: dê outro nome a este.", "caminho": caminho}
            vistos.add(nome.casefold())


def lacos_editaveis(blocos):
    """Os laços editáveis da fila, por nome sem maiúsculas."""
    return {b["editavel"].casefold(): b for b in blocos_de(blocos, *LACOS) if "editavel" in b}


def motivo_dos_lacos(lacos, blocos):
    """Por que os valores próprios `lacos` ({laço: {"vezes"} ou {"voltas"/"segundos"}}) de um bloco não servem aos laços editáveis dos `blocos`
    do fluxo de dentro, ou None. Só o número muda, nunca o tipo do limite, e dentro dos limites do painel do laço."""
    por_nome = lacos_editaveis(blocos)
    for nome, campos in lacos.items():
        laco = por_nome.get(nome.casefold())
        if laco is None:
            return f"{nome}: o fluxo não tem esse laço editável."
        if laco["tipo"] == "repetir":
            if campos.keys() != {"vezes"} or not vezes_validas(campos["vezes"]):
                return f"{nome}: {MOTIVO_DAS_VEZES}"
        elif campos.keys() != laco["limite"].keys() or not limite_valido(campos):
            tipo = next(iter(laco["limite"]))
            return f"{nome}: o limite vai de 1 a {LIMITES_DO_LACO[tipo]} {tipo}."


def com_lacos_proprios(blocos, lacos):
    """A fila do fluxo de dentro com o número dos laços editáveis trocado pelos valores próprios do bloco (só desta fila, não dos fluxos de dentro dela)."""
    por_nome = {n.casefold(): c for n, c in lacos.items()}

    def um(b):
        proprio = por_nome.get(b["editavel"].casefold()) if b["tipo"] in LACOS and "editavel" in b else None
        return b if not proprio else b | (proprio if b["tipo"] == "repetir" else {"limite": proprio})

    return mapear(blocos, um)


CAMPOS_DA_CONDICAO = {"x", "y", "largura", "altura", "referencia"}  # o que o valor próprio de uma condição pode trocar


def condicoes_editaveis(blocos):
    """As condições editáveis da fila, por nome sem maiúsculas."""
    return {c["editavel"].casefold(): c for d in blocos_de(blocos, *COM_CONDICOES) for c in d["condicoes"] if "editavel" in c}


def motivo_das_condicoes(condicoes, blocos):
    """Por que os valores próprios `condicoes` ({condição: campos da área e "referencia"}) de um bloco não servem às condições editáveis dos `blocos`
    do fluxo de dentro, ou None. Junto da condição, cada um passa pela validação dela."""
    por_nome = condicoes_editaveis(blocos)
    for nome, campos in condicoes.items():
        condicao = por_nome.get(nome.casefold())
        if condicao is None:
            return f"{nome}: o fluxo não tem essa condição editável."
        if not campos.keys() <= CAMPOS_DA_CONDICAO or not condicao_valida(condicao | campos):
            return f"{nome}: marque a área e tire o print de referência."


def com_condicoes_proprias(blocos, condicoes, imagens=None):
    """A fila do fluxo de dentro (já de `com_dados`) com a área e a referência das condições editáveis trocadas pelos valores próprios do bloco
    (só desta fila); a referência própria vem da pasta `imagens` do fluxo de fora. A resolução continua a do fluxo de dentro.
    Sem `imagens` (o ajuste rápido, que muda o próprio fluxo), a referência fica só pelo nome, como no arquivo."""
    por_nome = {n.casefold(): c for n, c in condicoes.items()}

    def condicao(c):
        proprio = por_nome.get(c["editavel"].casefold()) if "editavel" in c else None
        return c | proprio | ({"arquivo": str(imagens / proprio["referencia"])} if "referencia" in proprio and imagens else {}) if proprio else c

    def um(b):
        return b | {"condicoes": [condicao(c) for c in b["condicoes"]]} if b["tipo"] in COM_CONDICOES else b

    return mapear(blocos, um)


def com_valores_proprios(variaveis, valores):
    """As `variaveis` do fluxo de dentro com os valores próprios do bloco por cima."""
    por_nome = {n.casefold(): c for n, c in valores.items()}
    return [v | por_nome.get(v["nome"].casefold(), {}) for v in variaveis]


def valores_validos(valores):
    """A forma de `valores` num bloco Fluxo: ao menos uma variável, cada uma com ao menos um campo."""
    return type(valores) is dict and bool(valores) and all(type(n) is str and type(c) is dict and c and all(type(k) is str for k in c) for n, c in valores.items())


def com_variaveis(variaveis):
    """O campo `variaveis` como vai nos arquivos: só existe quando há variáveis."""
    return {"variaveis": variaveis} if variaveis else {}


def usos_de_variaveis(blocos):
    """Cada uso de variável nos blocos, em qualquer profundidade: (caminho do bloco, bloco, nome, o que usa)."""
    for aqui, b in com_caminhos(blocos):
        if b["tipo"] == "texto":
            yield from ((aqui, b, nome, "Digitar texto") for nome in USO_DE_VARIAVEL.findall(b["texto"]))
        elif b["tipo"] == "print":
            yield from ((aqui, b, nome, "Nome do print") for nome in USO_DE_VARIAVEL.findall(b.get("nome", "")))
        elif b["tipo"] == "clicar_em":
            yield from ((aqui, b, nome, "Clicar em") for nome in USO_DE_VARIAVEL.findall(b.get("texto") or ""))
        elif b["tipo"] == "proximo":
            yield aqui, b, b["variavel"], "Próximo valor"
        elif b["tipo"] == "calcular":
            yield from ((aqui, b, nome, "Calcular") for nome in [*USO_DE_VARIAVEL.findall(b.get("conta", "")), b.get("da_ai"), b["variavel"]] if nome)
        elif b["tipo"] == "transcrever":
            yield aqui, b, b["variavel"], "Transcrever"
        elif b["tipo"] == "ai":
            yield from ((aqui, b, nome, "AI") for nome in [b["ler"], *(r["variavel"] for r in b["resposta"])] if nome)
        for c in b.get("condicoes", ()):
            if c["tipo"] == "variavel":
                rotulo = "Condição da decisão" if b["tipo"] == "decisao" else 'Condição do "Repetir até"'
                yield from ((aqui, b, nome, rotulo) for nome in (c["variavel"], c.get("outra")) if nome)


def motivo_da_comparacao(c, por_nome):
    """Por que a condição de variável compara coisas que não se comparam (tipo do valor, da outra variável ou operador), ou None."""
    v, outra = por_nome.get(c["variavel"].casefold()), por_nome.get(str(c.get("outra")).casefold())
    if v is None or "outra" in c and outra is None:
        return  # variável que não existe é dita à parte
    tipo, grupo = v["tipo"], lambda t: "numero" if t in ("int", "double") else t  # noqa: E731
    if "outra" in c:
        igual = grupo(outra["tipo"]) == grupo(tipo)
    elif grupo(tipo) == "numero" and formato_de(v) != "numero":
        if milhao := motivo_do_milhao(c["valor"]):
            return f"{v['nome']}: {milhao}"
        valor = como_decimal(c["valor"]) if type(c["valor"]) in (str, int, float) else None
        igual = valor is not None and abs(valor) <= LIMITE_COM_FORMATO
    else:
        igual = numero_entre(c["valor"], -LIMITE_DE_VARIAVEL, LIMITE_DE_VARIAVEL) if grupo(tipo) == "numero" else TIPOS_DE_VARIAVEL[tipo][0](c["valor"])
    if not igual:
        return f"{v['nome']}: compare com um valor ou uma variável do mesmo tipo ({tipo}); {TIPOS_DE_VARIAVEL[tipo][2]}."
    if c["operador"] not in OPERADORES_DA_STRING if tipo == "string" else c["operador"] == "contém":
        return f"{v['nome']}: o operador {c['operador']} não serve para {tipo}."


def motivo_do_calculo(bloco, por_nome):
    """Por que o Calcular não pode usar ou receber as variáveis que escolheu, ou None (a que não existe é dita à parte)."""
    destino = por_nome.get(str(bloco["variavel"]).casefold())
    if destino and (destino["regra"] != "fixo" or destino["tipo"] not in NUMERICOS):
        return f"Calcular: só uma variável numérica de regra fixa recebe o resultado, e {destino['nome']} não é."
    if (da_ai := por_nome.get((bloco.get("da_ai") or "").casefold())) and da_ai["tipo"] != "string":
        return f"Calcular: a conta da AI fica numa variável de texto, e {da_ai['nome']} não é."
    for nome in USO_DE_VARIAVEL.findall(bloco.get("conta", "")):
        v = por_nome.get(nome.casefold())
        if v and v["tipo"] not in NUMERICOS:
            return f"Calcular: {v['nome']} não é numérica."


def motivo_das_variaveis_da_ai(bloco, por_nome):
    """Por que o bloco AI não pode ler ou preencher as variáveis que escolheu, ou None (a que não existe e os arrays são ditos à parte)."""
    lida = por_nome.get((bloco["ler"] or "").casefold())
    if lida and lida["tipo"] != "string":
        return f"AI: ela só lê uma variável de texto, e {lida['nome']} não é."
    for r in bloco["resposta"]:
        v = por_nome.get(r["variavel"].casefold())
        if v and v["regra"] not in ARRAYS and v["regra"] != "fixo":
            return f"AI: só uma variável de regra fixa recebe a resposta, e {v['nome']} não é."
        if v and "valores" in r and v["tipo"] != "string":
            return f"AI: só uma variável de texto tem valores possíveis, e {v['nome']} não é."
        if v and bloco["modo"] == "calculo" and v["tipo"] != "string":
            return f"AI: a conta fica numa variável de texto, e {v['nome']} não é."
        if v and "recebe" in r and (v["tipo"] in NUMERICOS) != (r["recebe"] == "posicao"):
            return f"AI: {v['nome']} precisa ser uma variável numérica para receber a posição." if r["recebe"] == "posicao" else (
                f"AI: {v['nome']} precisa ser uma variável de texto para receber {'a letra ou o número' if r['recebe'] == 'rotulo' else 'o texto'} da opção.")


def recusa_dos_usos(blocos, variaveis, lendo=False):
    """Os usos de variável que não batem com as `variaveis` do fluxo: {"motivo", "caminho"} do primeiro, ou None. Ao ler o arquivo (`lendo`), os
    do "Clicar em" passam, porque antes da v5.1 as chaves eram texto comum: o fluxo abre para ser corrigido, e salvar e executar o recusam."""
    por_nome = {v["nome"].casefold(): v for v in variaveis}
    for caminho, b, nome, _ in usos_de_variaveis(blocos):
        if lendo and b["tipo"] == "clicar_em":
            continue
        if nome.casefold() not in por_nome:
            ou = " Se o texto procurado é esse mesmo, tire as chaves dele." if b["tipo"] == "clicar_em" else ""
            return {"motivo": f"A variável {nome} não existe. Crie-a no painel de variáveis.{ou}", "caminho": caminho}
        if por_nome[nome.casefold()]["regra"] in ARRAYS:
            return {"motivo": f"A variável {nome} é um array: ele não muda nem tem próximo valor. Só outra variável do mesmo tipo pode percorrê-lo.", "caminho": caminho}
        if b["tipo"] == "proximo" and por_nome[nome.casefold()]["regra"] == "fixo":
            return {"motivo": f"A variável {nome} é fixa: ela não tem próximo valor.", "caminho": caminho}
        if b["tipo"] == "calcular" and (motivo := motivo_do_calculo(b, por_nome)):
            return {"motivo": motivo, "caminho": caminho}
        if b["tipo"] == "transcrever" and ((v := por_nome[nome.casefold()])["regra"] != "fixo" or v["tipo"] != "string"):
            return {"motivo": f"Transcrever: só uma variável de texto de regra fixa recebe o que foi lido, e {v['nome']} não é.", "caminho": caminho}
        if b["tipo"] == "ai" and (motivo := motivo_das_variaveis_da_ai(b, por_nome)):
            return {"motivo": motivo, "caminho": caminho}
        for c in b.get("condicoes", ()):
            if c["tipo"] == "variavel" and (motivo := motivo_da_comparacao(c, por_nome)):
                return {"motivo": motivo, "caminho": caminho}


def onde_na_fila(caminho):
    return " › ".join({"entao": "ENTÃO", "senao": "SENÃO", "respondeu": "RESPONDEU", "duvida": "EM DÚVIDA", "blocos": "dentro"}.get(p, str(p + 1) if type(p) is int else p) for p in caminho)


def trocar_variavel(blocos, nome, novo):
    """A fila com a variável `nome` chamada `novo`, em qualquer profundidade: nos textos (também os do "Clicar em"), no nome dos prints, nas contas, nos "Próximo valor", nos Transcrever, nos AI e nas condições."""
    mesmo = lambda outro: type(outro) is str and outro.casefold() == nome.casefold()  # noqa: E731
    troca = lambda texto: USO_DE_VARIAVEL.sub(lambda m: f"{{{novo}}}" if mesmo(m[1]) else m[0], texto)  # noqa: E731

    def um(b):
        if b["tipo"] in ("texto", "clicar_em") and b.get("texto"):
            b = b | {"texto": troca(b["texto"])}
        elif b["tipo"] == "print" and "nome" in b:
            b = b | {"nome": troca(b["nome"])}
        elif b["tipo"] in ("proximo", "transcrever") and mesmo(b["variavel"]):
            b = b | {"variavel": novo}
        elif b["tipo"] == "calcular":
            b = b | {k: novo if mesmo(b[k]) else b[k] for k in ("da_ai", "variavel") if k in b} | ({"conta": troca(b["conta"])} if "conta" in b else {})
        elif b["tipo"] == "ai":
            b = b | {"ler": novo if mesmo(b["ler"]) else b["ler"], "resposta": [r | {"variavel": novo} if mesmo(r["variavel"]) else r for r in b["resposta"]]}
        if "condicoes" in b:
            b = b | {"condicoes": [c | {k: novo for k in ("variavel", "outra") if mesmo(c.get(k))} if c["tipo"] == "variavel" else c for c in b["condicoes"]]}
        return b

    return mapear(blocos, um)


# tipo da ação -> (confere os campos que sobram sem o "tipo", o que dizer quando está incompleta)
ACOES = {
    "clique": (
        lambda r: r.keys() == {"botao", "duplo", "x", "y"} and r["botao"] in CLIQUES and type(r["duplo"]) is bool and coordenada(r["x"]) and coordenada(r["y"]),
        "Marque o ponto do clique na tela.",
    ),
    "clicar_em": (lambda r: clicar_em_valido(r),  # definida adiante, junto da imagem
         "Clicar em: escreva o texto a procurar (até 200 caracteres) ou tire o print do elemento, marque a área de procura, se for usar uma, e informe a semelhança de 1 a 100% e o prazo de 0 a 3600 segundos."),
    "teclas": (lambda r: r.keys() == {"atalho"} and teclas_validas(r["atalho"]), "Escolha as teclas da combinação."),
    "texto": (lambda r: r.keys() == {"texto"} and type(r["texto"]) is str and 0 < len(r["texto"]) <= 1000, "Escreva o texto a digitar, de até 1000 caracteres."),
    "esperar": (lambda r: r.keys() == {"segundos"} and numero_entre(r["segundos"], 0.1, 3600), "A espera vai de 0,1 a 3600 segundos."),
    "rolar": (lambda r: r.keys() == {"direcao", "cliques"} and r["direcao"] in ("cima", "baixo") and type(r["cliques"]) is int and 1 <= r["cliques"] <= 99, "A roda rola de 1 a 99 cliques, para cima ou para baixo."),
    "print": (
        lambda r: r.keys() == {"temporario"} and nome_temporario_valido(r["temporario"])
        or r.keys() <= {"nome"} and ("nome" not in r or type(r["nome"]) is str and NOME_DE_PRINT.fullmatch(r["nome"]) is not None),
        "O nome do print tem de 1 a 100 caracteres e não pode ter \\ / : * ? \" < > | nem terminar em ponto ou espaço; o do print temporário, de 1 a 40 caracteres.",
    ),
    "proximo": (lambda r: r.keys() == {"variavel"} and type(r["variavel"]) is str, "Escolha a variável do próximo valor."),
    "calcular": (
        lambda r: type(r.get("variavel")) is str and r["variavel"] != ""
        and (r.keys() == {"conta", "variavel"} and motivo_da_conta(r["conta"]) is None or r.keys() == {"da_ai", "variavel"} and type(r["da_ai"]) is str and r["da_ai"] != ""),
        f"Calcular: escreva uma conta válida, de até {TAMANHO_DA_CONTA} caracteres, ou escolha a variável com a conta da AI, e escolha a que recebe o resultado.",
    ),
    "transcrever": (
        lambda r: transcrever_valido(r),  # definida adiante, junto do "Clicar em"
        "Transcrever: escolha a variável de texto que recebe o que for lido, marque a área ou escolha o print temporário, se for usar um, e dê um prazo de 1 a 30 minutos.",
    ),
    "fluxo": (
        lambda r: {"nome"} <= r.keys() <= {"nome", "valores", "lacos", "imagens"} and type(r["nome"]) is str and not motivo_do_nome(r["nome"], "o fluxo")
        and all(valores_validos(r[k]) for k in ("valores", "lacos", "imagens") if k in r),
        "Escolha o fluxo a executar.",
    ),
}


HEX_DE_COR = re.compile(r"#[0-9A-Fa-f]{6}")


def cor_valida(r):
    """Os campos de uma condição de cor: onde olhar (ponto marcado ou cursor), o hexadecimal e a tolerância por canal (0 a 50)."""
    com_ponto = r.get("onde") == "ponto"
    return (
        r.keys() == {"onde", "cor", "tolerancia"} | ({"x", "y"} if com_ponto else set())
        and r["onde"] in ("ponto", "cursor")
        and (not com_ponto or coordenada(r["x"]) and coordenada(r["y"]))
        and type(r["cor"]) is str and HEX_DE_COR.fullmatch(r["cor"]) is not None
        and type(r["tolerancia"]) is int and 0 <= r["tolerancia"] <= 50
    )


REFERENCIA = re.compile(r"[0-9a-f]{16}\.png")  # o nome de uma imagem de referência: sem caminho, para a página não escolher arquivo


def nome_temporario_valido(nome):
    """O nome de um print temporário: um texto fixo de 1 a 40 caracteres, que não é só espaço."""
    return type(nome) is str and len(nome) <= 40 and nome.strip() != ""


def imagem_valida(r):
    """Os campos de uma condição de imagem: a área marcada, o print de referência dela (uma imagem na pasta do fluxo) ou, no lugar dele, o nome de um
    print temporário (só no modo "igual", sem `modo`), a semelhança mínima (1 a 100 %) e, opcional, o modo: "igual" (a área é igual à referência; o de sem modo)
    ou "existe" (a referência aparece em algum lugar dela)."""
    area = {"x", "y", "largura", "altura", "semelhanca"}
    temporario = "temporario" in r
    return (
        (r.keys() == area | {"temporario"} and nome_temporario_valido(r["temporario"]) if temporario
         else r.keys() - {"modo"} == area | {"referencia"} and r.get("modo", "igual") in ("igual", "existe")
         and type(r["referencia"]) is str and REFERENCIA.fullmatch(r["referencia"]) is not None)
        and coordenada(r["x"]) and coordenada(r["y"]) and coordenada(r["largura"]) and r["largura"] > 0 and coordenada(r["altura"]) and r["altura"] > 0
        and type(r["semelhanca"]) is int and 1 <= r["semelhanca"] <= 100
    )


def clicar_em_valido(r):
    """Os campos de "Clicar em": o botão, o clique duplo e o prazo (0 a 3600 segundos) para achar; no modo imagem, os da condição de imagem
    (a área onde procurar, o print do elemento e a semelhança mínima), e no modo texto, os da condição de texto (o texto e onde ler)."""
    resto = {k: v for k, v in r.items() if k not in ("modo", "botao", "duplo", "prazo")}
    return (
        r.keys() >= {"modo", "botao", "duplo", "prazo"} and r["botao"] in CLIQUES and type(r["duplo"]) is bool and numero_entre(r["prazo"], 0, 3600)
        and (r["modo"] == "imagem" and resto.keys() == {"x", "y", "largura", "altura", "referencia", "semelhanca"} and imagem_valida(resto)
             or r["modo"] == "texto" and texto_valido(resto))
    )


def transcrever_valido(r):
    """Os campos de "Transcrever": a variável, o prazo e o que ler: a tela inteira, uma área marcada nela ou um print temporário, inteiro ou só uma área dele."""
    area, onde = {"x", "y", "largura", "altura"}, r.get("onde")
    na_area = onde == "area" or onde == "print" and "x" in r
    return (
        onde in ("tela", "area", "print")
        and r.keys() == {"onde", "variavel", "prazo"} | (area if na_area else set()) | ({"temporario"} if onde == "print" else set())
        and type(r["variavel"]) is str and numero_entre(r["prazo"], *PRAZO)
        and (onde != "print" or nome_temporario_valido(r["temporario"]))
        and (not na_area or all(coordenada(r[k]) for k in area) and r["largura"] > 0 and r["altura"] > 0)
    )


def o_que_transcreve(b):
    """O que o Transcrever lê, por extenso, para o histórico."""
    area = f"área em {b['x']}, {b['y']}" if "x" in b else ""
    return {"tela": "a tela inteira", "area": f"a {area}"}.get(b["onde"]) or f"o print temporário {b['temporario']}{area and ', ' + area}"


def texto_valido(r):
    """Os campos de uma condição de texto: o texto procurado e onde ler (a tela inteira ou uma área marcada)."""
    na_area = r.get("onde") == "area"
    return (
        r.keys() == {"texto", "onde"} | ({"x", "y", "largura", "altura"} if na_area else set())
        and r["onde"] in ("tela", "area")
        and type(r["texto"]) is str and 0 < len(r["texto"].strip()) and len(r["texto"]) <= TAMANHO_DO_PROCURADO
        and (not na_area or coordenada(r["x"]) and coordenada(r["y"]) and coordenada(r["largura"]) and r["largura"] > 0 and coordenada(r["altura"]) and r["altura"] > 0)
    )


def variavel_valida(r):
    """Os campos de uma condição de variável: ela, o operador e o valor fixo ou outra variável."""
    com_valor = r.keys() == {"variavel", "operador", "valor"}
    return (
        (com_valor or r.keys() == {"variavel", "operador", "outra"})
        and r["operador"] in OPERADORES and type(r["variavel"]) is str
        and ((type(r["valor"]) is str and len(r["valor"]) <= 1000 or numero_entre(r["valor"], -LIMITE_DE_VARIAVEL, LIMITE_DE_VARIAVEL)) if com_valor else type(r["outra"]) is str)
    )


# tipo da condição -> (confere os campos que sobram sem "tipo" e "negar", o que dizer quando está incompleta, como ela se descreve no histórico).
# Uma condição nova entra aqui e ganha o `_condicao_<tipo>` que a avalia, no App.
CONDICOES = {
    "app": (
        lambda r: r.keys() == {"app"} and type(r["app"]) is str and 0 < len(r["app"]) <= 260,
        "Escolha o app da condição.",
        lambda c: f"{c['app']} {'não ' if c['negar'] else ''}aberto",
    ),
    "cor": (
        cor_valida,
        "Marque o ponto da cor e informe a cor em #RRGGBB, com tolerância de 0 a 50.",
        lambda c: f"cor {'não ' if c['negar'] else ''}{c['cor']} ±{c['tolerancia']} " + ("no ponto" if c["onde"] == "ponto" else "sob o cursor"),
    ),
    "imagem": (
        imagem_valida,
        "Marque a área da imagem, tire o print de referência (ou escolha o print temporário) e informe a semelhança de 1 a 100%.",
        lambda c: (
            f"área {'não ' if c['negar'] else ''}igual ao print temporário {c['temporario']} (≥{c['semelhanca']}%) em {c['x']}, {c['y']}" if "temporario" in c
            else f"imagem {'não ' if c['negar'] else ''}existe na área (≥{c['semelhanca']}%) em {c['x']}, {c['y']}" if c.get("modo") == "existe"
            else f"área {'não ' if c['negar'] else ''}igual à referência (≥{c['semelhanca']}%) em {c['x']}, {c['y']}"
        ),
    ),
    "texto": (
        texto_valido,
        "Informe o texto procurado e, se for ler só uma parte da tela, marque a área.",
        lambda c: f"texto {'não ' if c['negar'] else ''}\"{c['texto']}\" " + ("na tela" if c["onde"] == "tela" else f"na área em {c['x']}, {c['y']}"),
    ),
    "variavel": (
        variavel_valida,
        "Escolha a variável, o operador e o valor ou a outra variável da condição.",
        lambda c: f"{'não ' if c['negar'] else ''}{c['variavel']} {c['operador']} {c['outra'] if 'outra' in c else c['valor'] if type(c['valor']) is str else str(c['valor']).replace('.', ',')}",
    ),
}
JUNCOES = {"e": all, "ou": any}
PAUSA_PADRAO = 1  # segundos que um fluxo espera ao fim de cada bloco, até o usuário escolher outro tempo
PAUSA_MAXIMA = 60
ESPERA_DO_EDITOR = 0.3  # segundos para a janela do editor sumir antes de "Testar agora" ler a tela


def condicao_valida(condicao):
    if not isinstance(condicao, dict) or condicao.get("tipo") not in CONDICOES or type(condicao.get("negar")) is not bool or motivo_do_editavel(condicao):
        return False
    return CONDICOES[condicao["tipo"]][0]({k: v for k, v in condicao.items() if k not in ("tipo", "negar", "editavel")})


def motivo_do_editavel(condicao):
    """Por que a condição não pode ser editável por fora como está (só a de imagem com referência, com um nome válido), ou None."""
    if "editavel" not in condicao:
        return None
    if condicao["tipo"] != "imagem" or "temporario" in condicao:
        return "Só a condição de imagem com imagem de referência pode ser editável por fora; a com print temporário não pode."
    return None if nome_de_editavel_valido(condicao["editavel"]) else MOTIVO_DO_EDITAVEL


def motivo_da_condicao(condicao):
    """Por que a condição não serve, ou None."""
    if condicao_valida(condicao):
        return None
    if isinstance(condicao, dict) and condicao.get("tipo") in CONDICOES and type(condicao.get("negar")) is bool and (motivo := motivo_do_editavel(condicao)):
        return motivo
    if isinstance(condicao, dict) and condicao.get("tipo") in CONDICOES and type(condicao.get("negar")) is bool:
        return CONDICOES[condicao["tipo"]][1]
    return "A condição não está no formato esperado."


def motivo_da_decisao(bloco, alvo="decisão"):
    """Por que a decisão ou o "Repetir até" (só a junção e as condições, sem as filas de dentro) não serve, ou None. `alvo`: como o texto o chama."""
    if bloco.get("juncao") not in JUNCOES or not isinstance(bloco.get("condicoes"), list):
        return f"A {alvo} não está no formato esperado."
    if not bloco["condicoes"]:
        return f"Adicione ao menos uma condição à {alvo}."
    return next(filter(None, map(motivo_da_condicao, bloco["condicoes"])), None)


LIMITES_DO_LACO = {"voltas": 99999, "segundos": 86400}  # o que "Repetir até" aceita no limite opcional


def limite_valido(limite):
    return limite is None or isinstance(limite, dict) and len(limite) == 1 and all(
        k in LIMITES_DO_LACO and type(v) is int and 1 <= v <= LIMITES_DO_LACO[k] for k, v in limite.items()
    )


MAX_VEZES = 999  # o que "Repetir" aceita
MOTIVO_DAS_VEZES = f"Repetir vai de 1 a {MAX_VEZES} vezes."
MOTIVO_DO_LIMITE = f'O limite do "Repetir até" vai de 1 a {LIMITES_DO_LACO["voltas"]} voltas ou de 1 a {LIMITES_DO_LACO["segundos"]} segundos.'


def vezes_validas(vezes):
    return type(vezes) is int and 1 <= vezes <= MAX_VEZES


def fila_valida(fila):
    return type(fila) is list and all(bloco_valido(b) for b in fila)


def bloco_valido(bloco):
    if not isinstance(bloco, dict):
        return False
    fora = ("tipo", "editavel") if bloco.get("tipo") in LACOS else ("tipo",)
    resto = {k: v for k, v in bloco.items() if k not in fora}
    if bloco.get("tipo") in LACOS and not editavel_do_laco_valido(bloco):
        return False
    if bloco.get("tipo") == "decisao":
        return (
            resto.keys() == {"juncao", "condicoes", "entao", "senao"}
            and motivo_da_decisao(bloco) is None
            and all(fila_valida(bloco[f]) for f in ("entao", "senao"))
        )
    if bloco.get("tipo") == "ai":
        return ai.forma_valida(bloco) and ai.motivo_da_ai(bloco) is None and all(fila_valida(bloco[f]) for f in ai.RAMOS)
    if bloco.get("tipo") == "repetir":
        return resto.keys() == {"vezes", "blocos"} and vezes_validas(bloco["vezes"]) and fila_valida(bloco["blocos"])
    if bloco.get("tipo") == "repetir_ate":
        return (
            resto.keys() == {"juncao", "condicoes", "limite", "blocos"}
            and motivo_da_decisao(bloco, "repetição") is None
            and limite_valido(bloco["limite"])
            and fila_valida(bloco["blocos"])
        )
    if bloco.get("tipo") in ACOES:
        return ACOES[bloco["tipo"]][0](resto)
    return bloco.get("tipo") == "gravacao" and item_valido(resto)


def arredondar(blocos):
    """A fila com a velocidade das gravações, em qualquer profundidade, em passos de 0,1."""
    return mapear(blocos, lambda b: b | {"velocidade": round(b["velocidade"], 1)} if b["tipo"] == "gravacao" else b)


def blocos_de(blocos, *tipos):
    """Os blocos de um dos `tipos` da fila, em qualquer profundidade, na ordem do fluxo."""
    return (b for _, b in com_caminhos(blocos) if b["tipo"] in tipos)


def gravacoes_de(blocos):
    return blocos_de(blocos, "gravacao")


def marcada_na_tela(condicao):
    """A condição (ou o "Clicar em" ou o Transcrever) olha um lugar marcado na tela: o ponto da cor, a área da imagem ou a do texto (também a de um print temporário)."""
    return (condicao["tipo"] == "imagem" or condicao["tipo"] == "cor" and condicao["onde"] == "ponto" or condicao["tipo"] in ("texto", "clicar_em") and condicao.get("onde") == "area"
            or condicao["tipo"] == "clicar_em" and condicao["modo"] == "imagem" or condicao["tipo"] == "transcrever" and "x" in condicao)


def com_ponto_de(blocos):
    """Os cliques e as condições marcadas na tela (cor de ponto, imagem) da fila, em qualquer profundidade: tudo o que só vale na resolução em que foi marcado."""
    yield from blocos_de(blocos, "clique")
    yield from filter(marcada_na_tela, blocos_de(blocos, "clicar_em", "transcrever"))
    for d in blocos_de(blocos, *COM_CONDICOES):
        yield from filter(marcada_na_tela, d["condicoes"])


def recusa_dos_temporarios(blocos):
    """A condição ou o Transcrever que usa um print temporário que nenhuma ação do mesmo fluxo tira: {"motivo", "caminho"} do primeiro, ou None."""
    tirados = {b["temporario"] for b in blocos_de(blocos, "print") if "temporario" in b}
    for caminho, b in com_caminhos(blocos):
        for c in (b,) if b["tipo"] == "transcrever" else b.get("condicoes", ()):
            if c["tipo"] in ("imagem", "transcrever") and c.get("temporario", "") not in tirados | {""}:
                return {"motivo": f'Nenhuma ação "Print temporário" do fluxo tira o print temporário {c["temporario"]}.', "caminho": caminho}
    return None


def referencias_de(blocos):
    """Os nomes das imagens de referência que as condições, os "Clicar em" e os valores próprios de condições da fila usam."""
    return ({c["referencia"] for d in blocos_de(blocos, *COM_CONDICOES) for c in d["condicoes"] if c["tipo"] == "imagem" and "referencia" in c}
            | {b["referencia"] for b in blocos_de(blocos, "clicar_em") if b["modo"] == "imagem"}
            | {c["referencia"] for b in blocos_de(blocos, "fluxo") for c in b.get("imagens", {}).values() if "referencia" in c})


def tem_pontos(blocos):
    """O fluxo tem algum ponto marcado na tela (o dos cliques e o das condições de cor)?"""
    return next(com_ponto_de(blocos), None) is not None


def usos_de_fluxos(blocos):
    """Os nomes dos fluxos que os blocos Fluxo da fila usam, em qualquer profundidade."""
    return [b["nome"] for b in blocos_de(blocos, "fluxo")]


def com_os_abertos(passos):
    """A fila de passos e as dos fluxos de dentro que `App._abrir` abriu, em qualquer profundidade, cada fluxo uma vez."""
    todos, vistos, pendentes = [], set(), [passos]
    while pendentes:
        fila = pendentes.pop()
        todos += fila
        for bloco in blocos_de(fila, "fluxo"):
            if id(bloco["passos"]) not in vistos:  # `_abrir` abre cada fluxo uma vez: a mesma lista em todos os blocos dele
                vistos.add(id(bloco["passos"]))
                pendentes.append(bloco["passos"])
    return todos


def caminho_do_ciclo(grafo, nome):
    """O caminho ("A › B › A") por onde o fluxo `nome` acaba usando a si mesmo no `grafo` de `App._grafo_de_fluxos`, ou None."""

    def ir(atual, caminho, vistos):
        for filho in grafo.get(atual.casefold(), ()):
            if filho.casefold() == nome.casefold():
                return [*caminho, filho]
            if filho.casefold() not in vistos:
                vistos.add(filho.casefold())
                if achado := ir(filho, [*caminho, filho], vistos):
                    return achado

    achado = ir(nome, [nome], {nome.casefold()})
    return achado and " › ".join(achado)


def trocar_gravacao(blocos, nome, novo, tipo="gravacao"):
    """A fila com os blocos de `tipo` (gravação ou fluxo) `nome` passados a `novo` (None: tirados), em qualquer profundidade."""
    é = lambda b: b["tipo"] == tipo and b["nome"].casefold() == nome.casefold()  # noqa: E731
    return mapear(blocos, lambda b: (b | {"nome": novo} if novo else None) if é(b) else b)


def com_dados(blocos, lidas, resolucao=None, imagens=None):
    """A fila pronta para executar: cada bloco de gravação leva em "dados" a gravação lida, e cada clique e cada condição marcada na tela, em "resolucao", a do fluxo;
    a condição de imagem leva também em "arquivo" o caminho da referência, na pasta `imagens` do fluxo."""
    def ponto(c):
        if not marcada_na_tela(c):
            return c
        return c | {"resolucao": resolucao} | ({"arquivo": str(imagens / c["referencia"])} if "referencia" in c else {})

    def um(b):
        if b["tipo"] == "gravacao":
            return b | {"dados": lidas[b["nome"]]}
        if b["tipo"] == "clique" or b["tipo"] == "print" and "temporario" in b and resolucao:
            return b | {"resolucao": resolucao}
        if b["tipo"] in ("clicar_em", "transcrever"):
            return ponto(b)
        return b | {"condicoes": [ponto(c) for c in b["condicoes"]]} if b["tipo"] in COM_CONDICOES else b

    return mapear(blocos, um)


def item_com_nome(item):
    """Uma gravação dentro de um fluxo, ainda sem olhar a velocidade e os ciclos daquele ponto."""
    return (
        isinstance(item, dict)
        and item.keys() == {"nome", "velocidade", "ciclos"}
        and type(item["nome"]) is str
        and not motivo_do_nome(item["nome"])
    )


def item_valido(item):
    return item_com_nome(item) and ajustes_validos(item["velocidade"], item["ciclos"])


def ler_config(arquivo):
    """Conteúdo do config.json; ausente ou danificado vale como vazio."""
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def resolucao_valida(resolucao):
    return isinstance(resolucao, list) and len(resolucao) == 2 and all(type(n) is int and n > 0 for n in resolucao)


def ler_arquivo_do_app(arquivo, tipo):
    """Lista ou dicionário de um arquivo que acompanha o app; danificado vale como vazio."""
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return tipo()
    return dados if isinstance(dados, tipo) else tipo()


def particoes_validas(lista):
    """As partições do organizacao.json, na ordem; o que está fora do formato é ignorado."""
    unicas = {}
    for p in lista if isinstance(lista, list) else ():
        if isinstance(p, str) and p == p.strip() and 0 < len(p) <= MAX_PARTICAO:
            unicas.setdefault(p.casefold(), p)
    return list(unicas.values())


def motivo_da_particao(nome):
    """Por que o nome (já sem espaços nas pontas) não serve para uma partição, ou None."""
    if not nome:
        return "Informe um nome para a partição."
    if len(nome) > MAX_PARTICAO:
        return f"O nome da partição pode ter até {MAX_PARTICAO} caracteres."


def motivo_da_escolha(particao):
    """Por que o que a página mandou não serve como partição de um item (MANTER e None servem), ou None."""
    if particao is MANTER or particao is None:
        return None
    if not isinstance(particao, str):
        return "Essa partição não existe."
    return motivo_da_particao(particao.strip())


def particao_de(particoes, nome):
    """O nome com que a partição já existe ou, se é nova, acrescenta-a ao fim da lista."""
    for p in particoes:
        if p.casefold() == nome.casefold():
            return p
    particoes.append(nome)
    return nome


def tirar_item(itens, nome):
    """Tira de `itens` (do organizacao.json) a entrada de `nome`, sem diferenciar maiúsculas, e a devolve ({} se não há)."""
    chave = next((k for k in itens if k.casefold() == nome.casefold()), None)
    entrada = itens.pop(chave, None)
    return entrada if isinstance(entrada, dict) else {}


def mudar_item(itens, particoes, nome, novo, icone, padrao, particao=MANTER):
    """Leva a entrada de `nome` para `novo`; com `icone`, troca o ícone (o padrão não precisa ficar guardado)
    e com `particao` (None: nenhuma), troca a partição."""
    entrada = tirar_item(itens, nome)
    if novo.casefold() != nome.casefold():
        tirar_item(itens, novo)  # sobra de um item que já não existe
    if icone == padrao:
        entrada.pop("icone", None)
    elif icone is not None:
        entrada["icone"] = icone
    if particao is not MANTER:
        nova = None if particao is None else particao_de(particoes, particao.strip())
        antiga = entrada.get("particao")
        if (nova or "").casefold() != (antiga or "").casefold():
            entrada.pop("posicao", None)  # sem posição, entra depois dos que têm
        if nova is None:
            entrada.pop("particao", None)
        else:
            entrada["particao"] = nova
    if entrada:
        itens[novo] = entrada


def na_ordem(itens):
    """Os itens como a tela os mostra: os com posição guardada primeiro, o resto em ordem alfabética; some o campo "posicao"."""
    chave = lambda i: (i["posicao"] is None, i["posicao"] or 0, i["nome"].casefold())  # noqa: E731
    return [{k: v for k, v in i.items() if k != "posicao"} for i in sorted(itens, key=chave)]


def item_novo(itens, particoes, nome, icone, padrao, particao=MANTER):
    tirar_item(itens, nome)  # um item novo não herda o de outro que teve o mesmo nome
    entrada = {} if icone in (None, padrao) else {"icone": icone}
    if particao is not None and particao is not MANTER:
        entrada["particao"] = particao_de(particoes, particao.strip())
    if entrada:
        itens[nome] = entrada


def motivo_do_nome(nome, para="a gravação"):
    """Por que o nome (já sem espaços nas pontas) não serve para uma gravação ou fluxo, ou None."""
    if not nome:
        return f"Informe um nome para {para}."
    if any(c in nome for c in "/\\:") or nome.endswith(".") or os.path.isreserved(nome):
        return 'O Windows não aceita esse nome. Evite \\ / : * ? " < > | e ponto no final.'


def identidade(etapa):
    return etapa["botao"] if etapa["tipo"] == "botao" else (etapa["vk"], etapa["scan"], etapa["estendida"])


def arrumar(etapas, fim):
    """Tira as teclas do atalho e garante que todo apertar tenha o seu soltar."""
    presas, saida = {}, []
    for etapa in etapas:
        if "pressionar" in etapa:
            if etapa["pressionar"]:
                presas.setdefault(identidade(etapa), etapa)
            elif presas.pop(identidade(etapa), None) is None:
                continue  # foi apertada antes de a gravação começar
        saida.append(etapa)
    # Modificadores apertados por último e ainda presos são os do atalho que parou a gravação.
    while saida and (
        saida[-1]["tipo"] == "movimento"  # mexer o mouse depois da última interação não faz parte da tarefa
        or saida[-1].get("vk") in MODIFICADORES and identidade(saida[-1]) in presas
    ):
        saida.pop()
    return saida + [
        etapa | {"tempo": fim, "pressionar": False}
        for etapa in presas.values()
        if any(etapa is outra for outra in saida)
    ]


def sem_ultimo_gesto(etapas):
    """Tira o clique, ou o Alt+Tab, que trouxe o app de volta."""
    while etapas and etapas[-1]["tipo"] == "movimento":
        etapas.pop()
    if etapas and etapas[-1].get("pressionar") is False:
        for i in reversed(range(len(etapas) - 1)):
            if "pressionar" in etapas[i] and identidade(etapas[i]) == identidade(etapas[-1]):
                return etapas[:i]
    return etapas


