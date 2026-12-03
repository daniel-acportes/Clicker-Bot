import time

import pytest
from playwright.sync_api import expect

from conftest import ETAPAS as ETAPAS_DO_TESTE


def test_pasta_vazia_convida_a_gravar(abrir):
    expect(abrir().get_by_text("para fazer a primeira")).to_be_visible()


def test_detalhes_aparecem_no_hover_e_no_foco(abrir, criar):
    criar("Relatório")
    pagina = abrir()
    tile = pagina.get_by_role("button", name="Relatório")
    detalhes = pagina.get_by_text("1:12 · 5 etapas")
    expect(pagina.get_by_text("Relatório", exact=True)).to_be_visible()
    expect(detalhes).to_have_css("opacity", "0")
    tile.hover()
    expect(detalhes).to_have_css("opacity", "1")
    pagina.mouse.move(0, 0)
    expect(detalhes).to_have_css("opacity", "0")
    pagina.keyboard.press("Tab")
    expect(detalhes).to_have_css("opacity", "1")


def test_so_uma_selecionada(abrir, criar, app):
    criar("a")
    criar("b")
    pagina = abrir()
    a, b = (pagina.get_by_role("button", name=f"{n} 1:12") for n in "ab")
    a.click()
    expect(a).to_have_attribute("aria-pressed", "true")
    b.click()
    expect(b).to_have_attribute("aria-pressed", "true")
    expect(a).to_have_attribute("aria-pressed", "false")
    assert app.listar()["selecionada"] == "b"


def test_avisa_sobre_arquivo_danificado(abrir, criar):
    criar("boa")
    criar("ruim", etapas=None)
    pagina = abrir()
    expect(pagina.get_by_role("status")).to_contain_text("ruim")
    expect(pagina.get_by_role("button", name="boa")).to_be_visible()


def test_tema_segue_o_sistema(abrir):
    pagina = abrir(color_scheme="light")
    expect(pagina.locator("body")).to_have_css("background-color", "rgb(236, 236, 236)")
    pagina.emulate_media(color_scheme="dark")
    expect(pagina.locator("body")).to_have_css("background-color", "rgb(32, 32, 32)")


def test_fontes_carregam_sem_internet(abrir, criar):
    criar("a")
    pagina = abrir()
    expect(pagina.get_by_role("button", name="a 1:12")).to_be_visible()
    carregadas = pagina.evaluate(
        "document.fonts.ready.then(f => [...f].filter(x => x.status === 'loaded').map(x => x.family))"
    )
    assert {"Rajdhani", "Material Symbols Outlined"} <= {f.strip('"') for f in carregadas}


def gravar(dispositivo):
    dispositivo.atalho_de_gravar()
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    dispositivo.atalho_de_gravar()


def test_grava_pelo_botao_e_salva(abrir, dispositivo, app):
    pagina = abrir()
    pagina.get_by_role("button", name="Gravar").click()
    expect(pagina.get_by_text("Nenhuma gravação ainda")).to_be_visible()
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    dispositivo.atalho_de_gravar()
    modal = pagina.get_by_role("dialog", name="Nova gravação")
    expect(modal).to_contain_text("senhas")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal.get_by_role("alert")).to_be_visible()
    modal.get_by_label("Nome").fill("Caixa")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(pagina.get_by_role("button", name="Caixa")).to_have_attribute("aria-pressed", "true")


def test_aviso_de_senhas_no_botao_de_gravar(abrir):
    pagina = abrir()
    aviso = pagina.locator("#gravar .rotulo")
    expect(aviso).to_have_css("opacity", "0")
    pagina.get_by_role("button", name="Gravar").hover()
    expect(aviso).to_have_css("opacity", "1")
    expect(aviso).to_contain_text("Ctrl+F9")
    expect(aviso).to_contain_text("senhas")


def test_cancelar_o_nome_pede_confirmacao(abrir, dispositivo, app):
    pagina = abrir()
    gravar(dispositivo)
    nomear = pagina.get_by_role("dialog", name="Nova gravação")
    descartar = pagina.get_by_role("dialog", name="Descartar gravação")
    nomear.get_by_label("Nome").fill("Caixa")
    pagina.keyboard.press("Escape")
    descartar.get_by_role("button", name="Voltar").click()
    expect(nomear.get_by_label("Nome")).to_have_value("Caixa")
    nomear.get_by_role("button", name="Cancelar").click()
    descartar.get_by_role("button", name="Descartar").click()
    expect(descartar).to_be_hidden()
    assert app.salvar("x")
    assert app.listar()["gravacoes"] == []


def test_avisa_que_nada_foi_gravado(abrir, dispositivo):
    pagina = abrir()
    dispositivo.atalho_de_gravar()
    dispositivo.atalho_de_gravar()
    expect(pagina.get_by_role("status")).to_contain_text("Nada foi gravado")


def abrir_popup(pagina):
    pagina.get_by_role("button", name="Executar", exact=True).click()
    return pagina.get_by_role("dialog", name="Executar gravação")


def test_executar_sem_selecao_avisa_e_nao_abre_popup(abrir, criar):
    criar("g")
    pagina = abrir()
    modal = abrir_popup(pagina)
    expect(pagina.get_by_role("status")).to_contain_text("Selecione uma gravação")
    expect(modal).to_be_hidden()


def test_botao_de_executar_mostra_o_atalho_no_hover(abrir):
    pagina = abrir()
    rotulo = pagina.locator("#executar .rotulo")
    expect(rotulo).to_have_css("opacity", "0")
    pagina.get_by_role("button", name="Executar", exact=True).hover()
    expect(rotulo).to_have_css("opacity", "1")
    expect(rotulo).to_contain_text("F9")


def test_popup_abre_sem_executar_e_com_o_padrao(abrir, criar, dispositivo):
    criar("g")
    pagina = abrir()
    pagina.get_by_role("button", name="g 1:12").click()
    modal = abrir_popup(pagina)
    expect(modal).to_be_visible()
    expect(modal.get_by_label("Velocidade")).to_have_value("1")
    expect(modal.locator("output")).to_have_text("1×")
    expect(modal.get_by_role("radio", name="Até parar")).to_be_checked()
    assert dispositivo.enviadas == []


def test_popup_abre_com_os_ajustes_salvos(abrir, criar):
    criar("g", ajustes={"velocidade": 1.5, "ciclos": 7})
    pagina = abrir()
    pagina.get_by_role("button", name="g 1:12").click()
    modal = abrir_popup(pagina)
    expect(modal.locator("output")).to_have_text("1,5×")
    expect(modal.get_by_role("radio", name="Quantidade")).to_be_checked()
    expect(modal.get_by_label("Ciclos")).to_have_value("7")


def test_velocidade_vai_de_0_2_a_4_em_passos_de_0_1(abrir, criar):
    criar("g")
    pagina = abrir()
    pagina.get_by_role("button", name="g 1:12").click()
    campo = abrir_popup(pagina).get_by_label("Velocidade")
    assert campo.evaluate("c => [c.min, c.max, c.step]") == ["0.2", "4", "0.1"]
    campo.focus()
    pagina.keyboard.press("Home")
    expect(pagina.locator("dialog[open] output")).to_have_text("0,2×")
    pagina.keyboard.press("ArrowRight")
    expect(pagina.locator("dialog[open] output")).to_have_text("0,3×")
    pagina.keyboard.press("End")
    expect(pagina.locator("dialog[open] output")).to_have_text("4×")


def test_confirmar_salva_e_comeca(abrir, criar, app, dispositivo):
    criar("g")
    pagina = abrir()
    pagina.get_by_role("button", name="g 1:12").click()
    modal = abrir_popup(pagina)
    modal.get_by_label("Velocidade").fill("2.5")
    modal.get_by_role("radio", name="Quantidade").check()
    modal.get_by_label("Ciclos").fill("2")
    modal.get_by_role("button", name="Começar").click()
    expect(modal).to_be_hidden()
    prazo = time.monotonic() + 3
    while len(dispositivo.enviadas) < 2 * len(ETAPAS_DO_TESTE):
        assert time.monotonic() < prazo, "a execução não começou"
        time.sleep(0.01)
    app.fechar()
    assert app.ajustes() == {"velocidade": 2.5, "ciclos": 2}


def test_cancelar_nao_muda_nada(abrir, criar, app, dispositivo):
    criar("g", ajustes={"velocidade": 1.5, "ciclos": 7})
    pagina = abrir()
    pagina.get_by_role("button", name="g 1:12").click()
    modal = abrir_popup(pagina)
    modal.get_by_label("Velocidade").fill("3")
    modal.get_by_role("button", name="Cancelar").click()
    expect(modal).to_be_hidden()
    assert app.ajustes() == {"velocidade": 1.5, "ciclos": 7}
    assert dispositivo.enviadas == []
    modal = abrir_popup(pagina)
    modal.get_by_label("Velocidade").fill("3")
    pagina.keyboard.press("Escape")
    expect(modal).to_be_hidden()
    assert app.ajustes() == {"velocidade": 1.5, "ciclos": 7}


def test_restaurar_volta_os_campos_sem_salvar(abrir, criar, app):
    criar("g", ajustes={"velocidade": 1.5, "ciclos": 7})
    pagina = abrir()
    pagina.get_by_role("button", name="g 1:12").click()
    modal = abrir_popup(pagina)
    modal.get_by_role("button", name="Restaurar").click()
    expect(modal.locator("output")).to_have_text("1×")
    expect(modal.get_by_role("radio", name="Até parar")).to_be_checked()
    assert app.ajustes() == {"velocidade": 1.5, "ciclos": 7}


@pytest.mark.parametrize("valor", ["0", "100", "2.5", ""])
def test_ciclos_invalidos_sao_recusados_no_popup(abrir, criar, app, dispositivo, valor):
    criar("g")
    pagina = abrir()
    pagina.get_by_role("button", name="g 1:12").click()
    modal = abrir_popup(pagina)
    modal.get_by_role("radio", name="Quantidade").check()
    modal.get_by_label("Ciclos").fill(valor)
    modal.get_by_role("button", name="Começar").click()
    expect(modal.get_by_role("alert")).to_be_visible()
    expect(modal).to_be_visible()
    assert app.ajustes() == {"velocidade": 1, "ciclos": None}
    assert dispositivo.enviadas == []


def test_foco_vai_para_a_velocidade_e_o_tab_percorre_o_popup(abrir, criar):
    criar("g")
    pagina = abrir()
    pagina.get_by_role("button", name="g 1:12").click()
    modal = abrir_popup(pagina)
    expect(modal.get_by_label("Velocidade")).to_be_focused()
    pagina.keyboard.press("Tab")
    expect(modal.get_by_role("radio", name="Até parar")).to_be_focused()
