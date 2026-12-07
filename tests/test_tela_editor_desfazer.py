"""O Desfazer do editor: Ctrl+Z volta o fluxo aberto à mudança anterior, até 10 vezes, sem gravar nada."""

import pytest
from playwright.sync_api import expect

from conftest import salvar
from test_tela_editor import fluxo_salvo, pronto, titulos
from test_tela_editor_decisao import G, arrastar_para, cartao_de, salvar_como, salvo
from test_tela_editor_selecao import caixa, sobre
from test_tela_editor_variaveis import abrir_variaveis, criar_variavel, ver_nomes

TEXTO = {"tipo": "texto", "texto": "oi"}


@pytest.fixture
def pagina(app, abrir_editor, criar):
    """O fluxo f: a, b, c e o bloco de digitar 'oi'."""
    for nome in "abc":
        criar(nome)
    assert salvar(app, "f", [G("a"), G("b"), G("c"), TEXTO]) is None
    pagina = pronto(abrir_editor("f"), "f")
    pagina.set_viewport_size({"width": 1280, "height": 1200})  # a caixa longe das bordas, onde a vista rola sozinha
    pagina.mouse.move(8, 600)
    pagina.mouse.wheel(0, -100)
    expect(pagina.locator("#fila")).to_be_visible()
    return pagina


def desfazer(pagina, vezes=1):
    for _ in range(vezes):
        pagina.keyboard.press("Control+z")


def apagar(pagina, nome):
    cartao_de(pagina, nome).locator(".selecionar-bloco").click()
    pagina.keyboard.press("Delete")
    expect(cartao_de(pagina, nome)).to_have_count(0)


def test_desfaz_mover_e_apagar(pagina):
    arrastar_para(pagina, cartao_de(pagina, "c"), cartao_de(pagina, "a").locator(".cartao"))
    assert titulos(pagina) == ["a", "c", "b", "Digitar"]
    apagar(pagina, "b")
    desfazer(pagina)
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["a", "c", "b", "Digitar"])
    desfazer(pagina)
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["a", "b", "c", "Digitar"])


def test_a_digitacao_seguida_e_um_passo_e_ctrl_z_no_campo_desfaz_o_fluxo(pagina):
    cartao_de(pagina, "Digitar").locator(".selecionar-bloco").click()
    campo = pagina.locator("#texto")
    campo.press("End")
    campo.press_sequentially(" mundo")
    expect(cartao_de(pagina, "Digitar").locator(".resumo-bloco")).to_have_text("Digitar 'oi mundo'")
    campo.press("Control+z")
    expect(campo).to_have_value("oi")
    expect(cartao_de(pagina, "Digitar").locator(".resumo-bloco")).to_have_text("Digitar 'oi'")
    campo.press("Control+z")  # sem cópias, não faz nada
    expect(campo).to_have_value("oi")
    assert titulos(pagina) == ["a", "b", "c", "Digitar"]


def test_o_painel_fecha_se_o_bloco_dele_sumiu(pagina):
    pagina.get_by_role("button", name="Ações de a").click()
    pagina.get_by_role("menuitem", name="Duplicar").click()
    cartao_de(pagina, "a").locator(".selecionar-bloco").click()  # a cópia, a de baixo
    expect(pagina.locator("#painel")).not_to_have_attribute("inert", "")
    pagina.evaluate("document.activeElement.blur()")
    desfazer(pagina)
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["a", "b", "c", "Digitar"])
    expect(pagina.locator("#painel")).to_have_attribute("inert", "")


def test_apagar_a_selecao_inteira_e_um_passo(pagina):
    caixa(pagina, *sobre(pagina, "a", "b"))
    pagina.keyboard.press("Delete")
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["c", "Digitar"])
    desfazer(pagina)
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["a", "b", "c", "Digitar"])


def test_selecionar_mover_a_vista_e_zoom_nao_sao_passos(pagina):
    apagar(pagina, "c")
    cartao_de(pagina, "a").locator(".selecionar-bloco").click()
    pagina.mouse.move(8, 600)
    pagina.mouse.wheel(0, 80)
    pagina.keyboard.down("Control")
    pagina.mouse.wheel(0, -100)
    pagina.keyboard.up("Control")
    pagina.evaluate("document.activeElement.blur()")
    desfazer(pagina)
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["a", "b", "c", "Digitar"])
    desfazer(pagina)
    assert titulos(pagina) == ["a", "b", "c", "Digitar"]


def test_desfaz_criar_variavel(pagina):
    abrir_variaveis(pagina)
    criar_variavel(pagina, "n", Valor="3")
    ver_nomes(pagina, ["n"])
    pagina.evaluate("document.activeElement.blur()")
    desfazer(pagina)
    ver_nomes(pagina, [])


def test_11_mudancas_e_11_desfazer_param_depois_da_primeira(pagina):
    for _ in range(11):
        pagina.get_by_role("button", name="Ações de a").first.click()
        pagina.get_by_role("menuitem", name="Duplicar").click()
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["a"] * 12 + ["b", "c", "Digitar"])
    pagina.evaluate("document.activeElement.blur()")
    desfazer(pagina, 11)
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["a", "a", "b", "c", "Digitar"])


def test_o_historico_continua_depois_de_salvar_e_desfazer_nao_grava(pagina, tmp_path):
    apagar(pagina, "c")
    salvar_como(pagina)
    salvo(pagina)
    pagina.evaluate("document.activeElement.blur()")
    desfazer(pagina)
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["a", "b", "c", "Digitar"])
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [G("a"), G("b"), TEXTO]
