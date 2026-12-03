import time
from concurrent.futures import Future
from queue import Empty
from threading import Thread

import pytest

from clicker_bot.app import App
from conftest import ETAPAS

A = 65
BAIXO = {"tipo": "botao", "botao": "left", "pressionar": True, "x": 5, "y": 6}
TECLA_A = {"tipo": "tecla", "vk": A, "scan": 30, "estendida": False, "pressionar": True}
INICIO = 100.0  # relógio do dispositivo falso


@pytest.fixture
def executar(app, criar, dispositivo):
    """Cria e seleciona a gravação "g" e aperta o atalho de executar."""

    def executar(**campos):
        criar("g", **campos)
        app.selecionar("g")
        dispositivo.ao_atalho("executar")

    return executar


def ate(condicao):
    prazo = time.monotonic() + 2
    while not condicao():
        assert time.monotonic() < prazo, "a condição não aconteceu a tempo"
        time.sleep(0.001)


@pytest.fixture
def esperar_fim(notificacoes):
    """Espera o "fim" e devolve tudo que foi notificado até ele."""

    def esperar_fim():
        itens = []
        while not itens or itens[-1][0] != "fim":
            try:
                itens.append(notificacoes.get(timeout=2))
            except Empty:
                pytest.fail("a execução não terminou")
        return itens

    return esperar_fim


def teclas_e_botoes(dispositivo):
    return [(e.get("botao") or e["vk"], e["pressionar"]) for _, e in dispositivo.enviadas]


def test_envia_na_ordem_com_os_intervalos_divididos_pela_velocidade(executar, dispositivo, esperar_fim):
    executar(duracao=4, ajustes={"velocidade": 2, "ciclos": 1})
    assert esperar_fim() == [["inicio", None], ["fim", {}]]
    assert [e for _, e in dispositivo.enviadas] == ETAPAS
    assert [i for i, _ in dispositivo.enviadas] == pytest.approx([INICIO + e["tempo"] / 2 for e in ETAPAS])


def test_ciclo_dura_a_gravacao_inteira_com_as_pausas(executar, dispositivo, esperar_fim):
    executar(duracao=4, ajustes={"velocidade": 1, "ciclos": 3})
    esperar_fim()
    assert dispositivo.agora() == INICIO + 12
    assert [i for i, _ in dispositivo.enviadas[5:7]] == pytest.approx([INICIO + 4.5, INICIO + 4.6])


def test_para_sozinho_depois_do_numero_de_ciclos(executar, dispositivo, esperar_fim):
    executar(ajustes={"velocidade": 1, "ciclos": 2})
    esperar_fim()
    assert len(dispositivo.enviadas) == 2 * len(ETAPAS)


def test_sem_numero_de_ciclos_repete_ate_parar(app, executar, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 12.2  # logo depois do terceiro ciclo
    executar(duracao=4)
    ate(lambda: len(dispositivo.enviadas) == 3 * len(ETAPAS))
    app.executar()
    esperar_fim()
    assert len(dispositivo.enviadas) == 3 * len(ETAPAS)


def test_parar_em_pausa_longa_solta_o_que_ficou_pressionado(app, executar, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 30
    executar(duracao=60, etapas=[{"tempo": 1} | BAIXO, {"tempo": 2} | TECLA_A])
    ate(lambda: len(dispositivo.enviadas) == 2)
    antes = time.monotonic()
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert time.monotonic() - antes < 0.1
    assert sorted(teclas_e_botoes(dispositivo)[2:], key=str) == [("left", False), (A, False)]


def test_fechar_durante_a_execucao_para_e_solta_tudo(app, executar, dispositivo, notificadas):
    dispositivo.travar_a_partir_de = INICIO + 30
    executar(duracao=60, etapas=[{"tempo": 1} | TECLA_A])
    ate(lambda: len(dispositivo.enviadas) == 1)
    resposta = []
    fechando = Thread(target=lambda: resposta.append(app.fechar()), daemon=True)
    fechando.start()
    fechando.join(2)
    assert resposta == [True]
    assert teclas_e_botoes(dispositivo) == [(A, True), (A, False)]
    assert notificadas()[-1] == ["fim", {}]


def test_erro_no_envio_solta_tudo_e_avisa(executar, dispositivo, esperar_fim):
    dispositivo.falhar_no_envio = 1
    executar(duracao=60, etapas=[{"tempo": 1} | TECLA_A, {"tempo": 2} | BAIXO])
    fim = esperar_fim()[-1]
    assert fim[1]["aviso"]
    assert teclas_e_botoes(dispositivo) == [(A, True), (A, False)]


def test_comeca_de_novo_depois_de_terminar(app, executar, dispositivo, esperar_fim):
    executar(ajustes={"velocidade": 1, "ciclos": 1})
    esperar_fim()
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert len(dispositivo.enviadas) == 2 * len(ETAPAS)


def test_nao_grava_durante_a_execucao(app, executar, dispositivo, notificadas):
    dispositivo.travar_a_partir_de = INICIO + 30
    executar(duracao=60, etapas=[{"tempo": 1} | TECLA_A])
    ate(lambda: len(dispositivo.enviadas) == 1)
    dispositivo.ao_atalho("gravar")
    assert dispositivo.ao_capturar is None
    assert notificadas() == [["inicio", None]]
    app.executar()


def test_nao_executa_durante_a_gravacao(dispositivo, notificadas, criar, app):
    criar("g")
    app.selecionar("g")
    dispositivo.atalho_de_gravar()
    dispositivo.ao_atalho("executar")
    assert notificadas() == [["inicio", None]]
    assert dispositivo.enviadas == []


def _sem_selecao(app, criar, dispositivo):
    criar("g")


def _arquivo_sumiu(app, criar, dispositivo):
    app.selecionar("sumiu")


def _danificado(app, criar, dispositivo):
    criar("g", etapas="lixo")
    app.selecionar("g")


def _resolucao_diferente(app, criar, dispositivo):
    criar("g")
    app.selecionar("g")
    dispositivo.tela = [800, 600]


def _esperando_nome(app, criar, dispositivo):
    criar("g")
    app.selecionar("g")
    dispositivo.atalho_de_gravar()
    dispositivo.tecla(A, True)
    dispositivo.atalho_de_gravar()


@pytest.mark.parametrize(
    "preparar", [_sem_selecao, _arquivo_sumiu, _danificado, _resolucao_diferente, _esperando_nome]
)
def test_nao_envia_nada_e_avisa_quando_nao_pode_executar(app, criar, dispositivo, notificadas, preparar):
    preparar(app, criar, dispositivo)
    notificadas()
    app.executar()
    assert [n[0] for n in notificadas()] == ["aviso"]
    assert dispositivo.enviadas == []
    assert app.fechar() is not None  # nada ficou executando


def test_espera_a_janela_sair_da_frente_antes_de_enviar(dispositivo, tmp_path, criar):
    janela = Future()
    app = App(dispositivo, tmp_path, lambda evento, dados=None: janela)
    criar("g", ajustes={"velocidade": 1, "ciclos": 1})
    app.selecionar("g")
    app.executar()
    time.sleep(0.05)
    assert dispositivo.enviadas == []
    janela.set_result(None)
    ate(lambda: len(dispositivo.enviadas) == len(ETAPAS))


def test_parar_antes_de_a_janela_sair_da_frente_nao_trava(dispositivo, tmp_path, criar):
    app = App(dispositivo, tmp_path, lambda evento, dados=None: Future())
    criar("g")
    app.selecionar("g")
    app.executar()
    fechando = Thread(target=app.fechar, daemon=True)
    fechando.start()
    fechando.join(2)
    assert not fechando.is_alive()
    assert dispositivo.enviadas == []
