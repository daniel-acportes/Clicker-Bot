import json

import pytest

from conftest import ETAPAS


@pytest.fixture
def lido(tmp_path):
    return lambda nome="g": json.loads((tmp_path / "gravacoes" / f"{nome}.json").read_text(encoding="utf-8"))


@pytest.fixture
def selecionada(app, criar):
    criar("g", ajustes={"velocidade": 1.5, "ciclos": 7})
    app.selecionar("g")


def test_devolve_os_ajustes_salvos_da_gravacao_selecionada(app, selecionada):
    assert app.ajustes() == {"nome": "g", "velocidade": 1.5, "ciclos": 7}


def test_gravacao_nova_tem_1x_e_rodar_ate_parar(app, criar):
    criar("g")
    app.selecionar("g")
    assert app.ajustes() == {"nome": "g", "velocidade": 1, "ciclos": None}


def test_sem_gravacao_utilizavel_nao_ha_ajustes(app, criar):
    assert app.ajustes() is None
    criar("g", etapas="lixo")
    app.selecionar("g")
    assert app.ajustes() is None
    app.selecionar("sumiu")
    assert app.ajustes() is None


@pytest.mark.parametrize(
    "velocidade, ciclos",
    [(0.2, None), (4, 1), (1.3, 99), (4.0, None), (0.7, 50)],
)
def test_salva_ajustes_validos_sem_mexer_no_resto(app, criar, lido, velocidade, ciclos):
    criar("g", duracao=3.5)
    app.selecionar("g")
    assert app.salvar_ajustes(velocidade, ciclos) is None
    assert app.ajustes() == {"nome": "g", "velocidade": velocidade, "ciclos": ciclos}
    dados = lido()
    assert dados["etapas"] == ETAPAS
    assert dados["duracao"] == 3.5 and dados["resolucao"] == [1920, 1080]


@pytest.mark.parametrize(
    "velocidade, ciclos",
    [
        (0.1, None), (0, None), (4.1, None), (-1, None), (1.25, None), (0.35, 1),
        (True, None), ("1", None), (None, None), (float("nan"), None), (float("inf"), None),
        (1, 0), (1, 100), (1, -3), (1, 2.5), (1, "3"), (1, True), (1, float("nan")),
    ],
)
def test_recusa_ajustes_fora_dos_limites_e_nao_grava(app, selecionada, lido, velocidade, ciclos):
    assert app.salvar_ajustes(velocidade, ciclos)
    assert lido()["ajustes"] == {"velocidade": 1.5, "ciclos": 7}


def test_sem_selecao_ou_arquivo_ilegivel_recusa(app, criar):
    assert app.salvar_ajustes(1, None)
    criar("g", etapas="lixo")
    app.selecionar("g")
    assert app.salvar_ajustes(1, None)


def test_falha_na_escrita_nao_danifica_a_gravacao(app, selecionada, tmp_path, lido, monkeypatch):
    def quebra(*args, **kwargs):
        raise OSError("disco cheio")

    monkeypatch.setattr("clicker_bot.app.os.replace", quebra)
    assert app.salvar_ajustes(2, 3)
    assert lido()["ajustes"] == {"velocidade": 1.5, "ciclos": 7}
    assert [a.name for a in (tmp_path / "gravacoes").iterdir()] == ["g.json"]


def test_o_atalho_usa_os_ajustes_salvos_sem_popup(app, selecionada, dispositivo):
    app.salvar_ajustes(4, 1)
    app.selecionar("g")
    dispositivo.ao_atalho("executar")
    app.fechar()
    assert len(dispositivo.enviadas) == len(ETAPAS)
    assert [i for i, _ in dispositivo.enviadas][:2] == pytest.approx([100.125, 100.15])
