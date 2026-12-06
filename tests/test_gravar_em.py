"""Gravar em outra resolução (ADR 0003): a gravação troca a resolução do Windows e restaura ao terminar, cancelar ou sair."""

import json

import pytest

from clicker_bot.app import App

MENOR = [1600, 900]
ORIGINAL = [1920, 1080]


@pytest.fixture
def aceita(dispositivo):
    dispositivo.aceitos = [ORIGINAL, MENOR]
    return dispositivo


def gravar_um_clique(dispositivo):
    dispositivo.atalho_de_gravar()
    dispositivo.passar(1)
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    dispositivo.atalho_de_gravar()


def salva(tmp_path, nome):
    return json.loads((tmp_path / "gravacoes" / f"{nome}.json").read_text(encoding="utf-8"))


def avisos(notificadas):
    return [n[1] for n in notificadas() if n[0] == "aviso"]


def test_o_padrao_e_a_resolucao_atual_e_so_os_modos_aceitos_aparecem(app, aceita):
    assert app.gravar_em() == {"escolha": None, "modos": [ORIGINAL, MENOR]}


def test_gravar_em_outra_resolucao_troca_antes_de_capturar_e_restaura_ao_terminar(app, aceita, tmp_path):
    assert app.salvar_gravar_em(MENOR) is None
    aceita.atalho_de_gravar()
    assert aceita.tela == MENOR and aceita.ao_capturar  # trocou antes de capturar
    aceita.passar(1)
    aceita.botao("left", True)
    aceita.botao("left", False)
    aceita.atalho_de_gravar()
    assert aceita.tela == ORIGINAL and aceita.trocas == [(MENOR, 0), ("restaurar", 0)]
    assert app.salvar("g") is None
    assert salva(tmp_path, "g")["resolucao"] == MENOR


def test_pelo_botao_tambem(app, aceita):
    app.salvar_gravar_em(MENOR)
    app.gravar()
    assert aceita.tela == MENOR
    app.gravar()
    assert aceita.tela == ORIGINAL


def test_resolucao_atual_nao_troca_nada(app, aceita, tmp_path):
    gravar_um_clique(aceita)
    app.salvar("g")
    assert aceita.trocas == [] and salva(tmp_path, "g")["resolucao"] == ORIGINAL


def test_restaura_ao_gravar_nada(app, aceita, notificadas):
    app.salvar_gravar_em(MENOR)
    app.gravar()
    notificadas()
    app.gravar()
    assert aceita.tela == ORIGINAL
    assert ["fim", {"aviso": "Nada foi gravado."}] in notificadas()


def test_restaura_ao_sair_do_app_no_meio(app, aceita, tmp_path):
    app.salvar_gravar_em(MENOR)
    app.gravar()
    aceita.botao("left", True)
    aceita.botao("left", False)
    app.fechar()
    assert aceita.tela == ORIGINAL and aceita.trocas[-1][0] == "restaurar"


def test_regravar_usa_a_escolha(app, criar, aceita, tmp_path):
    criar("g")
    app.salvar_gravar_em(MENOR)
    assert app.regravar("g") is None
    assert aceita.tela == MENOR
    aceita.passar(1)
    aceita.botao("left", True)
    aceita.botao("left", False)
    app.gravar()
    assert aceita.tela == ORIGINAL
    assert app.substituir() is None
    assert salva(tmp_path, "g")["resolucao"] == MENOR


def test_falha_na_troca_nao_comeca_e_avisa(app, aceita, notificadas, criar):
    app.salvar_gravar_em(MENOR)
    aceita.falhar_na_troca = True
    notificadas()
    app.gravar()
    assert aceita.ao_capturar is None
    assert len(avisos(notificadas)) == 1
    criar("g")
    assert app.regravar("g")  # devolve o motivo
    assert aceita.ao_capturar is None
    aceita.falhar_na_troca = False
    assert app.regravar("g") is None  # a falha não deixou pendência nem destino


def test_a_escolha_sobrevive_a_reabrir_o_app(app, aceita, tmp_path):
    assert app.salvar_gravar_em(MENOR) is None
    novo = App(aceita, tmp_path, lambda *a: None)
    assert novo.gravar_em()["escolha"] == MENOR


def test_escolha_fora_dos_modos_e_recusada(app, aceita):
    assert app.salvar_gravar_em([1280, 1024])
    assert app.salvar_gravar_em("1600x900")
    assert app.gravar_em()["escolha"] is None


def test_voltar_para_resolucao_atual(app, aceita):
    app.salvar_gravar_em(MENOR)
    assert app.salvar_gravar_em(None) is None
    assert app.gravar_em()["escolha"] is None
    app.gravar()
    assert aceita.trocas == []


def test_modo_salvo_que_o_monitor_nao_aceita_mais_cai_em_resolucao_atual(app, aceita, tmp_path):
    app.salvar_gravar_em(MENOR)
    aceita.aceitos = [ORIGINAL]
    assert app.gravar_em() == {"escolha": None, "modos": [ORIGINAL]}
    app.gravar()
    assert aceita.trocas == []


def test_com_varios_monitores_so_resolucao_atual(app, aceita):
    app.salvar_gravar_em(MENOR)
    aceita.monitores_ligados = 2
    assert app.gravar_em() == {"escolha": None, "modos": []}
    assert app.salvar_gravar_em(MENOR)
    app.gravar()
    assert aceita.trocas == []
