"""As variáveis String, Date e Time: formatos, regras, "hoje" e "agora", comparações e o que é recusado ao salvar."""

import pytest

from conftest import salvar
from test_decisao import decisao, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)
from test_lacos import repetir
from test_variaveis import compara, digitar, fixa, proximo, rodar  # noqa: F401 (fixture)


def data(nome="d", regra="fixo", **campos):
    return {"nome": nome, "tipo": "date", "regra": regra} | campos


def hora(nome="h", regra="fixo", **campos):
    return {"nome": nome, "tipo": "time", "regra": regra} | campos


def saida(variaveis, app, dispositivo, esperar_fim, rodar, *blocos):
    return digitar(variaveis, app, dispositivo, esperar_fim, rodar, *blocos)


def recusado(app, variavel, *blocos):
    return salvar(app, "f", list(blocos) or [texto("a")], variaveis=[variavel])


# ---- String ----


def test_string_fixa_sai_como_escrita(app, dispositivo, esperar_fim, rodar):
    assert saida([fixa("s", "olá {x}", "string")], app, dispositivo, esperar_fim, rodar, texto("[{s}]")) == "[olá {x}]"


@pytest.mark.parametrize("regra", ["progressivo", "regressivo", "aleatorio"])
def test_string_so_aceita_a_regra_fixa(app, regra):
    campos = {"inicial": "a", "passo": 1, "limite": None} if regra != "aleatorio" else {"minimo": "a", "maximo": "b"}
    assert recusado(app, {"nome": "s", "tipo": "string", "regra": regra} | campos)
    assert app.listar_fluxos()["fluxos"] == []


@pytest.mark.parametrize("valor", [1, None, "x" * 1001])
def test_string_recusa_valor_que_nao_e_texto_ou_e_longo_demais(app, valor):
    assert recusado(app, fixa("s", valor, "string"))


@pytest.mark.parametrize(
    "operador, valor, esperado",
    [("=", "abc def", "E"), ("=", "abc", "S"), ("≠", "abc", "E"), ("≠", "abc def", "S"), ("contém", "c d", "E"), ("contém", "xyz", "S"), ("contém", "", "E")],
)  # fmt: skip
def test_string_compara_por_igual_diferente_e_contem(app, dispositivo, esperar_fim, rodar, operador, valor, esperado):
    blocos = [decisao([texto("E")], [texto("S")], [compara("s", operador, valor)])]
    assert saida([fixa("s", "abc def", "string")], app, dispositivo, esperar_fim, rodar, *blocos) == esperado


def test_string_compara_com_outra_string(app, dispositivo, esperar_fim, rodar):
    variaveis = [fixa("s", "abc def", "string"), fixa("t", "def", "string")]
    blocos = [decisao([texto("E")], [texto("S")], [compara("s", "contém", outra="t")]), decisao([texto("E")], [texto("S")], [compara("t", "=", outra="s")])]
    assert saida(variaveis, app, dispositivo, esperar_fim, rodar, *blocos) == "ES"


@pytest.mark.parametrize("operador", ["<", ">", "≤", "≥"])
def test_string_recusa_os_operadores_de_ordem(app, operador):
    assert salvar(app, "f", [decisao([], [], [compara("s", operador, "a")])], variaveis=[fixa("s", "a", "string")])


# ---- Date ----


def test_data_fixa_sai_como_dd_mm_aa(app, dispositivo, esperar_fim, rodar):
    assert saida([data(valor="05/03/26")], app, dispositivo, esperar_fim, rodar, texto("{d}")) == "05/03/26"


def test_hoje_vem_do_relogio_do_dispositivo_no_inicio_da_execucao(app, dispositivo, esperar_fim, rodar):
    assert saida([data(valor="hoje")], app, dispositivo, esperar_fim, rodar, texto("{d}")) == "04/12/26"


def test_hoje_e_o_valor_inicial_de_uma_data_progressiva(app, dispositivo, esperar_fim, rodar):
    v = data(regra="progressivo", inicial="hoje", passo=2, limite=None)
    assert saida([v], app, dispositivo, esperar_fim, rodar, repetir(texto("{d} "), proximo("d"), vezes=3)) == "04/12/26 06/12/26 08/12/26 "


def test_data_progressiva_passa_de_mes_e_de_ano_e_respeita_o_limite(app, dispositivo, esperar_fim, rodar):
    v = data(regra="progressivo", inicial="30/12/26", passo=1, limite="01/01/27")
    assert saida([v], app, dispositivo, esperar_fim, rodar, repetir(texto("{d} "), proximo("d"), vezes=4)) == "30/12/26 31/12/26 01/01/27 30/12/26 "


def test_data_regressiva_conta_os_dias_de_fevereiro_bissexto(app, dispositivo, esperar_fim, rodar):
    v = data(regra="regressivo", inicial="01/03/28", passo=1, limite=None)
    assert saida([v], app, dispositivo, esperar_fim, rodar, repetir(texto("{d} "), proximo("d"), vezes=2)) == "01/03/28 29/02/28 "


def test_data_aleatoria_fica_entre_as_duas_datas(app, dispositivo, esperar_fim, rodar):
    v = data(regra="aleatorio", minimo="30/12/26", maximo="01/01/27")
    texto_saida = saida([v], app, dispositivo, esperar_fim, rodar, repetir(proximo("d"), texto("{d};"), vezes=60))
    assert set(texto_saida.split(";")[:-1]) == {"30/12/26", "31/12/26", "01/01/27"}


@pytest.mark.parametrize(
    "variavel",
    [
        data(valor="31/02/26"), data(valor="29/02/26"), data(valor="1/2/26"), data(valor="01/01/2026"), data(valor="00/01/26"), data(valor="01/13/26"), data(valor=5), data(valor="amanhã"),
        data(valor="agora"), data(regra="aleatorio", minimo="hoje", maximo="01/01/27"), data(regra="progressivo", inicial="01/01/26", passo=1, limite="hoje"),
        data(regra="progressivo", inicial="01/01/26", passo=0, limite=None), data(regra="progressivo", inicial="01/01/26", passo=1.5, limite=None),
        data(regra="progressivo", inicial="05/01/26", passo=1, limite="04/01/26"), data(regra="regressivo", inicial="05/01/26", passo=1, limite="06/01/26"),
        data(regra="aleatorio", minimo="02/01/26", maximo="01/01/26"), data(regra="progressivo", inicial="01/01/26", passo=1, limite=None, unidade="horas"),
    ],
)  # fmt: skip
def test_data_invalida_e_recusada(app, variavel):
    assert recusado(app, variavel)
    assert app.listar_fluxos()["fluxos"] == []


def test_o_motivo_da_data_invalida_e_dito_no_painel(app):
    assert "dd/mm/aa" in app.motivo_da_variavel(data(valor="31/02/26"), [])
    assert app.motivo_da_variavel(data(valor="hoje"), []) is None


@pytest.mark.parametrize(
    "operador, valor, esperado",
    [("=", "05/03/26", "E"), ("≠", "05/03/26", "S"), ("<", "06/03/26", "E"), (">", "04/03/26", "E"), ("≤", "05/03/26", "E"), ("≥", "06/03/26", "S"), ("<", "01/01/27", "E"), (">", "31/12/25", "E")],
)  # fmt: skip
def test_data_compara_como_data_e_nao_como_texto(app, dispositivo, esperar_fim, rodar, operador, valor, esperado):
    blocos = [decisao([texto("E")], [texto("S")], [compara("d", operador, valor)])]
    assert saida([data(valor="05/03/26")], app, dispositivo, esperar_fim, rodar, *blocos) == esperado


def test_data_compara_com_outra_data_e_com_hoje(app, dispositivo, esperar_fim, rodar):
    variaveis = [data(valor="05/12/26"), data("e", valor="hoje")]
    blocos = [decisao([texto("E")], [texto("S")], [compara("d", ">", outra="e")]), decisao([texto("E")], [texto("S")], [compara("e", "=", "04/12/26")])]
    assert saida(variaveis, app, dispositivo, esperar_fim, rodar, *blocos) == "EE"


# ---- Time ----


def test_hora_fixa_sai_como_hh_mm_ss(app, dispositivo, esperar_fim, rodar):
    assert saida([hora(valor="07:05:09")], app, dispositivo, esperar_fim, rodar, texto("{h}")) == "07:05:09"


def test_agora_vem_do_relogio_do_dispositivo_no_inicio_da_execucao(app, dispositivo, esperar_fim, rodar):
    dispositivo.hora_local = dispositivo.hora_local.replace(hour=9, minute=8, second=7)
    assert saida([hora(valor="agora")], app, dispositivo, esperar_fim, rodar, texto("{h}")) == "09:08:07"


@pytest.mark.parametrize(
    "unidade, passo, esperado",
    [("segundos", 30, "10:00:00 10:00:30 10:01:00 "), ("minutos", 30, "10:00:00 10:30:00 11:00:00 "), ("horas", 2, "10:00:00 12:00:00 14:00:00 ")],
)  # fmt: skip
def test_hora_progressiva_em_segundos_minutos_ou_horas(app, dispositivo, esperar_fim, rodar, unidade, passo, esperado):
    v = hora(regra="progressivo", inicial="10:00:00", passo=passo, unidade=unidade, limite=None)
    assert saida([v], app, dispositivo, esperar_fim, rodar, repetir(texto("{h} "), proximo("h"), vezes=3)) == esperado


def test_hora_vira_a_meia_noite_para_os_dois_lados(app, dispositivo, esperar_fim, rodar):
    sobe = hora(regra="progressivo", inicial="23:59:59", passo=1, unidade="segundos", limite=None)
    desce = hora("g", regra="regressivo", inicial="00:00:00", passo=1, unidade="segundos", limite=None)
    assert saida([sobe, desce], app, dispositivo, esperar_fim, rodar, texto("{h} {g} "), proximo("h"), proximo("g"), texto("{h} {g}")) == "23:59:59 00:00:00 00:00:00 23:59:59"


def test_hora_progressiva_com_limite_volta_ao_inicial(app, dispositivo, esperar_fim, rodar):
    v = hora(regra="progressivo", inicial="08:00:00", passo=1, unidade="horas", limite="09:00:00")
    assert saida([v], app, dispositivo, esperar_fim, rodar, repetir(texto("{h} "), proximo("h"), vezes=4)) == "08:00:00 09:00:00 08:00:00 09:00:00 "


def test_hora_aleatoria_fica_entre_as_duas_horas(app, dispositivo, esperar_fim, rodar):
    v = hora(regra="aleatorio", minimo="10:00:00", maximo="10:00:02")
    texto_saida = saida([v], app, dispositivo, esperar_fim, rodar, repetir(proximo("h"), texto("{h};"), vezes=60))
    assert set(texto_saida.split(";")[:-1]) == {"10:00:00", "10:00:01", "10:00:02"}


@pytest.mark.parametrize(
    "variavel",
    [
        hora(valor="25:00:00"), hora(valor="24:00:00"), hora(valor="10:60:00"), hora(valor="10:00:60"), hora(valor="1:00:00"), hora(valor="10:00"), hora(valor=10), hora(valor="hoje"),
        hora(regra="aleatorio", minimo="agora", maximo="10:00:00"), hora(regra="progressivo", inicial="10:00:00", passo=1, unidade="semanas", limite=None),
        hora(regra="progressivo", inicial="10:00:00", passo=1, limite=None), hora(regra="progressivo", inicial="10:00:00", passo=0, unidade="horas", limite=None),
        hora(regra="progressivo", inicial="10:00:00", passo=1, unidade="horas", limite="09:00:00"), hora(regra="aleatorio", minimo="10:00:01", maximo="10:00:00"),
        hora(valor="10:00:00", unidade="horas"),
    ],
)  # fmt: skip
def test_hora_invalida_e_recusada(app, variavel):
    assert recusado(app, variavel)
    assert app.listar_fluxos()["fluxos"] == []


def test_o_motivo_da_hora_invalida_e_dito_no_painel(app):
    assert "hh:mm:ss" in app.motivo_da_variavel(hora(valor="25:00:00"), [])
    assert app.motivo_da_variavel(hora(valor="agora"), []) is None


@pytest.mark.parametrize(
    "operador, valor, esperado",
    [("=", "09:30:00", "E"), ("≠", "09:30:00", "S"), ("<", "10:00:00", "E"), (">", "09:29:59", "E"), ("≤", "09:30:00", "E"), ("≥", "09:30:01", "S"), ("<", "10:00:00", "E"), (">", "10:00:00", "S")],
)  # fmt: skip
def test_hora_compara_como_hora(app, dispositivo, esperar_fim, rodar, operador, valor, esperado):
    blocos = [decisao([texto("E")], [texto("S")], [compara("h", operador, valor)])]
    assert saida([hora(valor="09:30:00")], app, dispositivo, esperar_fim, rodar, *blocos) == esperado


# ---- comparações entre tipos ----


@pytest.mark.parametrize(
    "variavel, valor",
    [(fixa("n", 1), "a"), (fixa("n", 1), "01/01/26"), (data(valor="01/01/26"), 1), (data(valor="01/01/26"), "10:00:00"), (data(valor="01/01/26"), "31/02/26"),
     (hora(valor="10:00:00"), "25:00:00"), (hora(valor="10:00:00"), "01/01/26"), (fixa("n", "a", "string"), 1)],
)  # fmt: skip
def test_valor_de_outro_tipo_na_condicao_e_recusado_ao_salvar(app, variavel, valor):
    nome = variavel["nome"]
    assert salvar(app, "f", [decisao([], [], [compara(nome, "=", valor)])], variaveis=[variavel])
    assert app.listar_fluxos()["fluxos"] == []


@pytest.mark.parametrize(
    "outra",
    [fixa("o", "a", "string"), data("o", valor="01/01/26"), hora("o", valor="10:00:00")],
)  # fmt: skip
def test_outra_variavel_de_tipo_diferente_e_recusada_mas_numeros_se_misturam(app, outra):
    for base in (fixa("n", 1), data(valor="01/01/26"), hora(valor="10:00:00"), fixa("n", "a", "string")):
        base = base | {"nome": "b"}
        igual = base["tipo"] == outra["tipo"]
        motivo = salvar(app, "f", [decisao([], [], [compara("b", "=", outra="o")])], variaveis=[base, outra])
        assert (motivo is None) == igual


def test_int_e_double_continuam_se_comparando(app):
    variaveis = [fixa("a", 1), fixa("b", 1.5, "double")]
    assert salvar(app, "f", [decisao([], [], [compara("a", "<", outra="b")])], variaveis=variaveis) is None


def test_a_condicao_de_data_fica_valida_quando_a_variavel_tem_valor_hoje(app):
    assert salvar(app, "f", [decisao([], [], [compara("d", ">", "01/01/26")])], variaveis=[data(valor="hoje")]) is None


def test_data_hora_e_texto_no_nome_do_print_viram_um_nome_de_arquivo_valido(app, dispositivo, esperar_fim, rodar):
    variaveis = [data(valor="05/03/26"), hora(valor="12:30:00"), {"nome": "s", "tipo": "string", "regra": "fixo", "valor": 'a<b>"c"|d?*' + "x" * 300}]
    rodar(variaveis, {"tipo": "print", "nome": "dia {d} às {h}"}, {"tipo": "print", "nome": "{s}"})
    esperar_fim()
    primeiro, segundo = (a.name for a in dispositivo.prints)
    assert primeiro == "dia 05-03-26 às 12-30-00.png"
    assert not set('<>:"/\|?*') & set(segundo) and len(segundo) <= 104 and segundo.startswith("a-b--c--d--x")


@pytest.mark.parametrize("regra, inicial, passo, esperado", [
    ("progressivo", "30/12/99", 1, "30/12/99 31/12/99 30/12/99 "),  # depois de 2099 o dd/mm/aa não diria o ano: volta ao inicial
    ("regressivo", "02/01/00", 1, "02/01/00 01/01/00 02/01/00 "),
    ("progressivo", "01/01/26", 1_000_000_000, "01/01/26 01/01/26 01/01/26 "),
])
def test_data_que_sairia_de_2000_a_2099_volta_ao_inicial(app, dispositivo, esperar_fim, rodar, regra, inicial, passo, esperado):
    v = data(regra=regra, inicial=inicial, passo=passo, limite=None)
    assert saida([v], app, dispositivo, esperar_fim, rodar, repetir(texto("{d} "), proximo("d"), vezes=3)) == esperado
