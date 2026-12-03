import copy
import json

import pytest

from clicker_bot.app import ATALHOS, App

PADRAO = copy.deepcopy(ATALHOS)
F9, F10 = 0x78, 0x79


def escolher(app, dispositivo, qual, nome, vk, *modificadores):
    assert app.escolher_atalho(qual) is None
    dispositivo.pressionar_atalho(nome, vk, *modificadores)


def test_sem_escolha_salva_valem_ctrl_f9_e_f9(app, dispositivo):
    assert app.atalhos() == PADRAO
    assert PADRAO["gravar"]["nome"] == "Ctrl+F9" and PADRAO["executar"]["nome"] == "F9"
    assert dispositivo.atalhos == PADRAO


def test_novo_atalho_vale_na_hora_e_depois_de_reabrir(app, dispositivo, notificadas, tmp_path):
    escolher(app, dispositivo, "gravar", "Ctrl+F10", F10, "ctrl")
    novo = {"nome": "Ctrl+F10", "vk": F10, "modificadores": ["ctrl"]}
    assert notificadas() == [["atalho", {"atalhos": {"gravar": novo, "executar": PADRAO["executar"]}, "erro": None}]]
    assert dispositivo.atalhos["gravar"] == app.atalhos()["gravar"] == novo
    dispositivo.ao_atalho("gravar")  # o atalho novo dispara a gravação
    assert notificadas() == [["inicio", None]]
    reaberto = App(type(dispositivo)(), tmp_path, lambda *a: None)
    assert reaberto.atalhos()["gravar"] == novo and reaberto.atalhos()["executar"] == PADRAO["executar"]


def test_nao_altera_o_padrao_compartilhado(app, dispositivo, tmp_path):
    escolher(app, dispositivo, "executar", "F10", F10)
    assert ATALHOS == PADRAO
    outro = App(type(dispositivo)(), tmp_path / "outra", lambda *a: None)
    assert outro.atalhos() == PADRAO


def test_guarda_as_outras_chaves_do_config(app, dispositivo, tmp_path):
    (tmp_path / "config.json").write_text(json.dumps({"tema": "claro"}), encoding="utf-8")
    escolher(app, dispositivo, "executar", "F10", F10)
    config = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert config["tema"] == "claro" and config["atalhos"]["executar"]["nome"] == "F10"
    assert [a.name for a in tmp_path.iterdir() if a.suffix == ".tmp"] == []


@pytest.mark.parametrize(
    "nome, vk, modificadores",
    [("F10", F10, ()), ("Ctrl+A", 0x41, ("ctrl",)), ("Alt+Espaço", 0x20, ("alt",)), ("Shift+F1", 0x70, ("shift",)),
     ("Ctrl+Shift+Num 5", 0x65, ("ctrl", "shift")), ("Pause", 0x13, ()), ("Insert", 0x2D, ())],
)  # fmt: skip
def test_aceita_o_que_nao_digita_ou_vem_com_ctrl_ou_alt(app, dispositivo, notificadas, nome, vk, modificadores):
    escolher(app, dispositivo, "gravar", nome, vk, *modificadores)
    assert notificadas()[0][1]["erro"] is None
    assert app.atalhos()["gravar"]["nome"] == nome


@pytest.mark.parametrize(
    "nome, vk, modificadores, trecho",
    [
        ("A", 0x41, (), "Ctrl ou Alt"),
        ("Shift+A", 0x41, ("shift",), "Ctrl ou Alt"),
        ("7", 0x37, (), "Ctrl ou Alt"),
        ("Espaço", 0x20, (), "Ctrl ou Alt"),
        ("Enter", 0x0D, (), "Ctrl ou Alt"),
        ("Num 1", 0x61, (), "Ctrl ou Alt"),
        (",", 0xBC, (), "Ctrl ou Alt"),
        ("F9", F9, (), "já é o de"),  # igual ao de executar
    ],
)  # fmt: skip
def test_recusa_com_explicacao_e_mantem_o_anterior(app, dispositivo, notificadas, tmp_path, nome, vk, modificadores, trecho):
    escolher(app, dispositivo, "gravar", nome, vk, *modificadores)
    [[evento, dados]] = notificadas()
    assert evento == "atalho" and trecho in dados["erro"] and dados["atalhos"] == PADRAO
    assert app.atalhos() == PADRAO and not (tmp_path / "config.json").exists()


def test_recusa_atalho_igual_ao_outro_mesmo_com_nome_diferente(app, dispositivo, notificadas):
    escolher(app, dispositivo, "gravar", "Ctrl+F9 (outro nome)", F9, "ctrl")  # é o próprio atalho: ok
    notificadas()
    escolher(app, dispositivo, "executar", "outro", F9, "ctrl")
    assert "já é o de" in notificadas()[0][1]["erro"]


def test_recusa_atalho_usado_por_outro_programa(app, dispositivo, notificadas, tmp_path):
    dispositivo.ocupados = {"Ctrl+F10"}
    escolher(app, dispositivo, "gravar", "Ctrl+F10", F10, "ctrl")
    [[_, dados]] = notificadas()
    assert "outro programa" in dados["erro"] and app.atalhos() == PADRAO
    assert not (tmp_path / "config.json").exists()


def test_falha_ao_salvar_recusa_e_mantem_o_anterior(app, dispositivo, notificadas, monkeypatch):
    def quebra(*args, **kwargs):
        raise OSError("disco cheio")

    monkeypatch.setattr("clicker_bot.app.os.replace", quebra)
    escolher(app, dispositivo, "gravar", "Ctrl+F10", F10, "ctrl")
    assert "salvar" in notificadas()[0][1]["erro"]
    assert app.atalhos() == dispositivo.atalhos == PADRAO


@pytest.mark.parametrize(
    "conteudo",
    [
        "{não é json", "[]", '{"atalhos": 3}', '{"atalhos": {"gravar": null, "executar": null}}',
        json.dumps({"atalhos": {"gravar": PADRAO["gravar"]}}),
        json.dumps({"atalhos": {"gravar": {"nome": "F1", "vk": "x", "modificadores": []}, "executar": PADRAO["executar"]}}),
        json.dumps({"atalhos": {"gravar": {"nome": "A", "vk": 0x41, "modificadores": []}, "executar": PADRAO["executar"]}}),
        json.dumps({"atalhos": {"gravar": {"nome": "X", "vk": 0x70, "modificadores": ["win"]}, "executar": PADRAO["executar"]}}),
        json.dumps({"atalhos": {"gravar": PADRAO["executar"], "executar": PADRAO["executar"]}}),
    ],
)  # fmt: skip
def test_config_ausente_ou_invalido_volta_aos_padroes(dispositivo, tmp_path, conteudo):
    (tmp_path / "config.json").write_text(conteudo, encoding="utf-8")
    assert App(dispositivo, tmp_path, lambda *a: None).atalhos() == PADRAO


def test_nao_escolhe_durante_gravacao_ou_execucao(app, dispositivo, criar):
    criar("g")
    app.selecionar("g")
    app.gravar()
    assert app.escolher_atalho("gravar") and dispositivo.ao_escolher is None
    app.gravar()
    app.descartar()
    dispositivo.travar_a_partir_de = 0
    app.executar()
    assert app.escolher_atalho("gravar") and dispositivo.ao_escolher is None
    app.fechar()


def test_qual_desconhecido_e_recusado(app, dispositivo):
    assert app.escolher_atalho("apagar") and dispositivo.ao_escolher is None


def test_cancelar_a_escolha_desfaz_no_dispositivo(app, dispositivo):
    app.escolher_atalho("gravar")
    app.cancelar_escolha()
    assert dispositivo.ao_escolher is None


def test_modificador_estranho_no_config_nao_impede_o_app_de_abrir(dispositivo, tmp_path):
    ruim = {"nome": "F8", "vk": 0x77, "modificadores": [{}]}
    config = {"atalhos": {"gravar": ruim, "executar": ruim}}
    (tmp_path / "config.json").write_text(json.dumps(config), encoding="utf-8")
    assert App(dispositivo, tmp_path, print).atalhos() == ATALHOS


@pytest.mark.parametrize("vk", [0x2E, 0x25, 0x24, 0x22])
def test_recusa_tecla_de_edicao_sozinha(app, dispositivo, vk):
    escolher(app, dispositivo, "executar", "Delete", vk)
    assert app.atalhos() == PADRAO
