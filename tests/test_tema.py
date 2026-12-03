import json

import pytest

from clicker_bot.app import App

PADRAO = {"modo": "sistema", "cor": None}


def config(tmp_path):
    return json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))


def reabrir(dispositivo, tmp_path):
    return App(type(dispositivo)(), tmp_path, lambda *a: None)


def test_sem_tema_salvo_segue_o_sistema_sem_cor(app):
    assert app.tema() == PADRAO


@pytest.mark.parametrize("modo, cor", [("escuro", None), ("claro", "#e5484d"), ("sistema", "#3b7ef0")])
def test_tema_salvo_vale_na_hora_e_depois_de_reabrir(app, dispositivo, tmp_path, modo, cor):
    assert app.salvar_tema(modo, cor) is None
    assert app.tema() == {"modo": modo, "cor": cor}
    assert config(tmp_path)["tema"] == {"modo": modo, "cor": cor}
    assert reabrir(dispositivo, tmp_path).tema() == {"modo": modo, "cor": cor}
    assert [a.name for a in tmp_path.iterdir() if a.suffix == ".tmp"] == []


def test_cor_em_maiusculas_e_guardada_em_minusculas(app):
    assert app.salvar_tema("escuro", "#E5484D") is None
    assert app.tema()["cor"] == "#e5484d"


def test_guarda_as_outras_chaves_do_config(app, dispositivo, tmp_path):
    novo = {"nome": "Ctrl+F10", "vk": 0x79, "modificadores": ["ctrl"]}
    (tmp_path / "config.json").write_text(json.dumps({"atalhos": {"x": novo}, "outra": 1}), encoding="utf-8")
    assert app.salvar_tema("claro", None) is None
    assert config(tmp_path) == {"atalhos": {"x": novo}, "outra": 1, "tema": {"modo": "claro", "cor": None}}


def test_escolher_atalho_guarda_o_tema(app, dispositivo, tmp_path):
    app.salvar_tema("claro", "#3b7ef0")
    assert app.escolher_atalho("gravar") is None
    dispositivo.pressionar_atalho("Ctrl+F10", 0x79, "ctrl")
    assert config(tmp_path)["tema"] == {"modo": "claro", "cor": "#3b7ef0"}


@pytest.mark.parametrize(
    "modo, cor",
    [("roxo", None), ("", None), (None, None), (["claro"], None), (1, None),
     ("claro", "e5484d"), ("claro", "#e5484"), ("claro", "#e5484dd"), ("claro", "#gggggg"), ("claro", "red"),
     ("claro", ""), ("claro", 5), ("claro", ["#e5484d"])],
)  # fmt: skip
def test_tema_invalido_e_recusado_com_o_motivo_e_nada_muda(app, tmp_path, modo, cor):
    app.salvar_tema("escuro", "#3b7ef0")
    motivo = app.salvar_tema(modo, cor)
    assert isinstance(motivo, str) and motivo
    assert app.tema() == {"modo": "escuro", "cor": "#3b7ef0"}
    assert config(tmp_path)["tema"] == {"modo": "escuro", "cor": "#3b7ef0"}


@pytest.mark.parametrize(
    "lixo",
    ["claro", None, 3, [], {}, {"modo": "claro"}, {"modo": "roxo", "cor": None}, {"modo": "claro", "cor": "azul"},
     {"modo": "claro", "cor": None, "extra": 1}, {"modo": ["claro"], "cor": None}],
)  # fmt: skip
def test_tema_invalido_no_arquivo_vale_como_o_padrao_sem_erro(dispositivo, tmp_path, lixo):
    (tmp_path / "config.json").write_text(json.dumps({"tema": lixo}), encoding="utf-8")
    assert reabrir(dispositivo, tmp_path).tema() == PADRAO


def test_config_ilegivel_vale_como_o_padrao(dispositivo, tmp_path):
    (tmp_path / "config.json").write_text("{não é json", encoding="utf-8")
    assert reabrir(dispositivo, tmp_path).tema() == PADRAO


def test_falha_ao_gravar_devolve_o_motivo_e_mantem_o_tema(app, tmp_path):
    app.salvar_tema("escuro", None)
    (tmp_path / "config.json.tmp").mkdir()  # o temporário não pode ser criado
    motivo = app.salvar_tema("claro", "#3b7ef0")
    assert isinstance(motivo, str) and motivo
    assert app.tema() == {"modo": "escuro", "cor": None}


def test_o_tema_devolvido_nao_altera_o_do_app(app):
    app.tema()["modo"] = "claro"
    assert app.tema() == PADRAO
