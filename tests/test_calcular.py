"""A ação Calcular: o leitor de contas, a validação, a execução e o histórico."""

import json
import time
from decimal import Decimal

import pytest

from clicker_bot.contas import calcular, ErroNaConta, motivo_da_conta
from conftest import salvar
from test_decisao import digitado, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)
from test_lacos import linhas, repetir
from test_variaveis import fixa, progressiva, rodar  # noqa: F401 (fixture)

LIMITE = 1_000_000_000


def conta(c, destino="r"):
    return {"tipo": "calcular", "conta": c, "variavel": destino}


def calc(c, casas=2, inteiro=False, **valores):
    return calcular(c, {k: Decimal(str(v)) for k, v in valores.items()}, casas, inteiro, LIMITE)


@pytest.mark.parametrize("escrita, resultado", [
    ("(3 + 7) × 2³ − 15", 65),
    ("-5²", -25),
    ("(-5)²", 25),
    ("2^3^2", 512),
    ("2³^2", 512),
    ("2**3", 8),
    ("(5**2) + 4", 29),
    ("0,1 + 0,2", 0.3),
    ("0.1+0.2", 0.3),
    ("10 ÷ 4", 2.5),
    ("10 / 4 * 2", 5),
    ("2 + 3 × 4", 14),
    ("2^-1", 0.5),
    ("1 ÷ 3 × 3", 1),
    ("2¹⁰", 1024),
    ("1,005 + 0", 1.01),  # metade para longe do zero
    ("-1,005 + 0", -1.01),
    ("0 × -1", 0),
    ("{n} × {N} + 1", 10),
])
def test_tabela_de_contas(escrita, resultado):
    assert motivo_da_conta(escrita) is None
    assert str(calc(escrita, n=3)) == str(float(resultado))


def test_o_arredondamento_e_so_no_fim():
    assert calc("1 ÷ 3 × 100", casas=0, inteiro=False) == 33
    assert calc("0,4 + 0,4", casas=0) == 1


def test_o_inteiro_sai_inteiro_mesmo_passando_por_uma_divisao_sem_fim():
    assert calc("1 ÷ 3 × 3", inteiro=True, casas=0) == 1 and type(calc("4 ÷ 2", inteiro=True, casas=0)) is int


@pytest.mark.parametrize("escrita, trecho", [
    ("1 ÷ 0", "divisão por zero"),
    ("0 ÷ 0", "divisão por zero"),
    ("0^-1", "divisão por zero"),
    ("(-8)^0,5", "sem resultado real"),
    ("999999999 × 999", "acima do limite"),
    ("10^500 × 10^500", "acima do limite"),
    ("9^9^9^9", "expoente"),
])
def test_contas_sem_resultado(escrita, trecho):
    antes = time.perf_counter()
    with pytest.raises(ErroNaConta, match=trecho):
        calc(escrita)
    assert time.perf_counter() - antes < 1


def test_resultado_quebrado_em_inteiro_e_recusado():
    with pytest.raises(ErroNaConta, match="inteir"):
        calc("5 ÷ 2", inteiro=True, casas=0)


@pytest.mark.parametrize("escrita, posicao", [
    ("2 + ", 5), ("abc", 1), ("max(1)", 1), ("7 // 2", 3), ("7 % 2", 3), ("(1 + 2", 7), ("1 + 2)", 6), ("1 2", 3),
    ("2 + {1a}", 5), ("1__", 2), ("(" * 200, None), ("-" * 300, None), ("1+" * 200, None),
])
def test_o_leitor_recusa_o_resto_com_o_motivo_e_a_posicao(escrita, posicao):
    motivo = motivo_da_conta(escrita)
    assert motivo
    if posicao:
        assert f"posição {posicao}" in motivo


@pytest.mark.parametrize("escrita", ["", "   ", None, 3])
def test_conta_vazia(escrita):
    assert motivo_da_conta(escrita)


# ---- o fluxo ----


VARIAVEIS = [fixa("r", 0, "double"), fixa("n", 3), fixa("i", 0)]


def test_calcular_vai_no_arquivo_e_o_editor_o_recebe_de_volta(app, tmp_path):
    assert salvar(app, "f", [conta("{n} × 2")], variaveis=VARIAVEIS) is None
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["blocos"] == [conta("{n} × 2")]
    app.abrir_editor("f")
    assert app.dados_do_editor()["blocos"] == [conta("{n} × 2")]


@pytest.mark.parametrize("bloco, trecho", [
    (conta(""), "Calcular"),
    (conta("1 +"), "Calcular"),
    (conta("1", "nada"), "não existe"),
    (conta("{nada}"), "não existe"),
    (conta("1", "p"), "regra fixa"),
    (conta("1", "s"), "numérica"),
    (conta("{s}"), "numérica"),
    (conta("{l}"), "array"),
    ({"tipo": "calcular", "conta": "1", "variavel": None}, "Calcular"),
])
def test_salvar_recusa(app, bloco, trecho):
    variaveis = VARIAVEIS + [progressiva("p"), fixa("s", "x", "string"), {"nome": "l", "tipo": "int", "regra": "lista", "itens": [1]}]
    recusa = salvar(app, "f", [bloco], variaveis=variaveis)
    assert trecho in (recusa["motivo"] if isinstance(recusa, dict) else recusa)


def test_o_resultado_vale_entre_repeticoes_e_nao_muda_o_fluxo_salvo(app, dispositivo, esperar_fim, rodar, tmp_path):
    rodar([fixa("r", 1)], repetir(conta("{r} × 2"), vezes=3), texto("{r}"))
    esperar_fim()
    assert digitado(dispositivo) == "8"
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["variaveis"] == [fixa("r", 1)]


def test_a_double_e_arredondada_nas_casas_dela(app, dispositivo, esperar_fim, rodar):
    rodar([fixa("r", 0, "double") | {"casas": 4}, fixa("n", 3)], conta("2 ÷ {n}"), texto("{r}"))
    esperar_fim()
    assert digitado(dispositivo) == "0,6667"


@pytest.mark.parametrize("escrita, trecho", [("1 ÷ {n}", "divisão por zero"), ("3 ÷ 2", "inteir"), ("999999999 × 9", "limite")])
def test_o_erro_para_a_execucao_e_deixa_a_variavel(app, dispositivo, esperar_fim, rodar, escrita, trecho):
    rodar([fixa("r", 7), fixa("n", 0)], texto("{r}"), conta(escrita), texto("depois"))
    esperar_fim()
    assert digitado(dispositivo) == "7"
    [execucao] = app.historico()
    assert execucao["resultado"] == "erro" and trecho in execucao["motivo"]


def test_o_historico_mostra_a_conta_com_os_valores_e_o_resultado(app, dispositivo, esperar_fim, rodar):
    rodar(VARIAVEIS, conta("{n} × 2"))
    esperar_fim()
    assert [l["texto"] for l in linhas(app)] == ["Calcular: 3 × 2 = 6,00 → r"]


def test_renomear_troca_na_conta_e_no_destino(app):
    blocos = app.renomear_variavel([conta("{n} + {r}")], "r", "total")
    assert blocos == [conta("{n} + {total}", "total")]


def test_apagar_variavel_em_uso_diz_onde(app):
    assert app.usos_da_variavel([conta("{n}")], "n") == ["Calcular (bloco 1)"]
    assert app.usos_da_variavel([conta("1")], "r") == ["Calcular (bloco 1)"]
