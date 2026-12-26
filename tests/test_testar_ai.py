"""Testar o bloco AI no editor (`App.testar_ai`): o que ele mostra, o que recusa e como se cancela, com o motor falso."""

import time

import pytest

from clicker_bot.motor import ErroNoMotor, PrazoEsgotado
from conftest import salvar
from test_ai import VARIAVEIS, bloco_ai, certo
from test_executar import esperar_fim  # noqa: F401 (fixture)
from test_variaveis import fixa

IMAGEM = "0123456789abcdef.png"


@pytest.fixture
def testar(app, modelo):
    """Testa um bloco com o editor aberto e devolve o resultado, ou o motivo da recusa."""
    app.abrir_editor()

    def testar(bloco=None, variaveis=VARIAVEIS, **entrada):
        if motivo := app.testar_ai(bloco or bloco_ai(), variaveis, entrada or {"texto": "PADARIA SOL"}):
            return motivo
        return resultado(app)

    return testar


def resultado(app):
    fim = time.monotonic() + 5
    while time.monotonic() < fim:
        if (r := app.teste_da_ai()) is not None:
            return r
        time.sleep(0.005)
    pytest.fail("o teste não acabou")


def test_mostra_as_respostas_os_motivos_o_ramo_e_o_tempo(testar, motor, app, dispositivo):
    motor.respostas = [certo(loja="Sol")]
    r = testar()
    assert r["ramo"] == "respondeu" and r["segundos"] == 0 and "lido" not in r
    assert r["respostas"] == [{"valores": [["loja", "Sol"]], "motivo": "Está no topo.", "problema": ""}] * 3
    assert "PADARIA SOL" in motor.pedidos[0]["texto"] and motor.fechado
    assert dispositivo.enviadas == [] and app.teste_da_ai() is None  # o resultado sai uma vez só


def test_em_duvida_diz_por_que_e_o_problema_de_cada_resposta(testar, motor):
    motor.respostas = [[certo(loja="Sol"), certo(loja="Lua"), "nada disso"]]
    r = testar()
    assert r["ramo"] == "duvida" and "fora da forma" in r["porque"]
    assert [x["problema"] for x in r["respostas"]] == ["", "", "a resposta veio fora da forma pedida"]
    motor.respostas = [certo(True, loja="Sol")]
    assert testar()["respostas"][0]["problema"] == "faltam dados no texto"


def test_a_mais_votada_e_o_valor_como_a_variavel_o_mostra(testar, motor):
    motor.respostas = [[certo(N="1.5"), certo(N="1.5"), certo(N="2")]]
    r = testar(bloco_ai(("N", ""), na_duvida="mais_votada"), [*VARIAVEIS, fixa("n", 1, "double")], texto="custa 1.5 ou 2")
    assert r["ramo"] == "respondeu" and "2 de 3" in r["porque"]
    assert r["respostas"][0]["valores"][0][1].startswith("1,5")


def test_o_prazo_e_o_texto_vazio_seguem_por_em_duvida(testar, motor):
    motor.respostas = [PrazoEsgotado()]
    r = testar()
    assert r["ramo"] == "duvida" and "5 min" in r["porque"] and r["respostas"] == []
    assert "vazio" in testar(texto=" ")["porque"]


def test_a_area_e_lida_pelo_transcritor_e_o_texto_aparece(testar, motor, app, transcritor):
    app._rascunho.mkdir()
    (app._rascunho / IMAGEM).write_bytes(b"recorte")
    motor.respostas = [r"  PADARIA \(2 \times 3\) ", certo(loja="Sol")]
    r = testar(imagem=IMAGEM)
    assert r["lido"] == "PADARIA 2 × 3" and r["ramo"] == "respondeu"
    assert motor.pedidos[0]["imagem"] == b"recorte" and "PADARIA 2 × 3" in motor.pedidos[1]["texto"]
    assert "Marque" in testar(imagem="ffffffffffffffff.png") and "Marque" in testar(imagem=None)


def test_a_falha_do_motor_vira_motivo_e_deixa_testar_de_novo(testar, motor):
    motor.respostas = [ErroNoMotor("o motor não abriu"), certo(loja="Sol")]
    assert "o motor não abriu" in testar()["motivo"]
    assert testar()["ramo"] == "respondeu"


@pytest.mark.parametrize("bloco, trecho", [
    (bloco_ai(ler=None), "variável de texto que a AI lê"), (bloco_ai(contexto=""), "contexto"),
    (bloco_ai(("nada", "")), "não existe"), ({"tipo": "ai"}, "formato"), (None, "formato"),
])  # fmt: skip
def test_o_bloco_incompleto_e_recusado(app, modelo, motor, bloco, trecho):
    app.abrir_editor()
    assert trecho in app.testar_ai(bloco, VARIAVEIS, {"texto": "a"}) and motor.pedidos == []


def test_os_blocos_dos_ramos_nao_contam(testar, motor):
    motor.respostas = [certo(loja="Sol")]
    assert testar(bloco_ai(respondeu=[{"tipo": "texto", "texto": "{nada}"}]))["ramo"] == "respondeu"


def test_sem_modelo_ou_sem_transcritor_recusa(app, monkeypatch, testar):
    assert "transcritor" in testar(imagem=IMAGEM)
    monkeypatch.setattr(app._modelos, "_pronto", lambda arquivo: False)
    assert "modelo" in testar()


@pytest.mark.parametrize("parar", ["cancelar_teste_da_ai", "fechar_editor", "fechar"])
def test_cancelar_e_fechar_o_editor_ou_o_app_fecham_o_motor(app, modelo, motor, parar):
    app.abrir_editor()
    motor.demorar = True
    assert app.testar_ai(bloco_ai(), VARIAVEIS, {"texto": "a"}) is None
    assert app.teste_da_ai() is None
    getattr(app, parar)()
    assert resultado(app) == {"cancelado": True} and motor.fechado


def test_testar_e_executar_nao_se_misturam(app, modelo, motor, dispositivo, notificadas, criar, esperar_fim):  # noqa: F811
    criar("g")
    salvar(app, "f", [{"nome": "g", "velocidade": 1, "ciclos": 1}])
    app.selecionar_fluxo("f")
    app.abrir_editor()
    motor.demorar = True
    assert app.testar_ai(bloco_ai(), VARIAVEIS, {"texto": "a"}) is None
    assert "teste" in app.testar_ai(bloco_ai(), VARIAVEIS, {"texto": "a"})
    notificadas()
    assert app.ajustes() is None  # a janela principal pede direto para executar, que explica
    app.executar()
    [[evento, aviso]] = notificadas()
    assert evento == "aviso" and "testado" in aviso and dispositivo.enviadas == []
    assert "teste" in app.apagar_modelo("qwen3.5-9b")
    assert "testado" in app._impedimento({"tipo": "fluxo", "nome": "f"})
    app.cancelar_teste_da_ai()
    resultado(app)
    dispositivo.travar_a_partir_de = 0
    app.executar()
    assert "execução" in app.testar_ai(bloco_ai(), VARIAVEIS, {"texto": "a"})
    app.executar()
    esperar_fim()
