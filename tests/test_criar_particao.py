"""O botão "+" das abas Gravações e Fluxos: cria uma partição vazia."""

import json

import pytest

import clicker_bot.app as clicker_bot_app


def organizacao(tmp_path):
    return json.loads((tmp_path / "organizacao.json").read_text(encoding="utf-8"))


def test_cria_uma_particao_vazia_no_fim_e_ela_volta_ao_reabrir(app, criar, tmp_path):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    assert app.criar_particao("gravacao", "  Trabalho  ") is None
    assert app.listar()["particoes"] == ["Casa", "Trabalho"]
    assert organizacao(tmp_path)["gravacao"]["particoes"] == ["Casa", "Trabalho"]
    assert [g["particao"] for g in app.listar()["gravacoes"]] == ["Casa"]  # vazia: nenhum item entrou nela


def test_as_particoes_dos_fluxos_sao_separadas(app):
    assert app.criar_particao("fluxo", "Casa") is None
    assert app.listar_fluxos()["particoes"] == ["Casa"]
    assert app.listar()["particoes"] == []
    assert app.criar_particao("gravacao", "Casa") is None  # o mesmo nome na outra aba serve


@pytest.mark.parametrize("nome", ["", "   ", None, 3])
def test_sem_nome_nada_e_criado(app, tmp_path, nome):
    assert app.criar_particao("gravacao", nome) == "Informe um nome para a partição."
    assert app.listar()["particoes"] == []


def test_nome_repetido_na_mesma_aba_e_recusado_como_no_renomear(app):
    app.criar_particao("gravacao", "Casa")
    assert app.criar_particao("gravacao", "casa") == "Já existe uma partição com esse nome nesta aba."
    assert app.listar()["particoes"] == ["Casa"]


def test_nome_longo_demais_e_recusado(app):
    assert "caracteres" in app.criar_particao("gravacao", "x" * (clicker_bot_app.MAX_PARTICAO + 1))


def test_tipo_desconhecido_e_recusado(app):
    assert app.criar_particao("agendamento", "Casa") is not None


def test_falha_ao_gravar_avisa_e_nada_muda(app, monkeypatch):
    def falha(*_, **__):
        raise OSError

    monkeypatch.setattr(clicker_bot_app, "escrever_json", falha)
    assert app.criar_particao("gravacao", "Casa") == "Não foi possível criar a partição."
    monkeypatch.undo()
    assert app.listar()["particoes"] == []


def test_a_particao_criada_recebe_um_item_movido(app, criar):
    criar("g")
    app.criar_particao("gravacao", "Casa")
    assert app.mover_item("gravacao", "g", "Casa", 0) is None
    assert app.listar()["gravacoes"][0]["particao"] == "Casa"
