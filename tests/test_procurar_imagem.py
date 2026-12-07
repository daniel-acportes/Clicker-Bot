"""A busca de uma imagem de referência em qualquer lugar de uma área (numpy, ADR 0006), sem a tela: imagens montadas no teste."""

import time

import numpy as np
import pytest

from clicker_bot.dispositivo import procurar

TOLERANCIA = 10


def ruido(altura, largura, semente=1):
    return np.random.default_rng(semente).integers(0, 256, (altura, largura, 3), dtype=np.uint8)


def colar(tela, referencia, x, y):
    h, w, _ = referencia.shape
    tela[y : y + h, x : x + w] = referencia
    return tela


def test_acha_a_referencia_e_devolve_a_posicao_e_a_semelhanca():
    referencia = ruido(6, 8, semente=2)
    tela = colar(ruido(40, 60), referencia, 17, 9)
    assert procurar(tela, referencia, TOLERANCIA, 0.95) == (17, 9, 1.0)


def test_sem_a_referencia_na_area_nao_acha_nada():
    assert procurar(ruido(40, 60), ruido(6, 8, semente=2), TOLERANCIA, 0.5) is None


def test_referencia_maior_que_a_area_nao_acha_nada():
    assert procurar(ruido(5, 5), ruido(6, 8, semente=2), TOLERANCIA, 0.1) is None


def test_com_varias_iguais_fica_a_primeira_em_ordem_de_leitura():
    referencia = ruido(5, 5, semente=2)
    tela = ruido(40, 60)
    for x, y in [(40, 20), (3, 30), (30, 4), (50, 4)]:
        colar(tela, referencia, x, y)
    assert procurar(tela, referencia, TOLERANCIA, 0.9) == (30, 4, 1.0)


def test_a_mais_parecida_vence_a_primeira_em_ordem_de_leitura():
    referencia = ruido(10, 10, semente=2)
    parecida = referencia.copy()
    parecida[0, :3] ^= 0x80  # 3 pixels de 100 fora da tolerância
    tela = colar(colar(ruido(50, 50), parecida, 5, 2), referencia, 30, 35)
    assert procurar(tela, referencia, TOLERANCIA, 0.9) == (30, 35, 1.0)


def test_a_semelhanca_no_limite():
    referencia = ruido(10, 10, semente=2)
    parecida = referencia.copy()
    parecida[4, :5] ^= 0x80  # 5 pixels de 100 fora da tolerância: 95 %
    tela = colar(ruido(30, 30), parecida, 7, 11)
    assert procurar(tela, referencia, TOLERANCIA, 0.95) == (7, 11, 0.95)
    assert procurar(tela, referencia, TOLERANCIA, 0.96) is None


def test_a_tolerancia_vale_por_canal():
    referencia = np.full((4, 4, 3), 100, np.uint8)
    tela = np.zeros((10, 10, 3), np.uint8)
    tela[2:6, 3:7] = 100
    tela[2, 3] = (110, 90, 100)  # cada canal a 10: igual
    tela[2, 4] = (100, 100, 111)  # um canal a 11: diferente
    assert procurar(tela, referencia, TOLERANCIA, 0.5) == (3, 2, 15 / 16)


def tela_de_janelas():
    """Uma tela de 1920x1080 como a de verdade: fundo liso, painéis lisos e alguns ícones."""
    rng = np.random.default_rng(3)
    tela = np.full((1080, 1920, 3), 32, np.uint8)
    for _ in range(40):
        y, x = rng.integers(0, 1000), rng.integers(0, 1800)
        tela[y : y + rng.integers(20, 300), x : x + rng.integers(20, 500)] = rng.integers(0, 256, 3)
    for _ in range(30):
        y, x = rng.integers(0, 1040), rng.integers(0, 1880)
        tela[y : y + 32, x : x + 32] = rng.integers(0, 256, (32, 32, 3))
    return tela


@pytest.mark.parametrize("minimo", [0.95, 0.5])
def test_procura_numa_tela_inteira_em_menos_de_um_segundo(minimo):
    tela = tela_de_janelas()
    referencia = np.full((100, 100, 3), 32, np.uint8)  # um botão: quase todo do fundo, com o desenho no meio
    referencia[30:70, 20:80] = ruido(40, 60, semente=4)
    colar(tela, referencia, 1234, 567)
    procurar(tela, referencia, TOLERANCIA, minimo)  # aquece
    inicio = time.process_time()  # tempo de CPU: a busca usa um núcleo, e o relógio estourava com a suíte em paralelo
    achado = procurar(tela, referencia, TOLERANCIA, minimo)
    assert time.process_time() - inicio < 1
    assert achado == (1234, 567, 1.0)


def test_referencia_lisa_numa_tela_de_fundo_liso_acha_a_primeira_logo():
    inicio = time.process_time()
    assert procurar(tela_de_janelas(), np.full((100, 100, 3), 32, np.uint8), TOLERANCIA, 0.95) == (0, 0, 1.0)
    assert time.process_time() - inicio < 2
