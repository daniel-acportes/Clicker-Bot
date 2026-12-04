import time

import pytest

from test_executar import A, INICIO, TECLA_A, ate, esperar_fim, executar, teclas_e_botoes  # noqa: F401 (fixture)
from test_executar_fluxo import item, rodar, rola  # noqa: F401 (fixture)


def dys(dispositivo):
    return [e["dy"] for _, e in dispositivo.enviadas if e["tipo"] == "rolagem"]


@pytest.fixture
def duas(criar):
    """"a" é longa e "b" curta; a espera de 100,5 s do relógio falso trava "a" no primeiro envio."""
    criar("a", duracao=60, etapas=[{"tempo": 1, "tipo": "rolagem", "dx": 0, "dy": -1, "x": 1, "y": 2}])
    criar("b", duracao=0.3, etapas=[rola(0.2, dy=-2)])


def test_avancar_interrompe_a_gravacao_com_ciclos_ate_avancar_e_segue(rodar, duas, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 0.5
    rodar([item("a", ciclos=None), item("b")])
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")
    esperar_fim()
    assert dys(dispositivo) == [-2]  # "a" parou sem enviar mais nada e "b" rodou


def test_avancar_tambem_vale_com_numero_fixo_de_ciclos(rodar, duas, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 0.5
    rodar([item("a", ciclos=5), item("b")])
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")
    esperar_fim()
    assert dys(dispositivo) == [-2]


def test_a_gravacao_seguinte_conta_o_tempo_de_agora(rodar, duas, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 0.5
    dispositivo.soltou.clear()
    rodar([item("a", ciclos=None), item("b")])
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")
    ate(lambda: dispositivo.esperando_soltar)
    dispositivo.passar(10)
    dispositivo.travar_a_partir_de = None
    dispositivo.soltou.set()
    esperar_fim()
    [(instante, _)] = [(i, e) for i, e in dispositivo.enviadas if e["tipo"] == "rolagem"]
    assert instante == INICIO + 10.2


def test_solta_o_que_ficou_preso_e_so_segue_quando_o_usuario_solta(rodar, criar, dispositivo, esperar_fim):
    criar("a", duracao=60, etapas=[{"tempo": 0.1} | TECLA_A, rola(1)])
    criar("b", duracao=0.3, etapas=[rola(0.2, dy=-2)])
    dispositivo.travar_a_partir_de = INICIO + 0.5
    dispositivo.soltou.clear()
    rodar([item("a", ciclos=None), item("b")])
    ate(lambda: len(dispositivo.enviadas) == 1)
    time.sleep(0.02)
    dispositivo.ao_atalho("avancar")
    ate(lambda: dispositivo.esperando_soltar)
    assert teclas_e_botoes(dispositivo) == [(A, True), (A, False)]  # soltou antes de esperar
    time.sleep(0.05)
    assert len(dispositivo.enviadas) == 2  # "b" ainda não começou
    dispositivo.soltou.set()
    esperar_fim()
    assert dys(dispositivo) == [-2]


def test_executar_ainda_para_o_fluxo_durante_a_espera(rodar, duas, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 0.5
    dispositivo.soltou.clear()
    rodar([item("a", ciclos=None), item("b")])
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")
    ate(lambda: dispositivo.esperando_soltar)
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert dys(dispositivo) == []


def test_na_ultima_gravacao_segue_para_a_proxima_repeticao_e_depois_termina(rodar, duas, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 0.5
    rodar([item("a", ciclos=None)], repeticao=2)
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")  # a repetição 1 acaba, a 2 começa
    ate(lambda: len(dispositivo.esperas_de_soltar) == 1)
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")  # fim do fluxo: não espera soltar de novo
    esperar_fim()
    assert len(dispositivo.esperas_de_soltar) == 1 and dys(dispositivo) == []


def test_avancar_fora_de_um_fluxo_nao_faz_nada(app, executar, dispositivo, notificadas, notificacoes, esperar_fim):
    dispositivo.ao_atalho("avancar")  # nada rodando
    assert notificadas() == []
    app.gravar()
    notificadas()
    dispositivo.ao_atalho("avancar")  # gravando
    assert notificadas() == []
    app.gravar()
    app.descartar()
    notificadas()
    dispositivo.travar_a_partir_de = INICIO + 12.2
    executar(duracao=4)  # gravação avulsa, até parar
    ate(lambda: len(dispositivo.enviadas) == 15)
    dispositivo.ao_atalho("avancar")
    time.sleep(0.05)
    assert [e for e, _ in notificadas()] == ["inicio"] and len(dispositivo.enviadas) == 15
    app.executar()
    esperar_fim()
