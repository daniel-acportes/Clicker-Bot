"""A janela de marcar na tela, vista como o usuário a vê: a página de marcar sobre o App real, com a tela de mentira de 640×360."""

import time

import pytest
from playwright.sync_api import expect


@pytest.fixture(autouse=True)
def tela(dispositivo, png_de_teste):
    dispositivo.imagem, dispositivo.tela = png_de_teste, [640, 360]


def pronta(pagina):
    expect(pagina.locator("html[data-pronto]")).to_be_attached()
    return pagina


def resultado(app, pagina):
    """O que o App recebeu da página: chega um instante depois do clique."""
    prazo = time.monotonic() + 3
    while time.monotonic() < prazo:
        if (marcado := app.marcacao()) is not None:
            return marcado
        pagina.wait_for_timeout(10)
    pytest.fail("a página não marcou nada")


def arrastar(pagina, de, ate, soltar=True):
    pagina.mouse.move(*de)
    pagina.mouse.down()
    pagina.mouse.move(*ate, steps=6)
    if soltar:
        pagina.mouse.up()


def pixel(pagina, seletor, x, y):
    """A cor [r, g, b] do ponto (x, y) de um canvas ou de uma imagem da página."""
    return pagina.evaluate(
        """([seletor, x, y]) => {
            const el = document.querySelector(seletor), c = document.createElement("canvas");
            c.width = el.width || el.naturalWidth; c.height = el.height || el.naturalHeight;
            c.getContext("2d").drawImage(el, 0, 0);
            return [...c.getContext("2d").getImageData(x, y, 1, 1).data].slice(0, 3);
        }""",
        [seletor, x, y],
    )


def test_mostra_o_print_da_tela_congelado_em_tela_cheia_por_cima_de_tudo(abrir_marcar):
    pagina = pronta(abrir_marcar())
    assert pagina.locator("#tela").bounding_box() == {"x": 0, "y": 0, "width": 1280, "height": 720}
    assert pixel(pagina, "#tela", 10, 10) == [224, 0, 0] and pixel(pagina, "#tela", 600, 10) == [0, 0, 224]
    for x, y in [(1, 1), (640, 360), (1278, 718), (640, 20)]:  # nenhum clique chega ao que está embaixo
        assert pagina.evaluate("([x, y]) => document.elementFromPoint(x, y).closest('#marcar') !== null", [x, y])


def test_a_tela_cabe_inteira_na_janela_sem_entortar(abrir_marcar):
    pagina = pronta(abrir_marcar(viewport={"width": 1000, "height": 720}))
    caixa = pagina.locator("#tela").bounding_box()
    assert (caixa["x"], caixa["width"]) == (0, 1000)
    assert caixa["height"] == pytest.approx(562.5, abs=1) and caixa["y"] == pytest.approx(78.75, abs=1)  # sobra o mesmo em cima e embaixo


def test_explica_como_marcar(abrir_marcar):
    pagina = pronta(abrir_marcar())
    expect(pagina.locator("#dica")).to_contain_text("Clique")
    expect(pagina.locator("#dica")).to_contain_text("arraste")
    expect(pagina.locator("#dica")).to_contain_text("Esc")


def test_clicar_devolve_um_ponto_em_pixels_da_tela(abrir_marcar, app):
    pagina = pronta(abrir_marcar())
    pagina.mouse.click(101, 61)  # a imagem aparece ampliada 2×
    assert resultado(app, pagina) == {"ponto": [50, 30], "resolucao": [640, 360]}


def test_o_ponto_acompanha_a_borda_da_imagem_quando_a_janela_tem_outra_proporcao(abrir_marcar, app):
    pagina = pronta(abrir_marcar(viewport={"width": 1000, "height": 720}))
    pagina.mouse.click(500, 79 + 281)  # o meio da imagem
    assert resultado(app, pagina)["ponto"] == [320, 180]


def test_arrastar_devolve_uma_area_em_qualquer_direcao(abrir_marcar, app):
    pagina = pronta(abrir_marcar())
    arrastar(pagina, (300, 200), (100, 100))
    assert resultado(app, pagina) == {"area": [50, 50, 100, 50], "resolucao": [640, 360]}


def test_um_arrasto_minusculo_vale_como_clique(abrir_marcar, app):
    pagina = pronta(abrir_marcar())
    arrastar(pagina, (100, 100), (102, 101))
    assert resultado(app, pagina)["ponto"] == [50, 50]


def test_durante_o_arrasto_o_retangulo_mostra_a_medida(abrir_marcar, app):
    pagina = pronta(abrir_marcar())
    arrastar(pagina, (100, 100), (300, 200), soltar=False)
    expect(pagina.locator("#selecao")).to_be_visible()
    assert pagina.locator("#selecao").bounding_box() == pytest.approx({"x": 100, "y": 100, "width": 200, "height": 100}, abs=1)
    expect(pagina.locator("#selecao .medida")).to_have_text("100 × 50")
    assert app.marcacao() is None  # só marca ao soltar


def test_esc_cancela_sem_marcar_nada(abrir_marcar, app):
    pagina = pronta(abrir_marcar())
    pagina.keyboard.press("Escape")
    assert resultado(app, pagina) == {"cancelada": True}


def test_esc_no_meio_do_arrasto_cancela_tudo(abrir_marcar, app):
    pagina = pronta(abrir_marcar())
    arrastar(pagina, (100, 100), (300, 200), soltar=False)
    pagina.keyboard.press("Escape")
    assert resultado(app, pagina) == {"cancelada": True}


def test_o_botao_direito_nao_marca(abrir_marcar, app):
    pagina = pronta(abrir_marcar())
    pagina.mouse.click(101, 61, button="right")
    pagina.wait_for_timeout(100)
    assert app.marcacao() is None


def test_a_lupa_mostra_os_pixels_ampliados_e_a_coordenada(abrir_marcar):
    pagina = pronta(abrir_marcar())
    expect(pagina.locator("#lupa")).to_be_hidden()  # só aparece junto do cursor
    pagina.mouse.move(41, 21)  # o pixel branco, em (20, 10)
    expect(pagina.locator("#lupa")).to_be_visible()
    expect(pagina.locator("#lupa output")).to_have_text("20, 10")
    assert pixel(pagina, "#lupa canvas", 75, 75) == [255, 255, 255]  # o pixel sob o cursor, no meio
    assert pixel(pagina, "#lupa canvas", 75 + 10, 75) == [224, 0, 0]  # o vizinho da direita, ampliado 10×
    assert pixel(pagina, "#lupa canvas", 72, 78) == [255, 255, 255]  # o pixel branco ocupa um bloco inteiro de 10×10


def test_a_lupa_acompanha_o_cursor_e_mostra_a_cor_de_onde_ele_esta(abrir_marcar):
    pagina = pronta(abrir_marcar())
    pagina.mouse.move(1000, 300)
    expect(pagina.locator("#lupa output")).to_have_text("500, 150")
    assert pixel(pagina, "#lupa canvas", 75, 75) == [0, 0, 224]


@pytest.mark.parametrize("canto", [(0, 0), (1279, 0), (0, 719), (1279, 719), (640, 360)])
def test_a_lupa_nunca_sai_da_janela(abrir_marcar, canto):
    pagina = pronta(abrir_marcar())
    pagina.mouse.move(*canto)
    caixa = pagina.locator("#lupa").bounding_box()
    assert caixa["x"] >= 0 and caixa["y"] >= 0 and caixa["x"] + caixa["width"] <= 1280 and caixa["y"] + caixa["height"] <= 720
    assert not (caixa["x"] <= canto[0] <= caixa["x"] + caixa["width"] and caixa["y"] <= canto[1] <= caixa["y"] + caixa["height"])  # sem cobrir o cursor


def test_depois_de_marcar_nada_mais_e_aceito(abrir_marcar, app):
    pagina = pronta(abrir_marcar())
    pagina.mouse.click(101, 61)
    assert resultado(app, pagina)["ponto"] == [50, 30]
    pagina.mouse.click(300, 300)
    pagina.keyboard.press("Escape")
    pagina.wait_for_timeout(100)
    assert app.marcacao() is None


def test_segue_o_tema_do_app(abrir_marcar):
    pagina = pronta(abrir_marcar(color_scheme="light"))
    assert pagina.evaluate("document.documentElement.dataset.theme") == "light"


def test_pedindo_a_cor_o_ponto_volta_com_o_hexadecimal_do_pixel(abrir_editor, abrir_marcar, app):
    assert app.abrir_editor() is None
    assert app.iniciar_marcacao(None, True) is None
    pagina = pronta(abrir_marcar(iniciar=False))
    pagina.mouse.click(101, 61)
    assert resultado(app, pagina) == {"ponto": [50, 30], "cor": "#E00000", "resolucao": [640, 360]}


def test_pedindo_a_cor_arrastar_tambem_marca_um_ponto(abrir_marcar, app):
    assert app.abrir_editor() is None
    assert app.iniciar_marcacao(None, True) is None
    pagina = pronta(abrir_marcar(iniciar=False))
    arrastar(pagina, (100, 100), (300, 200))
    assert resultado(app, pagina)["ponto"] == [50, 50]  # onde o botão foi apertado; sem área, a cor não teria um pixel só
