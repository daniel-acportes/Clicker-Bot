"""A seleção por caixa no editor: arrastar com o botão direito no fundo, Ctrl para somar, Esc, mover a seleção e apagá-la com Delete."""

import pytest
from playwright.sync_api import expect

from conftest import salvar
from test_decisao import decisao
from test_lacos import repetir
from test_tela_editor import fluxo_salvo, pronto, titulos
from test_tela_editor_decisao import G, arrastar_para, cartao_de, ramo, salvar_como, salvo


@pytest.fixture
def pagina(app, abrir_editor, criar):
    """O fluxo f: a, a decisão (ENTÃO com b, SENÃO vazio), c e o laço com d."""
    for nome in "abcd":
        criar(nome)
    assert salvar(app, "f", [G("a"), decisao([G("b")], []), G("c"), repetir(G("d"))]) is None
    pagina = pronto(abrir_editor("f"), "f")
    pagina.set_viewport_size({"width": 1280, "height": 1200})  # longe das bordas, onde a vista rola sozinha
    pagina.mouse.move(8, 600)
    pagina.mouse.wheel(0, -100)
    expect(pagina.locator("#fila")).to_be_visible()
    return pagina


def caixa_de(pagina, nome):
    return cartao_de(pagina, nome).locator(".cartao").first.bounding_box()


def selecionados(pagina):
    return pagina.locator(".cartao[data-selecionado] .titulo-bloco").all_inner_texts()


def caixa(pagina, de, ate, ctrl=False, antes_de_soltar=None):
    """Arrasta com o botão direito de `de` até `ate` (pontos da tela)."""
    if ctrl:
        pagina.keyboard.down("Control")
    pagina.mouse.move(*de)
    pagina.mouse.down(button="right")
    pagina.mouse.move(*ate, steps=8)
    if antes_de_soltar:
        antes_de_soltar()
    pagina.mouse.up(button="right")
    if ctrl:
        pagina.keyboard.up("Control")


def sobre(pagina, *nomes):
    """Uma caixa que começa no fundo, à esquerda e acima do primeiro cartão, e acaba no meio do último (toca em parte)."""
    primeiro, ultimo = caixa_de(pagina, nomes[0]), caixa_de(pagina, nomes[-1])
    return (8, primeiro["y"] - 12), (ultimo["x"] + ultimo["width"] / 2, ultimo["y"] + ultimo["height"] / 2)


def test_a_caixa_aparece_e_seleciona_os_cartoes_que_toca(pagina):
    def no_meio():
        expect(pagina.locator("#caixa-selecao")).to_be_visible()
        assert selecionados(pagina) == ["a", "Decisão"]  # destacados enquanto a caixa cresce

    caixa(pagina, *sobre(pagina, "a", "Decisão"), antes_de_soltar=no_meio)
    expect(pagina.locator("#caixa-selecao")).to_be_hidden()
    assert selecionados(pagina) == ["a", "Decisão"]
    expect(pagina.locator("#anuncio-selecao")).to_have_text("2 blocos selecionados")


def test_menos_de_10_px_nao_faz_nada_nem_abre_o_menu_do_navegador(pagina):
    pagina.evaluate("addEventListener('contextmenu', (e) => { window.menuDoNavegador = !e.defaultPrevented; })")
    cartao_de(pagina, "a").locator(".selecionar-bloco").click()
    x, y = 8, caixa_de(pagina, "c")["y"]
    caixa(pagina, (x, y), (x + 6, y + 6))
    assert pagina.evaluate("window.menuDoNavegador") is False
    assert selecionados(pagina) == ["a"]


def test_com_ctrl_a_caixa_soma_a_selecao(pagina):
    caixa(pagina, *sobre(pagina, "a"))
    caixa(pagina, *sobre(pagina, "c"), ctrl=True)
    assert selecionados(pagina) == ["a", "c"]


def test_esc_durante_a_caixa_cancela_sem_mudar_a_selecao(pagina):
    cartao_de(pagina, "a").locator(".selecionar-bloco").click()
    caixa(pagina, *sobre(pagina, "c", "d"), antes_de_soltar=lambda: pagina.keyboard.press("Escape"))
    expect(pagina.locator("#caixa-selecao")).to_be_hidden()
    assert selecionados(pagina) == ["a"]


def test_com_mais_de_um_o_painel_fecha_e_um_clique_volta_a_um_so(pagina):
    cartao_de(pagina, "a").locator(".selecionar-bloco").click()
    expect(pagina.locator("#painel")).not_to_have_attribute("inert", "")
    caixa(pagina, *sobre(pagina, "a", "c"))
    expect(pagina.locator("#painel")).to_have_attribute("inert", "")
    cartao_de(pagina, "c").locator(".selecionar-bloco").click()
    assert selecionados(pagina) == ["c"]
    expect(pagina.locator("#painel")).not_to_have_attribute("inert", "")
    caixa(pagina, *sobre(pagina, "a", "c"))
    pagina.mouse.click(8, caixa_de(pagina, "c")["y"])  # um clique no fundo limpa
    assert selecionados(pagina) == []


def test_a_selecao_de_ramos_diferentes_vai_junta_e_na_ordem_do_fluxo(pagina, tmp_path):
    caixa(pagina, *sobre(pagina, "c"))
    caixa(pagina, *sobre(pagina, "b"), ctrl=True)
    assert selecionados(pagina) == ["b", "c"]
    arrastar_para(pagina, cartao_de(pagina, "c"), cartao_de(pagina, "a").locator(".cartao"))
    assert titulos(pagina) == ["a", "b", "c", "Decisão", "Repetir", "d"]
    assert selecionados(pagina) == ["b", "c"]
    arrastar_para(pagina, cartao_de(pagina, "b"), ramo(pagina, "senao").get_by_text("solte um bloco aqui"))
    assert ramo(pagina, "senao").locator(".titulo-bloco").all_inner_texts() == ["b", "c"]
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [G("a"), decisao([], [G("b"), G("c")]), repetir(G("d"))]


def test_o_laco_leva_os_de_dentro_e_o_de_dentro_selecionado_nao_duplica(pagina, tmp_path):
    caixa(pagina, *sobre(pagina, "Repetir", "d"))
    assert selecionados(pagina) == ["Repetir", "d"]
    arrastar_para(pagina, cartao_de(pagina, "Repetir"), cartao_de(pagina, "a").locator(".cartao"))
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [G("a"), repetir(G("d")), decisao([G("b")], []), G("c")]


def test_nao_se_solta_a_selecao_dentro_de_um_bloco_dela(pagina):
    caixa(pagina, *sobre(pagina, "Decisão"))
    caixa(pagina, *sobre(pagina, "c"), ctrl=True)
    assert selecionados(pagina) == ["Decisão", "c"]
    arrastar_para(pagina, cartao_de(pagina, "c"), ramo(pagina, "senao").get_by_text("solte um bloco aqui"))
    expect(ramo(pagina, "senao").get_by_text("solte um bloco aqui")).to_be_visible()
    assert ramo(pagina, "entao").locator(".titulo-bloco").all_inner_texts() == ["b"]


def test_delete_apaga_a_selecao_sem_perguntar(pagina, tmp_path):
    caixa(pagina, *sobre(pagina, "Decisão", "c"))
    pagina.get_by_label("Nome do fluxo").press("Delete")  # num campo de texto, não apaga
    assert titulos(pagina) == ["a", "Decisão", "b", "c", "Repetir", "d"]
    pagina.evaluate("document.activeElement.blur()")
    pagina.keyboard.press("Delete")
    expect(pagina.locator("dialog[open]")).to_have_count(0)
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["a", "Repetir", "d"])
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [G("a"), repetir(G("d"))]
