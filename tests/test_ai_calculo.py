"""O modo Texto em cálculo do bloco AI: as abreviações explicadas, a conta conferida pelo resultado e o Calcular que a usa."""

import pytest

from clicker_bot.calculo_da_ai import explicar, INCOGNITA, sem_explicar
from conftest import salvar
from test_ai import bloco_ai
from test_decisao import digitado, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)
from test_lacos import linhas
from test_variaveis import fixa, rodar  # noqa: F401 (fixture)


@pytest.mark.parametrize("lido, explicado", [
    ("Right gift: +1.33M Cheer.", "Right gift: +1.33M (= 1330000) Cheer."),
    ("US$ 2B, e 1k", "US$ 2B (= 2000000000), e 1k (= 1000)"),
    ("5m", "5m"),
    ("2 mil e 1,5 mi", "2 mil (= 2000) e 1,5 mi (= 1500000)"),
    ("3 bi; 1 TRI?", "3 bi (= 3000000000); 1 TRI (= 1000000000000)?"),
    ("R$ 1.152,00 em 48", "R$ 1.152,00 (= 1152) em 48"),
    ("1.152 por 9,90", "1.152 (= 1152) por 9,90"),  # o 9,90 diz que a vírgula é a decimal
    ("1.152 por 9.90", "1.152 por 9.90"),
    ("1.152", "1.152"),  # não dá para saber
    ("1.234M", "1.234M (= 1234000)"),
    ("2 M, 7 milhões, 2Mb", "2 M, 7 milhões, 2Mb"),
    ("192.168.1.1, 25.12.2026 e 123.456.789-00", "192.168.1.1, 25.12.2026 e 123.456.789-00"),
])
def test_as_abreviacoes_ganham_o_valor_ao_lado(lido, explicado):
    assert explicar(lido) == explicado
    assert sem_explicar(f"copiei: {explicado}", lido) == f"copiei: {lido}"


@pytest.mark.parametrize("lido, tem", [
    ("Calcule o valor de 2x + 4", True), ("3 * y", True), ("10 = 2x", True), ("2(x+1)", True), ("x² = 9", True), ("x-y", True), ("5-x", True), ("x-3", True),
    ("Calcule 2 x 4 + 1", False), ("2x4+1", False), ("em 3x sem juros", False), ("max + 3", False), ("( x ) Pedro", False),
    ("3 X-burgers a R$ 20", False), ("Um raio-X custa 80", False), ("raio-x: 80", False),
])
def test_a_incognita_nao_se_confunde_com_a_multiplicacao(lido, tem):
    assert bool(INCOGNITA.search(lido)) is tem


# ---- o bloco ----

LIDO = fixa("lido", "Quanto é cinco ao quadrado mais quatro?", "string")
VARIAVEIS = [LIDO, fixa("c", "antes", "string"), fixa("n", 0)]
RAMOS = {"respondeu": [texto("{c}")], "duvida": [texto("dúvida {c}")]}


def bloco(*variaveis, **campos):
    return bloco_ai(modo="calculo", contexto="Faça a conta.", **{"abreviacoes": True} | campos) | {"resposta": [{"variavel": v} for v in variaveis or ("c",)]}


def disse(conta, faltam=False):
    return {"motivo": "Porque sim.", "resposta": conta, "faltam_dados": faltam}


@pytest.fixture
def digita(app, dispositivo, esperar_fim, rodar, motor, modelo):  # noqa: F811
    """O que o fluxo digita quando o modelo responde as `contas` ao texto `lido`."""

    def digita(*contas, lido=LIDO["valor"], **campos):
        motor.respostas = [[disse(c) if isinstance(c, str) else c for c in contas]]
        rodar([fixa("lido", lido, "string"), *VARIAVEIS[1:]], bloco(**RAMOS | campos))
        esperar_fim()
        return digitado(dispositivo)

    return digita


def test_as_contas_batem_pelo_resultado_e_vale_a_primeira(digita):
    assert digita("4+5*5", "5**2+4", "(5 * 5) + 4.0") == "4+5*5"


@pytest.mark.parametrize("contas, porque", [
    (["5*5+4", "5*5+4", "5*2+4"], "não bateram"),
    (["4/0"] * 3, "divisão por zero"),
    (["5*(5+4"] * 3, "parêntese"),
    ([""] * 3, "sem resposta"),
    (["29"] * 3, "só um número"),  # a conta de cabeça é o que o modo evita
    ([disse("5*5+4", True)] * 3, "faltam dados"),
])
def test_a_conta_que_nao_serve_segue_por_em_duvida(app, digita, contas, porque):
    assert digita(*contas) == "dúvida antes"
    assert porque in linhas(app)[0]["texto"]


def test_a_mais_votada_vale_pelo_resultado(digita):
    assert digita("5*2+4", "5*5+4", "4+25", na_duvida="mais_votada") == "5*5+4"


def test_um_texto_com_incognita_nem_vai_ao_modelo(app, digita, motor):
    assert digita(lido="Calcule o valor de 2x + 4", na_duvida="mais_votada") == "dúvida antes"
    assert "incógnita" in linhas(app)[0]["texto"] and motor.pedidos == []


def test_o_ponto_que_pode_ser_de_milhar_segue_por_em_duvida(app, digita):
    assert digita(*["1.152/48"] * 3, lido="São 1.152 em 48 caixas") == "dúvida antes"
    assert "milhar" in linhas(app)[0]["texto"]


def test_um_numero_que_esta_no_texto_vale_como_conta(digita):
    assert digita(*["1330000"] * 3, lido="Digite 1.33M") == "1330000"


@pytest.mark.parametrize("abreviacoes, na_pergunta", [(True, "Ganhou 1.33M (= 1330000)"), (False, "Ganhou 1.33M\n")])
def test_a_explicacao_vai_so_na_pergunta(app, dispositivo, esperar_fim, rodar, motor, modelo, abreviacoes, na_pergunta):  # noqa: F811
    motor.respostas = [disse("1330000/4")]
    rodar([fixa("lido", "Ganhou 1.33M", "string"), *VARIAVEIS[1:]], bloco(abreviacoes=abreviacoes, respondeu=[texto("{lido}")]))
    esperar_fim()
    assert na_pergunta in motor.pedidos[0]["texto"] and digitado(dispositivo) == "Ganhou 1.33M"


def test_nos_outros_modos_o_que_foi_copiado_volta_a_ser_o_que_estava_escrito(app, dispositivo, esperar_fim, rodar, motor, modelo):  # noqa: F811
    motor.respostas = [{"motivo": "", "resposta": {"c": "Prêmio de 1.33M (= 1330000)"}, "faltam_dados": False}]
    rodar([fixa("lido", "Prêmio de 1.33M", "string"), *VARIAVEIS[1:]], bloco_ai(("c", ""), abreviacoes=True, **RAMOS))
    esperar_fim()
    assert digitado(dispositivo) == "Prêmio de 1.33M"


@pytest.mark.parametrize("b, trecho", [
    (bloco("n"), "variável de texto"), (bloco("c", "lido"), "só uma variável"), (bloco(abreviacoes=None), "formato"),
    (bloco() | {"resposta": [{"variavel": "c", "descricao": ""}]}, "variável de cada resposta"),
])
def test_salvar_recusa(app, modelo, b, trecho):
    recusa = salvar(app, "f", [b], variaveis=VARIAVEIS)
    assert trecho in (recusa["motivo"] if isinstance(recusa, dict) else recusa)


def test_o_esquema_so_aceita_os_sinais_da_conta(digita, motor):
    digita("5*5+4", "5*5+4", "5*5+4")
    import re

    forma = motor.pedidos[0]["esquema"]["properties"]["resposta"]["pattern"]
    assert re.search(forma, "(5**2 - 1.5) / 4") and not any(re.search(forma, c) for c in ("2x", "{n}", "2,5", "faltam_dados = True", ""))


# ---- o Calcular com a conta da AI ----

def da_ai(origem="c", destino="n"):
    return {"tipo": "calcular", "da_ai": origem, "variavel": destino}


def test_da_ai_ao_resultado(app, dispositivo, esperar_fim, rodar, motor, modelo):  # noqa: F811
    motor.respostas = [disse("5**2+4")]
    rodar(VARIAVEIS, bloco(respondeu=[da_ai(), texto("{n}")]))
    esperar_fim()
    assert digitado(dispositivo) == "29"
    assert "Calcular: 5**2+4 = 29 → n" in [l["texto"] for l in linhas(app)]


@pytest.mark.parametrize("conta, trecho", [("", "vazia"), ("  ", "vazia"), ("oi", "“oi”"), ("{n} + 1", "não é uma conta"), ("1/0", "divisão por zero")])
def test_a_conta_vazia_ou_invalida_para_a_execucao(app, dispositivo, esperar_fim, rodar, conta, trecho):  # noqa: F811
    rodar([fixa("c", conta, "string"), fixa("n", 7)], da_ai(), texto("depois"))
    esperar_fim()
    [execucao] = app.historico()
    assert digitado(dispositivo) == "" and execucao["resultado"] == "erro" and trecho in execucao["motivo"]


def test_uma_variavel_chamada_none_nao_se_confunde_com_a_falta_da_conta_da_ai(app):
    assert not salvar(app, "f", [{"tipo": "calcular", "conta": "1 + 1", "variavel": "None"}], variaveis=[fixa("None", 1)])


@pytest.mark.parametrize("b, trecho", [
    (da_ai("n"), "variável de texto"), (da_ai("nada"), "não existe"), (da_ai(None), "Calcular"), (da_ai() | {"conta": "1"}, "Calcular"), (da_ai(destino="c"), "numérica"),
])
def test_salvar_recusa_o_calcular(app, b, trecho):
    recusa = salvar(app, "f", [b], variaveis=VARIAVEIS)
    assert trecho in (recusa["motivo"] if isinstance(recusa, dict) else recusa)


def test_renomear_e_apagar_alcancam_o_calcular(app):
    assert app.renomear_variavel([da_ai()], "C", "conta") == [da_ai("conta")]
    assert app.renomear_variavel([da_ai()], "n", "total") == [da_ai(destino="total")]
    assert app.usos_da_variavel([da_ai()], "c") == ["Calcular (bloco 1)"]
