"""Variável editável e valores próprios no bloco do fluxo: formato salvo, validação, execução, exportar e importar."""

import json
import zipfile

import pytest

from conftest import salvar
from test_decisao import digitado, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)
from test_fluxo_dentro import arquivo, executar, fluxo, motivo_do_erro
from test_variaveis import aleatoria, fixa, progressiva, proximo


def editavel(v):
    return v | {"editavel": True}


def com_valores(nome, **valores):
    return {"tipo": "fluxo", "nome": nome, "valores": valores}


def lista(nome="l", itens=(1, 2), tipo="int"):
    return {"nome": nome, "tipo": tipo, "regra": "lista", "itens": list(itens)}


def lido(tmp_path, nome):
    return json.loads((tmp_path / "fluxos" / f"{nome}.json").read_text(encoding="utf-8"))


# ---- a variável editável ----


@pytest.mark.parametrize("v", [fixa(), progressiva(), progressiva(regra="regressivo"), aleatoria(), lista()])
def test_a_variavel_editavel_vai_no_arquivo(app, tmp_path, v):
    assert salvar(app, "f", [texto("a")], variaveis=[editavel(v)]) is None
    assert lido(tmp_path, "f")["variaveis"] == [editavel(v)]
    app.abrir_editor("f")
    assert app.dados_do_editor()["variaveis"] == [editavel(v)]


def test_o_painel_aceita_a_variavel_editavel(app):
    assert app.motivo_da_variavel(editavel(fixa()), []) is None


@pytest.mark.parametrize("v", [
    {"nome": "j", "tipo": "int", "regra": "juncao", "arrays": ["a", "b"], "editavel": True},
    {"nome": "p", "tipo": "int", "regra": "percorrer", "array": "a", "ordem": "progressivo", "editavel": True},
])
def test_salvar_recusa_editavel_em_juncao_e_percorrer(app, v):
    base = [lista("a"), lista("b"), v]
    assert salvar(app, "f", [texto("a")], variaveis=base) is not None


@pytest.mark.parametrize("valor", [False, 1, "sim", None])
def test_editavel_so_vale_verdadeiro(app, valor):
    assert salvar(app, "f", [texto("a")], variaveis=[fixa() | {"editavel": valor}]) is not None


# ---- o bloco com valores próprios ----


def dentro(app, *variaveis):
    assert salvar(app, "B", [texto("{n}" if any(v["nome"] == "n" for v in variaveis) else "x")], variaveis=list(variaveis)) is None


def test_o_bloco_guarda_so_os_valores_alterados_e_sem_valores_nao_tem_o_campo(app, tmp_path):
    dentro(app, editavel(fixa("n", 5)))
    assert salvar(app, "A", [com_valores("B", n={"valor": 9}), fluxo("B")]) is None
    assert lido(tmp_path, "A")["blocos"] == [com_valores("B", n={"valor": 9}), {"tipo": "fluxo", "nome": "B"}]


@pytest.mark.parametrize("valores", [{}, {"n": {}}, "x", {"n": 3}, {"n": {"valor": 1.5}}, {"n": {"valor": "a"}}])
def test_valores_malformados_ou_invalidos_sao_recusados(app, valores):
    dentro(app, editavel(fixa("n", 5)))
    assert salvar(app, "A", [{"tipo": "fluxo", "nome": "B", "valores": valores}]) is not None


@pytest.mark.parametrize("campo", [{"nome": "x"}, {"tipo": "double"}, {"regra": "lista"}, {"editavel": True}, {"inicial": 1}])
def test_so_os_campos_de_valor_da_regra_mudam(app, campo):
    dentro(app, editavel(fixa("n", 5)))
    assert salvar(app, "A", [com_valores("B", n=campo)]) is not None


def test_so_variavel_editavel_do_fluxo_de_dentro_aceita_valor_proprio(app):
    dentro(app, fixa("n", 5), editavel(fixa("e", 1)))
    assert salvar(app, "A", [com_valores("B", n={"valor": 1})]) is not None
    assert salvar(app, "A", [com_valores("B", sumida={"valor": 1})]) is not None
    assert salvar(app, "A", [com_valores("B", e={"valor": 2})]) is None


def test_a_recusa_diz_o_bloco_e_a_variavel(app):
    dentro(app, editavel(progressiva("sobe", 1, 1, 9)))
    recusa = salvar(app, "A", [texto("a"), com_valores("B", sobe={"inicial": 5, "limite": 2})])
    assert recusa["caminho"] == [1]
    assert "sobe" in recusa["motivo"] and "B" in recusa["motivo"]


def test_valor_proprio_de_aleatoria_e_lista_passa_pela_mesma_validacao(app):
    dentro(app, editavel(aleatoria("r", 1, 3)), editavel(lista("l", [1, 2])))
    assert salvar(app, "A", [com_valores("B", r={"minimo": 5, "maximo": 1})]) is not None
    assert salvar(app, "A", [com_valores("B", l={"itens": []})]) is not None
    assert salvar(app, "A", [com_valores("B", r={"minimo": 2, "maximo": 4}, l={"itens": [7, 8, 9]})]) is None


def test_valores_dentro_de_laco_e_ramo_tambem_sao_conferidos(app):
    dentro(app, editavel(fixa("n", 5)))
    ruim = com_valores("B", n={"valor": "x"})
    assert salvar(app, "A", [{"tipo": "repetir", "vezes": 2, "blocos": [ruim]}])["caminho"] == [0, "blocos", 0]


def test_as_variaveis_editaveis_do_fluxo_com_os_valores_atuais(app):
    dentro(app, fixa("n", 5), editavel(fixa("e", 1)), editavel(progressiva("p", 2, 3, 9)))
    assert app.variaveis_editaveis("B") == [editavel(fixa("e", 1)), editavel(progressiva("p", 2, 3, 9))]
    assert app.variaveis_editaveis("Fantasma") == []


# ---- a execução ----


def rodar_a(app, dispositivo, esperar_fim, *blocos):
    assert salvar(app, "A", list(blocos)) is None
    executar(app, dispositivo)
    esperar_fim()
    return digitado(dispositivo)


def test_o_fluxo_de_dentro_roda_com_o_valor_proprio_e_dois_blocos_sao_independentes(app, dispositivo, esperar_fim):
    dentro(app, editavel(fixa("n", 5)))
    assert rodar_a(app, dispositivo, esperar_fim, com_valores("B", n={"valor": 7}), fluxo("B"), com_valores("B", n={"valor": 9})) == "759"


def test_valor_proprio_de_progressiva_e_lista(app, dispositivo, esperar_fim):
    assert salvar(app, "B", [texto("{n}"), proximo(), texto("{n}")], variaveis=[editavel(progressiva("n", 1, 1))]) is None
    assert rodar_a(app, dispositivo, esperar_fim, com_valores("B", n={"inicial": 4, "passo": 10})) == "414"


def test_o_fluxo_de_dentro_sozinho_usa_os_dele(app, dispositivo, esperar_fim):
    dentro(app, editavel(fixa("n", 5)))
    assert salvar(app, "A", [com_valores("B", n={"valor": 7})]) is None
    executar(app, dispositivo, "B")
    esperar_fim()
    assert digitado(dispositivo) == "5"


def test_quem_usa_o_do_fluxo_acompanha_as_mudancas_do_fluxo_de_dentro(app, dispositivo, esperar_fim, tmp_path):
    dentro(app, editavel(fixa("n", 5)), editavel(fixa("m", 1)))
    assert salvar(app, "B", [texto("{n}{m}")], variaveis=[editavel(fixa("n", 5)), editavel(fixa("m", 1))], original="B") is None
    assert salvar(app, "A", [com_valores("B", m={"valor": 2})]) is None
    assert salvar(app, "B", [texto("{n}{m}")], variaveis=[editavel(fixa("n", 6)), editavel(fixa("m", 1))], original="B") is None
    executar(app, dispositivo)
    esperar_fim()
    assert digitado(dispositivo) == "62"


def test_so_o_fluxo_logo_de_fora_ajusta(app, dispositivo, esperar_fim):
    assert salvar(app, "C", [texto("{n}")], variaveis=[editavel(fixa("n", 1))]) is None
    assert salvar(app, "B", [fluxo("C")]) is None
    assert salvar(app, "A", [com_valores("B", n={"valor": 9})]) is not None  # B não tem a variável n
    assert salvar(app, "A", [fluxo("B")]) is None
    executar(app, dispositivo)
    esperar_fim()
    assert digitado(dispositivo) == "1"


def test_o_valor_proprio_de_um_bloco_de_dentro_de_b_vale_so_para_ele(app, dispositivo, esperar_fim):
    assert salvar(app, "C", [texto("{n}")], variaveis=[editavel(fixa("n", 1))]) is None
    assert salvar(app, "B", [com_valores("C", n={"valor": 4}), fluxo("C")]) is None
    assert rodar_a(app, dispositivo, esperar_fim, fluxo("B")) == "41"


@pytest.mark.parametrize(
    "como",
    ["sumida", "nao_editavel", "invalido"],
)
def test_valor_proprio_invalido_na_execucao_para_com_o_motivo_dizendo_o_fluxo(app, dispositivo, esperar_fim, tmp_path, como):
    dentro(app, editavel(fixa("n", 5)))
    assert salvar(app, "A", [com_valores("B", n={"valor": 7})]) is None
    mudado = {"sumida": [fixa("outra")], "nao_editavel": [fixa("n", 5)], "invalido": [editavel(fixa("n", 5, tipo="date") | {"valor": "01/01/26"})]}[como]
    arquivo(tmp_path, "B", [{"tipo": "texto", "texto": "x"}], variaveis=mudado)
    executar(app, dispositivo)
    esperar_fim()
    assert "B" in motivo_do_erro(app) and digitado(dispositivo) == ""


# ---- exportar e importar ----


def test_exportar_e_importar_levam_editavel_e_valores(app, tmp_path, escolha):
    dentro(app, editavel(fixa("n", 5)))
    assert salvar(app, "A", [com_valores("B", n={"valor": 7})]) is None
    pasta = tmp_path / "saida"
    pasta.mkdir()
    escolha.caminho = str(pasta / "p.clicker")
    app.exportar("P", [], ["A"])
    with zipfile.ZipFile(pasta / "p.clicker") as z:
        assert json.loads(z.read("fluxos/B.json"))["variaveis"] == [editavel(fixa("n", 5))]
        assert json.loads(z.read("fluxos/A.json"))["blocos"] == [com_valores("B", n={"valor": 7})]
    for n in ("A", "B"):
        (tmp_path / "fluxos" / f"{n}.json").unlink()
    assert "importado" in app.importar()
    assert lido(tmp_path, "A")["blocos"] == [com_valores("B", n={"valor": 7})]
    assert lido(tmp_path, "B")["variaveis"] == [editavel(fixa("n", 5))]


def test_fluxos_antigos_sem_os_campos_novos_abrem_e_rodam_igual(app, dispositivo, esperar_fim, tmp_path):
    arquivo(tmp_path, "B", [{"tipo": "texto", "texto": "{n}"}], variaveis=[fixa("n", 5)])
    arquivo(tmp_path, "A", [fluxo("B")])
    executar(app, dispositivo)
    esperar_fim()
    assert digitado(dispositivo) == "5"


def test_o_valor_proprio_aceita_as_casas_da_variavel_e_some_se_elas_diminuem(app, tmp_path):
    v = editavel(fixa("n", 0.5, "double") | {"casas": 4})
    dentro(app, v)
    assert salvar(app, "A", [com_valores("B", n={"valor": 0.1234})]) is None
    assert app.salvar_fluxo("B", [texto("{n}")], "B", None, None, [v | {"casas": 1}]) is None
    assert lido(tmp_path, "A")["blocos"] == [{"tipo": "fluxo", "nome": "B"}]


def test_o_valor_proprio_nao_muda_as_casas(app):
    dentro(app, editavel(fixa("n", 0.5, "double")))
    assert salvar(app, "A", [com_valores("B", n={"casas": 4})]) is not None


def test_o_ajuste_rapido_usa_as_casas_da_variavel(app, tmp_path):
    dentro(app, editavel(fixa("n", 0.5, "double") | {"casas": 5}))
    assert app.salvar_ajuste("B", {"n": {"valor": 0.00002}}, {}) is None
    assert "5 casas" in app.salvar_ajuste("B", {"n": {"valor": 0.000002}}, {})
