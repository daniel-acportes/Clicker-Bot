"""O editor e o App aceitam os mesmos valores. Os limites dos campos do editor (no HTML e em LIMITES) e a regra de "o fluxo tem
pontos marcados" (temPontos) são conferidos contra as regras do Python: quem mudar um lado fica sabendo do outro por aqui."""

from clicker_bot import ai
from clicker_bot.regras import bloco_valido, limite_valido, motivo_da_variavel, tem_pontos, vezes_validas
from test_ai import bloco_ai
from test_tela_editor import pronto

GRAVACAO = {"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": 1}
CLICAR_EM_TEXTO = {"tipo": "clicar_em", "modo": "texto", "botao": "left", "duplo": False, "prazo": 1, "texto": "ok", "onde": "tela"}
CLICAR_EM_IMAGEM = CLICAR_EM_TEXTO | {"modo": "imagem", "x": 0, "y": 0, "largura": 10, "altura": 10, "referencia": "0123456789abcdef.png", "semelhanca": 90}
del CLICAR_EM_IMAGEM["texto"], CLICAR_EM_IMAGEM["onde"]

# campo numérico do editor -> o bloco com o valor dele, para o Python dizer se aceita
NUMEROS = {
    "ciclos": lambda n: GRAVACAO | {"ciclos": n},
    "velocidade": lambda n: GRAVACAO | {"velocidade": n},
    "segundos": lambda n: {"tipo": "esperar", "segundos": n},
    "cliques": lambda n: {"tipo": "rolar", "direcao": "cima", "cliques": n},
    "vezes": lambda n: {"tipo": "repetir", "vezes": n, "blocos": []},
    "prazo-clicar": lambda n: CLICAR_EM_TEXTO | {"prazo": n},
    "prazo-ai": lambda n: bloco_ai(prazo=n * 60),
    "semelhanca-clicar": lambda n: CLICAR_EM_IMAGEM | {"semelhanca": n},
}
# campo de texto do editor -> o bloco com o texto dele
TEXTOS = {
    "texto": lambda t: {"tipo": "texto", "texto": t},
    "texto-clicar": lambda t: CLICAR_EM_TEXTO | {"texto": t},
    "nome-print": lambda t: {"tipo": "print", "nome": t},
    "nome-temporario": lambda t: {"tipo": "print", "temporario": t},
    "laco-editavel-nome": lambda t: {"tipo": "repetir", "vezes": 1, "blocos": [], "editavel": t},
}


def numero(texto):
    n = float(texto)
    return int(n) if n.is_integer() else n


def decisao(*condicoes, entao=()):
    return {"tipo": "decisao", "condicoes": list(condicoes), "entao": list(entao), "senao": []}


# só os campos que as duas regras olham: o tipo, onde (ponto, área, tela, cursor) e o modo do "Clicar em"
AMOSTRAS = [
    [],
    [GRAVACAO, {"tipo": "esperar", "segundos": 1}],
    [{"tipo": "clique"}],
    [CLICAR_EM_TEXTO],
    [CLICAR_EM_TEXTO | {"onde": "area"}],
    [CLICAR_EM_IMAGEM],
    [decisao({"tipo": "cor", "onde": "ponto"})],
    [decisao({"tipo": "cor", "onde": "cursor"})],
    [decisao({"tipo": "imagem"})],
    [decisao({"tipo": "texto", "onde": "tela"})],
    [decisao({"tipo": "texto", "onde": "area"})],
    [decisao({"tipo": "app"}, {"tipo": "variavel"})],
    [{"tipo": "repetir_ate", "condicoes": [{"tipo": "imagem"}], "blocos": []}],
    [{"tipo": "repetir", "blocos": [decisao({"tipo": "app"}, entao=[{"tipo": "clique"}])]}],
]


def test_o_minimo_e_o_maximo_de_cada_campo_sao_os_do_app(abrir_editor):
    pagina = pronto(abrir_editor())
    for campo, bloco in NUMEROS.items():
        minimo, maximo, passo = (numero(pagina.locator(f"#{campo}").get_attribute(a)) for a in ("min", "max", "step"))
        assert bloco_valido(bloco(minimo)) and bloco_valido(bloco(maximo)), campo
        assert not bloco_valido(bloco(minimo - passo)) and not bloco_valido(bloco(maximo + passo)), campo


def test_o_tamanho_de_cada_campo_de_texto_e_o_do_app(abrir_editor):
    pagina = pronto(abrir_editor())
    for campo, bloco in TEXTOS.items():
        n = int(pagina.locator(f"#{campo}").get_attribute("maxlength"))
        assert bloco_valido(bloco("a" * n)) and not bloco_valido(bloco("a" * (n + 1))), campo
    n = int(pagina.locator("#variavel-nome").get_attribute("maxlength"))
    variavel = lambda nome: {"nome": nome, "tipo": "int", "regra": "fixo", "valor": 1}  # noqa: E731
    assert motivo_da_variavel(variavel("a" * n)) is None and motivo_da_variavel(variavel("a" * (n + 1)))


def test_os_limites_dos_lacos_sao_os_do_app(abrir_editor):
    limites = pronto(abrir_editor()).evaluate("Object.fromEntries(Object.entries(LIMITES).map(([k, v]) => [k, v.max]))")
    assert limites.keys() == {"vezes", "voltas", "segundos"}
    assert vezes_validas(limites["vezes"]) and not vezes_validas(limites["vezes"] + 1)
    for tipo in ("voltas", "segundos"):
        assert limite_valido({tipo: limites[tipo]}) and not limite_valido({tipo: limites[tipo] + 1}), tipo


def test_ter_pontos_marcados_e_a_mesma_regra_nos_dois_lados(abrir_editor):
    pagina = pronto(abrir_editor())
    assert {tem_pontos(blocos) for blocos in AMOSTRAS} == {True, False}
    for blocos in AMOSTRAS:
        assert pagina.evaluate("blocos => { estado.blocos = blocos; return temPontos(); }", blocos) is tem_pontos(blocos), blocos


def test_os_limites_do_ai_sao_os_do_app(abrir_editor, modelo):
    pagina = pronto(abrir_editor())
    pagina.evaluate("() => adicionar(novaAi(), { abrirPainel: true })")
    n = int(pagina.locator("#respostas-ai input").get_attribute("maxlength"))
    assert (n, pagina.evaluate("MAX_RESPOSTAS")) == (ai.MAX_DESCRICAO, ai.MAX_RESPOSTAS)
