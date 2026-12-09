"""A pausa ao fim de cada bloco de um fluxo: configurável, salva no config.json, e só nos fluxos."""

import json
import time

from test_acoes import esperar, rodar, teclas  # noqa: F401 (fixture)
from test_executar import INICIO, esperar_fim  # noqa: F401 (fixture)

from clicker_bot.app import PAUSA_PADRAO, App


def test_sem_escolha_vale_1_segundo(dispositivo, tmp_path, monkeypatch):
    monkeypatch.setattr("clicker_bot.app.PAUSA_PADRAO", PAUSA_PADRAO)
    assert App(dispositivo, tmp_path, lambda *_: None).pausa() == 1


def test_a_pausa_salva_vale_ao_abrir_de_novo(app, dispositivo, tmp_path):
    assert app.salvar_pausa(2.25) is None
    assert json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))["pausa"] == 2.2
    assert App(dispositivo, tmp_path, lambda *_: None).pausa() == 2.2


def test_pausa_fora_do_limite_e_recusada(app):
    for errado in (-1, 61, "1", True, None):
        assert app.salvar_pausa(errado) == "A pausa vai de 0 a 60 segundos."
    assert app.pausa() == 0


def test_cada_bloco_espera_a_pausa_antes_do_seguinte(app, rodar, dispositivo, esperar_fim):
    app.salvar_pausa(1.5)
    rodar(teclas(), teclas())
    esperar_fim()
    assert [i for i, _ in dispositivo.enviadas] == [INICIO] * 6 + [INICIO + 1.5] * 6
    assert dispositivo.agora() == INICIO + 3  # o último bloco também tem a sua


def test_o_bloco_esperar_nao_soma_a_pausa(app, rodar, dispositivo, esperar_fim):
    app.salvar_pausa(1)
    rodar(esperar(2), teclas())
    esperar_fim()
    assert dispositivo.enviadas[0][0] == INICIO + 2


def test_parar_durante_a_pausa_nao_executa_o_resto(app, rodar, dispositivo, esperar_fim):
    app.salvar_pausa(5)
    dispositivo.travar_a_partir_de = INICIO + 1
    rodar(teclas(), teclas())
    time.sleep(0.05)
    dispositivo.ao_atalho("executar")
    assert esperar_fim()[-1] == ["fim", {}]
    assert len(dispositivo.enviadas) == 6


def test_avancar_encerra_a_pausa(app, rodar, dispositivo, esperar_fim):
    app.salvar_pausa(5)
    dispositivo.travar_a_partir_de = INICIO + 1
    rodar(teclas(), teclas())
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")
    time.sleep(0.05)
    assert len(dispositivo.enviadas) == 12  # o segundo bloco rodou e está na pausa dele
    dispositivo.ao_atalho("avancar")
    esperar_fim()


def test_avancar_na_pausa_dentro_do_repetir_ate_nao_encerra_o_laco(app, rodar, dispositivo, esperar_fim):
    from test_decisao import aberto
    from test_lacos import ate_
    app.salvar_pausa(5)
    dispositivo.travar_a_partir_de = INICIO + 1
    rodar(ate_(teclas(), teclas(), condicoes=[aberto()], limite={"voltas": 1}))
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")  # na pausa depois do primeiro bloco: só ela acaba
    time.sleep(0.05)
    assert len(dispositivo.enviadas) == 12  # o segundo bloco do laço rodou
    dispositivo.ao_atalho("executar")
    esperar_fim()
