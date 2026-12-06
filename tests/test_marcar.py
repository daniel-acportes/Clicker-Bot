"""Marcar na tela, do lado do App: esconde o editor, mostra o print congelado numa janela e devolve o ponto ou a área."""

import base64

import pytest

from conftest import salvar
from test_clique import ATUAL, MENOR, clique
from test_executar import esperar_fim  # noqa: F401 (fixture)


@pytest.fixture
def aceita(dispositivo):
    dispositivo.aceitos = [ATUAL, MENOR]
    return dispositivo


@pytest.fixture
def editando(app, editor):
    """O editor aberto; o pedido de abrir já foi dado à janela."""
    assert app.abrir_editor() is None
    editor.pedidos.clear()


def marcando(app, resolucao=None):
    assert app.iniciar_marcacao(resolucao) is None


def test_marcar_esconde_o_editor_abre_a_janela_e_entrega_o_print_da_tela(app, dispositivo, editor, marcador, editando):
    dispositivo.imagem = b"\x89PNGfoto"
    marcando(app)
    assert editor.pedidos == ["esconder"] and marcador.pedidos == ["abrir"]
    pedido = app.imagem_para_marcar()
    assert pedido["area"] == [0, 0, 1920, 1080]
    assert pedido["imagem"] == "data:image/png;base64," + base64.b64encode(b"\x89PNGfoto").decode()
    assert app.marcacao() is None  # ninguém marcou ainda


def test_clicar_devolve_um_ponto_e_o_editor_volta(app, editor, marcador, editando):
    marcando(app)
    assert app.marcado({"ponto": [640, 300]}) is None
    assert marcador.pedidos == ["abrir", "fechar"] and editor.pedidos == ["esconder", "mostrar"]
    assert app.marcacao() == {"ponto": [640, 300], "resolucao": ATUAL}
    assert app.marcacao() is None  # entregue uma vez só
    assert app.imagem_para_marcar() is None


def test_arrastar_devolve_uma_area(app, editando):
    marcando(app)
    assert app.marcado({"area": [100, 50, 300, 200]}) is None
    assert app.marcacao() == {"area": [100, 50, 300, 200], "resolucao": ATUAL}


def test_esc_cancela_sem_marcar_nada_e_o_editor_volta(app, editor, marcador, editando):
    marcando(app)
    app.cancelar_marcacao()
    assert app.marcacao() == {"cancelada": True}
    assert marcador.pedidos == ["abrir", "fechar"] and editor.pedidos == ["esconder", "mostrar"]


@pytest.mark.parametrize("lixo", [None, {}, {"ponto": [1]}, {"ponto": [1.5, 2]}, {"ponto": ["a", 2]}, {"area": [1, 2, 0, 5]}, {"area": [1, 2, 3]}, {"ponto": True}])
def test_marcacao_fora_do_formato_e_ignorada_e_a_janela_segue_aberta(app, marcador, editando, lixo):
    marcando(app)
    assert app.marcado(lixo)
    assert app.marcacao() is None and marcador.pedidos == ["abrir"]


def test_sem_marcar_nada_pedido_o_resto_nao_faz_nada(app, marcador, editando):
    assert app.marcado({"ponto": [1, 2]}) is None
    app.cancelar_marcacao()
    assert app.marcacao() is None and marcador.pedidos == []


def test_so_marca_com_o_editor_aberto(app, editor, marcador):
    assert app.iniciar_marcacao() == "Abra o editor de fluxos para marcar na tela."
    assert editor.pedidos == [] and marcador.pedidos == []


def test_uma_marcacao_por_vez(app, marcador, editando):
    marcando(app)
    assert app.iniciar_marcacao() == "Já está marcando na tela."
    assert marcador.pedidos == ["abrir"]


def test_nao_marca_durante_uma_gravacao(app, dispositivo, editor, editando):
    dispositivo.atalho_de_gravar()
    assert "gravação" in app.iniciar_marcacao()
    assert editor.pedidos == []
    dispositivo.atalho_de_gravar()


def test_nao_marca_durante_uma_execucao(app, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = 101
    assert salvar(app, "f", [{"tipo": "esperar", "segundos": 5}]) is None
    app.selecionar_fluxo("f")
    dispositivo.ao_atalho("executar")
    assert app.abrir_editor() is None
    assert "execução" in app.iniciar_marcacao()
    dispositivo.ao_atalho("executar")
    esperar_fim()


def test_os_atalhos_nao_gravam_nem_executam_enquanto_marca(app, dispositivo, notificadas):
    assert salvar(app, "f", [{"tipo": "esperar", "segundos": 1}]) is None
    app.selecionar_fluxo("f")
    assert app.abrir_editor() is None
    marcando(app)
    notificadas()
    dispositivo.ao_atalho("gravar")
    dispositivo.ao_atalho("executar")
    assert notificadas() == [] and dispositivo.ao_capturar is None and app._execucao is None


# ---- a resolução ----


def test_o_primeiro_ponto_usa_a_resolucao_escolhida_para_gravar_e_restaura_ao_fim(app, aceita, editando):
    assert app.salvar_gravar_em(MENOR) is None
    marcando(app)
    assert aceita.tela == MENOR and aceita.trocas == [(MENOR, 0)]
    assert app.imagem_para_marcar()["area"] == [0, 0, 1600, 900]  # o print saiu depois da troca
    app.marcado({"ponto": [10, 20]})
    assert aceita.tela == ATUAL and aceita.trocas[-1][0] == "restaurar"
    assert app.marcacao()["resolucao"] == MENOR


def test_sem_escolha_marca_na_resolucao_atual_sem_trocar(app, aceita, editando):
    marcando(app)
    app.marcado({"ponto": [10, 20]})
    assert aceita.trocas == [] and app.marcacao()["resolucao"] == ATUAL


def test_marcar_de_novo_troca_para_a_resolucao_do_fluxo_mesmo_com_outra_escolha(app, aceita, editando):
    assert app.salvar_gravar_em(ATUAL) is None
    marcando(app, MENOR)
    assert aceita.tela == MENOR
    app.cancelar_marcacao()
    assert aceita.tela == ATUAL and aceita.trocas[-1][0] == "restaurar"
    assert app.marcacao() == {"cancelada": True}


def test_resolucao_do_fluxo_que_o_monitor_nao_aceita_recusa_e_o_editor_fica(app, dispositivo, editor, marcador, editando):
    assert "1600×900" in app.iniciar_marcacao(MENOR)
    assert editor.pedidos == [] and marcador.pedidos == []


def test_com_varios_monitores_nao_troca_e_recusa(app, aceita, editor, editando):
    aceita.monitores_ligados = 2
    assert "um monitor" in app.iniciar_marcacao(MENOR)
    assert editor.pedidos == []


def test_falha_ao_trocar_a_resolucao_recusa_e_o_editor_volta(app, aceita, editor, marcador, editando):
    assert app.salvar_gravar_em(MENOR) is None
    aceita.falhar_na_troca = True
    assert "1600×900" in app.iniciar_marcacao()
    assert editor.pedidos == ["esconder", "mostrar"] and marcador.pedidos == []
    assert aceita.tela == ATUAL
    assert app.iniciar_marcacao() != "Já está marcando na tela."  # não ficou marcando


def test_fechar_o_app_cancela_a_marcacao_e_restaura_a_resolucao(app, aceita, marcador, editando):
    assert app.salvar_gravar_em(MENOR) is None
    marcando(app)
    assert app.fechar() is True
    assert aceita.tela == ATUAL and marcador.pedidos == ["abrir", "fechar"]


def test_o_editor_devolve_a_resolucao_do_fluxo(app, tmp_path):
    assert salvar(app, "f", [clique()], resolucao=MENOR) is None
    assert app.abrir_editor("f") is None
    assert app.dados_do_editor()["resolucao"] == MENOR
