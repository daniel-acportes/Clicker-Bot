import base64
import json
import math
import os
import re
import shutil
import struct
import tempfile
import zipfile
import zlib
from contextlib import suppress
from copy import deepcopy
from datetime import date, timedelta
from itertools import count
from operator import contains, eq, ge, gt, le, lt, ne
from pathlib import Path
from random import randint, randrange
from secrets import token_hex
from threading import Event, RLock, Thread
from types import SimpleNamespace
from urllib.request import urlopen

from clicker_bot import VERSAO, agendamentos, atualizacao, historico
from clicker_bot.dispositivo import SemOcr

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
AVISO_FINAL = timedelta(seconds=30)  # o segundo aviso, e quanto um atrasado espera depois de avisar
TOLERANCIA = timedelta(seconds=5)  # atraso do próprio relógio de 1 s: não é atraso
MANTER = ...  # "não mexer na partição", diferente de None ("nenhuma")
MAX_PARTICAO = 40
CLIQUES = ("left", "right", "middle")  # os botões que a ação de clique aceita
VERSAO_DO_FLUXO = 2  # o `versao` do arquivo do fluxo; sem ele, é o formato antigo (uma lista de gravações)
COM_CONDICOES = ("decisao", "repetir_ate")  # os blocos que decidem por condições
ESTRUTURAS = (*COM_CONDICOES, "repetir", "fluxo")  # os blocos que decidem, repetem ou entram em outro fluxo: com eles o fluxo não grava ponto de parada
FILAS = ("entao", "senao", "blocos")  # onde um bloco guarda as filas de dentro: os ramos da decisão e o corpo do laço
PRINTS = ("Clicker-Bot", "Prints")  # em Documentos: o app nunca apaga essa pasta
TECLAS_ESTENDIDAS = {*range(0x21, 0x29), 0x2D, 0x2E}  # PgUp a Seta baixo, Insert e Delete: o Windows só as distingue do teclado numérico com o bit de estendida
VK_PACKET = 0xE7  # o `vk` de uma etapa que o dispositivo digita como Unicode, com o caractere em `scan`
MODIFICADOR_DA_TECLA = {"ctrl": 0xA2, "alt": 0xA4, "shift": 0xA0}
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
        and recusa_dos_usos(blocos, variaveis) is None
    ):
        raise ValueError(f"fluxo inválido: {nome}")
    return {"versao": VERSAO_DO_FLUXO, "repeticao": repeticao, "blocos": blocos} | com_tempo(tempo) | ({"resolucao": resolucao} if resolucao else {}) | com_variaveis(variaveis)


def numero_entre(n, minimo, maximo):
    return type(n) in (int, float) and minimo <= n <= maximo


def coordenada(n):
    return type(n) is int and abs(n) <= 100_000


LIMITE_DE_VARIAVEL = 1_000_000_000
NOME_DE_VARIAVEL = re.compile(r"[^\W\d_]\w*")
USO_DE_VARIAVEL = re.compile(r"\{([^\W\d_]\w*)\}")  # `{nome}` num texto
NOME_DE_PRINT = re.compile(r'[^<>:"/\\|?*\x00-\x1f]{0,99}[^<>:"/\\|?*\x00-\x1f. ]')  # sem o que o Windows não aceita num arquivo, nem ponto ou espaço no fim
PROIBIDO_EM_ARQUIVO = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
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


# tipo da variável -> (confere um valor desse tipo, como ele sai no texto, o que o painel diz de um valor ruim, valor salvo -> valor de trabalho).
# Um tipo novo entra aqui.
TIPOS_DE_VARIAVEL = {
    "int": (lambda n: type(n) is int and abs(n) <= LIMITE_DE_VARIAVEL, str, "números inteiros, de até 1 bilhão", lambda n: n),
    "double": (
        lambda n: type(n) in (int, float) and abs(n) <= LIMITE_DE_VARIAVEL and round(n, 2) == n,
        lambda n: f"{n:.2f}".replace(".", ","),
        "números com até 2 casas decimais, de até 1 bilhão",
        lambda n: n,
    ),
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


def motivo_do_array(v, outras):
    """Por que o array `v` (lista ou junção) ou a variável que percorre um array não serve, olhando as `outras` variáveis (dicts) do fluxo, ou None."""
    nome, tipo, regra = v["nome"], v["tipo"], v["regra"]
    por_nome = {o["nome"].casefold(): o for o in outras if isinstance(o, dict) and type(o.get("nome")) is str}
    if regra == "lista":
        itens = v["itens"]
        if type(itens) is not list or not 1 <= len(itens) <= LIMITE_DE_ITENS:
            return f"{nome}: o array tem de 1 a {LIMITE_DE_ITENS} itens."
        if not all(TIPOS_DE_VARIAVEL[tipo][0](x) for x in itens):
            return f"{nome}: use {TIPOS_DE_VARIAVEL[tipo][2]}."
        return
    nomes = v["arrays"] if regra == "juncao" else [v["array"]]
    if regra == "juncao" and (type(nomes) is not list or len(nomes) < 2):
        return f"{nome}: junte dois ou mais arrays."
    if regra == "percorrer" and v["ordem"] not in ORDENS:
        return "A variável não está no formato esperado."
    pilha, vistos = [x for x in nomes if type(x) is str] if regra == "juncao" else [], set()
    while pilha:  # juntar um array a si mesmo, direta ou indiretamente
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


def itens_do_array(v, por_nome):
    """Os itens do array `v` em ordem, com as junções abertas (as validadas não têm ciclo)."""
    return v["itens"] if v["regra"] == "lista" else [i for a in v["arrays"] for i in itens_do_array(por_nome[a.casefold()], por_nome)]


def motivo_da_variavel(v, outras=()):
    """Por que a variável não serve (`outras`: as outras do fluxo, só os nomes ou os dicts inteiros; arrays e quem os percorre precisam dos dicts), ou None."""
    if not isinstance(v, dict) or v.get("tipo") not in TIPOS_DE_VARIAVEL or v.get("regra") not in REGRAS_DE_VARIAVEL:
        return "A variável não está no formato esperado."
    unidade = {"unidade"} if v["tipo"] == "time" and v["regra"] in ("progressivo", "regressivo") else set()
    if v.keys() != {"nome", "tipo", "regra"} | REGRAS_DE_VARIAVEL[v["regra"]] | unidade | v.keys() & {"editavel"}:
        return "A variável não está no formato esperado."
    nome = v["nome"]
    if type(nome) is not str or len(nome) > 40 or not NOME_DE_VARIAVEL.fullmatch(nome):
        return "O nome da variável começa com uma letra e só tem letras, números e _, até 40 caracteres."
    if "editavel" in v and (v["editavel"] is not True or v["regra"] in ("juncao", "percorrer")):
        return f"{nome}: só a variável fixa, progressiva, regressiva, aleatória ou lista pode ser editável por outro fluxo."
    if nome.casefold() in {str(o["nome"] if isinstance(o, dict) and "nome" in o else o).casefold() for o in outras}:
        return f"Já existe uma variável chamada {nome}."
    tipo = v["tipo"]
    if v["regra"] in ARRAYS + ("percorrer",):
        return motivo_do_array(v, outras)
    valido, _, dizer, ler = TIPOS_DE_VARIAVEL[tipo]
    if tipo == "string" and v["regra"] != "fixo":
        return f"{nome}: a variável String só tem a regra fixa."
    palavra = AGORA.get(tipo, ("",))[0]
    valores = {k: x for k, x in v.items() if k in CAMPOS_DE_VALOR and not (k == "limite" and x is None)}
    if not all(valido(x) or x == palavra and k in ("valor", "inicial") for k, x in valores.items()):
        return f"{nome}: use {dizer}."
    if "unidade" in v and v["unidade"] not in UNIDADES:
        return f"{nome}: a unidade do passo é segundos, minutos ou horas."
    passo = v.get("passo", 1)
    if tipo in ("date", "time") and (type(passo) is not int or passo > LIMITE_DE_VARIAVEL) or tipo in ("int", "double") and not valido(passo):
        return f"{nome}: o passo precisa ser um número {'inteiro ' if tipo in ('date', 'time') else ''}maior que zero, de até 1 bilhão."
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


VALOR_FIXO_DA_VARIAVEL = {"nome", "tipo", "regra", "editavel"}  # o que um valor próprio nunca muda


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
        return b | {f: [um(x) for x in b[f]] for f in FILAS if f in b}

    return [um(b) for b in blocos], perdeu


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
                return f"{nome}: Repetir vai de 1 a 999 vezes."
        elif campos.keys() != laco["limite"].keys() or not limite_valido(campos):
            tipo = next(iter(laco["limite"]))
            return f"{nome}: o limite vai de 1 a {LIMITES_DO_LACO[tipo]} {tipo}."


def com_lacos_proprios(blocos, lacos):
    """A fila do fluxo de dentro com o número dos laços editáveis trocado pelos valores próprios do bloco (só desta fila, não dos fluxos de dentro dela)."""
    por_nome = {n.casefold(): c for n, c in lacos.items()}

    def um(b):
        b = b | {f: [um(x) for x in b[f]] for f in FILAS if f in b}
        proprio = por_nome.get(b["editavel"].casefold()) if b["tipo"] in LACOS and "editavel" in b else None
        return b if not proprio else b | (proprio if b["tipo"] == "repetir" else {"limite": proprio})

    return [um(b) for b in blocos]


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
        b = b | {f: [um(x) for x in b[f]] for f in FILAS if f in b}
        return b | {"condicoes": [condicao(c) for c in b["condicoes"]]} if b["tipo"] in COM_CONDICOES else b

    return [um(b) for b in blocos]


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


def sortear(v):
    """Um valor ao acaso entre o mínimo e o máximo (incluídos); o double, com 2 casas."""
    escala = 100 if v["tipo"] == "double" else 1
    n = randint(round(v["minimo"] * escala), round(v["maximo"] * escala))
    return n / escala if escala > 1 else n


def com_valores_de_trabalho(v, agora):
    """A variável pronta para executar: valores no formato de trabalho de cada tipo ("hoje" e "agora" lidos de `agora`) e o passo da hora em segundos."""
    ler = TIPOS_DE_VARIAVEL[v["tipo"]][3]
    palavra, formato = AGORA.get(v["tipo"], (None, None))
    pronta = v | {k: ler(agora.strftime(formato) if v[k] == palavra else v[k]) for k in CAMPOS_DE_VALOR if v.get(k) is not None}
    return pronta | {"passo": pronta["passo"] * UNIDADES[pronta.pop("unidade")]} if "unidade" in pronta else pronta


def valor_inicial(v):
    if v["regra"] == "percorrer":  # `indice`: a posição no array, guardada na cópia de trabalho da execução
        v["indice"] = {"progressivo": 0, "regressivo": len(v["itens"]) - 1, "aleatorio": randrange(len(v["itens"]))}[v["ordem"]]
        return v["itens"][v["indice"]]
    return sortear(v) if v["regra"] == "aleatorio" else v["valor"] if v["regra"] == "fixo" else v["inicial"]


def proximo_valor(v, atual):
    """O valor que o "Próximo valor" dá à variável `v` que vale `atual`: passou do limite, volta ao inicial."""
    if v["regra"] == "percorrer":
        n = len(v["itens"])
        v["indice"] = randrange(n) if v["ordem"] == "aleatorio" else (v["indice"] + (1 if v["ordem"] == "progressivo" else -1)) % n
        return v["itens"][v["indice"]]
    if v["regra"] == "fixo":
        return atual
    if v["regra"] == "aleatorio":
        return sortear(v)
    sobe = v["regra"] == "progressivo"
    novo = round(atual + v["passo"] if sobe else atual - v["passo"], 2)  # doubles têm 2 casas: arredondar tira o erro do ponto flutuante
    passou = v["limite"] is not None and (novo > v["limite"] if sobe else novo < v["limite"])
    passou = passou or v["tipo"] == "date" and not PRIMEIRO_DIA <= novo <= ULTIMO_DIA  # o dd/mm/aa só diz o ano de 2000 a 2099
    return v["inicial"] if passou else novo % 86400 if v["tipo"] == "time" else novo  # a hora dá a volta no dia


def usos_de_variaveis(blocos, caminho=()):
    """Cada uso de variável nos blocos, em qualquer profundidade: (caminho do bloco, bloco, nome, o que usa)."""
    for i, b in enumerate(blocos):
        aqui = [*caminho, i]
        if b["tipo"] == "texto":
            yield from ((aqui, b, nome, "Digitar texto") for nome in USO_DE_VARIAVEL.findall(b["texto"]))
        elif b["tipo"] == "print":
            yield from ((aqui, b, nome, "Nome do print") for nome in USO_DE_VARIAVEL.findall(b.get("nome", "")))
        elif b["tipo"] == "proximo":
            yield aqui, b, b["variavel"], "Próximo valor"
        for c in b.get("condicoes", ()):
            if c["tipo"] == "variavel":
                rotulo = "Condição da decisão" if b["tipo"] == "decisao" else 'Condição do "Repetir até"'
                yield from ((aqui, b, nome, rotulo) for nome in (c["variavel"], c.get("outra")) if nome)
        for f in FILAS:
            yield from usos_de_variaveis(b.get(f, ()), [*aqui, f])


def motivo_da_comparacao(c, por_nome):
    """Por que a condição de variável compara coisas que não se comparam (tipo do valor, da outra variável ou operador), ou None."""
    v, outra = por_nome.get(c["variavel"].casefold()), por_nome.get(str(c.get("outra")).casefold())
    if v is None or "outra" in c and outra is None:
        return  # variável que não existe é dita à parte
    tipo, grupo = v["tipo"], lambda t: "numero" if t in ("int", "double") else t  # noqa: E731
    if "outra" in c:
        igual = grupo(outra["tipo"]) == grupo(tipo)
    else:
        igual = numero_entre(c["valor"], -LIMITE_DE_VARIAVEL, LIMITE_DE_VARIAVEL) if grupo(tipo) == "numero" else TIPOS_DE_VARIAVEL[tipo][0](c["valor"])
    if not igual:
        return f"{v['nome']}: compare com um valor ou uma variável do mesmo tipo ({tipo}); {TIPOS_DE_VARIAVEL[tipo][2]}."
    if c["operador"] not in OPERADORES_DA_STRING if tipo == "string" else c["operador"] == "contém":
        return f"{v['nome']}: o operador {c['operador']} não serve para {tipo}."


def recusa_dos_usos(blocos, variaveis):
    """Os usos de variável que não batem com as `variaveis` do fluxo: {"motivo", "caminho"} do primeiro, ou None."""
    por_nome = {v["nome"].casefold(): v for v in variaveis}
    for caminho, b, nome, _ in usos_de_variaveis(blocos):
        if nome.casefold() not in por_nome:
            return {"motivo": f"A variável {nome} não existe. Crie-a no painel de variáveis.", "caminho": caminho}
        if por_nome[nome.casefold()]["regra"] in ARRAYS:
            return {"motivo": f"A variável {nome} é um array: ele não muda nem tem próximo valor. Só outra variável do mesmo tipo pode percorrê-lo.", "caminho": caminho}
        if b["tipo"] == "proximo" and por_nome[nome.casefold()]["regra"] == "fixo":
            return {"motivo": f"A variável {nome} é fixa: ela não tem próximo valor.", "caminho": caminho}
        for c in b.get("condicoes", ()):
            if c["tipo"] == "variavel" and (motivo := motivo_da_comparacao(c, por_nome)):
                return {"motivo": motivo, "caminho": caminho}


def onde_na_fila(caminho):
    return " › ".join({"entao": "ENTÃO", "senao": "SENÃO", "blocos": "dentro"}.get(p, str(p + 1) if type(p) is int else p) for p in caminho)


def trocar_variavel(blocos, nome, novo):
    """A fila com a variável `nome` chamada `novo`, em qualquer profundidade: nos textos, no nome dos prints, nos "Próximo valor" e nas condições."""
    mesmo = lambda outro: type(outro) is str and outro.casefold() == nome.casefold()  # noqa: E731
    troca = lambda texto: USO_DE_VARIAVEL.sub(lambda m: f"{{{novo}}}" if mesmo(m[1]) else m[0], texto)  # noqa: E731

    def um(b):
        if b["tipo"] == "texto":
            b = b | {"texto": troca(b["texto"])}
        elif b["tipo"] == "print" and "nome" in b:
            b = b | {"nome": troca(b["nome"])}
        elif b["tipo"] == "proximo" and mesmo(b["variavel"]):
            b = b | {"variavel": novo}
        if "condicoes" in b:
            b = b | {"condicoes": [c | {k: novo for k in ("variavel", "outra") if mesmo(c.get(k))} if c["tipo"] == "variavel" else c for c in b["condicoes"]]}
        return b | {f: trocar_variavel(b[f], nome, novo) for f in FILAS if f in b}

    return [um(b) for b in blocos]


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
TOLERANCIA_DA_IMAGEM = 10  # quanto cada canal de um pixel pode diferir da referência e ainda valer como igual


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


def texto_valido(r):
    """Os campos de uma condição de texto: o texto procurado e onde ler (a tela inteira ou uma área marcada)."""
    na_area = r.get("onde") == "area"
    return (
        r.keys() == {"texto", "onde"} | ({"x", "y", "largura", "altura"} if na_area else set())
        and r["onde"] in ("tela", "area")
        and type(r["texto"]) is str and 0 < len(r["texto"].strip()) and len(r["texto"]) <= 200
        and (not na_area or coordenada(r["x"]) and coordenada(r["y"]) and coordenada(r["largura"]) and r["largura"] > 0 and coordenada(r["altura"]) and r["altura"] > 0)
    )


def sem_espacos_extras(texto):
    return " ".join(texto.split()).casefold()


def achar_texto(linhas, texto):
    """O centro do retângulo que junta as palavras da primeira ocorrência de `texto` nas linhas do OCR (em ordem de leitura), numa linha só e
    sem diferenciar maiúsculas nem espaços extras; None se não achar. Cada linha é uma lista de palavras (texto, x, y, largura, altura)."""
    procurado = sem_espacos_extras(texto)
    for linha in linhas:
        palavras = [(t, p[1:]) for p in linha if (t := sem_espacos_extras(p[0]))]  # uma palavra só de espaços sobraria como espaço duplo
        inicio = " ".join(t for t, _ in palavras).find(procurado)
        if inicio < 0:
            continue
        caixas, pos = [], 0
        for t, caixa in palavras:
            if pos < inicio + len(procurado) and pos + len(t) > inicio:
                caixas.append(caixa)
            pos += len(t) + 1
        x0, y0 = min(c[0] for c in caixas), min(c[1] for c in caixas)
        x1, y1 = max(c[0] + c[2] for c in caixas), max(c[1] + c[3] for c in caixas)
        return (x0 + x1) // 2, (y0 + y1) // 2
    return None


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
ESPERA_DO_LACO = 0.5  # segundos entre os testes de um "Repetir até" de corpo vazio
PAUSA_PADRAO = 1  # segundos que um fluxo espera ao fim de cada bloco, até o usuário escolher outro tempo
PAUSA_MAXIMA = 60
ESPERA_DO_EDITOR = 0.3  # segundos para a janela do editor sumir antes de "Testar agora" ler a tela


class LimiteDoLaco(Exception):
    """Um "Repetir até" chegou ao limite sem as condições darem verdadeiro."""


class ErroNoFluxo(RuntimeError):
    """Um erro que já diz em qual fluxo de dentro aconteceu."""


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


def vezes_validas(vezes):
    return type(vezes) is int and 1 <= vezes <= 999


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
    return [
        b | {"velocidade": round(b["velocidade"], 1)} if b["tipo"] == "gravacao" else b | {f: arredondar(b[f]) for f in FILAS if f in b}
        for b in blocos
    ]


def blocos_de(blocos, *tipos):
    """Os blocos de um dos `tipos` da fila, em qualquer profundidade, na ordem do fluxo."""
    for bloco in blocos:
        if bloco["tipo"] in tipos:
            yield bloco
        for fila in FILAS:
            yield from blocos_de(bloco.get(fila, ()), *tipos)


def gravacoes_de(blocos):
    return blocos_de(blocos, "gravacao")


def marcada_na_tela(condicao):
    """A condição (ou o "Clicar em") olha um lugar marcado na tela: o ponto da cor, a área da imagem ou a do texto."""
    return (condicao["tipo"] == "imagem" or condicao["tipo"] == "cor" and condicao["onde"] == "ponto" or condicao["tipo"] in ("texto", "clicar_em") and condicao.get("onde") == "area"
            or condicao["tipo"] == "clicar_em" and condicao["modo"] == "imagem")


def com_ponto_de(blocos):
    """Os cliques e as condições marcadas na tela (cor de ponto, imagem) da fila, em qualquer profundidade: tudo o que só vale na resolução em que foi marcado."""
    yield from blocos_de(blocos, "clique")
    yield from filter(marcada_na_tela, blocos_de(blocos, "clicar_em"))
    for d in blocos_de(blocos, *COM_CONDICOES):
        yield from filter(marcada_na_tela, d["condicoes"])


def recusa_dos_temporarios(blocos, caminho=(), tirados=None):
    """A condição que compara com um print temporário que nenhuma ação do mesmo fluxo tira: {"motivo", "caminho"} da primeira, ou None."""
    tirados = {b["temporario"] for b in blocos_de(blocos, "print") if "temporario" in b} if tirados is None else tirados
    for i, b in enumerate(blocos):
        aqui = [*caminho, i]
        for c in b.get("condicoes", ()):
            if c["tipo"] == "imagem" and c.get("temporario", "") not in tirados | {""}:
                return {"motivo": f'Nenhuma ação "Print temporário" do fluxo tira o print temporário {c["temporario"]}.', "caminho": aqui}
        for f in FILAS:
            if recusa := recusa_dos_temporarios(b.get(f, ()), [*aqui, f], tirados):
                return recusa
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
    return [
        b | {"nome": novo} if é(b) else b | {f: trocar_gravacao(b[f], nome, novo, tipo) for f in FILAS if f in b}
        for b in blocos
        if novo or not é(b)
    ]


def com_dados(blocos, lidas, resolucao=None, imagens=None):
    """A fila pronta para executar: cada bloco de gravação leva em "dados" a gravação lida, e cada clique e cada condição marcada na tela, em "resolucao", a do fluxo;
    a condição de imagem leva também em "arquivo" o caminho da referência, na pasta `imagens` do fluxo."""
    def ponto(c):
        if not marcada_na_tela(c):
            return c
        return c | {"resolucao": resolucao} | ({"arquivo": str(imagens / c["referencia"])} if "referencia" in c else {})

    return [
        b | {"dados": lidas[b["nome"]]} if b["tipo"] == "gravacao"
        else b | {"resolucao": resolucao} if b["tipo"] == "clique" or b["tipo"] == "print" and "temporario" in b and resolucao
        else ponto(b) if b["tipo"] == "clicar_em"
        else b | {f: com_dados(b[f], lidas, resolucao, imagens) for f in FILAS if f in b} | ({"condicoes": [ponto(c) for c in b["condicoes"]]} if b["tipo"] in COM_CONDICOES else {})
        for b in blocos
    ]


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


class App:
    """Tudo que a interface pode pedir. O pywebview expõe os métodos públicos à página.

    `notificar(evento, dados)` não pode bloquear; se devolver um Future, a execução espera por ele. Eventos: "inicio", "ponto" ({"nome", "gravacao", "total"}, mais "blocos": True se algum bloco não é uma gravação: o fluxo tem ponto de parada e espera a escolha), "fim" ({"nomear"}, {"substituir": nome} ou {"aviso"}), "aviso" e
    "atualizacao" ({"versao"}, {"progresso"} ou {"erro"}), "tema" (o tema salvo) e "fluxos" (a lista de fluxos mudou). Uma execução agendada termina com "fim" ({"agendado": True}, e
    {"aviso"} se deu errado); um agendamento cancelado vira "notificacao" ({"texto"}), e os avisos antes de rodar também, com {"agendamento": id, "ocorrencia": ISO}; o Windows sempre as mostra. `instalar(arquivo)` fecha o app e instala a versão nova, ou devolve False. `editor(acao)` cria ("abrir"), traz para a frente ("trazer"), esconde ("esconder", para marcar na tela) ou fecha ("fechar") a janela do editor de fluxos; "mostrar" a traz de volta. `marcador(acao)` abre ("abrir") ou fecha ("fechar") a janela de marcar na tela. `janela(acao)` esconde ("esconder") ou mostra ("mostrar") a janela principal, quando o ajuste rápido marca na tela. `arquivo(modo, sugestao)` pergunta ao usuário um caminho ("salvar" ou "abrir", com o nome sugerido) e devolve None se ele cancelou.
    """

    def __init__(self, dispositivo, pasta, notificar, instalar=None, abrir_url=urlopen, arquivo=None, editor=None, marcador=None, documentos=None, janela=None):
        self._documentos = documentos  # None: a pasta Documentos do usuário, pedida ao dispositivo na hora de guardar um print
        self._escolhidas = None  # a combinação que o usuário apertou no editor e a página ainda não buscou
        self._instalar, self._abrir_url, self._escolher_arquivo = instalar, abrir_url, arquivo
        self._editor = editor or (lambda acao: None)
        self._marcador = marcador or (lambda acao: None)
        self._janela = janela or (lambda acao: None)  # a principal: "esconder" e "mostrar", para marcar na tela pelo ajuste rápido
        self._marcando = None  # {"imagem", "area", "resolucao", "trocou"} enquanto a janela de marcar está aberta
        self._marcado = None  # o que o usuário marcou e o editor ainda não buscou
        self._editando = None  # {"original": nome do fluxo ou None} enquanto o editor está aberto
        self._ajustando = None  # o fluxo que o ajuste rápido está salvando: as imagens que ele já tem contam como existentes
        self._versao_nova, self._baixando, self._fechando = None, False, False
        self._dispositivo = dispositivo
        self._gravacoes = pasta / "gravacoes"
        self._fluxos = pasta / "fluxos"
        self._temporarios = pasta / "prints_temporarios"  # os prints temporários da execução em curso
        shutil.rmtree(self._temporarios, ignore_errors=True)  # sobra de uma execução que o app não terminou
        self._prints, self._numeros = {}, count()  # nome -> arquivo, só do fluxo que está executando
        self._rascunho = pasta / "editor_imagens"  # as referências tiradas no editor que o fluxo ainda não salvou
        shutil.rmtree(self._rascunho, ignore_errors=True)  # sobra de um app que fechou com o editor aberto
        self._pontos = pasta / "pontos_de_parada"  # um arquivo por fluxo, longe de fluxos/ para não ser listado como fluxo
        self._config = pasta / "config.json"
        self._organizacao = pasta / "organizacao.json"  # ícones e partições, à parte das gravações e dos fluxos
        self._notificar = notificar
        self._trava = RLock()
        self._importacao = None  # o pacote lido que espera o "sim" para substituir o que já existe
        self._selecao = None  # ("gravacao" | "fluxo", nome): o app tem uma só seleção
        self._etapas = None  # lista enquanto grava
        self._sem_nome = None  # gravação terminada que ainda não foi salva
        self._destino = None  # nome da gravação que a em curso ou pendente vai substituir (Regravar)
        self._execucao = None  # thread enquanto executa
        self._arquivo_agendamentos = pasta / "agendamentos.json"
        self._motivos = {}  # id do agendamento -> o que impediu a ocorrência que espera para rodar
        self._esperas = {}  # id -> (ocorrência, desde quando) de um atrasado que avisou e espera 30 s para começar
        self._avisados = set()  # (id, ocorrência, "antes" | "final"): cada aviso sai uma vez por ocorrência
        self._aviso_inicial = None
        try:
            self._agendamentos = agendamentos.ler(self._arquivo_agendamentos)
        except FileNotFoundError:
            self._agendamentos = []
        except ERROS_DE_LEITURA:  # a cópia fica: a próxima escrita troca o arquivo
            self._agendamentos = []
            with suppress(OSError):
                shutil.copy2(self._arquivo_agendamentos, self._arquivo_agendamentos.with_name("agendamentos.json.danificado"))
            self._aviso_inicial = "Os agendamentos estavam danificados e foram ignorados. Uma cópia do arquivo foi guardada."
        self._nomes_de_icones = [n for n in ler_arquivo_do_app(ARQUIVO_ICONES, list) if isinstance(n, str)]
        self._termos = {k: v for k, v in ler_arquivo_do_app(ARQUIVO_TERMOS, dict).items() if isinstance(v, str)}
        self._icones = {*self._nomes_de_icones, *ICONES_PADRAO.values()}
        config = ler_config(self._config)
        self._tema = tema_salvo(config.get("tema"))
        self._fotos = config.get("fotos") if type(config.get("fotos")) is bool else True
        self._pausa = config["pausa"] if numero_entre(config.get("pausa"), 0, PAUSA_MAXIMA) else PAUSA_PADRAO
        gravar_em = config.get("gravar_em")
        self._gravar_em = gravar_em if resolucao_valida(gravar_em) else None  # None: "Resolução atual"
        self._trocou_ao_gravar = False
        self._historico = historico.Historico(pasta, escrever_json)
        self._registro = None  # o da última execução
        salvos = config.get("atalhos")
        self._atalhos = ATALHOS  # nunca alterado: cada troca cria outro dicionário
        if (
            isinstance(salvos, dict)
            and atalho_valido(salvos.get("gravar"))
            and atalho_valido(salvos.get("executar"))
            and not mesmo_atalho(salvos["gravar"], salvos["executar"])
        ):
            dois = [salvos["gravar"], salvos["executar"]]
            avancar = salvos.get("avancar")  # a v1 não o tinha
            if not (atalho_valido(avancar) and not any(mesmo_atalho(avancar, a) for a in dois)):
                avancar = next(o for o in OPCOES_DO_AVANCAR if not any(mesmo_atalho(o, a) for a in dois))
            self._atalhos = {"gravar": dois[0], "executar": dois[1], "avancar": avancar}
        dispositivo.definir_atalhos(self._atalhos, self._ao_atalho)

    def icones(self):
        """Todos os ícones da fonte e, dos mais comuns, os termos em português para a busca."""
        return {"nomes": self._nomes_de_icones, "termos": self._termos}

    def _lido(self, tipo):
        """({nome em minúsculas: {"icone", "particao"}}, [partições]) do organizacao.json. O que estiver fora do formato
        vale como ausente; uma partição que não está na lista vale como nenhuma, nunca esconde o item."""
        grupo = ler_config(self._organizacao).get(tipo)
        grupo = grupo if isinstance(grupo, dict) else {}
        particoes = particoes_validas(grupo.get("particoes"))
        existentes = {p.casefold(): p for p in particoes}
        itens = grupo.get("itens")
        lidos = {}
        for nome, entrada in itens.items() if isinstance(itens, dict) else ():
            if not isinstance(entrada, dict):
                continue
            icone, particao, posicao = entrada.get("icone"), entrada.get("particao"), entrada.get("posicao")
            lidos[nome.casefold()] = {
                "posicao": posicao if type(posicao) is int and posicao >= 0 else None,
                "icone": icone if isinstance(icone, str) and icone in self._icones else ICONES_PADRAO[tipo],
                "particao": existentes.get(particao.casefold()) if isinstance(particao, str) else None,
            }
        return lidos, particoes

    def _motivo_do_icone(self, icone):
        if icone is not None and not (isinstance(icone, str) and icone in self._icones):
            return "Esse ícone não existe."

    def _ler_organizacao(self):
        """O organizacao.json, para ser reescrito. Um OSError recusa a escrita: trocar um arquivo que não deu para ler o perderia."""
        try:
            texto = self._organizacao.read_bytes()
        except FileNotFoundError:
            return {}
        with suppress(ValueError):
            if isinstance(dados := json.loads(texto), dict):
                return dados
        self._organizacao.with_name("organizacao.json.danificado").write_bytes(texto)
        return {}

    def _organizar(self, tipo, mudar):
        """Aplica `mudar(itens, particoes)` aos itens e às partições de `tipo` no organizacao.json e grava, deixando o resto
        como está. Devolve o conteúdo de antes se gravou (para `_desfazer`), ou None; OSError se não conseguiu gravar."""
        antes = self._ler_organizacao()
        grupo = antes.get(tipo)
        grupo = grupo if isinstance(grupo, dict) else {}
        itens = grupo.get("itens")
        itens = itens if isinstance(itens, dict) else {}
        particoes = particoes_validas(grupo.get("particoes"))
        novos, novas = deepcopy(itens), list(particoes)
        mudar(novos, novas)
        if novos != itens or novas != particoes:
            novo = grupo | {"itens": novos} | ({"particoes": novas} if novas != particoes else {})
            escrever_json(self._organizacao, antes | {tipo: novo})
            return antes

    def _desfazer(self, antes):
        if antes is not None:
            with suppress(OSError):
                escrever_json(self._organizacao, antes)

    def listar(self):
        dados_de, particoes = self._lido("gravacao")
        gravacoes, danificadas = [], []
        for arquivo in sorted(self._gravacoes.glob("*.json"), key=lambda a: a.stem.casefold()):
            try:
                dados = ler(arquivo)
            except ERROS_DE_LEITURA:
                danificadas.append(arquivo.stem)
            else:
                gravacoes.append(
                    {
                        "nome": arquivo.stem,
                        "duracao": dados["duracao"],
                        "etapas": sum(e["tipo"] != "movimento" for e in dados["etapas"]),
                    }
                    | dados_de.get(arquivo.stem.casefold(), SEM_DADOS["gravacao"])
                )
        return {
            "gravacoes": na_ordem(gravacoes),
            "danificadas": danificadas,
            "selecionada": self._selecionado("gravacao"),
            "particoes": particoes,
        }

    def listar_fluxos(self):
        dados_de, particoes = self._lido("fluxo")
        fluxos, danificados = [], []
        for arquivo in sorted(self._fluxos.glob("*.json"), key=lambda a: a.stem.casefold()):
            try:
                fluxos.append(
                    {"nome": arquivo.stem}
                    | dados_de.get(arquivo.stem.casefold(), SEM_DADOS["fluxo"])
                    | (fluxo := ler_fluxo(arquivo))
                    | {"gravacoes": [{k: g[k] for k in ("nome", "velocidade", "ciclos")} for g in gravacoes_de(fluxo["blocos"])], "fluxos": usos_de_fluxos(fluxo["blocos"])}
                    | {"ajustavel": any(v.get("editavel") for v in fluxo.get("variaveis", [])) or bool(lacos_editaveis(fluxo["blocos"]) or condicoes_editaveis(fluxo["blocos"]))}
                )
            except ERROS_DE_LEITURA:
                danificados.append(arquivo.stem)
        return {"fluxos": na_ordem(fluxos), "danificados": danificados, "selecionado": self._selecionado("fluxo"), "particoes": particoes}

    def _selecionado(self, tipo):
        """Nome do item selecionado se for desse tipo; uma gravação e um fluxo podem ter o mesmo nome."""
        return self._selecao[1] if self._selecao and self._selecao[0] == tipo else None

    def selecionar(self, nome):
        with self._trava:  # não muda enquanto executar() lê o que está selecionado
            self._selecao = ("gravacao", nome)

    def selecionar_fluxo(self, nome):
        with self._trava:
            self._selecao = ("fluxo", nome)

    def atalhos(self):
        return self._atalhos

    def historico(self):
        """As execuções da mais recente para a mais antiga: {id, tipo, nome, inicio, duracao, agendado, resultado, motivo, fotos}."""
        return self._historico.listar()

    def fotos_da_execucao(self, id):
        """As fotos da execução por tempo: {arquivo, tempo, area, cliques: [[x, y], ...]}."""
        return self._historico.fotos(id)

    def linhas_da_execucao(self, id):
        """As linhas da execução, na ordem: {tempo, texto, resultado, ramo} (decisões: ramo "entao" ou "senao"; saídas e limites de laço: resultado e ramo None)."""
        return self._historico.linhas(id)

    def foto(self, id, arquivo):
        """A foto como "data:image/jpeg;base64,...", ou None."""
        return self._historico.foto(id, arquivo)

    def fotos_ligadas(self):
        return self._fotos

    def ligar_fotos(self, ligadas):
        """Vale a partir da próxima execução. Devolve o motivo, se for recusado."""
        if type(ligadas) is not bool:
            return "Escolha ligar ou desligar as fotos."
        with self._trava:
            try:
                escrever_json(self._config, ler_config(self._config) | {"fotos": ligadas})
            except OSError:
                return "Não foi possível salvar a escolha das fotos."
            self._fotos = ligadas

    def pausa(self):
        """Os segundos que um fluxo espera ao fim de cada bloco."""
        return self._pausa

    def salvar_pausa(self, segundos):
        """Vale a partir do próximo bloco. Devolve o motivo, se for recusada."""
        if type(segundos) is bool or not numero_entre(segundos, 0, PAUSA_MAXIMA):
            return f"A pausa vai de 0 a {PAUSA_MAXIMA} segundos."
        segundos = round(segundos, 1)
        with self._trava:
            try:
                escrever_json(self._config, ler_config(self._config) | {"pausa": segundos})
            except OSError:
                return "Não foi possível salvar a pausa."
            self._pausa = segundos

    def apagar_historico(self):
        """Devolve o motivo, se for recusado."""
        with self._trava:
            if self._execucao:
                return "Não dá para apagar o histórico durante uma execução."
            if not self._historico.apagar():
                return "Não foi possível apagar tudo. Algum arquivo do histórico pode estar em uso."

    def tema(self):
        return dict(self._tema)

    def salvar_tema(self, modo, cor):
        """Salva o modo ("escuro", "claro" ou "sistema") e a cor de destaque ("#rrggbb" ou None).
        Devolve o motivo, se forem recusados."""
        if motivo := motivo_do_tema(modo, cor):
            return motivo
        novo = {"modo": modo, "cor": cor and cor.lower()}
        with self._trava:
            try:
                escrever_json(self._config, ler_config(self._config) | {"tema": novo})
            except OSError:
                return "Não foi possível salvar o tema."
            self._tema = novo
        self._notificar("tema", dict(novo))

    def escolher_atalho(self, qual):
        """Espera o usuário apertar o novo atalho de `qual`; o resultado chega em "atalho".
        Devolve o motivo, se não dá para escolher agora."""
        with self._trava:
            if qual not in ATALHOS:
                return "Atalho desconhecido."
            if self._etapas is not None or self._execucao:
                return "Não dá para trocar um atalho durante uma gravação ou execução."
            self._dispositivo.escolher_atalho(lambda atalho: self._escolhido(qual, atalho))

    def escolher_teclas(self):
        """Espera o usuário apertar a combinação de uma ação do editor (qualquer tecla, nada é gravado no config); a página a
        busca com `teclas_escolhidas`. Devolve o motivo, se não dá para escolher agora."""
        with self._trava:
            if self._etapas is not None or self._execucao:
                return "Não dá para escolher teclas durante uma gravação ou execução."
            self._escolhidas = None
            self._dispositivo.escolher_atalho(lambda atalho: setattr(self, "_escolhidas", atalho))

    def teclas_escolhidas(self):
        """A combinação apertada desde `escolher_teclas` ou None, se ainda não veio; só entrega uma vez."""
        escolhidas, self._escolhidas = self._escolhidas, None
        return escolhidas

    def cancelar_escolha(self):
        self._escolhidas = None
        self._dispositivo.cancelar_escolha()

    def gravar(self):
        """Começa a gravar ou, se já estiver gravando, termina."""
        with self._trava:
            if self._etapas is not None:
                self._terminar_gravacao()
            elif self._execucao or self._marcando:
                return
            elif self._sem_nome:
                self._notificar("aviso", f"{self._pendencia()} antes de começar outra.")
            else:
                self._destino = None
                if motivo := self._comecar():
                    self._notificar("aviso", motivo)

    def _pendencia(self):
        return "Confirme ou descarte a regravação" if self._destino else "Dê um nome à gravação"

    def gravar_em(self):
        """A resolução escolhida para gravar (None: a atual) e os modos que se pode escolher. Com vários monitores, nenhum."""
        dispositivo = self._dispositivo
        if dispositivo.monitores() != 1:
            return {"escolha": None, "modos": []}
        modos = dispositivo.modos()
        return {"escolha": self._gravar_em if self._gravar_em in modos else None, "modos": modos}

    def salvar_gravar_em(self, resolucao):
        """Salva a resolução para gravar ([L, A], ou None para a atual). Devolve o motivo, se for recusada."""
        with self._trava:
            if resolucao is not None and resolucao not in self.gravar_em()["modos"]:
                return "Esse monitor não aceita essa resolução."
            try:
                escrever_json(self._config, ler_config(self._config) | {"gravar_em": resolucao})
            except OSError:
                return "Não foi possível salvar a resolução para gravar."
            self._gravar_em = resolucao

    def _comecar(self):
        """Troca a resolução, se escolhida, e começa a capturar. Devolve o motivo, se não começar."""
        escolhida = self.gravar_em()["escolha"]
        if escolhida and escolhida != self._dispositivo.resolucao():
            try:
                self._dispositivo.trocar_resolucao(*escolhida)
            except OSError:
                return f"Não foi possível trocar a tela para {escolhida[0]}×{escolhida[1]}. A gravação não começou."
            self._trocou_ao_gravar = True
        etapas = self._etapas = []
        self._inicio = self._dispositivo.agora()
        try:
            self._dispositivo.iniciar_captura(lambda etapa: etapas.append({"tempo": self._tempo()} | etapa))
        except Exception:
            self._etapas = None
            if self._trocou_ao_gravar:
                self._trocou_ao_gravar = False
                with suppress(Exception):
                    self._dispositivo.restaurar_resolucao()
            raise
        self._notificar("inicio")

    def regravar(self, nome):
        """Grava de novo a gravação `nome`; ao terminar, `substituir` grava por cima. Devolve o motivo, se não começar."""
        with self._trava:
            arquivo = self._arquivo(nome)
            if not arquivo or not arquivo.is_file():
                return "Essa gravação não existe mais."
            if self._etapas is not None or self._execucao or self._marcando:
                return "Não dá para regravar durante uma gravação, execução ou marcação na tela."
            if self._sem_nome:
                return f"{self._pendencia()} antes de regravar."
            self._destino = nome
            if motivo := self._comecar():
                self._destino = None
                return motivo

    def substituir(self):
        """Grava a regravação por cima da antiga, mantendo nome e ajustes. Devolve o motivo, se falhar."""
        with self._trava:
            if not (self._sem_nome and self._destino):
                return "Não há regravação para substituir."
            arquivo = self._arquivo(self._destino)
            try:
                ajustes = ler(arquivo)["ajustes"]
            except ERROS_DE_LEITURA:  # a nova não pode se perder por causa da antiga
                ajustes = {"velocidade": 1, "ciclos": None}
            try:
                escrever_json(arquivo, self._sem_nome | {"ajustes": ajustes})
            except OSError:
                return "Não foi possível substituir a gravação."
            self._sem_nome = None
            self._selecao = ("gravacao", self._destino)

    def executar(self, continuar=None):
        """Começa a executar a gravação ou o fluxo selecionado ou, se já estiver executando, para. Um fluxo com ponto de
        parada não começa sozinho: o evento "ponto" ({"nome", "gravacao", "total"}) pede a escolha, e a página chama de novo
        com `continuar` True (recomeça na gravação interrompida) ou False (do começo, apagando o ponto)."""
        with self._trava:
            if self._execucao:
                self._pedir_parada()
                return
            if self._etapas is not None or self._marcando:
                return
            aviso = f"{self._pendencia()} antes de executar." if self._sem_nome else None
            if not aviso and self._em_edicao(*self._selecao or ()):
                aviso = "Feche o editor antes de executar este fluxo."
            passos = repeticao = tempo = None
            if not aviso:
                passos, repeticao, tempo, variaveis, aviso = self._preparar(*self._selecao or (None, None))
            if aviso:
                self._notificar("aviso", aviso)
                return
            tipo, nome = self._selecao
            ponto, comeco = None, (0, 0)
            if tipo == "fluxo" and not variaveis and next(blocos_de(passos, *ESTRUTURAS), None) is None:  # com decisão, laço, outro fluxo ou variável, o fluxo sempre começa do começo
                ponto = self._pontos / f"{nome}.json"
                achado = self._ler_ponto(ponto, len(passos), repeticao)
                if achado and continuar is None:
                    self._notificar("ponto", {"nome": nome, "gravacao": achado[0] + 1, "total": len(passos)} | ({"blocos": True} if any(b["tipo"] != "gravacao" for b in passos) else {}))
                    return
                if continuar and achado:
                    comeco = achado
                elif continuar is False:
                    with suppress(OSError):
                        ponto.unlink()
            self._iniciar(passos, repeticao, tempo, tipo == "fluxo", nome, ponto=ponto, comeco=comeco, variaveis=variaveis)

    @staticmethod
    def _ler_ponto(arquivo, gravacoes, repeticao):
        """(bloco, repetição) de 0 do ponto de parada, ou None se não há, está danificado ou não cabe mais no fluxo.
        O ponto da v3.1 guardava a gravação em "gravacao": naquela fila, é o mesmo número."""
        try:
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            i, n = dados["bloco"] if "bloco" in dados else dados["gravacao"], dados["repeticao"]
        except ERROS_DE_LEITURA:
            return None
        if type(i) is type(n) is int and 0 <= i < gravacoes and 0 <= n and (repeticao is None or n < repeticao):
            return i, n

    def _apagar_ponto(self, nome):
        with suppress(OSError):
            (self._pontos / f"{nome}.json").unlink()

    def _iniciar(self, passos, repeticao, tempo, em_fluxo, nome, agendado=None, ponto=None, comeco=(0, 0), variaveis=()):
        """Começa a executar o que `_preparar` devolveu. `agendado`: o texto que identifica o agendamento, se for um.
        `ponto`: o arquivo do ponto de parada, só quando um fluxo é executado à mão; `comeco`: (gravação, repetição) de onde ele começa. `variaveis`: as do fluxo."""
        # `_interromper` também acorda a espera quando o usuário avança; `_parar` diz qual dos dois foi.
        self._parar, self._interromper, self._em_fluxo, self._nome_em_execucao = Event(), Event(), em_fluxo, nome
        self._registro = self._historico.comecar(self._dispositivo, "fluxo" if em_fluxo else "gravacao", nome, bool(agendado), self._fotos)
        aviso = self._aviso_de_inicio(passos)
        janela = self._notificar("inicio", {"aviso": aviso}) if aviso else self._notificar("inicio")
        args = (passos, repeticao, tempo, self._parar, self._interromper, janela, agendado, ponto, comeco, variaveis)
        self._execucao = Thread(target=self._rodar, args=args, daemon=True)
        self._execucao.start()

    def _pedir_parada(self):
        self._parar.set()  # antes: quem acorda por `_interromper` já enxerga o `_parar`
        self._interromper.set()

    def _avancar(self):
        """Encerra a gravação atual do fluxo e segue para a próxima. Fora de um fluxo, não faz nada."""
        with self._trava:
            if self._execucao and self._em_fluxo:
                self._interromper.set()

    def _preparar(self, tipo, nome, agendamento=None):
        """Lê a gravação ou o fluxo. Devolve (passos, repetição, tempo, variáveis, aviso); passos: a fila de blocos de `com_dados`.
        Com um `agendamento`, as repetições ou o tempo dele valem no lugar dos ciclos da gravação e da repetição do fluxo."""
        selecionada = agendamento is None  # o agendamento diz qual é no próprio aviso
        repeticoes, tempo = (agendamento["repeticoes"], agendamento.get("tempo")) if agendamento else (None, None)
        grav, flux = ("gravação selecionada", "fluxo selecionado") if selecionada else ("gravação", "fluxo")
        if tipo == "gravacao" and nome:
            try:
                dados = ler(self._gravacoes / f"{nome}.json")
            except ERROS_DE_LEITURA:
                return None, None, None, None, f"Não foi possível ler a {grav}."
            if motivo := self._motivo_da_resolucao(dados["resolucao"], "A gravação", "desde a gravação"):
                return None, None, None, None, motivo
            ajustes = dados["ajustes"]
            bloco = {"tipo": "gravacao", "dados": dados, "velocidade": ajustes["velocidade"]}
            if agendamento:
                return [bloco | {"ciclos": repeticoes}], 1, tempo, [], None
            return [bloco | {"ciclos": ajustes["ciclos"]}], 1, ajustes.get("tempo"), [], None
        if tipo != "fluxo" or not nome:
            return None, None, None, None, "Selecione uma gravação ou um fluxo para executar."
        try:
            fluxo = ler_fluxo(self._fluxos / f"{nome}.json")
        except ERROS_DE_LEITURA:
            return None, None, None, None, f"Não foi possível ler o {flux}."
        if not fluxo["blocos"]:
            return None, None, None, None, f"O {flux} não tem gravações."
        if agendamento and any(item["ciclos"] is None for item in gravacoes_de(self._com_os_de_dentro(fluxo["blocos"]))):
            return None, None, None, None, 'O fluxo tem uma gravação que roda "até avançar".'
        passos, aviso = self._abrir(nome, fluxo)
        if aviso:
            return None, None, None, None, aviso
        if agendamento:
            return passos, repeticoes, tempo, fluxo.get("variaveis", []), None
        return passos, fluxo["repeticao"], fluxo.get("tempo"), fluxo.get("variaveis", []), None

    def _abrir(self, nome, fluxo, fora=(), abertos=None):
        """Os passos do `fluxo` já lido, nome `nome` (a fila de `com_dados`), ou o aviso do que impede de executá-lo: (passos, aviso). Tudo é conferido antes de enviar qualquer coisa,
        também os fluxos de dentro, em qualquer profundidade: cada bloco Fluxo leva em "passos" os do dele. `fora`: os nomes dos fluxos em que este está (o aviso de um fluxo de dentro diz qual é);
        `abertos`: os fluxos de dentro já abertos nesta conferência, por nome sem maiúsculas."""
        abertos = {} if abertos is None else abertos
        pilha = [*fora, nome]
        rotulo = f'No fluxo "{nome}": ' if fora else ""
        if tem_pontos(fluxo["blocos"]) and (motivo := self._motivo_da_resolucao(fluxo["resolucao"], "O fluxo", "desde que o fluxo foi marcado")):
            return None, rotulo + motivo
        if any(not (self._fluxos / nome / r).is_file() for r in referencias_de(fluxo["blocos"])):
            return None, rotulo + "Uma imagem de referência do fluxo não existe mais. Tire o print de novo no editor."
        for dentro in usos_de_fluxos(fluxo["blocos"]):
            if dentro.casefold() in (n.casefold() for n in pilha):
                return None, rotulo + f"Um fluxo não pode conter a si mesmo: {' › '.join([*pilha, dentro])}."
            if dentro.casefold() in abertos:
                continue
            try:
                lido = ler_fluxo(self._fluxos / f"{dentro}.json")
            except FileNotFoundError:
                return None, rotulo + f'O fluxo "{dentro}" não existe mais.'
            except ERROS_DE_LEITURA:
                return None, rotulo + f'O fluxo "{dentro}" está danificado.'
            abertos[dentro.casefold()], aviso = self._abrir(dentro, lido, pilha, abertos)
            if aviso:
                return None, aviso
        lidas = {}
        for item in gravacoes_de(fluxo["blocos"]):
            if item["nome"] in lidas:
                continue
            arquivo = self._gravacoes / f"{item['nome']}.json"
            try:
                dados = ler(arquivo)
            except FileNotFoundError:
                return None, rotulo + f'A gravação "{item["nome"]}" do fluxo não existe mais.'
            except ERROS_DE_LEITURA:
                return None, rotulo + f'A gravação "{item["nome"]}" do fluxo está danificada.'
            gravacao = f'A gravação "{item["nome"]}" do fluxo'
            if motivo := self._motivo_da_resolucao(dados["resolucao"], gravacao, f'desde a gravação "{item["nome"]}" do fluxo'):
                return None, rotulo + motivo
            lidas[item["nome"]] = dados
        passos = com_dados(fluxo["blocos"], lidas, fluxo.get("resolucao"), self._fluxos / nome)
        for bloco in blocos_de(passos, "fluxo"):  # cópias: o arquivo não muda
            bloco["passos"] = abertos[bloco["nome"].casefold()]
        return passos, None

    def _com_os_de_dentro(self, blocos):
        """A fila `blocos` e as dos fluxos que ela usa, em qualquer profundidade (o que não dá para ler fica de fora: a execução avisa)."""
        achados, vistos, pendentes = list(blocos), set(), usos_de_fluxos(blocos)
        while pendentes:
            nome = pendentes.pop()
            if nome.casefold() in vistos:
                continue
            vistos.add(nome.casefold())
            with suppress(*ERROS_DE_LEITURA):
                dentro = ler_fluxo(self._fluxos / f"{nome}.json")["blocos"]
                achados += dentro
                pendentes += usos_de_fluxos(dentro)
        return achados

    def _grafo_de_fluxos(self, nome=None, blocos=(), original=None):
        """{nome sem maiúsculas: nomes dos fluxos que ele usa} dos fluxos salvos; com `nome`, ele passa a usar o que `blocos` usa e, com `original`
        (o fluxo que está sendo renomeado para `nome`), o nome antigo sai do grafo e quem o usa passa a usar `nome`."""
        antigo = original.casefold() if isinstance(original, str) and nome is not None and original.casefold() != nome.casefold() else None
        grafo = {}
        for arquivo in self._fluxos.glob("*.json"):
            with suppress(*ERROS_DE_LEITURA):
                grafo[arquivo.stem.casefold()] = [nome if f.casefold() == antigo else f for f in usos_de_fluxos(ler_fluxo(arquivo)["blocos"])]
        grafo.pop(antigo, None)
        if nome is not None:
            grafo[nome.casefold()] = usos_de_fluxos(blocos)
        return grafo

    def fluxos_para_o_bloco(self, nome=None):
        """Os fluxos que o bloco Fluxo do fluxo `nome` (None: um novo) pode escolher, em ordem alfabética: {"nome", "icone"}. Sem ele mesmo nem os que o usam, direta ou indiretamente."""
        grafo = self._grafo_de_fluxos()
        alvo = nome.casefold() if isinstance(nome, str) else None
        usado_por = {}
        for n, usados in grafo.items():
            for f in usados:
                usado_por.setdefault(f.casefold(), set()).add(n)
        contem, pendentes = set(), [alvo]  # uma busca só, de baixo para cima a partir do alvo
        while pendentes:
            for n in usado_por.get(pendentes.pop(), ()):
                if n not in contem:
                    contem.add(n)
                    pendentes.append(n)
        dados_de, _ = self._lido("fluxo")
        oferecidos = [
            {"nome": n} | dados_de.get(n.casefold(), SEM_DADOS["fluxo"])
            for arquivo in self._fluxos.glob("*.json")
            if (n := arquivo.stem).casefold() in grafo and n.casefold() != alvo and n.casefold() not in contem
        ]
        return sorted(({k: f[k] for k in ("nome", "icone")} for f in oferecidos), key=lambda f: f["nome"].casefold())

    def _motivo_da_resolucao(self, resolucao, gravacao, desde):
        """Por que a gravação feita em `resolucao` não pode rodar, ou None. Outra resolução só roda com um monitor ligado,
        num modo que ele aceita: a execução troca a resolução do Windows (ADR 0003)."""
        dispositivo = self._dispositivo
        if resolucao == dispositivo.resolucao():
            return None
        if dispositivo.monitores() != 1:
            return f"A resolução da tela mudou {desde}. O app só troca a resolução com um monitor ligado."
        if resolucao not in dispositivo.modos():
            return f"{gravacao} precisa da tela em {resolucao[0]}×{resolucao[1]}, que este monitor não aceita."
        return None

    def _aviso_de_inicio(self, passos):
        """O que avisar ao começar: a resolução para a qual a tela vai mudar e a escala do Windows diferente da gravada."""
        atual, escala = self._dispositivo.resolucao(), self._dispositivo.escala()
        passos = com_os_abertos(passos)
        lidas = [b["dados"] for b in gravacoes_de(passos)]
        resolucoes = [d["resolucao"] for d in lidas] + [b["resolucao"] for b in com_ponto_de(passos)]
        trocas = list(dict.fromkeys(f"{r[0]}×{r[1]}" for r in resolucoes if r != atual))
        gravada = next((d["escala"] for d in lidas if d.get("escala") not in (None, escala)), None)
        partes = []
        if trocas:
            partes.append(f"A tela vai mudar para {' e '.join(trocas)} durante a execução.")
        if gravada:
            partes.append(f"A escala do Windows está em {escala}%, e a gravação foi feita em {gravada}%: os cliques podem errar.")
        return " ".join(partes)

    def ajustes(self):
        """Ajustes do item selecionado, ou None se não há como abrir o popup de execução.
        Gravação: {"nome", "velocidade", "ciclos"}; fluxo: {"nome", "repeticao"}. Com tempo de execução, ele vem em "tempo"."""
        with self._trava:
            if self._sem_nome or self._etapas is not None or self._execucao or not self._selecao or self._em_edicao(*self._selecao):
                return None  # em edição, `executar` explica
            tipo, nome = self._selecao
            try:
                if tipo == "fluxo":
                    fluxo = ler_fluxo(self._fluxos / f"{nome}.json")
                    return {"nome": nome, "repeticao": fluxo["repeticao"]} | com_tempo(fluxo.get("tempo")) if fluxo["blocos"] else None
                return {"nome": nome} | ler(self._gravacoes / f"{nome}.json")["ajustes"]
            except ERROS_DE_LEITURA:
                return None

    def salvar_ajustes(self, velocidade, ciclos, tempo=None):
        """Salva os ajustes na gravação selecionada; `tempo` (segundos) vale no lugar dos ciclos. Devolve o motivo, se forem recusados."""
        if motivo := motivo_do_tempo(tempo, ciclos):
            return motivo
        if not ajustes_validos(velocidade, ciclos):
            return "A velocidade vai de 0,2× a 4×, e os ciclos de 1 a 99."
        with self._trava:
            if not (nome := self._selecionado("gravacao")):
                return "Selecione uma gravação."
            arquivo = self._gravacoes / f"{nome}.json"
            try:
                dados = ler(arquivo)
            except ERROS_DE_LEITURA:
                return "Não foi possível ler a gravação selecionada."
            dados["ajustes"] = {"velocidade": round(velocidade, 1), "ciclos": ciclos} | com_tempo(tempo)
            try:
                escrever_json(arquivo, dados)
            except OSError:
                return "Não foi possível salvar os ajustes."

    def salvar_repeticao(self, repeticao, tempo=None):
        """Salva a repetição (1 a 99, ou None para até parar) ou o tempo (segundos) no fluxo selecionado. Devolve o motivo, se for recusada."""
        if motivo := motivo_do_tempo(tempo, repeticao):
            return motivo
        if not (repeticao is None or type(repeticao) is int and 1 <= repeticao <= 99):
            return "A repetição vai de 1 a 99 vezes."
        with self._trava:
            if not (nome := self._selecionado("fluxo")):
                return "Selecione um fluxo."
            arquivo = self._fluxos / f"{nome}.json"
            try:
                dados = ler_fluxo(arquivo)
            except ERROS_DE_LEITURA:
                return "Não foi possível ler o fluxo selecionado."
            try:
                escrever_json(arquivo, {"versao": VERSAO_DO_FLUXO, "repeticao": repeticao, "blocos": dados["blocos"]} | com_tempo(tempo) | ({"resolucao": dados["resolucao"]} if "resolucao" in dados else {}) | com_variaveis(dados.get("variaveis")))
            except OSError:
                return "Não foi possível salvar a repetição."

    def salvar(self, nome):
        """Salva a gravação que acabou de ser feita. Devolve o motivo, se for recusada."""
        with self._trava:
            if not self._sem_nome:
                return "Não há gravação para salvar."
            nome = nome.strip()
            if motivo := motivo_do_nome(nome):
                return motivo
            try:
                self._gravacoes.mkdir(exist_ok=True)
                escrever_json(self._gravacoes / f"{nome}.json", self._sem_nome, novo=True)
            except FileExistsError:
                return "Já existe uma gravação com esse nome."
            except OSError:
                return "Não foi possível salvar. Tente um nome mais curto."
            with suppress(OSError):  # sobra de uma gravação que já não existe: não vale para esta
                self._organizar("gravacao", lambda itens, _: tirar_item(itens, nome))
            self._sem_nome = None
            self._selecao = ("gravacao", nome)

    def _arquivo(self, nome, pasta=None):
        """Arquivo da gravação (ou do fluxo, em `pasta`), ou None se o nome da página não serve."""
        if isinstance(nome, str) and not motivo_do_nome(nome):
            return (pasta or self._gravacoes) / f"{nome}.json"

    def renomear(self, nome, novo, icone=None, particao=MANTER):
        """Troca o nome de uma gravação e, com `icone`, o ícone dela (sem `icone`, ele continua). Com `particao`, troca a
        partição (None: nenhuma; um nome novo cria a partição); sem ela, continua. Tudo ou nada. Devolve o motivo, se for recusado."""
        with self._trava:
            novo = novo.strip()
            if motivo := motivo_do_nome(novo) or self._motivo_do_icone(icone) or motivo_da_escolha(particao):
                return motivo
            origem = self._arquivo(nome)
            if not origem or not origem.is_file():
                return "Essa gravação não existe mais."
            if novo != nome:
                try:
                    origem.rename(self._gravacoes / f"{novo}.json")  # recusa destino existente
                except FileExistsError:
                    return "Já existe uma gravação com esse nome."
                except OSError:
                    if not origem.exists():
                        return "Essa gravação não existe mais."
                    return "Não foi possível renomear. Ela pode estar em uso; tente um nome mais curto."
            try:
                self._organizar(
                    "gravacao",
                    lambda itens, ps: mudar_item(itens, ps, nome, novo, icone, ICONES_PADRAO["gravacao"], particao),
                )
            except OSError:
                if novo != nome:
                    with suppress(OSError):
                        (self._gravacoes / f"{novo}.json").rename(origem)
                return "Não foi possível salvar o ícone e a partição."
            if novo != nome:
                self._atualizar_fluxos(nome, novo)
                self._renomear_agendamentos("gravacao", nome, novo)
            if self._selecao == ("gravacao", nome):
                self._selecao = ("gravacao", novo)

    def _atualizar_fluxos(self, nome, novo, tipo="gravacao", variaveis=None, renomeadas=None, dentro=(), editaveis_renomeados=None, antes=()):
        """Troca `nome` por `novo` (None: tira) nos fluxos que usam a gravação (ou, com `tipo` "fluxo", o fluxo). Com `variaveis` e `dentro` (as novas variáveis e a
        nova fila do fluxo `novo`; `antes`: a fila dele antes de salvar), põe em dia os valores próprios dos blocos dele, seguindo as `renomeadas` e os `editaveis_renomeados`.
        Apaga as imagens que os valores próprios descartados deixam de usar. Avisa os que não conseguir atualizar e os que perderam valores."""
        falharam, perderam = [], []
        for arquivo in sorted(self._fluxos.glob("*.json")):
            try:
                fluxo = ler_fluxo(arquivo)
            except OSError:  # em uso por outro programa: pode ter ficado com o nome antigo
                if variaveis is None or nome != novo:  # salvar sem renomear não precisa mexer em quem não dá para ler
                    falharam.append(arquivo.stem)
                continue
            except ERROS_DE_LEITURA:  # o danificado já é avisado em listar_fluxos
                continue
            if not any(g["nome"].casefold() == nome.casefold() for g in blocos_de(fluxo["blocos"], tipo)):
                continue
            blocos = trocar_gravacao(fluxo["blocos"], nome, novo, tipo)
            if variaveis is not None:
                blocos, perdeu = atualizar_valores(blocos, novo, variaveis, renomeadas or {}, dentro, editaveis_renomeados, antes)
                if blocos == fluxo["blocos"]:
                    continue
            sobrou = referencias_de(fluxo["blocos"]) - referencias_de(blocos)  # a imagem do valor próprio descartado
            fluxo["blocos"] = blocos
            try:
                escrever_json(arquivo, fluxo)
            except OSError:
                falharam.append(arquivo.stem)
            else:
                for imagem in sobrou:
                    with suppress(OSError):
                        (self._fluxos / arquivo.stem / imagem).unlink()
                if variaveis is not None and perdeu:
                    perderam.append(arquivo.stem)
                if not novo:  # tirar uma gravação desloca as posições: o ponto não vale mais
                    self._apagar_ponto(arquivo.stem)
        avisos = ([f"Não foi possível atualizar os fluxos: {', '.join(falharam)}."] if falharam else []) + (
            [f"Estes fluxos perderam valores próprios do fluxo {novo}: {', '.join(perderam)}."] if perderam else []
        )
        if avisos:  # um aviso só: o seguinte cobriria o anterior
            self._notificar("aviso", " ".join(avisos))

    def excluir(self, nome):
        """Apaga uma gravação. Devolve o motivo, se for recusado."""
        with self._trava:
            arquivo = self._arquivo(nome)
            if not arquivo:
                return "Essa gravação não existe mais."
            try:
                arquivo.unlink()
            except FileNotFoundError:
                erro = "Essa gravação não existe mais."
            except OSError:
                return "Não foi possível excluir. A gravação pode estar em uso."
            else:
                erro = None
                self._atualizar_fluxos(nome, None)
            with suppress(OSError):
                self._organizar("gravacao", lambda itens, _: tirar_item(itens, nome))
            self._renomear_agendamentos("gravacao", nome, None)
            if self._selecao == ("gravacao", nome):
                self._selecao = None
            return erro

    def _em_edicao(self, tipo=None, nome=None):
        """O fluxo `nome` está aberto no editor?"""
        edicao = self._editando
        return bool(edicao and tipo == "fluxo" and isinstance(nome, str) and (edicao["original"] or "").casefold() == nome.casefold())

    def abrir_editor(self, nome=None):
        """Abre o editor de fluxos, vazio ou com o fluxo `nome`. Só um fica aberto: pedir outro traz o aberto para a frente.
        Devolve o motivo, se o fluxo não pode ser editado."""
        with self._trava:
            if not self._editando:
                if nome is not None:
                    arquivo = self._arquivo(nome, self._fluxos)
                    if not arquivo or not arquivo.is_file():
                        return "Esse fluxo não existe mais."
                    try:
                        ler_fluxo(arquivo)
                    except ERROS_DE_LEITURA:
                        return "Não foi possível ler esse fluxo."
                self._editando = {"original": nome}
                acao = "abrir"
            else:
                acao = "trazer"
        self._editor(acao)

    def editor_aberto(self):
        return self._editando is not None

    def dados_do_editor(self):
        """O que a página do editor mostra ao abrir: {"original", "nome", "icone", "blocos", "variaveis"} e, se há pontos marcados, "resolucao"; None se não há editor aberto."""
        with self._trava:
            if not self._editando:
                return None
            original = self._editando["original"]
        fluxo = next((f for f in self.listar_fluxos()["fluxos"] if f["nome"] == original), None)
        if fluxo is None:  # fluxo novo (ou apagado por fora): começa vazio
            return {"original": None, "nome": "", "icone": ICONES_PADRAO["fluxo"], "blocos": [], "variaveis": []}
        return {"original": original, "nome": original, "icone": fluxo["icone"], "blocos": fluxo["blocos"], "variaveis": fluxo.get("variaveis", [])} | ({"resolucao": fluxo["resolucao"]} if "resolucao" in fluxo else {})

    def executaveis_abertos(self):
        """Os nomes dos executáveis com janela aberta agora, sem repetir e em ordem alfabética; vazio se o Windows não os lista."""
        try:
            nomes = self._dispositivo.executaveis_abertos()
        except Exception:
            return []
        return sorted(set(nomes), key=str.casefold)

    def _referencia(self, nome):
        """O arquivo da imagem de referência `nome` para o editor: o print novo ainda não salvo ou o da pasta do fluxo aberto; None se não existe."""
        if type(nome) is not str or not REFERENCIA.fullmatch(nome):
            return None
        original = self._editando["original"] if self._editando else self._ajustando
        achados = [self._rascunho / nome] + ([self._fluxos / original / nome] if original else [])
        return next((a for a in achados if a.is_file()), None)

    def imagem_da_referencia(self, nome):
        """A imagem de referência `nome` como data URL, para a miniatura do painel; None se não existe."""
        with self._trava:
            arquivo = self._referencia(nome)
            try:
                return f"data:image/png;base64,{base64.b64encode(arquivo.read_bytes()).decode()}" if arquivo else None
            except OSError:
                return None

    def variaveis_editaveis(self, fluxo):
        """As variáveis editáveis do fluxo `fluxo`, inteiras, com os valores que ele tem agora (o editor mostra o do fluxo e deixa dar um valor próprio); vazio se não dá para ler."""
        try:
            return [v for v in ler_fluxo(self._fluxos / f"{fluxo}.json").get("variaveis", []) if v.get("editavel")]
        except ERROS_DE_LEITURA:
            return []

    def lacos_editaveis(self, fluxo):
        """Os laços editáveis do fluxo `fluxo`, na ordem do fluxo, com o número que têm agora: {nome, tipo, vezes} ou {nome, tipo, limite}; vazio se não dá para ler."""
        try:
            blocos = ler_fluxo(self._fluxos / f"{fluxo}.json")["blocos"]
        except ERROS_DE_LEITURA:
            return []
        return [{"nome": b["editavel"], "tipo": b["tipo"]} | ({"vezes": b["vezes"]} if b["tipo"] == "repetir" else {"limite": b["limite"]})
                for b in blocos_de(blocos, *LACOS) if "editavel" in b]

    def condicoes_editaveis(self, fluxo):
        """As condições editáveis do fluxo `fluxo`, na ordem do fluxo: {nome, modo, x, y, largura, altura, semelhanca, resolucao (a do fluxo, em que a área
        própria é marcada), miniatura (a imagem dele, como data URL, ou None)}; vazio se não dá para ler."""
        try:
            lido = ler_fluxo(self._fluxos / f"{fluxo}.json")
        except ERROS_DE_LEITURA:
            return []

        def miniatura(referencia):
            try:
                return f"data:image/png;base64,{base64.b64encode((self._fluxos / fluxo / referencia).read_bytes()).decode()}"
            except OSError:
                return None

        return [{"nome": c["editavel"], "modo": c.get("modo", "igual"), "resolucao": lido.get("resolucao"), "miniatura": miniatura(c["referencia"])}
                | {k: c[k] for k in ("x", "y", "largura", "altura", "semelhanca")} for c in condicoes_editaveis(lido["blocos"]).values()]

    def salvar_ajuste(self, nome, valores, lacos, imagens=None):
        """O ajuste rápido (ADR 0009): muda as variáveis, laços e condições editáveis do próprio fluxo `nome`, nas formas dos valores próprios
        ({variável: campos}, {laço: número}, {condição: área e referência}), e salva como o editor. Devolve o motivo, se for recusado."""
        imagens = {} if imagens is None else imagens
        if not all(type(x) is dict and all(type(n) is str and type(c) is dict for n, c in x.items()) for x in (valores, lacos, imagens)):
            return "O ajuste não está no formato esperado."
        with self._trava:  # do ler ao salvar: o editor não abre este fluxo no meio
            if self._em_edicao("fluxo", nome):
                return "Feche o editor antes de ajustar este fluxo."
            arquivo = self._arquivo(nome, self._fluxos)
            if not arquivo or not arquivo.is_file():
                return "Esse fluxo não existe mais."
            try:
                lido = ler_fluxo(arquivo)
            except ERROS_DE_LEITURA:
                return "Não foi possível ler o fluxo."
            variaveis, blocos = lido.get("variaveis", []), lido["blocos"]
            if motivo := motivo_dos_valores(valores, variaveis) or motivo_dos_lacos(lacos, blocos) or motivo_das_condicoes(imagens, blocos):
                return motivo
            blocos = com_condicoes_proprias(com_lacos_proprios(blocos, lacos), imagens)
            self._ajustando = arquivo.stem
            try:
                motivo = self._salvar_fluxo(arquivo.stem, blocos, arquivo.stem, None, lido.get("resolucao"), com_valores_proprios(variaveis, valores), {}, {})
            finally:
                self._ajustando = None
        return motivo["motivo"] if isinstance(motivo, dict) else motivo

    def motivo_da_variavel(self, variavel, outras):
        """Por que a variável do painel não serve (`outras`: as outras variáveis do fluxo, só os nomes ou inteiras), ou None."""
        return motivo_da_variavel(variavel, outras if isinstance(outras, list) else [])

    def usos_da_variavel(self, blocos, nome, variaveis=()):
        """Onde a variável `nome` é usada nos `blocos` do editor: um texto por uso, como "Digitar texto (bloco 2 › ENTÃO › 1)".
        Com as `variaveis` do fluxo, também as junções e as variáveis que percorrem o array `nome`."""
        mesmo = lambda outro: str(outro).casefold() == str(nome).casefold()  # noqa: E731
        usos = [f"{rotulo} (bloco {onde_na_fila(caminho)})" for caminho, _, usada, rotulo in usos_de_variaveis(blocos) if mesmo(usada)]
        for v in variaveis if isinstance(variaveis, list) else []:
            if isinstance(v, dict) and (v.get("regra") == "juncao" and any(map(mesmo, v.get("arrays", ()))) or v.get("regra") == "percorrer" and mesmo(v.get("array"))):
                usos.append(f"Junção do array {v['nome']}" if v["regra"] == "juncao" else f"Variável {v['nome']}, que percorre o array")
        return usos

    def renomear_variavel(self, blocos, nome, novo):
        """Os `blocos` do editor com a variável `nome` trocada por `novo`, nos blocos, nos textos e nas condições."""
        return trocar_variavel(blocos, nome, novo)

    def testar_condicao(self, condicao):
        """"Testar agora": esconde o editor, avalia a condição (como ela está, com a negação) e o mostra de novo. Devolve {"resultado": bool}
        ou {"motivo"}, se a condição está incompleta, não dá para testar agora ou a avaliação falhou."""
        if motivo := motivo_da_condicao(condicao):
            return {"motivo": motivo}
        if condicao["tipo"] == "variavel":
            return {"motivo": "O valor de uma variável só existe durante a execução: não dá para testar agora."}
        if condicao.get("temporario"):
            return {"motivo": "O print temporário só existe durante a execução: não dá para testar agora."}
        with self._trava:
            if self._etapas is not None or self._execucao or self._marcando:
                return {"motivo": "Não dá para testar durante uma gravação, execução ou marcação."}
            if condicao["tipo"] == "imagem":
                if not (arquivo := self._referencia(condicao["referencia"])):
                    return {"motivo": "A imagem de referência não existe mais. Tire o print de novo."}
                condicao = condicao | {"arquivo": str(arquivo)}
            self._editor("esconder")
            try:
                if condicao["tipo"] in ("cor", "imagem", "texto"):  # a janela do editor precisa sumir antes de a tela ser lida
                    self._dispositivo.esperar(self._dispositivo.agora() + ESPERA_DO_EDITOR, Event())
                return {"resultado": self._avaliar(condicao)}
            except SemOcr as erro:
                return {"motivo": str(erro)}
            except Exception:
                return {"motivo": "Não foi possível testar a condição."}
            finally:
                self._editor("mostrar")

    def fechar_editor(self):
        """Fecha o editor (a página já perguntou o que fazer com as alterações). Vale chamar mais de uma vez."""
        with self._trava:
            if not self._editando:
                return
            self._editando = None
            shutil.rmtree(self._rascunho, ignore_errors=True)  # descartar as alterações descarta os prints novos
        self._editor("fechar")

    def salvar_fluxo(self, nome, blocos, original=None, icone=None, resolucao=None, variaveis=None, renomeadas=None, editaveis_renomeados=None):
        """Cria o fluxo `nome` ou, com `original`, edita e renomeia esse fluxo (a partição fica como está; o novo não tem). Sem
        `icone`, o fluxo novo fica com o padrão e o editado mantém o dele. `blocos`: a árvore do editor; `resolucao`: a da tela em que os pontos dos blocos foram marcados ([L, A]; sem pontos, é ignorada); `variaveis`: as variáveis do fluxo; `renomeadas`: {nome que a variável tinha ao abrir: nome de agora}, para os valores próprios dos outros fluxos a seguirem; `editaveis_renomeados`: o mesmo, dos laços editáveis. Devolve o motivo, se for
        recusado: um texto, ou {"motivo", "caminho"} se o problema é de um bloco (`caminho`: índice na fila, e, dentro de um
        bloco, o nome da fila e o índice, como [2, "entao", 0])."""
        textos = lambda d: {a: n for a, n in d.items() if type(a) is str and type(n) is str} if isinstance(d, dict) else {}  # noqa: E731
        motivo = self._salvar_fluxo(nome, blocos, original, icone, resolucao, variaveis or [], textos(renomeadas), textos(editaveis_renomeados))
        if motivo is None:
            with self._trava:
                if self._editando and self._editando["original"] == original:
                    self._editando["original"] = nome.strip()
            self._notificar("fluxos", None)
        return motivo

    def _recusar_blocos(self, blocos, caminho):
        """O motivo de recusar a fila `blocos` (que está em `caminho`, como em `salvar_fluxo`), ou None. Devolve {"motivo", "caminho"}
        para o problema de um bloco e um texto para o que não tem bloco."""
        for i, bloco in enumerate(blocos):
            aqui = [*caminho, i]
            if isinstance(bloco, dict) and bloco.get("tipo") in ("repetir", "repetir_ate"):
                if recusa := self._recusar_laco(bloco, aqui):
                    return recusa
                continue
            if isinstance(bloco, dict) and bloco.get("tipo") == "decisao":
                forma = {k for k in bloco if k != "tipo"} == {"juncao", "condicoes", "entao", "senao"} and type(bloco["entao"]) is list and type(bloco["senao"]) is list
                if not forma:
                    return "Um dos blocos do fluxo não está no formato esperado."
                if motivo := motivo_da_decisao(bloco):
                    return {"motivo": motivo, "caminho": aqui}
                if any(not self._referencia(r) for r in referencias_de([bloco])):
                    return {"motivo": "A imagem de referência não existe mais. Tire o print de novo.", "caminho": aqui}
                for ramo in ("entao", "senao"):
                    if recusa := self._recusar_blocos(bloco[ramo], [*aqui, ramo]):
                        return recusa
                continue
            if isinstance(bloco, dict) and bloco.get("tipo") in ACOES:
                if not bloco_valido(bloco):
                    return {"motivo": ACOES[bloco["tipo"]][1], "caminho": aqui}
                if bloco["tipo"] == "clicar_em" and bloco["modo"] == "imagem" and not self._referencia(bloco["referencia"]):
                    return {"motivo": "A imagem de referência não existe mais. Tire o print de novo.", "caminho": aqui}
                if bloco["tipo"] == "fluxo" and not (self._fluxos / f"{bloco['nome']}.json").is_file():
                    return {"motivo": f"O fluxo {bloco['nome']} não existe mais.", "caminho": aqui}
                if bloco["tipo"] == "fluxo" and bloco.keys() & {"valores", "lacos", "imagens"}:
                    try:
                        lido = ler_fluxo(self._fluxos / f"{bloco['nome']}.json")
                        motivo = ("valores" in bloco and motivo_dos_valores(bloco["valores"], lido.get("variaveis", []))
                                  or "lacos" in bloco and motivo_dos_lacos(bloco["lacos"], lido["blocos"])
                                  or "imagens" in bloco and motivo_das_condicoes(bloco["imagens"], lido["blocos"]))
                    except ERROS_DE_LEITURA:
                        motivo = "o fluxo está danificado"
                    if motivo:
                        return {"motivo": f'Valores próprios do fluxo {bloco["nome"]}: {motivo}', "caminho": aqui}
                    if any(not self._referencia(r) for r in referencias_de([bloco])):
                        return {"motivo": "A imagem de referência não existe mais. Tire o print de novo.", "caminho": aqui}
                continue
            if not (isinstance(bloco, dict) and bloco.get("tipo") == "gravacao" and item_com_nome({k: v for k, v in bloco.items() if k != "tipo"})):
                return "Um dos blocos do fluxo não está no formato esperado."
            if not bloco_valido(bloco):
                return {"motivo": f"{bloco['nome']}: a velocidade vai de 0,2× a 4×, e os ciclos de 1 a 99.", "caminho": aqui}
            arquivo = self._arquivo(bloco["nome"])
            if not arquivo or not arquivo.is_file():
                return {"motivo": f"A gravação {bloco['nome']} não existe mais.", "caminho": aqui}

    def _recusar_laco(self, bloco, aqui):
        """O motivo de recusar o laço (o bloco em `aqui`), ou None; vale também para o que há dentro dele."""
        ate = bloco["tipo"] == "repetir_ate"
        campos = {"juncao", "condicoes", "limite", "blocos"} if ate else {"vezes", "blocos"}
        if {k for k in bloco if k not in ("tipo", "editavel")} != campos or type(bloco["blocos"]) is not list:
            return "Um dos blocos do fluxo não está no formato esperado."
        if "editavel" in bloco and not nome_de_editavel_valido(bloco["editavel"]):
            return {"motivo": MOTIVO_DO_EDITAVEL, "caminho": aqui}
        if not editavel_do_laco_valido(bloco):
            return {"motivo": 'O "Repetir até" sem limite não pode ser editável por fora: não há número para mudar. Dê um limite a ele.', "caminho": aqui}
        if ate:
            if motivo := motivo_da_decisao(bloco, "repetição"):
                return {"motivo": motivo, "caminho": aqui}
            if not limite_valido(bloco["limite"]):
                return {"motivo": "O limite do \"Repetir até\" vai de 1 a 99999 voltas ou de 1 a 86400 segundos.", "caminho": aqui}
            if any(not self._referencia(r) for r in referencias_de([bloco])):
                return {"motivo": "A imagem de referência não existe mais. Tire o print de novo.", "caminho": aqui}
        elif not vezes_validas(bloco["vezes"]):
            return {"motivo": "Repetir vai de 1 a 999 vezes.", "caminho": aqui}
        if not bloco["blocos"] and not ate:  # o "Repetir até" vazio é o jeito de esperar algo aparecer
            return {"motivo": "Coloque ao menos um bloco dentro do laço.", "caminho": aqui}
        return self._recusar_blocos(bloco["blocos"], [*aqui, "blocos"])

    def _salvar_fluxo(self, nome, blocos, original, icone, resolucao, variaveis, renomeadas, editaveis_renomeados):
        if not isinstance(nome, str):
            return motivo_do_nome("", "o fluxo")
        nome = nome.strip()
        if motivo := motivo_do_nome(nome, "o fluxo"):
            return motivo
        if motivo := self._motivo_do_icone(icone):
            return motivo
        if not isinstance(blocos, list) or not blocos:
            return "Adicione ao menos uma gravação ao fluxo."
        if recusa := self._recusar_blocos(blocos, []) or recusa_dos_editaveis(blocos):
            return recusa
        if caminho := caminho_do_ciclo(self._grafo_de_fluxos(nome, blocos, original), nome):
            return f"Um fluxo não pode conter a si mesmo, nem por outro fluxo: {caminho}."
        if motivo := motivo_das_variaveis(variaveis):
            return motivo
        if recusa := recusa_dos_usos(blocos, variaveis) or recusa_dos_temporarios(blocos):
            return recusa
        if tem_pontos(blocos):
            if not resolucao_valida(resolucao):
                return "Marque os pontos de novo: a resolução da tela em que foram marcados se perdeu."
        else:
            resolucao = None  # um fluxo sem pontos não tem resolução
        with self._trava:
            repeticao, tempo, blocos_antes = 1, None, []
            if original is not None:
                antigo = self._arquivo(original, self._fluxos)
                if not antigo or not antigo.is_file():
                    return "Esse fluxo não existe mais."
                with suppress(*ERROS_DE_LEITURA):
                    antigo_lido = ler_fluxo(antigo)
                    repeticao, tempo, blocos_antes = antigo_lido["repeticao"], antigo_lido.get("tempo"), antigo_lido["blocos"]
            blocos = arredondar(blocos)
            dados = {"versao": VERSAO_DO_FLUXO, "repeticao": repeticao, "blocos": blocos} | com_tempo(tempo) | ({"resolucao": resolucao} if resolucao else {}) | com_variaveis(variaveis)
            destino = self._fluxos / f"{nome}.json"
            if original is None:
                try:
                    self._fluxos.mkdir(exist_ok=True)
                    escrever_json(destino, dados, novo=True)
                except FileExistsError:
                    return "Já existe um fluxo com esse nome."
                except OSError:
                    return "Não foi possível salvar o fluxo. Tente um nome mais curto."
                try:
                    self._organizar("fluxo", lambda itens, ps: item_novo(itens, ps, nome, icone, ICONES_PADRAO["fluxo"]))
                except OSError:
                    with suppress(OSError):
                        destino.unlink()
                    return "Não foi possível salvar o ícone e a partição do fluxo."
                self._guardar_referencias(nome, None, blocos)
                return
            trocou = nome != original
            if trocou:
                try:
                    antigo.rename(destino)  # recusa destino existente; só maiúsculas troca o mesmo arquivo
                except FileExistsError:
                    return "Já existe um fluxo com esse nome."
                except OSError:
                    return "Não foi possível renomear o fluxo. Ele pode estar em uso; tente um nome mais curto."
            try:
                antes = self._organizar(
                    "fluxo",
                    lambda itens, ps: mudar_item(itens, ps, original, nome, icone, ICONES_PADRAO["fluxo"]),
                )
            except OSError:
                if trocou:
                    with suppress(OSError):
                        destino.rename(antigo)
                return "Não foi possível salvar o ícone e a partição do fluxo."
            try:
                escrever_json(destino, dados)
            except OSError:
                if trocou:
                    with suppress(OSError):
                        destino.rename(antigo)
                self._desfazer(antes)
                return "Não foi possível salvar o fluxo."
            self._guardar_referencias(nome, original, blocos)
            self._atualizar_fluxos(original, nome, "fluxo", variaveis, renomeadas, blocos, editaveis_renomeados, blocos_antes)
            if original:
                self._apagar_ponto(original)
            self._apagar_ponto(nome)
            if trocou:
                self._renomear_agendamentos("fluxo", original, nome)
            if self._selecao == ("fluxo", original):
                self._selecao = ("fluxo", nome)

    def _guardar_referencias(self, nome, original, blocos):
        """Põe na pasta do fluxo `nome` (que antes se chamava `original`) as imagens de referência que as condições de `blocos` usam, vindas do editor
        ou da pasta antiga, e apaga as que nenhuma usa mais."""
        usadas, pasta = referencias_de(blocos), self._fluxos / nome
        try:
            if original and original != nome and (self._fluxos / original).is_dir():
                (self._fluxos / original).rename(pasta)
            if usadas:
                pasta.mkdir(exist_ok=True)
            for usada in usadas:
                if (novo := self._rascunho / usada).is_file():
                    shutil.move(novo, pasta / usada)
            for arquivo in pasta.glob("*") if pasta.is_dir() else ():
                if arquivo.name not in usadas:
                    arquivo.unlink()
            if pasta.is_dir() and not usadas:
                pasta.rmdir()
        except OSError:
            self._notificar("aviso", "Não foi possível guardar as imagens de referência do fluxo.")

    def iniciar_marcacao(self, resolucao=None, cor=False, referencia=False, principal=False):
        """Esconde o editor, tira o print da tela e abre a janela de marcar. `resolucao`: a dos pontos que o fluxo já tem ([L, A]); sem ela,
        vale a escolha de "Gravar em". `cor`: a janela devolve também a cor do pixel marcado (só de um ponto). `referencia`: só vale uma área, e
        o App tira o print dela (o nome vem em "referencia" no resultado). A tela troca para ela, como numa gravação (ADR 0003), e volta ao fim. O resultado vem em `marcacao`.
        `principal`: quem pede é o ajuste rápido, e é a janela principal que sai da frente, só com o editor fechado (ADR 0009). Devolve o motivo, se não começou."""
        janela = self._janela if principal else self._editor
        with self._trava:
            if principal and self._editando:
                return "Feche o editor para marcar na tela pelo ajuste rápido."
            if not principal and not self._editando:
                return "Abra o editor de fluxos para marcar na tela."
            if self._marcando:
                return "Já está marcando na tela."
            if self._etapas is not None or self._execucao:
                return "Não dá para marcar durante uma gravação ou execução."
            if resolucao is None:
                resolucao = self.gravar_em()["escolha"]
            elif not resolucao_valida(resolucao):
                return "A resolução do fluxo não é válida."
            dispositivo, trocar = self._dispositivo, bool(resolucao) and resolucao != self._dispositivo.resolucao()
            if trocar and (motivo := self._motivo_da_resolucao(resolucao, "O fluxo", "desde que o fluxo foi marcado")):
                return motivo
            janela("esconder")
            if trocar:
                try:
                    dispositivo.trocar_resolucao(*resolucao)
                except OSError:
                    janela("mostrar")
                    return f"Não foi possível trocar a tela para {resolucao[0]}×{resolucao[1]}."
            try:
                with tempfile.TemporaryDirectory() as pasta:
                    arquivo = Path(pasta) / "tela.png"
                    area = dispositivo.guardar_print(arquivo)
                    imagem = base64.b64encode(arquivo.read_bytes()).decode()
            except Exception:  # a falha do print vem do Windows, em qualquer tipo
                if trocar:
                    with suppress(Exception):
                        dispositivo.restaurar_resolucao()
                janela("mostrar")
                return "Não foi possível tirar o print da tela."
            self._marcando = {"imagem": f"data:image/png;base64,{imagem}", "area": area, "resolucao": dispositivo.resolucao(), "trocou": trocar, "cor": bool(cor), "referencia": bool(referencia), "janela": janela}
            self._marcado = None
            self._marcador("abrir")

    def imagem_para_marcar(self):
        """O que a janela de marcar mostra: {"imagem" (data URL), "area" ([x, y, largura, altura] da tela nela)}; None se ninguém pediu."""
        marcando = self._marcando
        return {"imagem": marcando["imagem"], "area": marcando["area"]} | ({"cor": True} if marcando["cor"] else {}) | ({"referencia": True} if marcando["referencia"] else {}) if marcando else None

    def marcado(self, resultado):
        """A janela de marcar entrega o que o usuário marcou, em pixels da tela: {"ponto": [x, y]} (com "cor": "#RRGGBB", se a janela a pediu) ou {"area": [x, y, largura, altura]}.
        Devolve o motivo, se não está no formato (a janela segue aberta)."""
        def inteiros(valor, n):
            return isinstance(valor, list) and len(valor) == n and all(coordenada(i) for i in valor)

        with self._trava:
            if not self._marcando:
                return
            if isinstance(resultado, dict) and resultado.keys() in ({"ponto"}, {"ponto", "cor"}) and inteiros(resultado["ponto"], 2) and (
                "cor" not in resultado or type(resultado["cor"]) is str and HEX_DE_COR.fullmatch(resultado["cor"])
            ):
                marcado = {"ponto": resultado["ponto"]} | ({"cor": resultado["cor"]} if "cor" in resultado else {})
            elif isinstance(resultado, dict) and resultado.keys() == {"area"} and inteiros(resultado["area"], 4) and min(resultado["area"][2:]) > 0:
                marcado = {"area": resultado["area"]}
            else:
                return "A marcação não está no formato esperado."
            if self._marcando["referencia"] and "area" not in marcado:
                return "Arraste para marcar uma área."
            self._terminar_marcacao(marcado | {"resolucao": self._marcando["resolucao"]})

    def cancelar_marcacao(self):
        with self._trava:
            if self._marcando:
                self._terminar_marcacao({"cancelada": True})

    def marcacao(self):
        """O que foi marcado ({"ponto" ou "area", "resolucao"}) ou {"cancelada": True}, uma vez só; None enquanto não há nada."""
        with self._trava:
            marcado, self._marcado = self._marcado, None
            return marcado

    def _terminar_marcacao(self, resultado):
        marcando, self._marcando, self._marcado = self._marcando, None, resultado
        self._marcador("fechar")
        if marcando["referencia"] and "area" in resultado:  # antes de a tela voltar à resolução de antes, e com a janela de marcar já fora
            try:
                self._dispositivo.esperar(self._dispositivo.agora() + ESPERA_DO_EDITOR, Event())
                self._rascunho.mkdir(exist_ok=True)
                nome = f"{token_hex(8)}.png"
                self._dispositivo.recortar_tela(self._rascunho / nome, resultado["area"])
                self._marcado = resultado | {"referencia": nome}
            except Exception:
                self._marcado = {"cancelada": True, "motivo": "Não foi possível tirar o print da área."}
        if marcando["trocou"]:
            with suppress(Exception):
                self._dispositivo.restaurar_resolucao()
        marcando["janela"]("mostrar")

    def excluir_fluxo(self, nome):
        """Apaga um fluxo, nunca as gravações dele. Devolve o motivo, se for recusado."""
        with self._trava:
            arquivo = self._arquivo(nome, self._fluxos)
            if not arquivo:
                return "Esse fluxo não existe mais."
            if self._em_edicao("fluxo", nome):
                return "Feche o editor antes de excluir este fluxo."
            try:
                arquivo.unlink()
            except FileNotFoundError:
                erro = "Esse fluxo não existe mais."
            except OSError:
                return "Não foi possível excluir. O fluxo pode estar em uso."
            else:
                erro = None
            self._apagar_ponto(nome)
            if not erro:
                self._atualizar_fluxos(nome, None, "fluxo")
            shutil.rmtree(self._fluxos / nome, ignore_errors=True)  # as imagens de referência
            with suppress(OSError):
                self._organizar("fluxo", lambda itens, _: tirar_item(itens, nome))
            self._renomear_agendamentos("fluxo", nome, None)
            if self._selecao == ("fluxo", nome):
                self._selecao = None
            return erro

    def exportar(self, nome, gravacoes, fluxos):
        """Salva num `.clicker` (zip) as gravações e os fluxos marcados, mais as gravações dos fluxos. Devolve {"erro"}, {"salvo": nome do
        arquivo} ou {} se o usuário cancelou a janela de salvar. Formato: exportacao.json ({"versao", "nome"}), gravacoes/<nome>.json, fluxos/<nome>.json e imagens/<fluxo>/<referência>.png (as imagens de referência das condições)."""
        nome = nome.strip() if isinstance(nome, str) else ""
        if motivo := motivo_do_nome(nome, "a exportação"):
            return {"erro": motivo}
        if not all(isinstance(lista, list) and all(isinstance(n, str) for n in lista) for lista in (gravacoes, fluxos)):
            return {"erro": "Marque ao menos uma gravação ou um fluxo."}
        if not gravacoes and not fluxos:
            return {"erro": "Marque ao menos uma gravação ou um fluxo."}
        dados_dos_fluxos, dados_das_gravacoes, escolhidas, dados_das_imagens = {}, {}, {}, {}  # nome -> bytes do arquivo; casefold -> nome; "fluxo/arquivo.png" -> bytes
        lendo = None
        try:
            pendentes, vistos = list(fluxos), set()
            while pendentes:  # os marcados e, em qualquer profundidade, os que eles usam
                lendo = n = pendentes.pop(0)
                arquivo = self._arquivo(n, self._fluxos)
                fluxo = ler_fluxo(arquivo)
                n = next((e.stem for e in self._fluxos.glob("*.json") if e.stem.casefold() == n.casefold()), n)  # o nome como está no disco
                if n.casefold() in vistos:
                    continue
                vistos.add(n.casefold())
                pendentes += usos_de_fluxos(fluxo["blocos"])
                dados_dos_fluxos[n] = json.dumps(fluxo, indent=1)
                for imagem in referencias_de(fluxo["blocos"]):
                    dados_das_imagens[f"{n}/{imagem}"] = (self._fluxos / n / imagem).read_bytes()
                for item in gravacoes_de(fluxo["blocos"]):
                    escolhidas.setdefault(item["nome"].casefold(), item["nome"])
            for n in gravacoes:
                escolhidas.setdefault(n.casefold(), n)
            for n in escolhidas.values():
                lendo = n
                arquivo = self._arquivo(n)
                ler(arquivo)
                dados_das_gravacoes[n] = arquivo.read_bytes()
        except (AttributeError, *ERROS_DE_LEITURA):  # AttributeError: nome que não serve para arquivo
            return {"erro": f"Não foi possível ler {lendo} para exportar."}
        caminho = self._escolher_arquivo("salvar", f"{nome}{EXTENSAO}")
        if not caminho:
            return {}
        caminho = Path(caminho)
        if caminho.suffix.lower() != EXTENSAO:
            caminho = caminho.with_name(caminho.name + EXTENSAO)
        temporario = caminho.with_name(caminho.name + ".tmp")
        try:
            with zipfile.ZipFile(temporario, "w", zipfile.ZIP_DEFLATED) as zip:
                zip.writestr("exportacao.json", json.dumps({"versao": VERSAO_DA_EXPORTACAO, "nome": nome}, indent=1))
                for pasta, itens in (("gravacoes", dados_das_gravacoes), ("fluxos", dados_dos_fluxos), ("imagens", dados_das_imagens)):
                    for n, dados in itens.items():
                        zip.writestr(f"{pasta}/{n}" if pasta == "imagens" else f"{pasta}/{n}.json", dados)
            os.replace(temporario, caminho)
        except OSError:
            with suppress(OSError):
                temporario.unlink()
            return {"erro": "Não foi possível salvar o arquivo. Escolha outro lugar."}
        return {"salvo": caminho.name}

    def _ler_pacote(self, caminho):
        """Lê e confere o `.clicker`: {"nome", "gravacoes": {nome: dados}, "fluxos": {nome: dados}} ou lança um dos erros de leitura."""
        pacote = {"gravacoes": {}, "fluxos": {}, "imagens": {}}  # imagens: (fluxo, arquivo) -> bytes
        with zipfile.ZipFile(caminho) as z:
            if sum(i.file_size for i in z.infolist()) > MAX_IMPORTACAO:
                raise ValueError("arquivo grande demais")
            manifesto = json.loads(z.read("exportacao.json"))
            if manifesto["versao"] != VERSAO_DA_EXPORTACAO or type(manifesto["nome"]) is not str:
                raise ValueError("versão desconhecida")
            pacote["nome"] = manifesto["nome"].strip()
            if motivo_do_nome(pacote["nome"]):
                raise ValueError("nome da exportação inválido")
            vistos = set()
            for entrada in z.namelist():
                pasta, _, arquivo = entrada.partition("/")
                nome = arquivo.removesuffix(".json")
                if entrada == "exportacao.json":
                    continue
                if pasta == "imagens":
                    fluxo, _, imagem = arquivo.partition("/")
                    if motivo_do_nome(fluxo) or not REFERENCIA.fullmatch(imagem) or (fluxo, imagem) in pacote["imagens"]:
                        raise ValueError(f"entrada inesperada: {entrada}")
                    pacote["imagens"][fluxo, imagem] = z.read(entrada)
                    continue
                if pasta not in pacote or not arquivo.endswith(".json") or motivo_do_nome(nome) or (pasta, nome.casefold()) in vistos:
                    raise ValueError(f"entrada inesperada: {entrada}")
                vistos.add((pasta, nome.casefold()))
                dados = json.loads(z.read(entrada))
                pacote[pasta][nome] = conferir_gravacao(dados, entrada) if pasta == "gravacoes" else conferir_fluxo(dados, entrada)
        if any(fluxo not in pacote["fluxos"] for fluxo, _ in pacote["imagens"]) or any(
            (nome, imagem) not in pacote["imagens"] for nome, dados in pacote["fluxos"].items() for imagem in referencias_de(dados["blocos"])
        ):
            raise ValueError("as imagens de referência não batem com os fluxos")
        return pacote

    def _motivo_do_pacote(self, pacote):
        """Por que os fluxos do pacote não podem entrar junto com o que há agora no PC, ou None: uma gravação ou um fluxo de dentro que não veio nem existe, ou um ciclo."""
        existentes = {a.stem for a in self._gravacoes.glob("*.json")} | set(pacote["gravacoes"])
        presentes = {n.casefold() for n in pacote["fluxos"]} | {a.stem.casefold() for a in self._fluxos.glob("*.json")}
        for nome, dados in pacote["fluxos"].items():
            for g in gravacoes_de(dados["blocos"]):
                if g["nome"] not in existentes:
                    return f'O fluxo "{nome}" usa a gravação "{g["nome"]}", que não veio no arquivo nem existe neste PC.'
            for f in usos_de_fluxos(dados["blocos"]):
                if f.casefold() not in presentes:
                    return f'O fluxo "{nome}" usa o fluxo "{f}", que não veio no arquivo nem existe neste PC.'
        grafo = self._grafo_de_fluxos() | {n.casefold(): usos_de_fluxos(d["blocos"]) for n, d in pacote["fluxos"].items()}
        for nome in pacote["fluxos"]:
            if caminho := caminho_do_ciclo(grafo, nome):
                return f"Um fluxo não pode conter a si mesmo, nem por outro fluxo: {caminho}."

    def _conflitos(self, pacote):
        return [
            {"tipo": tipo, "nome": nome}
            for tipo, pasta, itens in (("gravacao", self._gravacoes, pacote["gravacoes"]), ("fluxo", self._fluxos, pacote["fluxos"]))
            for nome in itens
            if (pasta / f"{nome}.json").exists()
        ]

    def importar(self):
        """Abre um `.clicker` escolhido pelo usuário. Devolve {"erro"}, {} (cancelou), {"conflitos": [{"tipo", "nome"}]} (nomes que já
        existem: a página pergunta e chama `confirmar_importacao` ou `cancelar_importacao`) ou {"importado": {"particao", "gravacoes", "fluxos"}}."""
        caminho = self._escolher_arquivo("abrir", None)
        if not caminho:
            return {}
        with self._trava:
            self._importacao = None
            try:
                pacote = self._ler_pacote(caminho)
            except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError, EOFError, zlib.error, *ERROS_DE_LEITURA):
                return {"erro": "Esse arquivo está danificado ou não é uma exportação deste app."}
            if motivo := self._motivo_do_pacote(pacote):
                return {"erro": motivo}
            if conflitos := self._conflitos(pacote):
                self._importacao = pacote
                return {"conflitos": conflitos}
            return self._aplicar(pacote)

    def confirmar_importacao(self):
        """O "sim" do aviso de `importar`: substitui o que já existe. Mesmo retorno de `importar`, sem conflitos."""
        with self._trava:
            pacote, self._importacao = self._importacao, None
            if not pacote:
                return {"erro": "Não há importação para confirmar."}
            if motivo := self._motivo_do_pacote(pacote):  # o que existia pode ter sumido enquanto o usuário decidia
                return {"erro": motivo}
            return self._aplicar(pacote)

    def cancelar_importacao(self):
        self._importacao = None

    def _aplicar(self, pacote):
        """Grava tudo ou nada: o que falhar desfaz o que já foi escrito."""
        particao = pacote["nome"][:MAX_PARTICAO].rstrip()
        escritos, antes = [], []  # (arquivo, bytes de antes ou None); o organizacao.json de antes
        trocados = []  # (tipo, nome antigo) dos que o "sim" apagou com outras maiúsculas: as referências passam ao nome novo
        try:
            for tipo, pasta, itens in (("gravacao", self._gravacoes, pacote["gravacoes"]), ("fluxo", self._fluxos, pacote["fluxos"])):
                pasta.mkdir(exist_ok=True)
                for nome, dados in itens.items():
                    for antigo in [a for a in pasta.glob("*.json") if a.stem.casefold() == nome.casefold()]:  # apaga o item com o nome exato dele
                        escritos.append((antigo, antigo.read_bytes()))
                        antigo.unlink()
                        if antigo.stem != nome:
                            trocados.append((tipo, antigo.stem, nome))
                    arquivo = pasta / f"{nome}.json"
                    escritos.append((arquivo, arquivo.read_bytes() if arquivo.exists() else None))
                    escrever_json(arquivo, dados)
            for nome in pacote["fluxos"]:  # a pasta de imagens do fluxo importado toma o lugar da que existia
                pasta = self._fluxos / nome
                for antigo in pasta.glob("*") if pasta.is_dir() else ():
                    escritos.append((antigo, antigo.read_bytes()))
                    antigo.unlink()
            for (nome, imagem), dados in pacote["imagens"].items():
                (self._fluxos / nome).mkdir(exist_ok=True)
                arquivo = self._fluxos / nome / imagem
                escritos.append((arquivo, None))
                arquivo.write_bytes(dados)
            for tipo, itens in (("gravacao", pacote["gravacoes"]), ("fluxo", pacote["fluxos"])):
                if itens:
                    def mudar(guardados, particoes, tipo=tipo, itens=itens):
                        for nome in itens:
                            item_novo(guardados, particoes, nome, None, ICONES_PADRAO[tipo], particao)

                    antes.append(self._organizar(tipo, mudar))
        except OSError:
            for anterior in reversed(antes):
                self._desfazer(anterior)
            for arquivo, bytes_antigos in reversed(escritos):
                with suppress(OSError):
                    arquivo.unlink() if bytes_antigos is None else arquivo.write_bytes(bytes_antigos)
            return {"erro": "Não foi possível importar. Nada foi alterado."}
        for tipo, antigo, nome in trocados:
            self._atualizar_fluxos(antigo, nome, tipo)
            if tipo == "fluxo":
                self._apagar_ponto(antigo)
            self._renomear_agendamentos(tipo, antigo, nome)
        for nome in pacote["fluxos"]:
            self._apagar_ponto(nome)
        return {"importado": {"particao": particao, "gravacoes": len(pacote["gravacoes"]), "fluxos": len(pacote["fluxos"])}}

    def criar_particao(self, tipo, nome):
        """Cria uma partição vazia no fim das partições de `tipo`. Devolve o motivo, se for recusado."""
        nome = nome.strip() if isinstance(nome, str) else ""
        if motivo := motivo_da_particao(nome):
            return motivo
        if tipo not in TIPOS:
            return "Não foi possível criar a partição."
        with self._trava:
            atual, _ = self._particao(tipo, nome)
            if atual:
                return "Já existe uma partição com esse nome nesta aba."
            try:
                self._organizar(tipo, lambda _, particoes: particoes.append(nome))
            except OSError:
                return "Não foi possível criar a partição."

    def renomear_particao(self, tipo, nome, novo):
        """Troca o nome da partição `nome` das gravações ou dos fluxos (`tipo`) para todos os itens dela, numa só escrita.
        Devolve o motivo, se for recusado."""
        novo = novo.strip() if isinstance(novo, str) else ""
        if motivo := motivo_da_particao(novo):
            return motivo
        with self._trava:
            atual, particoes = self._particao(tipo, nome)
            if not atual:
                return "Essa partição não existe mais."
            if novo.casefold() != atual.casefold() and novo.casefold() in (p.casefold() for p in particoes):
                return "Já existe uma partição com esse nome nesta aba."

            def mudar(itens, particoes):
                particoes[particoes.index(atual)] = novo
                for entrada in itens.values():
                    if isinstance(entrada, dict) and isinstance(entrada.get("particao"), str) and entrada["particao"].casefold() == atual.casefold():
                        entrada["particao"] = novo

            try:
                self._organizar(tipo, mudar)
            except OSError:
                return "Não foi possível renomear a partição."

    def excluir_particao(self, tipo, nome):
        """Apaga uma partição vazia, nunca os itens. Devolve o motivo, se for recusado."""
        with self._trava:
            atual, _ = self._particao(tipo, nome)
            if not atual:
                return "Essa partição não existe mais."
            itens = self.listar()["gravacoes"] if tipo == "gravacao" else self.listar_fluxos()["fluxos"]
            if any(item["particao"] == atual for item in itens):
                return "Só dá para excluir uma partição vazia."

            def mudar(itens, particoes):
                particoes.remove(atual)
                for entrada in itens.values():  # sobra de um item que já não existe não pode voltar com um nome igual
                    if isinstance(entrada, dict) and isinstance(entrada.get("particao"), str) and entrada["particao"].casefold() == atual.casefold():
                        del entrada["particao"]

            try:
                self._organizar(tipo, mudar)
            except OSError:
                return "Não foi possível excluir a partição."

    def mover_item(self, tipo, nome, particao, indice):
        """Leva a gravação ou o fluxo `nome` (ou a lista deles, a Seleção, juntos e nessa ordem) para a partição `particao` (None: nenhuma)
        e para a posição `indice` dela, contada sem os próprios itens. A ordem de todo o destino passa a ficar guardada.
        Devolve o motivo, se for recusado."""
        nomes = [nome] if isinstance(nome, str) else nome
        if (tipo not in TIPOS or type(indice) is not int or indice < 0 or not isinstance(nomes, list) or not nomes
                or not all(isinstance(n, str) for n in nomes) or len(set(nomes)) < len(nomes)):
            return "Não foi possível mover."
        with self._trava:
            itens = self.listar()["gravacoes"] if tipo == "gravacao" else self.listar_fluxos()["fluxos"]
            existentes = {i["nome"] for i in itens}
            if not all(n in existentes for n in nomes):
                return "Esse item não existe mais."
            destino = None
            if particao is not None:
                destino, _ = self._particao(tipo, particao)
                if not destino:
                    return "Essa partição não existe mais."
            ordem = [i["nome"] for i in itens if i["particao"] == destino and i["nome"] not in nomes]
            ordem[indice:indice] = nomes

            def mudar(guardados, _):
                for posicao, n in enumerate(ordem):
                    chave = next((k for k in guardados if k.casefold() == n.casefold()), n)
                    entrada = guardados[chave] if isinstance(guardados.get(chave), dict) else {}
                    guardados[chave] = entrada | {"posicao": posicao}
                    if n in nomes:
                        guardados[chave].pop("particao", None)
                        if destino is not None:
                            guardados[chave]["particao"] = destino

            try:
                self._organizar(tipo, mudar)
            except OSError:
                return "Não foi possível mover. Nada foi alterado."

    def ordenar_particoes(self, tipo, nomes):
        """Guarda a nova ordem das partições de `tipo`: `nomes` tem de ser todas elas, cada uma uma vez. Devolve o motivo, se for recusado."""
        with self._trava:
            _, atuais = self._particao(tipo, None)
            if not isinstance(nomes, list) or sorted(map(str, nomes), key=str.casefold) != sorted(atuais, key=str.casefold) or not all(isinstance(n, str) for n in nomes):
                return "As partições mudaram. Tente de novo."
            nova = [next(p for p in atuais if p.casefold() == n.casefold()) for n in nomes]

            def mudar(_, particoes):
                particoes[:] = nova

            try:
                self._organizar(tipo, mudar)
            except OSError:
                return "Não foi possível mudar a ordem. Nada foi alterado."

    def _particao(self, tipo, nome):
        """(nome como está guardado ou None, partições) da partição `nome` de `tipo`."""
        particoes = self._lido(tipo)[1] if tipo in TIPOS else []
        achada = next((p for p in particoes if isinstance(nome, str) and p.casefold() == nome.casefold()), None)
        return achada, particoes

    def _motivo_do_alvo(self, tipo, nome):
        """Por que a gravação ou o fluxo não pode ser agendado, ou None."""
        arquivo = self._arquivo(nome, self._fluxos if tipo == "fluxo" else None)
        if not arquivo or not arquivo.is_file():
            return "Essa gravação não existe mais." if tipo == "gravacao" else "Esse fluxo não existe mais."
        if tipo == "fluxo":
            try:
                fluxo = ler_fluxo(arquivo)
            except ERROS_DE_LEITURA:
                return "Não foi possível ler o fluxo."
            todos = self._com_os_de_dentro(fluxo["blocos"])
            if any(item["ciclos"] is None for item in gravacoes_de(todos)):
                return 'O fluxo tem uma gravação que roda "até avançar": não dá para agendá-lo.'
            if any(laco["limite"] is None for laco in blocos_de(todos, "repetir_ate")):
                return 'O fluxo tem um "Repetir até" sem limite: dê um limite de voltas ou de tempo a ele para agendá-lo.'

    def _guardar(self, novos, manter=False):
        """Grava os agendamentos e passa a usá-los. Com `manter`, passa a usá-los mesmo se a gravação falhar."""
        try:
            escrever_json(self._arquivo_agendamentos, novos)
        except OSError:
            if manter:
                self._agendamentos = novos
            return False
        self._agendamentos = novos
        return True

    def _achar(self, id):
        return next((a for a in self._agendamentos if a["id"] == id), None)

    def _mudar_agendamento(self, id, campos):
        """Troca `campos` do agendamento (None: exclui). Devolve o motivo, se falhar."""
        if not self._achar(id):
            return "Esse agendamento não existe mais."
        novos = [a | campos if campos is not None and a["id"] == id else a for a in self._agendamentos if campos is not None or a["id"] != id]
        if not self._guardar(novos):
            return "Não foi possível salvar os agendamentos."

    def _visto(self, agendamento, agora):
        """O agendamento com a "proxima" ocorrência que vai mesmo rodar e a "seguinte", que ignora o `pular`."""
        seguinte = proxima = None
        if agendamento["ligado"]:
            seguinte = proxima = agendamentos.proxima(agendamento, max(agendamentos.instante(agendamento["feito_ate"]), agora))
        if seguinte and agendamento["pular"] and agendamentos.instante(agendamento["pular"]) == seguinte:
            proxima = agendamentos.proxima(agendamento, seguinte)
        return deepcopy(agendamento) | {
            "proxima": proxima and proxima.isoformat(),
            "seguinte": seguinte and seguinte.isoformat(),
        }

    def agendamentos(self):
        """Os agendamentos, cada um com "proxima" e "seguinte" (ISO local, ou None)."""
        with self._trava:
            agora = self._dispositivo.hora()
            return [self._visto(a, agora) for a in self._agendamentos]

    def salvar_agendamento(self, dados, id=None):
        """Cria o agendamento ou, com `id`, edita esse. `dados`: hora ("08:00"), dias (0 = segunda) ou data ("2026-12-10"),
        tipo, nome, repeticoes, antecedencia e, se quiser, ligado. Vale a partir de agora. Devolve o motivo, se for recusado."""
        with self._trava:
            agora = self._dispositivo.hora()
            if motivo := agendamentos.motivo(dados, agora):
                return motivo
            antigo = self._achar(id)
            if id is not None and not antigo:
                return "Esse agendamento não existe mais."
            if motivo := self._motivo_do_alvo(dados["tipo"], dados["nome"]):
                return motivo
            ligado = dados["ligado"] if type(dados.get("ligado")) is bool else antigo["ligado"] if antigo else True
            novo = agendamentos.limpo(dados) | {
                "id": id or token_hex(4),
                "ligado": ligado,
                "pular": None,
                "feito_ate": agora.isoformat(),
            }
            while not antigo and self._achar(novo["id"]):  # id curto: confere antes de usar
                novo["id"] = token_hex(4)
            novos = [novo if a["id"] == id else a for a in self._agendamentos] + ([] if antigo else [novo])
            self._esquecer(novo["id"])
            self._avisados = {a for a in self._avisados if a[0] != novo["id"]}
            if not self._guardar(novos):
                return "Não foi possível salvar os agendamentos."

    def excluir_agendamento(self, id):
        """Devolve o motivo, se for recusado."""
        with self._trava:
            return self._mudar_agendamento(id, None)

    def ligar_agendamento(self, id, ligado):
        """Liga ou desliga. Ligar vale a partir de agora. Devolve o motivo, se for recusado."""
        with self._trava:
            agendamento, agora = self._achar(id), self._dispositivo.hora()
            if not agendamento:
                return "Esse agendamento não existe mais."
            self._esquecer(id)
            if not ligado:
                return self._mudar_agendamento(id, {"ligado": False})
            if agendamento["data"] and agendamentos.proxima(agendamento, agora) is None:
                return "Essa data já passou. Edite o agendamento para escolher outra."
            return self._mudar_agendamento(id, {"ligado": True, "pular": None, "feito_ate": agora.isoformat()})

    def pular_agendamento(self, id, pular=True):
        """Não roda só a próxima ocorrência (`pular=False` desfaz); as seguintes rodam normalmente. Devolve o motivo, se for recusado."""
        with self._trava:
            agendamento = self._achar(id)
            if not agendamento:
                return "Esse agendamento não existe mais."
            seguinte = self._visto(agendamento, self._dispositivo.hora())["seguinte"]
            if pular and not seguinte:
                return "Não há próxima ocorrência para pular."
            return self._mudar_agendamento(id, {"pular": seguinte if pular else None})

    def nao_rodar(self, id, ocorrencia):
        """Não roda a ocorrência (ISO local) de um aviso: a que ainda vem é pulada; a que chegou e espera é dada por tratada.
        Devolve o motivo, se já começou, já passou ou deixou de valer."""
        with self._trava:
            agendamento, agora = self._achar(id), self._dispositivo.hora()
            if not agendamento:
                return "Esse agendamento não existe mais."
            try:
                quando = agendamentos.instante(ocorrencia)
            except (TypeError, ValueError):
                return "Essa ocorrência não existe mais."
            if quando > agora:
                if self._visto(agendamento, agora)["seguinte"] != quando.isoformat():
                    return "Essa ocorrência não vai mais rodar."
                return self.pular_agendamento(id)
            if not (agendamento["ligado"] and agendamentos.ultima(agendamento, agora) == quando > agendamentos.instante(agendamento["feito_ate"])):
                return "Essa ocorrência já começou ou já passou."
            self._tratar(id, quando)

    def _renomear_agendamentos(self, tipo, nome, novo):
        """Troca `nome` por `novo` (None: exclui) nos agendamentos do `tipo`."""
        achou = lambda a: a["tipo"] == tipo and a["nome"].casefold() == nome.casefold()  # noqa: E731
        novos = [a | {"nome": novo} if achou(a) else a for a in self._agendamentos if novo or not achou(a)]
        if novos != self._agendamentos and not self._guardar(novos):
            self._notificar("aviso", "Não foi possível atualizar os agendamentos.")

    def conferir_agendamentos(self):
        """Avisa, roda, adia (até 10 minutos) ou cancela os agendamentos. Uma thread o chama a cada segundo."""
        with self._trava:
            if self._fechando:
                return
            if self._aviso_inicial:
                aviso, self._aviso_inicial = self._aviso_inicial, None
                self._notificar("aviso", aviso)
            agora = self._dispositivo.hora()
            self._avisar_antes(agora)
            pendentes = []  # só a ocorrência mais recente de cada um: as outras se perderam
            for a in self._agendamentos:
                quando = a["ligado"] and agendamentos.ultima(a, agora)
                if quando and quando > agendamentos.instante(a["feito_ate"]):
                    pendentes.append((quando, a))
            for quando, a in sorted(pendentes, key=lambda p: p[0]):
                if a["pular"] and agendamentos.instante(a["pular"]) == quando:
                    self._tratar(a["id"], quando)
                    continue
                esperando = self._esperas.get(a["id"], (None, None))
                motivo = None
                if esperando[0] == quando:  # já avisou: o limite de 10 minutos valeu para quando ficou livre
                    if impedimento := self._impedimento(a):
                        self._esquecer(a["id"], impedimento)
                        continue
                    if agora - esperando[1] < AVISO_FINAL:
                        continue
                    if agora - esperando[1] > 2 * AVISO_FINAL:  # o aviso ficou velho: volta a valer o limite, e avisa de novo
                        self._esquecer(a["id"], "o PC estava suspenso")
                        continue
                elif agora - quando > agendamentos.JANELA:
                    motivo = self._motivos.get(a["id"], "o PC ou o app estava desligado")
                elif impedimento := self._impedimento(a):
                    self._motivos[a["id"]] = impedimento
                    continue
                elif a["antecedencia"] and (a["id"] in self._motivos or agora - quando > TOLERANCIA):
                    self._esperas[a["id"]] = quando, agora
                    self._avisar(a, quando, AVISO_FINAL, maiusculas=True)
                    continue
                if not motivo:
                    passos, repeticao, tempo, variaveis, aviso = self._preparar(a["tipo"], a["nome"], a)
                    motivo = aviso and aviso[0].lower() + aviso[1:].rstrip(".")
                if not self._tratar(a["id"], quando) and not motivo:  # gravar antes de rodar: é o que impede rodar em dobro
                    motivo = "não foi possível gravar os agendamentos"
                if motivo:
                    self._notificar("notificacao", {"texto": f"{self._rotulo(a)} não rodou: {motivo}."})
                else:
                    self._iniciar(passos, repeticao, tempo, a["tipo"] == "fluxo", a["nome"], self._rotulo(a), variaveis=variaveis)

    @staticmethod
    def _rotulo(a):
        return f'O agendamento das {int(a["hora"][:2])}:{a["hora"][3:]} de "{a["nome"]}"'

    def _avisar(self, a, quando, falta, maiusculas=False):
        """O balão "vai rodar em ..." com o que falta de verdade; o Windows leva o clique ao "Não rodar desta vez"."""
        segundos = math.ceil(falta.total_seconds())
        n, unidade = (math.ceil(segundos / 60), "minuto") if segundos >= 60 else (segundos, "segundo")
        texto = f"{self._rotulo(a)} vai rodar em {n} {unidade}{'s' * (n > 1)}."
        dados = {"texto": texto.upper() if maiusculas else texto, "agendamento": a["id"], "ocorrencia": quando.isoformat()}
        self._notificar("notificacao", dados)

    def _avisar_antes(self, agora):
        """Avisa na antecedência escolhida e de novo a 30 segundos, nunca de um desligado ou pulado (`_visto`)."""
        self._avisados = {k for k in self._avisados if k[1] > agora}
        for a in self._agendamentos:
            proxima = a["antecedencia"] and self._visto(a, agora)["proxima"]
            if not proxima:
                continue
            quando = agendamentos.instante(proxima)
            falta = quando - agora
            qual = "final" if falta <= AVISO_FINAL else "antes" if falta <= timedelta(minutes=a["antecedencia"]) else None
            if qual and (a["id"], quando, qual) not in self._avisados:
                self._avisados.add((a["id"], quando, qual))
                self._avisar(a, quando, falta, maiusculas=qual == "final")

    def _impedimento(self, agendamento):
        """O que impede de executar agora, ou None."""
        if self._marcando:
            return "estava marcando na tela"
        if self._em_edicao(agendamento["tipo"], agendamento["nome"]):
            return "o fluxo estava aberto no editor"
        if self._dispositivo.tela_bloqueada():
            return "a tela estava bloqueada"
        if self._etapas is not None:
            return "uma gravação estava em andamento"
        if self._execucao:
            return "outra execução estava em andamento"
        if self._sem_nome:
            return "uma gravação sem nome estava esperando"

    def _esquecer(self, id, motivo=None):
        """Esquece a espera de 30 s do agendamento e o que o impediu; com `motivo`, é ele que passa a valer."""
        self._esperas.pop(id, None)
        self._motivos.pop(id, None)
        if motivo:
            self._motivos[id] = motivo

    def _tratar(self, id, quando):
        """Dá a ocorrência por tratada (rodou, cancelou ou pulou) e grava. Na memória vale mesmo se a gravação falhar,
        para não repetir; um de data única fica desligado."""
        a = self._achar(id)
        pular = a["pular"] if a["pular"] and agendamentos.instante(a["pular"]) > quando else None
        self._esquecer(id)
        return self._guardar(
            [a | {"feito_ate": quando.isoformat(), "pular": pular, "ligado": a["ligado"] and bool(a["dias"])} if b is a else b for b in self._agendamentos],
            manter=True,
        )

    def janela_voltou(self):
        """Abrir o app durante a gravação a termina: os cliques nele não fazem parte da tarefa."""
        with self._trava:
            if self._etapas is not None:
                self._terminar_gravacao(pelo_app=True)

    def procurar_atualizacao(self):
        if nova := atualizacao.procurar(VERSAO, self._abrir_url):
            self._versao_nova = nova
            self._notificar("atualizacao", {"versao": nova["versao"]})

    def versao_nova(self):
        return self._versao_nova and self._versao_nova["versao"]

    def atualizar(self):
        """Baixa e instala a versão nova; o andamento chega em "atualizacao". Devolve o motivo, se não dá para atualizar agora."""
        with self._trava:
            if not self._versao_nova:
                return "Não há versão nova."
            if motivo := self._motivo_para_nao_atualizar():
                return motivo
            if not self._baixando:
                self._baixando = True
                Thread(target=self._atualizar, daemon=True).start()

    def _motivo_para_nao_atualizar(self):
        if self._etapas is not None or self._execucao:
            return "Não dá para atualizar durante uma gravação ou execução."
        if self._sem_nome:
            return f"{self._pendencia()} antes de atualizar."

    def _atualizar(self):
        arquivo = self._config.with_name("atualizacao.exe")
        try:
            atualizacao.baixar(
                self._versao_nova, arquivo, lambda p: self._notificar("atualizacao", {"progresso": p}), self._abrir_url
            )
            with self._trava:
                erro = self._motivo_para_nao_atualizar()  # começou durante o download
            if not erro and self._instalar(arquivo) is False:
                erro = "O app não pôde fechar para atualizar. Tente de novo."
        except Exception:
            erro = "Não foi possível atualizar. Verifique a internet e tente de novo."
        self._baixando = False
        if erro:
            self._notificar("atualizacao", {"erro": erro})

    def descartar(self):
        self._sem_nome = None

    def fechar(self):
        """Diz se o app pode fechar sem perder uma gravação."""
        with self._trava:
            self._fechando = True  # nenhum agendamento começa daqui em diante
            execucao = self._execucao
            if self._marcando:
                self._terminar_marcacao({"cancelada": True})
        if execucao:
            self._pedir_parada()
            execucao.join()  # sem segurar a trava: a execução a pede ao terminar
        if self._registro:
            self._registro.esperar(1)  # a foto em andamento não pode segurar o fechamento
        with self._trava:
            if self._etapas is not None:
                self._terminar_gravacao(pelo_app=True)
            if self._sem_nome:
                self._notificar("aviso", "Salve ou descarte a gravação antes de fechar.")
            self._fechando = not self._sem_nome
            return self._fechando

    def _ao_atalho(self, nome):
        if nome == "gravar":
            self.gravar()
        elif nome == "executar":
            self.executar()
        elif nome == "avancar":
            self._avancar()

    def _escolhido(self, qual, atalho):
        """Roda numa thread do dispositivo: valida, aplica e salva o atalho que o usuário apertou."""
        with self._trava:
            repetido = next((k for k, a in self._atalhos.items() if k != qual and mesmo_atalho(atalho, a)), None)
            if digita(atalho):
                erro = "Teclas usadas para digitar ou editar texto precisam de Ctrl ou Alt."
            elif repetido:
                erro = f"Esse atalho já é o de {NOMES_DOS_ATALHOS[repetido]}."
            elif not self._dispositivo.atalho_livre(atalho):
                erro = "Esse atalho já é usado por outro programa."
            else:
                erro = None
                novos = self._atalhos | {qual: atalho}
                try:
                    escrever_json(self._config, ler_config(self._config) | {"atalhos": novos})
                except OSError:
                    erro = "Não foi possível salvar o atalho."
                else:
                    self._atalhos = novos
                    self._dispositivo.definir_atalhos(novos, self._ao_atalho)
            self._notificar("atalho", {"atalhos": self._atalhos, "erro": erro})

    def _tempo(self):
        return round(self._dispositivo.agora() - self._inicio, 4)

    def _terminar_gravacao(self, pelo_app=False):
        self._dispositivo.parar_captura()
        resolucao = self._dispositivo.resolucao()  # a escolhida, antes de restaurar
        if self._trocou_ao_gravar:
            self._trocou_ao_gravar = False
            with suppress(Exception):
                self._dispositivo.restaurar_resolucao()
        duracao = self._tempo()
        # um hook em andamento ainda pode acrescentar uma etapa depois do fim
        etapas, self._etapas = [etapa for etapa in self._etapas if etapa["tempo"] <= duracao], None
        etapas = arrumar(sem_ultimo_gesto(etapas) if pelo_app else etapas, duracao)
        if not etapas:
            self._notificar("fim", {"aviso": "Nada foi gravado."})
            return
        self._sem_nome = {
            "resolucao": resolucao,
            "escala": self._dispositivo.escala(),
            "duracao": duracao,
            "ajustes": {"velocidade": 1, "ciclos": None},
            "etapas": etapas,
        }
        self._notificar("fim", {"substituir": self._destino} if self._destino else {"nomear": True})

    def _rodar(self, passos, repeticao, tempo, parar, interromper, janela, agendado=None, ponto=None, comeco=(0, 0), variaveis=()):
        # A espera desiste ao parar: fechar() ocupa a thread de que a janela precisa para sair da frente.
        while janela and not janela.done() and not parar.wait(0.01):
            pass
        presas, aviso, registro = {}, {}, self._registro
        resolucao = self._dispositivo.resolucao()
        resultado, motivo = "terminou", None
        try:
            self._tocar(passos, repeticao, tempo, parar, interromper, presas, ponto, comeco, variaveis)
            if parar.is_set():
                resultado = "interrompida"
            elif ponto:  # só o fim normal (também pelo tempo) apaga; parar e erro deixam o ponto
                with suppress(OSError):
                    ponto.unlink()
        except Exception as erro:
            aviso = {"aviso": f"{agendado or 'A execução'} parou por um erro: {erro}"}
            resultado, motivo = "erro", str(erro)
        self._soltar(presas)
        shutil.rmtree(self._temporarios, ignore_errors=True)
        if self._dispositivo.resolucao() != resolucao:  # terminou, parou, deu erro ou o app está fechando
            with suppress(Exception):
                self._dispositivo.restaurar_resolucao()
        if registro:
            registro.terminar(resultado, motivo)
        with self._trava:
            self._execucao = None
        self._notificar("fim", aviso | ({"agendado": True} if agendado else {}))

    def _soltar(self, presas):
        for etapa in presas.values():
            with suppress(Exception):  # um soltar que falha não pode impedir os outros
                self._dispositivo.enviar(etapa | {"pressionar": False})
        presas.clear()

    def _tocar(self, passos, repeticao, tempo, parar, interromper, presas, ponto=None, comeco=(0, 0), variaveis=()):
        """`passos`: a fila de blocos de `com_dados`. Cada ciclo começa no fim previsto do anterior, sem acumular atraso.
        Com `tempo` (segundos), nenhum ciclo novo começa depois dele, contado do início pelo relógio do dispositivo.
        Com `ponto` (arquivo), ao começar cada bloco da fila guarda onde está; `comeco`: (bloco, repetição) por onde começar."""
        self._variaveis, self._prints = self._variaveis_de(variaveis), {}
        inicio = self._dispositivo.agora()
        ex = SimpleNamespace(parar=parar, interromper=interromper, presas=presas, inicio=inicio, limite=tempo and inicio + tempo, avancou=False, ate=0, pilha=[self._nome_em_execucao] if self._em_fluxo else [])
        primeiro, repeticao_inicial = comeco
        for n in count(repeticao_inicial) if repeticao is None else range(repeticao_inicial, repeticao):
            for i, bloco in enumerate(passos):
                if n == repeticao_inicial and i < primeiro:
                    continue
                if ex.avancou:
                    self._depois_de_avancar(ex)
                if ponto:
                    with suppress(OSError):  # sem o ponto a execução segue; só não dá para continuar depois
                        self._pontos.mkdir(exist_ok=True)
                        escrever_json(ponto, {"bloco": i, "repeticao": n})
                if self._bloco(bloco, ex):
                    return

    def _variaveis_de(self, variaveis):
        """As variáveis de um fluxo prontas para a execução, cada uma no valor inicial; o valor segue entre as repetições."""
        por_nome = {v["nome"].casefold(): v for v in variaveis}
        prontas = [  # "hoje" e "agora": o relógio de agora, lido uma vez; os arrays só valem pelos itens de quem os percorre
            com_valores_de_trabalho(v, self._dispositivo.hora()) | ({"itens": [TIPOS_DE_VARIAVEL[v["tipo"]][3](i) for i in itens_do_array(por_nome[v["array"].casefold()], por_nome)]} if v["regra"] == "percorrer" else {})
            for v in variaveis if v["regra"] not in ARRAYS
        ]
        return {v["nome"].casefold(): [v, valor_inicial(v)] for v in prontas}

    def _depois_de_avancar(self, ex):
        """O bloco seguinte a um avançar só começa quando o usuário solta o atalho; se não há seguinte, não espera."""
        ex.avancou = False
        self._soltar(ex.presas)
        self._dispositivo.esperar_soltar(ex.interromper)
        ex.inicio = self._dispositivo.agora()

    def _bloco(self, bloco, ex):
        """Executa um bloco. Devolve True se a execução acabou (parada ou tempo de execução esgotado)."""
        if bloco["tipo"] == "gravacao":
            return self._gravacao(bloco, ex) or self._pausar(ex)
        if ex.parar.is_set() or ex.limite and self._dispositivo.agora() >= ex.limite:
            return True
        if bloco["tipo"] == "decisao":
            return self._decisao(bloco, ex)
        if bloco["tipo"] == "repetir":
            return self._repetir(bloco, ex)
        if bloco["tipo"] == "repetir_ate":
            return self._repetir_ate(bloco, ex)
        if bloco["tipo"] == "fluxo":
            return self._fluxo(bloco, ex)
        if bloco["tipo"] == "esperar":
            self._dispositivo.esperar(self._dispositivo.agora() + bloco["segundos"], ex.interromper)
            ex.avancou = ex.interromper.is_set()  # o avançar encerra a espera
        else:
            getattr(self, f"_acao_{bloco['tipo']}")(bloco, ex)
        ex.interromper.clear()  # um avançar fora de uma espera não faz nada; só depois confere `_parar`: um parar simultâneo acende o evento de novo
        ex.inicio = self._dispositivo.agora()  # a gravação seguinte não corre atrás do tempo gasto aqui
        return ex.parar.is_set() or bloco["tipo"] != "esperar" and self._pausar(ex)  # o "Esperar" já é uma pausa

    def _pausar(self, ex):
        """A pausa ao fim de um bloco de fluxo; um avançar a encerra, e depois do avançar de uma gravação ela não acontece. Devolve True se a execução parou."""
        if not self._em_fluxo or not self._pausa or ex.avancou:
            return False
        self._dispositivo.esperar(self._dispositivo.agora() + self._pausa, ex.interromper)
        if ex.interromper.is_set():  # o avançar encerra só a pausa: no "Repetir até", `ex.avancou` encerraria o laço
            ex.interromper.clear()  # só depois confere `_parar`: um parar simultâneo acende o evento de novo
            if ex.parar.is_set():
                return True
            self._dispositivo.esperar_soltar(ex.interromper)  # o bloco seguinte só começa quando o usuário solta o atalho
            ex.interromper.clear()
            if ex.parar.is_set():
                return True
        ex.inicio = self._dispositivo.agora()  # a gravação seguinte não corre atrás da pausa
        return False

    def _fluxo(self, bloco, ex):
        """Roda o fluxo de dentro uma vez, lido agora, com as variáveis dele. Um erro lá dentro diz o fluxo. Devolve True se a execução acabou."""
        nome = bloco["nome"]
        if nome.casefold() in (n.casefold() for n in ex.pilha):
            raise RuntimeError(f"Um fluxo não pode conter a si mesmo: {' › '.join([*ex.pilha, nome])}.")
        try:
            fluxo = ler_fluxo(self._fluxos / f"{nome}.json")
        except FileNotFoundError:
            raise RuntimeError(f'O fluxo "{nome}" não existe mais.') from None
        except ERROS_DE_LEITURA:
            raise RuntimeError(f'O fluxo "{nome}" está danificado.') from None
        passos, aviso = self._abrir(nome, fluxo, ex.pilha)  # a reserva: o arquivo pode ter mudado depois da conferência do começo
        if aviso:
            raise ErroNoFluxo(aviso)  # o aviso já diz o fluxo
        variaveis = fluxo.get("variaveis", [])
        if "valores" in bloco:  # o fluxo de dentro pode ter mudado fora do app desde que o bloco foi salvo
            if motivo := motivo_dos_valores(bloco["valores"], variaveis):
                raise ErroNoFluxo(f'Valores próprios do fluxo "{nome}": {motivo}')
            variaveis = com_valores_proprios(variaveis, bloco["valores"])
        if "lacos" in bloco:
            if motivo := motivo_dos_lacos(bloco["lacos"], fluxo["blocos"]):
                raise ErroNoFluxo(f'Valores próprios do fluxo "{nome}": {motivo}')
            passos = com_lacos_proprios(passos, bloco["lacos"])
        if "imagens" in bloco:
            if motivo := motivo_das_condicoes(bloco["imagens"], fluxo["blocos"]):
                raise ErroNoFluxo(f'Valores próprios do fluxo "{nome}": {motivo}')
            passos = com_condicoes_proprias(passos, bloco["imagens"], self._fluxos / ex.pilha[-1])  # as imagens ficam com o fluxo que tem o bloco
        registro, fora, prints_fora = self._registro, self._variaveis, self._prints
        if registro:
            registro.fluxo(nome)
        ex.pilha.append(nome)
        self._variaveis, self._prints = self._variaveis_de(variaveis), {}
        try:
            return self._fila(passos, ex)
        except ErroNoFluxo:  # só o fluxo mais de dentro
            raise
        except Exception as erro:
            raise ErroNoFluxo(f'No fluxo "{nome}": {erro}') from erro
        finally:
            ex.pilha.pop()
            for foto in self._prints.values():
                foto[0].unlink(missing_ok=True)
            self._variaveis, self._prints = fora, prints_fora
            if registro:
                registro.sair_do_fluxo()
            ex.inicio = self._dispositivo.agora()

    def _decisao(self, bloco, ex):
        """Avalia as condições, anota a decisão no histórico e executa o ramo escolhido. Devolve True se a execução acabou."""
        verdadeiro = JUNCOES[bloco["juncao"]](self._avaliar(c) for c in bloco["condicoes"])
        ramo = "entao" if verdadeiro else "senao"
        if self._registro:
            juntar = f" {bloco['juncao']} "
            texto = juntar.join(CONDICOES[c["tipo"]][2](c) for c in bloco["condicoes"])
            self._registro.decisao(texto, verdadeiro, ramo)
        ex.inicio = self._dispositivo.agora()  # a gravação seguinte não corre atrás do tempo gasto aqui
        return self._fila(bloco[ramo], ex)

    def _fila(self, blocos, ex):
        """Executa a fila de dentro de um bloco. Devolve True se a execução acabou."""
        for filho in blocos:
            if ex.avancou:
                if ex.ate:  # o avançar encerra o "Repetir até" em que está: o resto do corpo não roda
                    return False
                self._depois_de_avancar(ex)
            if self._bloco(filho, ex):
                return True
        return False

    def _repetir(self, bloco, ex):
        for _ in range(bloco["vezes"]):
            if self._fila(bloco["blocos"], ex):
                return True
            if ex.avancou and ex.ate:
                break
        return False

    def _repetir_ate(self, bloco, ex):
        ex.ate += 1
        try:
            fim = self._voltas_do_repetir_ate(bloco, ex)
        finally:
            ex.ate -= 1
        if ex.avancou and ex.ate:  # o avançar valeu só para este; um "Repetir até" de fora segue
            self._depois_de_avancar(ex)
        return fim

    def _voltas_do_repetir_ate(self, bloco, ex):
        """Testa as condições antes de cada volta e sai quando dão verdadeiro. Com o corpo vazio, testa no máximo duas vezes por segundo.
        O limite atingido para a execução com erro. Devolve True se a execução acabou."""
        dispositivo, registro, limite = self._dispositivo, self._registro, bloco["limite"] or {}
        inicio, voltas = dispositivo.agora(), 0
        texto = f" {bloco['juncao']} ".join(CONDICOES[c["tipo"]][2](c) for c in bloco["condicoes"])
        while True:
            if ex.parar.is_set() or ex.limite and dispositivo.agora() >= ex.limite:
                return True
            testou = dispositivo.agora()
            if JUNCOES[bloco["juncao"]](self._avaliar(c) for c in bloco["condicoes"]):
                registro and registro.laco(f"Repetir até {texto}: saiu depois de {voltas} volta(s)")
                return False
            if "voltas" in limite and voltas >= limite["voltas"]:
                motivo = f"o \"Repetir até {texto}\" chegou ao limite de {limite['voltas']} volta(s) sem as condições darem verdadeiro"
            elif "segundos" in limite and dispositivo.agora() - inicio >= limite["segundos"]:
                motivo = f"o \"Repetir até {texto}\" chegou ao limite de {limite['segundos']} segundo(s) sem as condições darem verdadeiro"
            else:
                motivo = None
            if motivo:
                registro and registro.laco(f"Repetir até: limite atingido, {motivo}")
                raise LimiteDoLaco(motivo)
            if bloco["blocos"]:
                if self._fila(bloco["blocos"], ex):
                    return True
            else:
                dispositivo.esperar(testou + ESPERA_DO_LACO, ex.interromper)
                ex.avancou = ex.interromper.is_set()
                ex.interromper.clear()  # só depois confere `_parar`: um parar simultâneo acende o evento de novo
            voltas += 1
            if ex.avancou:  # o avançar encerra o "Repetir até" e segue
                registro and registro.laco(f"Repetir até {texto}: encerrado pelo atalho de avançar depois de {voltas} volta(s)")
                return ex.parar.is_set()

    def _avaliar(self, condicao):
        """O valor da condição agora, já com a negação. Uma condição nova ganha o seu `_condicao_<tipo>` (e entra em CONDICOES)."""
        return bool(getattr(self, f"_condicao_{condicao['tipo']}")(condicao)) != condicao["negar"]

    def _condicao_app(self, condicao):
        """O executável está aberto (com janela, mesmo minimizada), sem diferenciar maiúsculas?"""
        return condicao["app"].casefold() in {n.casefold() for n in self._dispositivo.executaveis_abertos()}

    def _condicao_cor(self, condicao):
        """A cor do ponto marcado (ou de onde o cursor está) difere do hexadecimal no máximo pela tolerância em cada canal?"""
        dispositivo = self._dispositivo
        if "resolucao" in condicao and condicao["resolucao"] != dispositivo.resolucao():  # só na execução; "Testar agora" olha a tela de agora
            dispositivo.trocar_resolucao(*condicao["resolucao"])
        x, y = (condicao["x"], condicao["y"]) if condicao["onde"] == "ponto" else dispositivo.posicao_do_cursor()
        esperada = bytes.fromhex(condicao["cor"][1:])
        return all(abs(a - b) <= condicao["tolerancia"] for a, b in zip(dispositivo.cor_do_pixel(x, y), esperada))

    def _condicao_imagem(self, condicao):
        """Pelo menos `semelhanca` % dos pixels da área marcada estão dentro da tolerância por canal do print de referência?
        No modo "existe", de um pedaço da área do tamanho da referência, em qualquer lugar dela."""
        dispositivo = self._dispositivo
        if "resolucao" in condicao and condicao["resolucao"] != dispositivo.resolucao():  # só na execução; "Testar agora" olha a tela de agora
            dispositivo.trocar_resolucao(*condicao["resolucao"])
        area = [condicao[k] for k in ("x", "y", "largura", "altura")]
        if "temporario" in condicao:
            if not (foto := self._prints.get(condicao["temporario"])):
                raise RuntimeError(f"O print temporário {condicao['temporario']} ainda não foi tirado.")
            return dispositivo.semelhanca_do_print(foto[0], area, TOLERANCIA_DA_IMAGEM, foto[1]) >= condicao["semelhanca"] / 100
        if condicao.get("modo") == "existe":
            return dispositivo.procurar_imagem(Path(condicao["arquivo"]), area, TOLERANCIA_DA_IMAGEM, condicao["semelhanca"] / 100) is not None
        return dispositivo.semelhanca(Path(condicao["arquivo"]), area, TOLERANCIA_DA_IMAGEM) >= condicao["semelhanca"] / 100

    def _condicao_variavel(self, condicao):
        """A variável está como a condição diz em relação ao valor fixo ou à outra variável?"""
        valor = lambda nome: self._variaveis[nome.casefold()][1]  # noqa: E731
        ler = TIPOS_DE_VARIAVEL[self._variaveis[condicao["variavel"].casefold()][0]["tipo"]][3]
        return OPERADORES[condicao["operador"]](valor(condicao["variavel"]), ler(condicao["valor"]) if "valor" in condicao else valor(condicao["outra"]))

    def _condicao_texto(self, condicao):
        """O OCR do Windows lê o texto procurado na tela inteira (ou na área marcada), sem diferenciar maiúsculas nem espaços extras?"""
        dispositivo = self._dispositivo
        if "resolucao" in condicao and condicao["resolucao"] != dispositivo.resolucao():  # só na execução; "Testar agora" olha a tela de agora
            dispositivo.trocar_resolucao(*condicao["resolucao"])
        area = [condicao[k] for k in ("x", "y", "largura", "altura")] if condicao["onde"] == "area" else None
        return sem_espacos_extras(condicao["texto"]) in sem_espacos_extras(dispositivo.ler_texto(area))

    def _acao_clique(self, bloco, ex):
        if bloco["resolucao"] != self._dispositivo.resolucao():  # a troca acontece entre um bloco e outro, como nas gravações
            self._dispositivo.trocar_resolucao(*bloco["resolucao"])
        x, y = bloco["x"], bloco["y"]
        self._dispositivo.enviar({"tipo": "movimento", "x": x, "y": y})
        for _ in range(2 if bloco["duplo"] else 1):
            for pressionar in (True, False):
                etapa = {"tipo": "botao", "botao": bloco["botao"], "pressionar": pressionar, "x": x, "y": y}
                self._dispositivo.enviar(etapa)
                if pressionar:  # o que ficar apertado por um erro no meio é solto no fim da execução
                    ex.presas[identidade(etapa)] = etapa
                    if self._registro:
                        self._registro.clique(x, y)
                else:
                    ex.presas.pop(identidade(etapa), None)

    def _acao_clicar_em(self, bloco, ex):
        """Procura a imagem ou o texto (no máximo duas vezes por segundo) até o prazo e clica no centro do que achou; sem achar, a execução para com erro."""
        dispositivo = self._dispositivo
        if "resolucao" in bloco and bloco["resolucao"] != dispositivo.resolucao():  # o texto na tela inteira não tem resolução
            dispositivo.trocar_resolucao(*bloco["resolucao"])
        area = [bloco[k] for k in ("x", "y", "largura", "altura")] if marcada_na_tela(bloco) else None
        if bloco["modo"] == "texto":
            procurar = lambda: achar_texto(dispositivo.ler_linhas(area), bloco["texto"])  # noqa: E731
            o_que = f"o texto “{bloco['texto']}” " + (f"na área em {bloco['x']}, {bloco['y']}" if area else "na tela")
        else:
            arquivo = Path(bloco["arquivo"])
            largura, altura = struct.unpack(">II", arquivo.read_bytes()[16:24])  # o tamanho vem do cabeçalho do PNG
            achado = lambda: dispositivo.procurar_imagem(arquivo, area, TOLERANCIA_DA_IMAGEM, bloco["semelhanca"] / 100)  # noqa: E731
            procurar = lambda: (a := achado()) and (a[0] + largura // 2, a[1] + altura // 2)  # noqa: E731
            o_que = f"a imagem na área em {bloco['x']}, {bloco['y']}"
        fim = dispositivo.agora() + bloco["prazo"]
        while True:
            testou = dispositivo.agora()
            if centro := procurar():
                return self._acao_clique(bloco | {"x": centro[0], "y": centro[1], "resolucao": dispositivo.resolucao()}, ex)
            if testou >= fim or ex.parar.is_set() or ex.limite and testou >= ex.limite:
                break
            dispositivo.esperar(min(testou + ESPERA_DO_LACO, fim), ex.interromper)
            if ex.interromper.is_set():  # o avançar e o parar cortam a espera
                ex.avancou = not ex.parar.is_set()
                return
        if not ex.parar.is_set() and not (ex.limite and testou >= ex.limite):
            raise RuntimeError(f"não achou {o_que} em {bloco['prazo']:g} s")

    def _acao_teclas(self, bloco, ex):
        atalho = bloco["atalho"]
        todas = [*(vk for m, vk in MODIFICADOR_DA_TECLA.items() if m in atalho["modificadores"]), atalho["vk"]]
        for pressionar, vks in ((True, todas), (False, todas[::-1])):  # modificadores primeiro; a soltura, na ordem inversa
            for vk in vks:
                etapa = {"tipo": "tecla", "vk": vk, "scan": 0, "estendida": vk == atalho["vk"] and vk in TECLAS_ESTENDIDAS, "pressionar": pressionar}
                self._dispositivo.enviar(etapa)
                # o que ficar apertado por um erro no meio é solto no fim da execução, como numa gravação
                if pressionar:
                    ex.presas[identidade(etapa)] = etapa
                else:
                    ex.presas.pop(identidade(etapa), None)

    def _com_valores(self, texto):
        """O texto com cada `{nome}` trocado pelo valor que a variável tem agora."""
        def valor(m):
            v, atual = self._variaveis[m[1].casefold()]
            return TIPOS_DE_VARIAVEL[v["tipo"]][1](atual)

        return USO_DE_VARIAVEL.sub(valor, texto)

    def _acao_proximo(self, bloco, ex):
        estado = self._variaveis[bloco["variavel"].casefold()]
        estado[1] = proximo_valor(*estado)

    def _acao_texto(self, bloco, ex):
        unidades = self._com_valores(bloco["texto"]).encode("utf-16-le")  # um pacote por unidade UTF-16: o que passa de U+FFFF vai em dois
        for i in range(0, len(unidades), 2):
            for pressionar in (True, False):
                self._dispositivo.enviar({"tipo": "tecla", "vk": VK_PACKET, "scan": int.from_bytes(unidades[i : i + 2], "little"), "estendida": False, "pressionar": pressionar})

    def _acao_rolar(self, bloco, ex):
        for _ in range(bloco["cliques"]):
            self._dispositivo.enviar({"tipo": "roda", "dy": 120 if bloco["direcao"] == "cima" else -120})

    def _acao_print(self, bloco, ex):
        if "temporario" in bloco:  # a tela inteira, num arquivo da execução: o mesmo nome troca o anterior
            if antigo := self._prints.pop(bloco["temporario"], None):
                antigo[0].unlink(missing_ok=True)
            self._temporarios.mkdir(parents=True, exist_ok=True)
            if "resolucao" in bloco and bloco["resolucao"] != self._dispositivo.resolucao():  # a mesma que a condição vai usar
                self._dispositivo.trocar_resolucao(*bloco["resolucao"])
            self._prints[bloco["temporario"]] = (foto := self._temporarios / f"{next(self._numeros)}.png"), self._dispositivo.guardar_print(foto)
            return
        pasta = (self._documentos or self._dispositivo.documentos()).joinpath(*PRINTS, ex.pilha[-1])  # o fluxo que tem o bloco, como se rodasse sozinho
        pasta.mkdir(parents=True, exist_ok=True)
        # o valor de uma variável pode trazer / e : (data, hora) ou qualquer coisa (String): o nome preenchido é que vira arquivo
        nome = (PROIBIDO_EM_ARQUIVO.sub("-", self._com_valores(bloco["nome"]))[:100].rstrip(". ") or "print") if "nome" in bloco else self._dispositivo.hora().strftime("%Y-%m-%d %H-%M-%S")
        arquivo, n = pasta / f"{nome}.png", 1
        while arquivo.exists():  # dois prints no mesmo segundo
            n += 1
            arquivo = pasta / f"{nome} ({n}).png"
        self._dispositivo.guardar_print(arquivo)

    def _gravacao(self, bloco, ex):
        dados, velocidade, ciclos = bloco["dados"], bloco["velocidade"], bloco["ciclos"]
        for _ in count() if ciclos is None else range(ciclos):
            if ex.limite and self._dispositivo.agora() >= ex.limite:
                return True
            if dados["resolucao"] != self._dispositivo.resolucao():  # a troca acontece entre uma gravação e outra
                self._dispositivo.trocar_resolucao(*dados["resolucao"])
                ex.inicio = self._dispositivo.agora()  # a troca demora: o ciclo começa depois dela
            ex.inicio = self._ciclo(dados, velocidade, ex.inicio, ex.interromper, ex.presas)
            if not ex.interromper.is_set():
                continue
            ex.interromper.clear()  # só depois confere `_parar`: um parar simultâneo acende o evento de novo
            if ex.parar.is_set():
                return True
            ex.avancou = True  # o avançar encerra esta gravação
            return False
        return False

    def _ciclo(self, dados, velocidade, inicio, interromper, presas):
        """Uma passada pela gravação a partir de `inicio`. Devolve onde o próximo ciclo começa."""
        dispositivo = self._dispositivo
        for etapa in dados["etapas"]:
            dispositivo.esperar(inicio + etapa["tempo"] / velocidade, interromper)
            if interromper.is_set():
                return inicio
            dispositivo.enviar(etapa)
            if "pressionar" in etapa:
                if etapa["pressionar"]:
                    presas[identidade(etapa)] = etapa
                    if etapa["tipo"] == "botao" and self._registro:
                        self._registro.clique(etapa["x"], etapa["y"])
                else:
                    presas.pop(identidade(etapa), None)
        fim = inicio + dados["duracao"] / velocidade
        dispositivo.esperar(fim, interromper)
        return fim
