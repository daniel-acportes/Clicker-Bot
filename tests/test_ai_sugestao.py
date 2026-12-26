"""A sugestão do Livre: o pedido ao modelo e o que o app faz com os nomes, os tipos e o contexto que voltam."""

import time

import pytest

from clicker_bot.motor import ErroNoMotor, PrazoEsgotado
from test_ai import VARIAVEIS, bloco_ai
from test_variaveis import fixa, progressiva


def sugeriu(*variaveis, contexto="O texto é um recibo. Ache a loja e o valor.", pergunta=""):
    return {"pergunta": pergunta, "contexto": contexto, "variaveis": [{"nome": n, "tipo": t, "descricao": d} for n, t, d in variaveis or [("loja", "texto", "o nome da loja")]]}


@pytest.fixture
def sugerir(app, modelo, motor):
    """O que volta ao editor para um objetivo quando o modelo responde `resposta`."""
    app.abrir_editor()

    def sugerir(resposta=None, variaveis=(), ler=None, objetivo="saber a loja"):
        motor.respostas = [resposta or sugeriu()]
        if motivo := app.sugerir_ai(objetivo, list(variaveis), ler):
            return motivo
        fim = time.monotonic() + 5
        while (resultado := app.teste_da_ai()) is None and time.monotonic() < fim:
            time.sleep(0.01)
        return resultado

    return sugerir


def test_do_objetivo_saem_o_contexto_e_as_variaveis_com_tipo_e_descricao(sugerir, motor):
    r = sugerir(sugeriu(("loja", "texto", "o nome da loja"), ("total", "decimal", "o valor pago"), ("dia", "data", ""), ("hora", "hora", ""), ("itens", "inteiro", "")))
    assert r["contexto"] == "O texto é um recibo. Ache a loja e o valor." and r["pergunta"] == ""
    assert r["resposta"][:2] == [{"variavel": "loja", "descricao": "o nome da loja"}, {"variavel": "total", "descricao": "o valor pago"}]
    assert [(v["nome"], v["tipo"], v["regra"], v["valor"]) for v in r["novas"]] == [
        ("loja", "string", "fixo", ""), ("total", "double", "fixo", 0), ("dia", "date", "fixo", "hoje"), ("hora", "time", "fixo", "agora"), ("itens", "int", "fixo", 0),
    ]
    [pedido] = motor.pedidos
    assert pedido["texto"] == "saber a loja" and pedido["vezes"] == 1 and pedido["raciocinio"] == {"enable_thinking": False}
    assert pedido["esquema"]["properties"]["variaveis"]["maxItems"] == 6 and motor.fechado


def test_o_que_foi_sugerido_e_aceito_ao_testar_o_bloco(app, sugerir):
    r = sugerir(sugeriu(("total", "decimal", "o valor pago"), ("dia", "data", "")), VARIAVEIS, "lido")
    assert app.testar_ai(bloco_ai() | {"contexto": r["contexto"], "resposta": r["resposta"]}, VARIAVEIS + r["novas"], {"texto": "a"}) is None


def test_aproveita_a_de_mesmo_nome_e_tipo_e_da_outro_nome_a_que_nao_serve(sugerir):
    fluxo = [fixa("Loja", "", "string"), fixa("total", 0), progressiva("n"), fixa("lido", "", "string"), {"nome": "itens", "tipo": "int", "regra": "lista", "itens": [1]}]
    r = sugerir(sugeriu(("loja", "texto", ""), ("total", "decimal", ""), ("n", "inteiro", ""), ("lido", "texto", ""), ("itens", "inteiro", ""), ("loja", "texto", "")), fluxo, "lido")
    assert [x["variavel"] for x in r["resposta"]] == ["Loja", "total_2", "n_2", "lido_2", "itens_2", "loja_2"]
    assert [v["nome"] for v in r["novas"]] == ["total_2", "n_2", "lido_2", "itens_2", "loja_2"]
    assert r["trocadas"] == {"total_2": "total", "n_2": "n", "lido_2": "lido", "itens_2": "itens", "loja_2": "loja"}


def test_a_pergunta_volta_junto_da_sugestao(sugerir):
    assert sugerir(sugeriu(pergunta=" Qual tela? "))["pergunta"] == "Qual tela?"


def test_o_contexto_nao_fala_da_forma_da_resposta(sugerir, motor):
    r = sugerir(sugeriu(contexto="Leia o recibo. Se faltar o total, retorne null. Responda em JSON! Avise se não for um recibo."))
    assert r["contexto"] == "Leia o recibo. Avise se não for um recibo."
    assert "JSON" in motor.pedidos[0]["instrucao"]  # e pede que não fale


@pytest.mark.parametrize("resposta, trecho", [
    ("isto não é JSON", "fora da forma"), ({"contexto": "a"}, "fora da forma"), (sugeriu(("Loja 1", "texto", "")), "fora da forma"), (sugeriu(("a", "lista", "")), "fora da forma"),
    (sugeriu(contexto="Retorne null."), "sem contexto"), (PrazoEsgotado(), "5 min"), (ErroNoMotor("o motor não abriu"), "o motor não abriu"),
])
def test_a_que_nao_serve_mostra_o_motivo(sugerir, resposta, trecho):
    r = sugerir(resposta)
    assert trecho in r["motivo"] and "sugerir" in r["motivo"]
    assert sugerir()["contexto"]  # e deixa pedir de novo


@pytest.mark.parametrize("objetivo", ["", "  ", "a" * 1001, None])
def test_o_objetivo_vazio_ou_longo_e_recusado(sugerir, motor, objetivo):
    assert "objetivo" in sugerir(objetivo=objetivo) and motor.pedidos == []


def test_cancelar_interrompe_e_fecha_o_motor(app, modelo, motor):
    app.abrir_editor()
    motor.demorar = True
    assert app.sugerir_ai("a loja", []) is None
    assert "ainda não acabou" in app.sugerir_ai("a loja", [])
    app.cancelar_teste_da_ai()
    fim = time.monotonic() + 5
    while (r := app.teste_da_ai()) is None and time.monotonic() < fim:
        time.sleep(0.01)
    assert r == {"cancelado": True} and motor.fechado


def test_sem_modelo_recusa(app, monkeypatch, sugerir):
    monkeypatch.setattr(app._modelos, "_pronto", lambda arquivo: False)
    assert "modelo" in sugerir()
