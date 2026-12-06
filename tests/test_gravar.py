import json

import pytest

from conftest import CTRL

A, C = 65, 67


@pytest.fixture
def gravar_a(app, dispositivo):
    """Deixa uma gravação com a tecla A esperando o nome."""

    def gravar_a():
        dispositivo.atalho_de_gravar()
        dispositivo.tecla(A, True)
        dispositivo.tecla(A, False)
        dispositivo.atalho_de_gravar()

    return gravar_a


def salva(tmp_path, nome):
    return json.loads((tmp_path / "gravacoes" / f"{nome}.json").read_text(encoding="utf-8"))


def teclas(etapas):
    return [(e["vk"], e["pressionar"]) for e in etapas]


def test_grava_etapas_com_tempo_e_pausas(app, dispositivo, tmp_path):
    dispositivo.atalho_de_gravar()
    dispositivo.passar(2)
    dispositivo.botao("left", True, 300, 400)
    dispositivo.passar(0.5)
    dispositivo.botao("left", False, 350, 400)
    dispositivo.ao_capturar({"tipo": "rolagem", "dx": 0, "dy": -120, "x": 1, "y": 2})
    dispositivo.passar(3)
    dispositivo.atalho_de_gravar()
    assert app.salvar("Café") is None
    assert salva(tmp_path, "Café") == {
        "resolucao": [1920, 1080],
        "escala": 100,  # v3.1: a gravação guarda a escala do Windows, para avisar se ela mudar
        "duracao": 5.5,
        "ajustes": {"velocidade": 1, "ciclos": None},
        "etapas": [
            {"tempo": 2, "tipo": "botao", "botao": "left", "pressionar": True, "x": 300, "y": 400},
            {"tempo": 2.5, "tipo": "botao", "botao": "left", "pressionar": False, "x": 350, "y": 400},
            {"tempo": 2.5, "tipo": "rolagem", "dx": 0, "dy": -120, "x": 1, "y": 2},
        ],
    }


def test_atalho_nao_vira_etapa(app, gravar_a, tmp_path):
    gravar_a()
    app.salvar("a")
    assert teclas(salva(tmp_path, "a")["etapas"]) == [(A, True), (A, False)]


def test_ctrl_segurado_com_repeticao_antes_de_parar_nao_vira_etapa(app, dispositivo, tmp_path):
    dispositivo.atalho_de_gravar()
    dispositivo.tecla(A, True)
    dispositivo.tecla(A, False)
    dispositivo.tecla(CTRL, True)
    dispositivo.atalho_de_gravar()
    app.salvar("a")
    assert teclas(salva(tmp_path, "a")["etapas"]) == [(A, True), (A, False)]


def test_ctrl_usado_em_uma_combinacao_antes_de_parar_e_mantido_e_solto(app, dispositivo, tmp_path):
    dispositivo.atalho_de_gravar()
    dispositivo.tecla(CTRL, True)
    dispositivo.tecla(C, True)
    dispositivo.tecla(C, False)
    dispositivo.passar(1)
    dispositivo.ao_atalho("gravar")
    app.salvar("copiar")
    assert teclas(salva(tmp_path, "copiar")["etapas"]) == [(CTRL, True), (C, True), (C, False), (CTRL, False)]


def test_comeca_e_termina_avisando(dispositivo, notificadas, gravar_a):
    gravar_a()
    assert notificadas() == [["inicio", None], ["fim", {"nomear": True}]]


def test_sem_etapas_nao_salva_e_avisa(app, dispositivo, notificadas):
    dispositivo.atalho_de_gravar()
    dispositivo.atalho_de_gravar()
    assert notificadas()[-1] == ["fim", {"aviso": "Nada foi gravado."}]
    assert app.listar()["gravacoes"] == []


@pytest.mark.parametrize("nome", ["", "   ", "a/b", "a\\b", "a:b", "a?", "NUL", "con.txt", "fim.", "x" * 300])
def test_recusa_nome_invalido(app, gravar_a, nome):
    gravar_a()
    assert app.salvar(nome)
    assert app.listar()["gravacoes"] == []
    assert app.salvar("bom") is None


def test_recusa_nome_repetido_sem_sobrescrever(app, criar, gravar_a, tmp_path):
    criar("Café")
    antes = salva(tmp_path, "Café")
    gravar_a()
    assert "Já existe" in app.salvar("CAFÉ")
    assert salva(tmp_path, "Café") == antes


def test_salva_fica_selecionada(app, gravar_a):
    gravar_a()
    app.salvar(" nova ")
    assert app.listar()["selecionada"] == "nova"


def test_nao_grava_por_cima_de_uma_sem_nome(app, gravar_a, dispositivo, notificadas, tmp_path):
    gravar_a()
    notificadas()
    dispositivo.atalho_de_gravar()
    assert notificadas()[0][0] == "aviso"
    assert app.salvar("a") is None


def test_descartar_permite_gravar_de_novo(app, gravar_a):
    gravar_a()
    app.descartar()
    gravar_a()
    assert app.salvar("a") is None


def test_fechar_nao_perde_gravacao_sem_nome(app, dispositivo):
    assert app.fechar() is True
    dispositivo.atalho_de_gravar()
    dispositivo.tecla(A, True)
    assert app.fechar() is False
    assert app.salvar("a") is None
    assert app.fechar() is True


def test_voltar_ao_app_termina_a_gravacao_sem_o_clique_que_o_trouxe(app, gravar_a, dispositivo, tmp_path):
    dispositivo.atalho_de_gravar()
    dispositivo.tecla(A, True)
    dispositivo.tecla(A, False)
    dispositivo.botao("left", True, 900, 1070)
    dispositivo.botao("left", False, 900, 1070)
    app.janela_voltou()
    app.salvar("a")
    assert teclas(salva(tmp_path, "a")["etapas"]) == [(A, True), (A, False)]


def test_janela_voltar_sem_gravacao_nao_faz_nada(app, notificadas):
    app.janela_voltou()
    assert notificadas() == []


def test_falha_ao_salvar_nao_ocupa_o_nome(app, gravar_a, monkeypatch, tmp_path):
    gravar_a()

    def disco_cheio(dados, arquivo, **_):
        arquivo.write("{")
        raise OSError("disco cheio")

    with monkeypatch.context() as m:
        m.setattr(json, "dump", disco_cheio)
        assert app.salvar("a")
    assert list((tmp_path / "gravacoes").iterdir()) == []
    assert app.salvar("a") is None


@pytest.mark.parametrize("nome", [".", ".."])
def test_recusa_nome_so_de_pontos(app, gravar_a, nome):
    gravar_a()
    assert app.salvar(nome)
