"""O formato do número: a leitura e a escrita com letras e notação científica, a validação, a execução e as condições."""

from decimal import Decimal

import pytest

from clicker_bot.numeros import escrever_numero, ler_numero
from conftest import salvar
from test_decisao import decisao, digitado, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)
from test_variaveis import aleatoria, compara, fixa, progressiva, proximo, rodar  # noqa: F401 (fixture)


def em(v, formato):
    return v | {"formato": formato}


@pytest.mark.parametrize("escrito, valor", [
    ("1M", "1e6"), ("1,5B", "1500000000"), ("1.5B", "1500000000"), ("5Qa", "5e15"), ("10k", "10000"), ("10K", "10000"),
    ("2 × 10^6", "2e6"), ("2×10⁶", "2e6"), ("2e6", "2e6"), ("1,33 × 10⁶", "1330000"), ("1 × 10⁻³", "0.001"), ("-2Dc", "-2e33"),
    ("123456789012345678901234567890,5", "123456789012345678901234567890.5"), ("7", "7"), (" 1,5T ", "1.5e12"),
])
def test_a_leitura_e_exata(escrito, valor):
    assert ler_numero(escrito) == Decimal(valor)


@pytest.mark.parametrize("escrito", ["", "M", "1m", "5 m", "1X", "1,5,2", "1e", "2 × 10", "abc", "1 M M", "1" * 80])
def test_o_que_nao_e_numero(escrito):
    assert ler_numero(escrito) is None


def test_o_m_minusculo_diz_que_milhao_e_M(app):
    assert "M" in app.motivo_da_variavel(em(fixa("n", "5m"), "letras"), [])
    assert "milhão" in app.motivo_da_variavel(em(fixa("n", "5m"), "letras"), [])
    assert "milhão" in app.motivo_da_variavel(em({"nome": "l", "tipo": "int", "regra": "lista", "itens": ["1", "5m"]}, "letras"), [])


@pytest.mark.parametrize("valor, formato, casas, saida", [
    ("1330000", "letras", 2, "1,33M"), ("1330000", "cientifica", 2, "1,33 × 10⁶"), ("999999", "letras", 2, "1M"), ("999", "letras", 2, "999,00"),
    ("999.999", "letras", 2, "1K"), ("-1500", "letras", 2, "-1,5K"), ("1e36", "letras", 2, "1000Dc"), ("0", "cientifica", 2, "0"),
    ("0.001", "cientifica", 2, "1 × 10⁻³"), ("9999999", "cientifica", 2, "1 × 10⁷"), ("1234.5", "numero", 2, "1234,50"),
])
def test_a_escrita(valor, formato, casas, saida):
    assert escrever_numero(Decimal(valor), formato, casas) == saida


def test_o_inteiro_abaixo_de_mil_em_letras_sai_sem_casas():
    assert escrever_numero(Decimal("12"), "letras", None) == "12"


@pytest.mark.parametrize("v", [
    em(fixa("n", "1M"), "letras"), em(fixa("n", "1,5K", "double"), "cientifica"), em(fixa("n", "10Dc"), "auto"),
    em(progressiva("n", "1M", "500K", "2B"), "letras"), em(aleatoria("n", "1B", "2B"), "letras"),
    em({"nome": "n", "tipo": "int", "regra": "lista", "itens": ["1M", "2"]}, "auto"),
])
def test_salvar_aceita_o_texto_fora_do_numero(app, v):
    assert app.motivo_da_variavel(v, []) is None


@pytest.mark.parametrize("v", [
    fixa("n", "1M"),  # em Número, só número
    fixa("n", 2_000_000_000),
    em(fixa("n", 5), "letras"),  # fora do Número, só texto
    em(fixa("n", "2000000Dc"), "letras"),
    em(fixa("n", "1,5"), "letras"),  # int quebrado
    em(fixa("n", "0,123", "double"), "letras"),  # mais casas que a variável
    em(fixa("n", "1", "int"), "romano"),
    em(fixa("n", "x", "string"), "letras"),
    em(progressiva("n", "1", "0"), "letras"),
    em(progressiva("n", "2M", "1", "1M"), "letras"),
    em(aleatoria("n", "2M", "1M"), "letras"),
])
def test_salvar_recusa(app, v):
    assert app.motivo_da_variavel(v, [])


def rodar_e_digitar(variaveis, blocos, dispositivo, esperar_fim, rodar):
    rodar(variaveis, *blocos)
    esperar_fim()
    return digitado(dispositivo)


def test_variavel_em_texto_sai_no_formato_dela(app, dispositivo, esperar_fim, rodar):
    variaveis = [em(fixa("a", "1330000"), "letras"), em(fixa("b", "1,33M"), "cientifica"), em(fixa("c", "2,5M"), "auto"), em(fixa("d", "2e3"), "auto"), fixa("e", 5)]
    assert rodar_e_digitar(variaveis, [texto("{a};{b};{c};{d};{e}")], dispositivo, esperar_fim, rodar) == "1,33M;1,33 × 10⁶;2,5M;2 × 10³;5"


@pytest.mark.parametrize("regra, inicial, esperado", [("progressivo", "999999999999999999999999999999999998", "999999999999999999999999999999999999"), ("regressivo", "1000Dc", "999999999999999999999999999999999999")])
def test_o_proximo_valor_nao_perde_digitos(app, dispositivo, esperar_fim, rodar, regra, inicial, esperado):
    v = em(progressiva("n", inicial, "1", None, regra=regra), "letras")
    blocos = [proximo(), decisao(condicoes=[compara("n", "=", esperado)], entao=[texto("ok")], senao=[texto("não")])]
    assert rodar_e_digitar([v], blocos, dispositivo, esperar_fim, rodar) == "ok"


def test_o_aleatorio_acima_de_um_bilhao(app, dispositivo, esperar_fim, rodar):
    v = em(aleatoria("n", "7Qa", "7Qa"), "letras")
    assert rodar_e_digitar([v], [texto("{n}")], dispositivo, esperar_fim, rodar) == "7Qa"


@pytest.mark.parametrize("a, operador, b, verdade", [
    ("1000K", "=", "1M", True), ("999K", "<", "1M", True), ("1,000001M", ">", "1M", True), ("1M", "≠", "1000000", False),
])
def test_a_condicao_compara_o_valor(app, dispositivo, esperar_fim, rodar, a, operador, b, verdade):
    blocos = [decisao(condicoes=[compara("n", operador, b)], entao=[texto("s")], senao=[texto("n")])]
    assert rodar_e_digitar([em(fixa("n", a), "letras")], blocos, dispositivo, esperar_fim, rodar) == ("s" if verdade else "n")


def test_entre_variaveis_de_formatos_diferentes(app, dispositivo, esperar_fim, rodar):
    variaveis = [em(fixa("a", "0,5K", "double"), "letras"), fixa("b", 500, "double")]
    blocos = [decisao(condicoes=[compara("a", "=", outra="b")], entao=[texto("s")], senao=[texto("n")])]
    assert rodar_e_digitar(variaveis, blocos, dispositivo, esperar_fim, rodar) == "s"


def test_o_array_percorrido_mostra_o_formato_de_cada_item_no_auto(app, dispositivo, esperar_fim, rodar):
    lista = em({"nome": "l", "tipo": "int", "regra": "lista", "itens": ["1M", "2e3"]}, "auto")
    p = em({"nome": "p", "tipo": "int", "regra": "percorrer", "array": "l", "ordem": "progressivo"}, "auto")
    assert rodar_e_digitar([lista, p], [texto("{p};"), proximo("p"), texto("{p}")], dispositivo, esperar_fim, rodar) == "1M;2 × 10³"


def test_condicao_em_numero_recusa_texto(app):
    recusa = salvar(app, "f", [decisao(condicoes=[compara("n", "=", "1M")], entao=[texto("s")])], variaveis=[fixa("n", 1)])
    assert recusa


def test_o_valor_proprio_e_o_ajuste_rapido_aceitam_o_formato(app):
    v = em(fixa("n", "1M"), "letras") | {"editavel": True}
    assert salvar(app, "B", [texto("{n}")], variaveis=[v]) is None
    assert salvar(app, "A", [{"tipo": "fluxo", "nome": "B", "valores": {"n": {"valor": "3B"}}}]) is None
    assert app.salvar_ajuste("B", {"n": {"valor": "2T"}}, {}) is None
    assert app.salvar_ajuste("B", {"n": {"valor": "5m"}}, {})


def test_o_item_de_texto_terminado_em_m_nao_e_um_milhao(app):
    assert app.motivo_da_variavel({"nome": "l", "tipo": "string", "regra": "lista", "itens": ["5m", "10m"]}, []) is None


@pytest.mark.parametrize("formato, aceita", [("numero", False), ("letras", True)])
@pytest.mark.parametrize("array", ["l", "j"])
def test_em_numero_nao_percorre_um_array_com_item_acima_do_limite(app, formato, aceita, array):
    grande = em({"nome": "l", "tipo": "int", "regra": "lista", "itens": ["1", "5B"]}, "letras")
    pequena = em({"nome": "p", "tipo": "int", "regra": "lista", "itens": ["1M"]}, "letras")
    junta = {"nome": "j", "tipo": "int", "regra": "juncao", "arrays": ["p", "l"]}
    n = em({"nome": "n", "tipo": "int", "regra": "percorrer", "array": array, "ordem": "progressivo"}, formato)
    motivo = app.motivo_da_variavel(n, [grande, pequena, junta])
    assert motivo is None if aceita else "1 bilhão" in motivo
    assert app.motivo_da_variavel(n | {"array": "p"}, [grande, pequena, junta]) is None
