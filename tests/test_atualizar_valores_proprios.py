"""Salvar o fluxo de dentro atualiza os valores próprios nos fluxos que o usam, e avisa os que perderam valores."""

import json

import pytest

import clicker_bot.app as clicker_bot_app
from clicker_bot.regras import FILAS
from conftest import salvar
from test_decisao import decisao, texto
from test_lacos import repetir
from test_valores_proprios import com_valores, editavel, lido, lista
from test_variaveis import aleatoria, fixa, progressiva


def avisos(notificadas):
    return [d for e, d in notificadas() if e == "aviso"]


def dentro(app, *variaveis, blocos=None, renomeadas=None):
    """Salva o fluxo B (de dentro) com as `variaveis`; a segunda vez que é chamado, edita o B que já existe."""
    existe = (app._fluxos / "B.json").exists()
    return app.salvar_fluxo("B", blocos or [texto("x")], "B" if existe else None, None, None, list(variaveis), renomeadas)


@pytest.fixture
def usa(app, notificadas):
    """B com a variável editável n (valor 5) e o fluxo A usando B com n=9, em laço e em ramo; devolve A."""
    assert dentro(app, editavel(fixa("n", 5))) is None
    bloco = com_valores("B", n={"valor": 9})
    assert salvar(app, "A", [bloco, repetir(bloco), decisao(entao=[bloco], senao=[bloco])]) is None
    notificadas()


def valores_de_A(tmp_path):
    def pegar(blocos):
        for b in blocos:
            if b["tipo"] == "fluxo":
                yield b.get("valores")
            for f in FILAS:
                yield from pegar(b.get(f, ()))

    return list(pegar(lido(tmp_path, "A")["blocos"]))


def test_renomear_a_variavel_leva_o_valor_proprio_em_qualquer_fila(app, usa, tmp_path, notificadas):
    assert dentro(app, editavel(fixa("m", 5)), renomeadas={"n": "m"}) is None
    assert valores_de_A(tmp_path) == [{"m": {"valor": 9}}] * 4
    assert avisos(notificadas) == []


def test_renomear_varias_trocando_os_nomes(app, tmp_path, notificadas):
    assert dentro(app, editavel(fixa("x", 1)), editavel(fixa("y", 2))) is None
    assert salvar(app, "A", [com_valores("B", x={"valor": 10}, y={"valor": 20})]) is None
    assert dentro(app, editavel(fixa("y", 1)), editavel(fixa("x", 2)), renomeadas={"x": "y", "y": "x"}) is None
    assert valores_de_A(tmp_path) == [{"y": {"valor": 10}, "x": {"valor": 20}}]


def test_apagar_a_variavel_descarta_o_valor_e_avisa_o_fluxo(app, usa, tmp_path, notificadas):
    assert dentro(app) is None
    assert valores_de_A(tmp_path) == [None] * 4
    assert lido(tmp_path, "A")["blocos"][0] == {"tipo": "fluxo", "nome": "B"}
    [aviso] = avisos(notificadas)
    assert "A" in aviso


@pytest.mark.parametrize("nova", [fixa("n", 5), progressiva("n"), fixa("n", "texto") | {"tipo": "string"}, lista("n")])
def test_desmarcar_editavel_ou_trocar_tipo_ou_regra_descarta_o_valor(app, usa, tmp_path, notificadas, nova):
    assert dentro(app, nova) is None
    assert valores_de_A(tmp_path) == [None] * 4
    assert len(avisos(notificadas)) == 1


def test_valor_que_ficou_invalido_e_descartado_so_ele(app, tmp_path, notificadas):
    assert dentro(app, editavel(aleatoria("n", 1, 10)), editavel(fixa("k", 1))) is None
    assert salvar(app, "A", [com_valores("B", n={"minimo": 8}, k={"valor": 7})]) is None
    notificadas()
    assert dentro(app, editavel(aleatoria("n", 1, 5)), editavel(fixa("k", 1))) is None  # o mínimo 8 passaria do máximo 5
    assert valores_de_A(tmp_path) == [{"k": {"valor": 7}}]
    assert len(avisos(notificadas)) == 1


def test_sem_perdas_nao_ha_aviso_e_quem_nao_usa_nao_e_regravado(app, usa, tmp_path, notificadas, monkeypatch):
    assert salvar(app, "Outro", [texto("o")]) is None
    gravados = []
    original = clicker_bot_app.escrever_json
    monkeypatch.setattr(clicker_bot_app, "escrever_json", lambda arquivo, dados, novo=False: (gravados.append(arquivo.stem), original(arquivo, dados, novo)))
    assert dentro(app, editavel(fixa("n", 6))) is None
    assert avisos(notificadas) == [] and "Outro" not in gravados
    assert valores_de_A(tmp_path) == [{"n": {"valor": 9}}] * 4


def test_fluxo_de_fora_que_nao_atualiza_e_avisado(app, usa, tmp_path, notificadas, monkeypatch):
    original = clicker_bot_app.escrever_json

    def escrever(arquivo, dados, novo=False):
        if arquivo.stem == "A":
            raise OSError("em uso")
        original(arquivo, dados, novo)

    monkeypatch.setattr(clicker_bot_app, "escrever_json", escrever)
    assert dentro(app) is None
    assert [a for a in avisos(notificadas) if "A" in a]
    assert valores_de_A(tmp_path) == [{"n": {"valor": 9}}] * 4


def test_trocar_o_nome_do_fluxo_e_a_variavel_juntos(app, usa, tmp_path):
    assert app.salvar_fluxo("C", [texto("x")], "B", None, None, [editavel(fixa("m", 5))], {"n": "m"}) is None
    assert {b["nome"] for b in lido(tmp_path, "A")["blocos"] if b["tipo"] == "fluxo"} == {"C"}
    assert valores_de_A(tmp_path) == [{"m": {"valor": 9}}] * 4
    assert json.loads((tmp_path / "fluxos" / "C.json").read_text(encoding="utf-8"))["variaveis"][0]["nome"] == "m"
