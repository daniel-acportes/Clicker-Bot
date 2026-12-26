import json
import re
import time
from pathlib import Path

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
    assert app.ajustes() == {"nome": "g", "velocidade": 2.5, "ciclos": 2}


def test_cancelar_nao_muda_nada(abrir, criar, app, dispositivo):
    criar("g", ajustes={"velocidade": 1.5, "ciclos": 7})
    pagina = abrir()
    pagina.get_by_role("button", name="g 1:12").click()
    modal = abrir_popup(pagina)
    modal.get_by_label("Velocidade").fill("3")
    modal.get_by_role("button", name="Cancelar").click()
    expect(modal).to_be_hidden()
    assert app.ajustes() == {"nome": "g", "velocidade": 1.5, "ciclos": 7}
    assert dispositivo.enviadas == []
    modal = abrir_popup(pagina)
    modal.get_by_label("Velocidade").fill("3")
    pagina.keyboard.press("Escape")
    expect(modal).to_be_hidden()
    assert app.ajustes() == {"nome": "g", "velocidade": 1.5, "ciclos": 7}


def test_restaurar_volta_os_campos_sem_salvar(abrir, criar, app):
    criar("g", ajustes={"velocidade": 1.5, "ciclos": 7})
    pagina = abrir()
    pagina.get_by_role("button", name="g 1:12").click()
    modal = abrir_popup(pagina)
    modal.get_by_role("button", name="Restaurar").click()
    expect(modal.locator("output")).to_have_text("1×")
    expect(modal.get_by_role("radio", name="Até parar")).to_be_checked()
    assert app.ajustes() == {"nome": "g", "velocidade": 1.5, "ciclos": 7}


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
    assert app.ajustes() == {"nome": "g", "velocidade": 1, "ciclos": None}
    assert dispositivo.enviadas == []


def test_foco_vai_para_a_velocidade_e_o_tab_percorre_o_popup(abrir, criar):
    criar("g")
    pagina = abrir()
    pagina.get_by_role("button", name="g 1:12").click()
    modal = abrir_popup(pagina)
    expect(modal.get_by_label("Velocidade")).to_be_focused()
    pagina.keyboard.press("Tab")
    expect(modal.get_by_role("radio", name="Até parar")).to_be_focused()


# --- menu de ações (renomear e excluir) ---


def item(pagina, nome):
    return pagina.locator(f'.gravacao[data-nome="{nome}"]')


def engrenagem(pagina, nome):
    return item(pagina, nome).get_by_role("button", name="Ações")


def menu(pagina):
    return pagina.get_by_role("menu")


def abrir_menu(pagina, nome, rolar=False):
    item(pagina, nome).get_by_role("button", name=f"{nome} 1:12").hover()
    if rolar:
        engrenagem(pagina, nome).scroll_into_view_if_needed()
        pagina.wait_for_timeout(150)  # rolar fecha o menu: deixa o evento de rolagem passar antes do clique
    engrenagem(pagina, nome).click()
    expect(menu(pagina).get_by_role("menuitem", name="Editar gravação")).to_be_visible()
    return menu(pagina)


def test_engrenagem_desgruda_do_tile_no_hover_e_no_foco(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    gota = engrenagem(pagina, "g")
    expect(gota).to_have_css("opacity", "0")  # espera a lista aparecer
    item(pagina, "g").get_by_role("button", name="g 1:12").hover()
    expect(gota).to_have_css("opacity", "1")
    pagina.mouse.move(0, 0)
    expect(gota).to_have_css("opacity", "0")
    pagina.keyboard.press("Tab")
    pagina.keyboard.press("Tab")
    expect(gota).to_be_focused()
    expect(gota).to_have_css("opacity", "1")


def test_engrenagem_abre_editar_e_excluir_com_a_destrutiva_em_vermelho(abrir, criar):
    criar("g")
    pagina = abrir()
    aberto = abrir_menu(pagina, "g")
    expect(engrenagem(pagina, "g")).to_have_attribute("aria-expanded", "true")
    expect(aberto.get_by_role("menuitem")).to_have_text(["editEditar gravação", "deleteExcluir gravação"])
    excluir = aberto.get_by_role("menuitem", name="Excluir gravação")
    expect(excluir).to_have_css("border-color", "rgb(229, 72, 77)")
    expect(aberto.get_by_role("menuitem", name="Editar gravação")).not_to_have_css("border-color", "rgb(229, 72, 77)")


def test_botao_direito_abre_o_menu_sem_selecionar(abrir_parado, criar, app):
    criar("g")
    pagina = abrir_parado()
    pagina.get_by_role("button", name="g 1:12").click(button="right")
    expect(menu(pagina).get_by_role("menuitem", name="Excluir")).to_be_visible()
    assert app.listar()["selecionada"] is None


def test_toque_longo_abre_o_menu_sem_selecionar(abrir, criar, app):
    criar("g")
    pagina = abrir()
    tile = pagina.get_by_role("button", name="g 1:12")
    tile.hover()
    pagina.mouse.down()
    pagina.wait_for_timeout(300)
    expect(menu(pagina)).to_be_hidden()
    pagina.wait_for_timeout(300)
    expect(menu(pagina).get_by_role("menuitem", name="Editar gravação")).to_be_visible()
    pagina.mouse.up()
    expect(menu(pagina)).to_be_visible()
    assert app.listar()["selecionada"] is None


def test_clique_curto_continua_selecionando(abrir_parado, criar, app):
    criar("g")
    pagina = abrir_parado()
    pagina.get_by_role("button", name="g 1:12").click()
    expect(menu(pagina)).to_be_hidden()
    assert app.listar()["selecionada"] == "g"


def test_esc_fecha_o_menu_e_devolve_o_foco_a_engrenagem(abrir, criar):
    criar("g")
    pagina = abrir()
    abrir_menu(pagina, "g")
    pagina.keyboard.press("Escape")
    expect(menu(pagina)).to_be_hidden()
    expect(engrenagem(pagina, "g")).to_be_focused()
    expect(engrenagem(pagina, "g")).to_have_attribute("aria-expanded", "false")


def test_clicar_fora_fecha_o_menu(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    abrir_menu(pagina, "g")
    pagina.mouse.click(900, 500)
    expect(menu(pagina)).to_be_hidden()


def test_menu_funciona_so_pelo_teclado(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    expect(engrenagem(pagina, "g")).to_be_attached()
    pagina.keyboard.press("Tab")
    pagina.keyboard.press("Tab")
    pagina.keyboard.press("Enter")
    editar = menu(pagina).get_by_role("menuitem", name="Editar gravação")
    excluir = menu(pagina).get_by_role("menuitem", name="Excluir gravação")
    expect(editar).to_be_focused()
    pagina.keyboard.press("ArrowDown")
    expect(excluir).to_be_focused()
    pagina.keyboard.press("Enter")
    expect(pagina.get_by_role("dialog", name="Excluir gravação")).to_be_visible()


@pytest.mark.parametrize("viewport", [{"width": 1000, "height": 720}, {"width": 420, "height": 300}])
def test_menu_nao_fica_cortado_nem_sob_os_botoes_flutuantes(abrir_parado, criar, viewport):
    for n in range(12):
        criar(f"gravacao {n:02}")
    pagina = abrir_parado(viewport=viewport)
    for nome in ("gravacao 00", "gravacao 05", "gravacao 11"):
        item(pagina, nome).scroll_into_view_if_needed()
        # o último tile da linha e o fim da página são os casos de borda
        abrir_menu(pagina, nome, rolar=True)
        caixa = menu(pagina).bounding_box()
        assert caixa["x"] >= 0 and caixa["y"] >= 0, (nome, caixa)
        assert caixa["x"] + caixa["width"] <= viewport["width"], (nome, caixa)
        assert caixa["y"] + caixa["height"] <= viewport["height"], (nome, caixa)
        for opcao in menu(pagina).get_by_role("menuitem").all():
            c = opcao.bounding_box()
            sob = pagina.evaluate(
                "([x, y]) => !!document.elementFromPoint(x, y).closest('#menu')",
                [c["x"] + c["width"] / 2, c["y"] + c["height"] / 2],
            )
            assert sob, f"{nome}: o item do menu está coberto"
        pagina.keyboard.press("Escape")
        expect(menu(pagina)).to_be_hidden()


def test_ultimo_tile_da_linha_com_menu_perto_da_borda_direita(abrir_parado, criar):
    for n in range(6):
        criar(f"g{n}")
    pagina = abrir_parado(viewport={"width": 456, "height": 700})
    # duas por linha: g1 é o último da linha e fica rente à borda direita
    abrir_menu(pagina, "g1")
    caixa = menu(pagina).bounding_box()
    assert 0 <= caixa["x"] and caixa["x"] + caixa["width"] <= 456


def test_renomear_pelo_menu_mantem_selecao_e_ordem(abrir_parado, criar, app, tmp_path):
    criar("b", ajustes={"velocidade": 2, "ciclos": 4})
    criar("c")
    pagina = abrir_parado()
    pagina.get_by_role("button", name="b 1:12").click()
    abrir_menu(pagina, "b").get_by_role("menuitem", name="Editar gravação").click()
    modal = pagina.get_by_role("dialog", name="Editar gravação")
    campo = modal.get_by_label("Nome")
    expect(campo).to_have_value("b")
    expect(campo).to_be_focused()
    assert campo.evaluate("c => [c.selectionStart, c.selectionEnd]") == [0, 1]
    campo.fill("z")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(pagina.locator(".gravacao .nome")).to_have_text(["c", "z"])
    expect(pagina.get_by_role("button", name="z 1:12")).to_have_attribute("aria-pressed", "true")
    assert (tmp_path / "gravacoes" / "z.json").exists() and not (tmp_path / "gravacoes" / "b.json").exists()
    assert app.listar()["selecionada"] == "z"
    assert app.ajustes() == {"nome": "z", "velocidade": 2, "ciclos": 4}


def test_renomear_recusado_fica_no_modal_com_erro(abrir_parado, criar, tmp_path):
    criar("g")
    criar("outra")
    pagina = abrir_parado()
    abrir_menu(pagina, "g").get_by_role("menuitem", name="Editar gravação").click()
    modal = pagina.get_by_role("dialog", name="Editar gravação")
    for novo, trecho in (("", "Informe um nome"), ("a:b", "Windows"), ("OUTRA", "Já existe")):
        modal.get_by_label("Nome").fill(novo)
        modal.get_by_role("button", name="Salvar").click()
        expect(modal.get_by_role("alert")).to_contain_text(trecho)
        expect(modal).to_be_visible()
        assert (tmp_path / "gravacoes" / "g.json").exists()


def test_renomear_cancelar_nao_muda_nada(abrir_parado, criar, tmp_path):
    criar("g")
    pagina = abrir_parado()
    abrir_menu(pagina, "g").get_by_role("menuitem", name="Editar gravação").click()
    modal = pagina.get_by_role("dialog", name="Editar gravação")
    modal.get_by_label("Nome").fill("outro")
    pagina.keyboard.press("Escape")
    expect(modal).to_be_hidden()
    assert (tmp_path / "gravacoes" / "g.json").exists()


def test_excluir_pede_confirmacao_em_tom_de_perigo_com_o_nome(abrir_parado, criar, tmp_path):
    criar("Caixa")
    pagina = abrir_parado()
    abrir_menu(pagina, "Caixa").get_by_role("menuitem", name="Excluir").click()
    modal = pagina.get_by_role("dialog", name="Excluir gravação")
    expect(modal).to_have_class("perigo")
    expect(modal).to_contain_text("Caixa")
    modal.get_by_role("button", name="Voltar").click()
    expect(modal).to_be_hidden()
    assert (tmp_path / "gravacoes" / "Caixa.json").exists()
    expect(pagina.get_by_role("button", name="Caixa 1:12")).to_be_visible()


def test_excluir_confirmado_apaga_e_limpa_a_selecao(abrir_parado, criar, app, tmp_path):
    criar("a")
    criar("b")
    pagina = abrir_parado()
    pagina.get_by_role("button", name="a 1:12").click()
    pagina.wait_for_timeout(800)  # termina a animação de entrada
    primeiro = item(pagina, "a").bounding_box()
    abrir_menu(pagina, "a").get_by_role("menuitem", name="Excluir").click()
    modal = pagina.get_by_role("dialog", name="Excluir gravação")
    modal.get_by_role("button", name="Excluir").click()
    expect(modal).to_be_hidden()
    expect(item(pagina, "a")).to_have_count(0)
    assert not (tmp_path / "gravacoes" / "a.json").exists()
    assert app.listar()["selecionada"] is None
    expect(pagina.get_by_role("button", name="b 1:12")).to_have_attribute("aria-pressed", "false")
    pagina.wait_for_timeout(800)
    assert item(pagina, "b").bounding_box()["x"] == pytest.approx(primeiro["x"], abs=1)


def test_excluir_a_ultima_volta_ao_convite(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    abrir_menu(pagina, "g").get_by_role("menuitem", name="Excluir").click()
    pagina.get_by_role("dialog", name="Excluir gravação").get_by_role("button", name="Excluir").click()
    expect(pagina.get_by_text("Nenhuma gravação ainda")).to_be_visible()


def test_excluir_com_erro_avisa_no_modal(abrir_parado, criar, tmp_path):
    criar("g")
    pagina = abrir_parado()
    abrir_menu(pagina, "g").get_by_role("menuitem", name="Excluir").click()
    modal = pagina.get_by_role("dialog", name="Excluir gravação")
    with open(tmp_path / "gravacoes" / "g.json", encoding="utf-8"):
        modal.get_by_role("button", name="Excluir").click()
        expect(modal.get_by_role("alert")).to_contain_text("em uso")
    assert (tmp_path / "gravacoes" / "g.json").exists()


def test_menu_respeita_reduced_motion(abrir, criar):
    criar("g")
    pagina = abrir(reduced_motion="reduce")
    abrir_menu(pagina, "g")
    expect(menu(pagina).get_by_role("menuitem", name="Excluir")).to_have_css("opacity", "1")
    pagina.keyboard.press("Escape")
    expect(menu(pagina)).to_be_hidden()


# --- aparência da engrenagem e da gota ---


def test_tile_so_tem_contorno_com_foco_visivel(abrir_parado, criar):
    criar("a")
    criar("b")
    pagina = abrir_parado()
    tiles = pagina.locator(".tile")
    expect(tiles).to_have_count(2)
    for tile in tiles.all():
        expect(tile).to_have_css("outline-style", "none")
    pagina.keyboard.press("Tab")
    expect(tiles.first).to_have_css("outline-style", "solid")
    expect(tiles.last).to_have_css("outline-style", "none")


def test_engrenagem_anuncia_a_gravacao_sem_mudar_o_nome(abrir_parado, criar):
    criar("a")
    criar("b")
    pagina = abrir_parado()
    for nome in "ab":
        gota = engrenagem(pagina, nome)
        expect(gota).to_have_attribute("aria-label", "Ações")
        expect(gota).to_have_attribute("aria-description", nome)


def test_engrenagem_fica_solta_do_tile_sem_cortar_nem_cobrir_o_vizinho(abrir_parado, criar):
    for n in range(6):
        criar(f"g{n}")
    pagina = abrir_parado(viewport={"width": 456, "height": 700})  # duas por linha: g1 é o último e fica rente à borda
    for nome, vizinho in (("g0", "g1"), ("g1", "g3")):
        item(pagina, nome).get_by_role("button", name=f"{nome} 1:12").hover()
        gota = engrenagem(pagina, nome).bounding_box()
        tile = item(pagina, nome).locator(".tile").bounding_box()
        assert gota["x"] >= tile["x"] + tile["width"] * 0.7 and gota["y"] >= tile["y"] + tile["height"] - 8, (gota, tile)
        assert gota["x"] + gota["width"] <= 456
        for outro in pagina.locator(".tile").all():
            c = outro.bounding_box()
            if c == tile:
                continue
            sobrepoe = gota["x"] < c["x"] + c["width"] and c["x"] < gota["x"] + gota["width"]
            sobrepoe = sobrepoe and gota["y"] < c["y"] + c["height"] and c["y"] < gota["y"] + gota["height"]
            assert not sobrepoe, f"a engrenagem de {nome} cobre outro tile"


def test_ponteiro_vai_do_tile_a_engrenagem_sem_perder_o_hover(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    tile = item(pagina, "g").get_by_role("button", name="g 1:12")
    tile.hover()
    g = engrenagem(pagina, "g").bounding_box()
    alvo = (g["x"] + g["width"] / 2, g["y"] + g["height"] / 2)
    pagina.mouse.move(*alvo, steps=25)
    pagina.wait_for_timeout(100)
    expect(engrenagem(pagina, "g")).to_have_css("opacity", "1")
    engrenagem(pagina, "g").click(position={"x": g["width"] / 2, "y": g["height"] / 2})
    expect(menu(pagina)).to_be_visible()


def test_gota_usa_filtro_goo_so_numa_camada_decorativa_atras_do_conteudo(abrir, criar):
    criar("g")
    pagina = abrir()
    item(pagina, "g").get_by_role("button", name="g 1:12").hover()
    r = pagina.evaluate(
        """() => {
            const i = document.querySelector('.gravacao'), gota = i.querySelector('.gota');
            const f = document.querySelector('filter#goo');
            const css = getComputedStyle(gota);
            return {
                ariaHidden: gota.getAttribute('aria-hidden'), eventos: css.pointerEvents, filtro: css.filter,
                primitivas: [...f.children].map(c => c.localName),
                conteudoDentro: gota.contains(i.querySelector('.selecionar')) || !!gota.querySelector('.face, .nome, .icone'),
                atras: +css.zIndex < +getComputedStyle(i.querySelector('.selecionar')).zIndex,
                conteudoComFiltro: [i.querySelector('.selecionar'), i.querySelector('.engrenagem')].map(e => getComputedStyle(e).filter),
            };
        }"""
    )
    assert r["ariaHidden"] == "true" and r["eventos"] == "none" and "#goo" in r["filtro"]
    assert r["primitivas"] == ["feGaussianBlur", "feColorMatrix"]
    assert not r["conteudoDentro"] and r["atras"]
    assert r["conteudoComFiltro"] == ["none", "none"]


def test_gota_estica_a_ponte_no_meio_da_animacao_e_some_no_fim(abrir, criar):
    criar("g")
    pagina = abrir()
    item(pagina, "g").get_by_role("button", name="g 1:12").hover()
    escala = """() => {
        const m = new DOMMatrix(getComputedStyle(document.querySelector('.gota .raiz')).transform);
        return m.a;
    }"""
    pagina.evaluate("document.getAnimations().forEach(a => { a.pause(); a.currentTime = 200; })")
    assert pagina.evaluate(escala) > 0.9  # a raiz está inchada no meio da ida
    pagina.evaluate("document.getAnimations().forEach(a => { a.currentTime = 700; })")
    assert pagina.evaluate(escala) == 0  # ponte rompida: só sobra a engrenagem
    expect(engrenagem(pagina, "g")).to_have_css("opacity", "1")


def test_gota_com_reduced_motion_so_aparece_no_lugar(abrir, criar):
    criar("g")
    pagina = abrir(reduced_motion="reduce")
    item(pagina, "g").get_by_role("button", name="g 1:12").hover()
    expect(engrenagem(pagina, "g")).to_have_css("opacity", "1")
    expect(item(pagina, "g").locator(".gota")).to_be_hidden()
    assert pagina.evaluate("document.getAnimations().length") == 0


# --- escolher os atalhos ---


def abrir_atalhos(pagina):
    pagina.get_by_role("button", name="Atalhos").click()
    return pagina.get_by_role("dialog", name="Atalhos")


def espera_cancelada(pagina, dispositivo):
    """O cancelamento chega ao App por uma chamada assíncrona da página."""
    for _ in range(100):
        if dispositivo.ao_escolher is None:
            return True
        pagina.wait_for_timeout(20)
    return False


def linha_de(modal, acao):
    return modal.get_by_role("group", name=acao).get_by_role("button")


def test_botao_de_atalhos_e_redondo_de_44px_no_canto_superior_direito(abrir_parado):
    pagina = abrir_parado(viewport={"width": 1000, "height": 700})
    botao = pagina.get_by_role("button", name="Atalhos")
    caixa = botao.bounding_box()
    assert (caixa["width"], caixa["height"]) == (44, 44)
    assert caixa["y"] < 40 and 1000 - (caixa["x"] + 44) < 40
    expect(botao).to_have_css("border-radius", "50%")
    expect(botao).to_have_text("keyboard")  # ícone Material Symbols


def test_modal_mostra_os_dois_atalhos_atuais(abrir_parado):
    modal = abrir_atalhos(abrir_parado())
    expect(linha_de(modal, "Gravar")).to_have_text("Ctrl+F9")
    expect(linha_de(modal, "Executar")).to_have_text("F9")


def test_captura_o_novo_atalho_e_atualiza_a_tela(abrir_parado, dispositivo, app):
    pagina = abrir_parado()
    modal = abrir_atalhos(pagina)
    gravar = linha_de(modal, "Gravar")
    gravar.click()
    expect(gravar).to_have_text("Pressione o novo atalho…")
    expect(gravar).to_have_class("escolha capturando")
    dispositivo.pressionar_atalho("Ctrl+F10", 0x79, "ctrl")
    expect(gravar).to_have_text("Ctrl+F10")
    expect(gravar).not_to_have_class("capturando")
    expect(pagina.locator("#gravar .tecla")).to_have_text("Ctrl+F10")
    expect(pagina.locator("#executar .tecla")).to_have_text("F9")
    assert app.atalhos()["gravar"]["nome"] == "Ctrl+F10"


def test_atalho_recusado_mostra_o_motivo_e_mantem_o_anterior(abrir_parado, dispositivo):
    pagina = abrir_parado()
    modal = abrir_atalhos(pagina)
    gravar = linha_de(modal, "Gravar")
    gravar.click()
    dispositivo.pressionar_atalho("A", 0x41)
    expect(modal.get_by_role("alert")).to_contain_text("Ctrl ou Alt")
    expect(gravar).to_have_text("Ctrl+F9")
    gravar.click()  # tentar de novo esconde o erro
    expect(modal.get_by_role("alert")).to_be_hidden()
    dispositivo.ocupados = {"Ctrl+F10"}
    dispositivo.pressionar_atalho("Ctrl+F10", 0x79, "ctrl")
    expect(modal.get_by_role("alert")).to_contain_text("outro programa")
    expect(pagina.locator("#gravar .tecla")).to_have_text("Ctrl+F9")


def test_esc_cancela_a_escolha_e_fecha_o_modal(abrir_parado, dispositivo):
    pagina = abrir_parado()
    modal = abrir_atalhos(pagina)
    linha_de(modal, "Gravar").click()
    expect(linha_de(modal, "Gravar")).to_have_text("Pressione o novo atalho…")
    pagina.keyboard.press("Escape")
    expect(modal).to_be_hidden()
    assert espera_cancelada(pagina, dispositivo)


def test_fechar_trocar_de_linha_ou_perder_o_foco_cancela(abrir_parado, dispositivo):
    pagina = abrir_parado()
    modal = abrir_atalhos(pagina)
    gravar, executar = linha_de(modal, "Gravar"), linha_de(modal, "Executar")
    gravar.click()
    executar.click()  # trocar de linha
    expect(gravar).to_have_text("Ctrl+F9")
    expect(executar).to_have_text("Pressione o novo atalho…")
    pagina.evaluate("dispatchEvent(new Event('blur'))")  # a janela perdeu o foco
    expect(executar).to_have_text("F9")
    assert espera_cancelada(pagina, dispositivo)
    gravar.click()
    modal.get_by_role("button", name="Fechar", exact=True).first.click()
    expect(modal).to_be_hidden()
    assert espera_cancelada(pagina, dispositivo)


def test_nao_escolhe_durante_a_gravacao(abrir_parado, app, dispositivo):
    pagina = abrir_parado()
    modal = abrir_atalhos(pagina)
    app.gravar()
    linha_de(modal, "Gravar").click()
    expect(modal.get_by_role("alert")).to_contain_text("durante")
    expect(linha_de(modal, "Gravar")).to_have_text("Ctrl+F9")
    assert dispositivo.ao_escolher is None


@pytest.mark.parametrize("largura", [320, 480, 1000])
def test_opcoes_nao_cobrem_o_titulo_nem_os_tiles(abrir_parado, criar, largura):
    criar("g")
    pagina = abrir_parado(viewport={"width": largura, "height": 600})
    expect(pagina.get_by_role("button", name="g 1:12")).to_be_visible()

    def caixa(seletor):
        return pagina.locator(seletor).first.bounding_box()

    opcoes = caixa("#opcoes")
    for outro in (caixa("h1"), caixa(".tile")):
        separados = (
            opcoes["x"] + opcoes["width"] <= outro["x"] or outro["x"] + outro["width"] <= opcoes["x"]
            or opcoes["y"] + opcoes["height"] <= outro["y"] or outro["y"] + outro["height"] <= opcoes["y"]
        )
        assert separados


# ---- temas ----

CORES = {  # a grade do modal: nome -> hexadecimal
    "Cinza": "#7d8189", "Vermelho": "#e5484d", "Laranja": "#d55f24", "Âmbar": "#b0770b",
    "Amarelo": "#938004", "Lima": "#6f8e16", "Verde": "#379745", "Esmeralda": "#0f9774", "Turquesa": "#138ea8",
    "Azul": "#3b7ef0", "Índigo": "#6a6ff0", "Violeta": "#9061f0", "Rosa": "#d94b90", "Magenta": "#c64ad6",
}  # fmt: skip
FUNDO = {"dark": "rgb(32, 32, 32)", "light": "rgb(236, 236, 236)"}
LEITURA_DO_ACCENT = "getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()"


def abrir_temas(pagina):
    pagina.get_by_role("button", name="Temas").click()
    return pagina.get_by_role("dialog", name="Temas")


def luminancia(cor):
    if cor.startswith("#"):
        cor = [int(cor[i : i + 2], 16) for i in (1, 3, 5)]
    else:  # rgb(r, g, b) ou, para color-mix, color(srgb r g b) com os canais de 0 a 1
        canais = [float(n) for n in re.findall(r"[\d.]+", cor)[:3]]
        cor = [c * 255 for c in canais] if cor.startswith("color(srgb") else canais
    r, g, b = [(c / 255 / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4) for c in cor]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b):
    claro, escuro = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (claro + 0.05) / (escuro + 0.05)


def matiz(hexa):
    import colorsys

    return colorsys.rgb_to_hsv(*[int(hexa[i : i + 2], 16) / 255 for i in (1, 3, 5)])[0]


def estilo(pagina, seletor, propriedade):
    return pagina.locator(seletor).first.evaluate(f"e => getComputedStyle(e).{propriedade}")


def test_botao_de_temas_e_redondo_com_paleta_ao_lado_do_de_atalhos(abrir_parado):
    pagina = abrir_parado(viewport={"width": 1000, "height": 700})
    botao = pagina.get_by_role("button", name="Temas")
    caixa, atalhos = botao.bounding_box(), pagina.get_by_role("button", name="Atalhos").bounding_box()
    assert (caixa["width"], caixa["height"]) == (44, 44) and caixa["y"] == atalhos["y"]
    assert abs(abs(caixa["x"] - atalhos["x"]) - 54) <= 1  # 44 + o espaço entre os dois
    expect(botao).to_have_class("redondo icone")
    expect(botao).to_have_text("palette")
    expect(pagina.locator("#opcoes")).to_contain_text("keyboard")


def test_modal_tem_modo_cores_hexadecimal_cancelar_e_salvar(abrir_parado):
    pagina = abrir_parado()
    modal = abrir_temas(pagina)
    expect(modal.get_by_role("heading", name="Temas")).to_be_visible()
    for modo in ("Escuro", "Claro", "Sistema"):
        expect(modal.get_by_role("radio", name=modo)).to_be_attached()
    expect(modal.get_by_role("radio", name="Sistema")).to_be_checked()
    nomes = [n.get_attribute("aria-label") for n in modal.locator(".cores input").all()]
    assert nomes == ["Padrão", *CORES]  # a padrão vem primeiro
    expect(modal.get_by_role("radio", name="Padrão")).to_be_checked()
    expect(modal.get_by_role("textbox", name="Hexadecimal")).to_have_attribute("placeholder", "#RRGGBB")
    expect(modal.get_by_role("button", name="Cancelar")).to_be_visible()
    expect(modal.get_by_role("button", name="Salvar")).to_be_visible()


def test_modal_mostra_o_tema_salvo(abrir_parado, app):
    app.salvar_tema("claro", "#3b7ef0")
    modal = abrir_temas(abrir_parado())
    expect(modal.get_by_role("radio", name="Claro")).to_be_checked()
    expect(modal.get_by_role("radio", name="Azul")).to_be_checked()
    expect(modal.get_by_role("textbox", name="Hexadecimal")).to_have_value("#3b7ef0")


def test_cor_fora_da_grade_nao_marca_nenhuma(abrir_parado, app):
    app.salvar_tema("escuro", "#123456")
    modal = abrir_temas(abrir_parado())
    expect(modal.locator(".cores input:checked")).to_have_count(0)
    expect(modal.get_by_role("textbox", name="Hexadecimal")).to_have_value("#123456")


def test_o_modo_escolhido_aparece_na_hora_e_vale_depois_de_reabrir(abrir_parado, app):
    pagina = abrir_parado(color_scheme="dark")
    modal = abrir_temas(pagina)
    modal.get_by_role("radio", name="Claro").check(force=True)
    expect(pagina.locator("html")).to_have_attribute("data-theme", "light")
    expect(pagina.locator("body")).to_have_css("background-color", FUNDO["light"])
    assert app.tema()["modo"] == "sistema"  # só vale depois de salvar
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    assert app.tema() == {"modo": "claro", "cor": None}
    outra = abrir_parado(color_scheme="dark")
    expect(outra.locator("html")).to_have_attribute("data-theme", "light")
    expect(outra.locator("body")).to_have_css("background-color", FUNDO["light"])


@pytest.mark.parametrize("modo, esperado", [("Escuro", "dark"), ("Sistema", "light")])
def test_modo_escuro_ignora_o_sistema_e_sistema_o_segue(abrir_parado, app, modo, esperado):
    pagina = abrir_parado(color_scheme="light")
    modal = abrir_temas(pagina)
    modal.get_by_role("radio", name="Escuro").check(force=True)
    expect(pagina.locator("html")).to_have_attribute("data-theme", "dark")
    modal.get_by_role("radio", name=modo).check(force=True)
    expect(pagina.locator("html")).to_have_attribute("data-theme", esperado)


def test_modo_sistema_acompanha_o_windows_e_o_fixo_nao(abrir_parado, app):
    app.salvar_tema("sistema", "#3b7ef0")
    pagina = abrir_parado(color_scheme="dark")
    expect(pagina.locator("html")).to_have_attribute("data-theme", "dark")
    pagina.emulate_media(color_scheme="light")
    expect(pagina.locator("html")).to_have_attribute("data-theme", "light")
    app.salvar_tema("escuro", "#3b7ef0")
    fixo = abrir_parado(color_scheme="light")
    expect(fixo.locator("html")).to_have_attribute("data-theme", "dark")
    fixo.emulate_media(color_scheme="dark")
    fixo.emulate_media(color_scheme="light")
    fixo.wait_for_timeout(100)
    expect(fixo.locator("html")).to_have_attribute("data-theme", "dark")


@pytest.mark.parametrize("como", ["Cancelar", "Fechar", "Esc", "fora"])
def test_cancelar_esc_fechar_e_clicar_fora_voltam_ao_tema_salvo(abrir_parado, app, como):
    app.salvar_tema("escuro", None)
    pagina = abrir_parado(color_scheme="light")
    modal = abrir_temas(pagina)
    modal.get_by_role("radio", name="Claro").check(force=True)
    modal.get_by_role("radio", name="Azul").check(force=True)
    expect(pagina.locator("html")).to_have_attribute("data-theme", "light")
    expect(pagina.locator("html")).to_have_attribute("data-accent", "")
    if como == "Esc":
        pagina.keyboard.press("Escape")
    elif como == "fora":
        pagina.mouse.click(5, 300)
    elif como == "Fechar":
        modal.get_by_role("button", name="Fechar").click()
    else:
        modal.get_by_role("button", name="Cancelar").click()
    expect(modal).to_be_hidden()
    expect(pagina.locator("html")).to_have_attribute("data-theme", "dark")
    expect(pagina.locator("html")).not_to_have_attribute("data-accent", "")
    assert app.tema() == {"modo": "escuro", "cor": None}
    modal = abrir_temas(pagina)  # reabrir mostra o salvo, não a prévia descartada
    expect(modal.get_by_role("radio", name="Escuro")).to_be_checked()
    expect(modal.get_by_role("radio", name="Padrão")).to_be_checked()


def test_cor_da_grade_aparece_na_hora_preenche_o_hexadecimal_e_salva(abrir_parado, app):
    pagina = abrir_parado(color_scheme="dark")
    modal = abrir_temas(pagina)
    modal.get_by_role("radio", name="Azul").check(force=True)
    expect(modal.get_by_role("textbox", name="Hexadecimal")).to_have_value("#3b7ef0")
    expect(pagina.locator("html")).to_have_attribute("data-accent", "")
    assert pagina.evaluate(LEITURA_DO_ACCENT) == "#3b7ef0"
    assert pagina.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent-rgb').trim()") == "59, 126, 240"
    modal.get_by_role("radio", name="Padrão").check(force=True)
    expect(modal.get_by_role("textbox", name="Hexadecimal")).to_have_value("")
    expect(pagina.locator("html")).not_to_have_attribute("data-accent", "")
    modal.get_by_role("radio", name="Verde").check(force=True)
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    assert app.tema() == {"modo": "sistema", "cor": "#379745"}


def test_hexadecimal_digitado_vale_na_hora_e_marca_a_da_grade(abrir_parado, app):
    pagina = abrir_parado(color_scheme="dark")
    modal = abrir_temas(pagina)
    campo = modal.get_by_role("textbox", name="Hexadecimal")
    campo.fill("#E5484D")
    assert pagina.evaluate(LEITURA_DO_ACCENT) == "#e5484d"
    expect(modal.get_by_role("radio", name="Vermelho")).to_be_checked()
    campo.fill("#123abc")
    assert pagina.evaluate(LEITURA_DO_ACCENT) == "#123abc" or contraste(pagina.evaluate(LEITURA_DO_ACCENT), FUNDO["dark"]) >= 3
    expect(modal.locator(".cores input:checked")).to_have_count(0)
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    assert app.tema()["cor"] == "#123abc"


@pytest.mark.parametrize("texto", ["azul", "#12", "#12345", "#gggggg", "12 34 5"])
def test_hexadecimal_invalido_e_recusado_no_modal_acima_dos_botoes(abrir_parado, app, texto):
    pagina = abrir_parado()
    modal = abrir_temas(pagina)
    modal.get_by_role("textbox", name="Hexadecimal").fill(texto)
    modal.get_by_role("button", name="Salvar").click()
    erro = modal.get_by_role("alert")
    expect(erro).to_contain_text("#RRGGBB")
    expect(modal).to_be_visible()
    assert erro.bounding_box()["y"] + erro.bounding_box()["height"] <= modal.get_by_role("button", name="Salvar").bounding_box()["y"]
    assert app.tema() == PADRAO_DO_TEMA
    modal.get_by_role("radio", name="Azul").check(force=True)  # corrigir esconde o erro
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    assert app.tema()["cor"] == "#3b7ef0"


PADRAO_DO_TEMA = {"modo": "sistema", "cor": None}


def test_hexadecimal_aceita_sem_o_jogo_da_velha_e_vazio_e_a_cor_padrao(abrir_parado, app):
    app.salvar_tema("escuro", "#3b7ef0")
    pagina = abrir_parado()
    modal = abrir_temas(pagina)
    campo = modal.get_by_role("textbox", name="Hexadecimal")
    campo.fill("e5484d")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    assert app.tema()["cor"] == "#e5484d"
    modal = abrir_temas(pagina)
    modal.get_by_role("textbox", name="Hexadecimal").fill("")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    assert app.tema()["cor"] is None


def test_cor_de_pouco_contraste_e_ajustada_so_na_tela_e_avisada_no_modal(abrir_parado, app):
    pagina = abrir_parado(color_scheme="dark")
    modal = abrir_temas(pagina)
    nota = modal.get_by_role("status")
    expect(nota).to_be_hidden()
    modal.get_by_role("textbox", name="Hexadecimal").fill("#2a2a8c")
    aplicada = pagina.evaluate(LEITURA_DO_ACCENT)
    assert aplicada != "#2a2a8c" and contraste(aplicada, FUNDO["dark"]) >= 3
    assert abs(matiz(aplicada) - matiz("#2a2a8c")) < 0.02  # mesmo matiz, só mais clara
    assert luminancia(aplicada) > luminancia("#2a2a8c")
    expect(nota).to_be_visible()
    expect(nota).to_contain_text("ajustad")
    modal.get_by_role("radio", name="Claro").check(force=True)  # no claro a mesma cor serve: sem ajuste
    assert pagina.evaluate(LEITURA_DO_ACCENT) == "#2a2a8c"
    expect(nota).to_be_hidden()
    modal.get_by_role("radio", name="Escuro").check(force=True)  # volta o ajuste
    assert pagina.evaluate(LEITURA_DO_ACCENT) == aplicada
    expect(nota).to_be_visible()
    modal.get_by_role("button", name="Salvar").click()
    assert app.tema()["cor"] == "#2a2a8c"  # a cor salva é a escolhida
    reaberta = abrir_parado(color_scheme="dark")
    assert reaberta.evaluate(LEITURA_DO_ACCENT) == aplicada
    expect(abrir_temas(reaberta).get_by_role("textbox", name="Hexadecimal")).to_have_value("#2a2a8c")


def test_cor_clara_demais_e_escurecida_no_modo_claro(abrir_parado, app):
    app.salvar_tema("claro", "#ffeb3b")
    pagina = abrir_parado()
    expect(pagina.locator("html")).to_have_attribute("data-theme", "light")
    aplicada = pagina.evaluate(LEITURA_DO_ACCENT)
    assert contraste(aplicada, FUNDO["light"]) >= 3 and luminancia(aplicada) < luminancia("#ffeb3b")
    assert abs(matiz(aplicada) - matiz("#ffeb3b")) < 0.02
    expect(abrir_temas(pagina).get_by_role("status")).to_contain_text("ajustad")


def test_toda_cor_da_grade_fica_legivel_nos_dois_modos(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    abrir_temas(pagina)
    resultado = pagina.evaluate(
        r"""(cores) => {
        const canais = (c) => c.match(/[\d.]+/g).slice(0, 3).map((v) => (c.startsWith("color(srgb") ? v * 255 : +v) / 255);
        const lum = (c) => { const [r, g, b] = canais(c).map((v) => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
          return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
        const razao = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05); };
        const piores = [];
        for (const modo of ["escuro", "claro"]) for (const cor of cores) {
          aplicar({ modo, cor });
          const css = (seletor) => getComputedStyle(document.querySelector(seletor));
          const fundo = css("body").backgroundColor;
          piores.push([modo, cor, razao(css("#temas .botao.principal").color, css("#temas .botao.principal").backgroundColor),
            razao(css(".tile .face").color, css("#temas .botao.principal").backgroundColor), // o tile é da cor do destaque
            razao(css("h1").borderTopColor, fundo), razao(css("body").color, fundo)]);
        }
        return piores;
      }""",
        list(CORES.values()),
    )
    ruins = [r for r in resultado if min(r[2:]) < 3]
    assert not ruins, ruins


def test_destaque_tinge_borda_botao_ativo_tile_e_brilho_nos_dois_modos(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    modal = abrir_temas(pagina)
    for modo, tema in (("Escuro", "dark"), ("Claro", "light")):
        modal.get_by_role("radio", name=modo).check(force=True)
        modal.get_by_role("radio", name="Laranja").check(force=True)
        accent = pagina.evaluate(LEITURA_DO_ACCENT)
        rgb = "rgb({}, {}, {})".format(*[int(accent[i : i + 2], 16) for i in (1, 3, 5)])
        assert estilo(pagina, "h1", "borderTopColor") == rgb
        assert estilo(pagina, "#temas .botao.principal", "backgroundColor") == rgb
        assert estilo(pagina, "#temas .segmentado label:has(:checked)", "backgroundColor") == rgb
        assert rgb in estilo(pagina, ".tile .face", "backgroundImage")
        assert rgb.replace("rgb", "rgba").replace(")", ", ") in estilo(pagina, "h1", "textShadow")
        assert pagina.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--glow-rgb').trim()") == rgb[4:-1]
        assert estilo(pagina, ".tile .face", "color") != rgb  # o ícone usa a cor legível sobre o destaque


def test_icone_sobre_o_tile_colorido_segue_o_modo(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    modal = abrir_temas(pagina)
    modal.get_by_role("radio", name="Laranja").check(force=True)
    modal.get_by_role("radio", name="Escuro").check(force=True)
    escuro = estilo(pagina, ".tile .face", "color")
    modal.get_by_role("radio", name="Claro").check(force=True)
    claro = estilo(pagina, ".tile .face", "color")
    assert luminancia(escuro) < 0.2 < luminancia(claro)  # escuro no escuro, claro no claro (ref. 12 e 13)


def test_nota_de_ajuste_some_ao_voltar_para_a_cor_padrao(abrir_parado):
    pagina = abrir_parado(color_scheme="dark")
    modal = abrir_temas(pagina)
    modal.get_by_role("textbox", name="Hexadecimal").fill("#101010")
    expect(modal.get_by_role("status")).to_be_visible()
    modal.get_by_role("radio", name="Padrão").check(force=True)
    expect(modal.get_by_role("status")).to_be_hidden()


def abrir_com_tema_pendente(navegador, app, notificadas, **opcoes):
    """Abre a tela com a resposta de `tema()` presa até `window.liberar()`: o que se vê antes dela."""
    contexto = navegador.new_context(offline=True, **opcoes)
    pagina = contexto.new_page()
    pagina.expose_function("chamarApp", lambda metodo, args: getattr(app, metodo)(*args))
    pagina.expose_function("notificadas", notificadas)
    pagina.add_init_script(
        """window.pywebview = { api: new Proxy({}, { get: (_, metodo) => (...args) => metodo === "tema"
            ? new Promise((certo, errado) => { window.liberar = certo; window.falhar = errado; })
            : window.chamarApp(metodo, args) }) };"""
    )
    pagina.goto(PAGINA_PRINCIPAL.as_uri())
    return contexto, pagina


PAGINA_PRINCIPAL = Path(__file__).parent.parent / "clicker_bot" / "ui" / "index.html"


def test_sem_flash_a_pagina_nao_pinta_antes_de_saber_o_tema(navegador, app, notificadas, criar):
    criar("g")
    contexto, pagina = abrir_com_tema_pendente(navegador, app, notificadas, color_scheme="light")
    try:
        pagina.wait_for_function("typeof window.liberar === 'function'")
        pagina.wait_for_timeout(200)
        assert pagina.evaluate("document.documentElement.dataset.theme") is None
        assert estilo(pagina, "body", "visibility") == "hidden"
        assert estilo(pagina, "body", "backgroundColor") == "rgba(0, 0, 0, 0)"  # deixa ver a cor da janela
        pagina.evaluate("liberar({ modo: 'escuro', cor: null })")
        expect(pagina.locator("html")).to_have_attribute("data-theme", "dark")
        assert estilo(pagina, "body", "visibility") == "visible"
        # a primeira aplicação não anima: já nasce na cor final
        assert estilo(pagina, "body", "backgroundColor") == FUNDO["dark"]
        assert pagina.evaluate("document.getAnimations().filter(a => a instanceof CSSTransition).length") == 0
    finally:
        contexto.close()


def test_se_a_api_falhar_ao_devolver_o_tema_a_pagina_aparece_seguindo_o_sistema(navegador, app, notificadas):
    contexto, pagina = abrir_com_tema_pendente(navegador, app, notificadas, color_scheme="light")
    try:
        pagina.wait_for_function("typeof window.falhar === 'function'")
        pagina.evaluate("falhar(new Error('sem tema'))")
        expect(pagina.locator("html")).to_have_attribute("data-theme", "light")
        expect(pagina.locator("body")).to_be_visible()
        expect(pagina.locator("body")).to_have_css("background-color", FUNDO["light"])
        pagina.emulate_media(color_scheme="dark")
        expect(pagina.locator("html")).to_have_attribute("data-theme", "dark")
    finally:
        contexto.close()


def test_troca_de_tema_anima_por_uns_0_4_s_e_a_primeira_nao(abrir, app):
    app.salvar_tema("escuro", None)
    pagina = abrir()
    expect(pagina.locator("html")).to_have_attribute("data-theme", "dark")
    modal = abrir_temas(pagina)
    modal.get_by_role("radio", name="Claro").check(force=True)
    duracoes = pagina.evaluate(
        """document.getAnimations().filter(a => a instanceof CSSTransition && a.effect.target === document.body
            && a.transitionProperty === 'background-color').map(a => a.effect.getComputedTiming().duration)"""
    )
    assert duracoes == [400]
    pagina.wait_for_timeout(600)
    expect(pagina.locator("body")).to_have_css("background-color", FUNDO["light"])
    assert pagina.evaluate("'animando' in document.documentElement.dataset") is False


def test_troca_de_tema_respeita_reduced_motion(abrir_parado):
    pagina = abrir_parado(color_scheme="dark")
    modal = abrir_temas(pagina)
    modal.get_by_role("radio", name="Claro").check(force=True)
    expect(pagina.locator("body")).to_have_css("background-color", FUNDO["light"])
    assert pagina.evaluate("document.getAnimations().filter(a => a instanceof CSSTransition && a.effect.target === document.body).length") == 0


def test_modal_de_temas_fecha_com_animacao_de_saida_mesmo_trocando_o_tema(abrir, app):
    app.salvar_tema("escuro", None)
    pagina = abrir()
    modal = abrir_temas(pagina)
    modal.get_by_role("radio", name="Claro").check(force=True)
    modal.get_by_role("button", name="Cancelar").click()  # desfaz a prévia ao fechar
    pagina.wait_for_function("() => { const o = +getComputedStyle(document.querySelector('#temas')).opacity; return 0 < o && o < 1 }", polling="raf")  # ainda saindo, não sumiu de repente
    expect(modal).to_be_hidden()
    expect(pagina.locator("html")).to_have_attribute("data-theme", "dark")


def test_com_destaque_os_outros_modais_o_menu_e_o_aviso_continuam_legiveis(abrir_parado, criar, app):
    criar("g")
    pagina = abrir_parado(color_scheme="dark")
    resultado = []
    for modo, cor in (("escuro", "#3b7ef0"), ("claro", "#d55f24"), ("escuro", "#101010"), ("claro", "#ffeb3b")):
        pagina.evaluate("([modo, cor]) => aplicar({ modo, cor })", [modo, cor])
        fundo = estilo(pagina, "body", "backgroundColor")
        for seletor in ("#editar h2", "#editar .botao.principal", "#excluir h2", "#atalhos .escolha", "#aviso",
                        "#menu .acao:not(.destrutiva)", "#executar", ".nome"):  # fmt: skip
            sobre = estilo(pagina, seletor, "backgroundColor")
            texto = estilo(pagina, seletor, "color")
            if seletor in ("#editar .botao.principal",):
                fundo_do_texto = sobre
            else:
                fundo_do_texto = fundo
            resultado.append((modo, cor, seletor, round(contraste(texto, fundo_do_texto), 1)))
    ruins = [r for r in resultado if r[3] < 3]
    assert not ruins, ruins


def test_gravar_pelo_atalho_fecha_o_popup_de_execucao(abrir_parado, criar, app, dispositivo):
    criar("a")
    app.selecionar("a")
    pagina = abrir_parado()
    pagina.get_by_role("button", name="Executar").click()
    popup = pagina.get_by_role("dialog", name="Executar gravação")
    expect(popup).to_be_visible()
    dispositivo.atalho_de_gravar()
    expect(popup).to_be_hidden()


# ---- barra lateral ----


def aba(pagina, nome):
    return pagina.get_by_role("tab", name=nome)


def test_abre_em_gravacoes_com_a_aba_atual_em_face_cheia(abrir_parado):
    pagina = abrir_parado(color_scheme="dark")
    gravacoes, fluxos = aba(pagina, "Gravações"), aba(pagina, "Fluxos")
    expect(gravacoes).to_have_attribute("aria-selected", "true")
    expect(fluxos).to_have_attribute("aria-selected", "false")
    face = pagina.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--face-color').trim()")
    cor = lambda e: e.evaluate("e => getComputedStyle(e).backgroundColor")  # noqa: E731
    assert cor(gravacoes) == "rgb(242, 242, 242)" and face == "#f2f2f2"
    assert cor(fluxos) == "rgba(0, 0, 0, 0)"
    expect(pagina.get_by_role("heading", name="Gravações")).to_be_visible()
    expect(pagina.get_by_role("heading", name="Fluxos")).to_be_hidden()


def test_a_barra_e_uma_pilula_vertical_a_esquerda_e_fica_fixa(abrir_parado, criar):
    for n in range(12):
        criar(f"g{n:02}")
    pagina = abrir_parado(viewport={"width": 1000, "height": 500})
    barra = pagina.get_by_role("tablist")
    expect(barra).to_be_visible()
    antes = barra.bounding_box()
    assert antes["x"] < 40 and antes["height"] > antes["width"]
    assert estilo(pagina, "[role=tablist]", "borderRadius") != "0px"
    pagina.mouse.wheel(0, 600)
    pagina.wait_for_function("scrollY > 300")
    assert barra.bounding_box() == antes


def test_nome_da_aba_aparece_no_hover_e_no_foco(abrir_parado):
    pagina = abrir_parado()
    nome = aba(pagina, "Fluxos").locator(".nome-aba")
    expect(nome).to_have_css("opacity", "0")
    aba(pagina, "Fluxos").hover()
    expect(nome).to_have_css("opacity", "1")
    pagina.mouse.move(500, 300)
    expect(nome).to_have_css("opacity", "0")
    aba(pagina, "Gravações").focus()
    pagina.keyboard.press("ArrowDown")
    expect(nome).to_have_css("opacity", "1")


def test_fluxos_vazio_convida_a_criar_o_primeiro_na_aba(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    aba(pagina, "Fluxos").click()
    expect(pagina.get_by_text("Nenhum fluxo ainda")).to_be_visible()
    expect(pagina.get_by_role("heading", name="Fluxos")).to_be_visible()
    expect(pagina.get_by_role("button", name="g 1:12")).to_be_hidden()
    expect(pagina.get_by_role("tab", name="Fluxos")).to_have_attribute("aria-selected", "true")
    aba(pagina, "Gravações").click()
    expect(pagina.get_by_role("button", name="g 1:12")).to_be_visible()
    expect(pagina.get_by_text("Nenhum fluxo ainda")).to_be_hidden()


def test_abas_funcionam_pelo_teclado_com_um_so_tab_stop(abrir_parado):
    pagina = abrir_parado()
    expect(aba(pagina, "Fluxos")).to_have_attribute("tabindex", "-1")
    aba(pagina, "Gravações").focus()
    pagina.keyboard.press("ArrowDown")
    expect(aba(pagina, "Fluxos")).to_be_focused()
    expect(aba(pagina, "Fluxos")).to_have_attribute("aria-selected", "true")
    expect(aba(pagina, "Gravações")).to_have_attribute("tabindex", "-1")
    expect(pagina.get_by_text("Nenhum fluxo ainda")).to_be_visible()
    pagina.keyboard.press("ArrowDown")
    expect(aba(pagina, "Agendamentos")).to_be_focused()
    pagina.keyboard.press("ArrowDown")
    expect(aba(pagina, "Histórico")).to_be_focused()
    pagina.keyboard.press("ArrowDown")
    expect(aba(pagina, "Inteligência artificial")).to_be_focused()
    pagina.keyboard.press("ArrowDown")  # dá a volta
    expect(aba(pagina, "Gravações")).to_be_focused()
    pagina.keyboard.press("End")
    expect(aba(pagina, "Inteligência artificial")).to_be_focused()
    pagina.keyboard.press("Home")
    expect(aba(pagina, "Gravações")).to_have_attribute("aria-selected", "true")


def test_primeiro_tab_continua_caindo_na_primeira_gravacao(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    expect(pagina.get_by_role("button", name="g 1:12")).to_be_visible()
    pagina.keyboard.press("Tab")
    expect(pagina.get_by_role("button", name="g 1:12")).to_be_focused()


def test_gravar_so_aparece_em_gravacoes_e_executar_nas_duas(abrir_parado):
    pagina = abrir_parado()
    gravar, executar = (pagina.get_by_role("button", name=n, exact=True) for n in ("Gravar", "Executar"))
    expect(gravar).to_be_visible()
    aba(pagina, "Fluxos").click()
    expect(gravar).to_be_hidden()
    expect(executar).to_be_visible()
    aba(pagina, "Gravações").click()
    expect(gravar).to_be_visible()
    expect(executar).to_be_visible()


def test_gravar_entra_e_sai_animado(abrir):
    pagina = abrir()
    gravar = pagina.locator("#gravar")
    expect(gravar).to_have_css("opacity", "1")
    meio = "() => { const o = +getComputedStyle(document.querySelector('#gravar')).opacity; return 0 < o && o < 1 }"
    aba(pagina, "Fluxos").click()
    pagina.wait_for_function(meio, polling="raf")  # ainda saindo; espera fixa falhava com o navegador frio
    expect(gravar).to_be_hidden()
    aba(pagina, "Gravações").click()
    pagina.wait_for_function(meio, polling="raf")  # ainda entrando
    expect(gravar).to_have_css("opacity", "1")


def test_executar_na_aba_de_fluxos_usa_a_gravacao_selecionada(abrir_parado, criar, app):
    criar("g")
    app.selecionar("g")
    pagina = abrir_parado()
    aba(pagina, "Fluxos").click()
    pagina.get_by_role("button", name="Executar", exact=True).click()
    expect(pagina.get_by_role("dialog", name="Executar gravação")).to_be_visible()


def test_troca_de_aba_anima_a_saida_e_a_entrada(abrir):
    pagina = abrir()
    aba(pagina, "Fluxos").click()
    painel = pagina.locator("#aba-gravacoes")
    pagina.wait_for_function("() => { const o = +getComputedStyle(document.querySelector('#aba-gravacoes')).opacity; return 0 < o && o < 1 }", polling="raf")  # não some de repente
    expect(painel).to_be_hidden()
    expect(pagina.get_by_text("Nenhum fluxo ainda")).to_be_visible()


def test_troca_de_aba_sem_animacao_com_reduced_motion(abrir_parado):
    pagina = abrir_parado()
    aba(pagina, "Fluxos").click()
    expect(pagina.locator("#aba-gravacoes")).to_be_hidden()
    assert pagina.evaluate("document.getAnimations().length") == 0


def test_cada_aba_lembra_a_propria_rolagem(abrir_parado, criar):
    for n in range(12):
        criar(f"g{n:02}")
    pagina = abrir_parado(viewport={"width": 1000, "height": 400})
    expect(pagina.get_by_role("button", name="g00 1:12")).to_be_visible()
    pagina.mouse.wheel(0, 500)
    pagina.wait_for_function("scrollY > 300")
    visto = pagina.evaluate("scrollY")
    aba(pagina, "Fluxos").click()
    expect(pagina.get_by_text("Nenhum fluxo ainda")).to_be_visible()
    assert pagina.evaluate("scrollY") == 0
    aba(pagina, "Gravações").click()
    expect(pagina.get_by_role("button", name="g00 1:12")).to_be_attached()
    assert pagina.evaluate("scrollY") == visto


def test_trocar_de_aba_fecha_o_menu(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    abrir_menu(pagina, "g")
    aba(pagina, "Fluxos").click()
    expect(menu(pagina)).to_be_hidden()


def test_gravacao_salva_pelo_atalho_em_fluxos_leva_a_gravacoes(abrir_parado, dispositivo):
    pagina = abrir_parado()
    aba(pagina, "Fluxos").click()
    gravar(dispositivo)
    modal = pagina.get_by_role("dialog", name="Nova gravação")
    modal.get_by_label("Nome").fill("Caixa")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(aba(pagina, "Gravações")).to_have_attribute("aria-selected", "true")
    expect(pagina.get_by_role("button", name="Caixa")).to_be_visible()


def test_descartar_a_gravacao_em_fluxos_nao_troca_de_aba(abrir_parado, dispositivo):
    pagina = abrir_parado()
    aba(pagina, "Fluxos").click()
    gravar(dispositivo)
    nomear = pagina.get_by_role("dialog", name="Nova gravação")
    nomear.get_by_role("button", name="Cancelar").click()
    pagina.get_by_role("dialog", name="Descartar gravação").get_by_role("button", name="Descartar").click()
    expect(nomear).to_be_hidden()
    expect(aba(pagina, "Fluxos")).to_have_attribute("aria-selected", "true")


@pytest.mark.parametrize("viewport", [{"width": 320, "height": 600}, {"width": 400, "height": 700}, {"width": 1000, "height": 720}])
def test_a_barra_nao_cobre_gravacoes_titulo_nem_botoes(abrir_parado, criar, viewport):
    criar("g")
    pagina = abrir_parado(viewport=viewport)
    expect(pagina.get_by_role("button", name="g 1:12")).to_be_visible()
    barra = pagina.get_by_role("tablist").bounding_box()
    for seletor in ("h1", ".tile", "#opcoes button", "#executar", "#gravar"):
        for outro in pagina.locator(seletor).locator("visible=true").all():
            c = outro.bounding_box()
            assert (
                barra["x"] + barra["width"] <= c["x"] or c["x"] + c["width"] <= barra["x"]
                or barra["y"] + barra["height"] <= c["y"] or c["y"] + c["height"] <= barra["y"]
            ), seletor  # fmt: skip
    # nada da página vaza para fora da largura
    assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_modal_mostra_o_avancar_com_a_explicacao_e_deixa_trocar(abrir_parado, dispositivo, app):
    modal = abrir_atalhos(abrir_parado())
    avancar = linha_de(modal, "Avançar")
    expect(avancar).to_have_text("Ctrl+Shift+F9")
    expect(modal).to_contain_text("durante um fluxo")
    avancar.click()
    dispositivo.pressionar_atalho("Ctrl+F11", 0x7A, "ctrl")
    expect(avancar).to_have_text("Ctrl+F11")
    assert app.atalhos()["avancar"]["nome"] == "Ctrl+F11"
    avancar.click()
    dispositivo.pressionar_atalho("F9", 0x78)
    expect(modal.get_by_role("alert")).to_contain_text("já é o de executar")


# --- regravar ---


def regravar_pelo_menu(pagina, nome, dispositivo):
    """Editar gravação > Regravar; devolve quando o App já começou a gravar."""
    abrir_menu(pagina, nome).get_by_role("menuitem", name="Editar gravação").click()
    pagina.get_by_role("dialog", name="Editar gravação").get_by_role("button", name="Regravar").click()
    for _ in range(100):  # o pedido ao App sai depois de a janela fechar
        if dispositivo.ao_capturar:
            return
        pagina.wait_for_timeout(20)


def regravando(pagina, dispositivo, nome="g"):
    """Pede Regravar pelo menu, grava um clique e termina pelo atalho."""
    regravar_pelo_menu(pagina, nome, dispositivo)
    dispositivo.passar(1)
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    dispositivo.atalho_de_gravar()
    return pagina.get_by_role("dialog", name="Substituir gravação")


def lido(tmp_path, nome):
    return json.loads((tmp_path / "gravacoes" / f"{nome}.json").read_text(encoding="utf-8"))


def test_regravar_pelo_menu_comeca_a_gravar(abrir_parado, criar, dispositivo):
    criar("g")
    pagina = abrir_parado()
    regravar_pelo_menu(pagina, "g", dispositivo)
    expect(menu(pagina)).to_be_hidden()
    assert dispositivo.ao_capturar is not None


def test_regravar_termina_com_confirmacao_em_perigo_que_diz_o_nome(abrir_parado, criar, dispositivo, tmp_path):
    criar("g", ajustes={"velocidade": 2, "ciclos": 3})
    pagina = abrir_parado()
    modal = regravando(pagina, dispositivo)
    expect(modal).to_have_class("perigo")
    expect(modal).to_contain_text("g")
    assert lido(tmp_path, "g")["duracao"] == 72.4
    modal.get_by_role("button", name="Substituir").click()
    expect(modal).to_be_hidden()
    depois = lido(tmp_path, "g")
    assert depois["duracao"] == 1 and depois["ajustes"] == {"velocidade": 2, "ciclos": 3}
    expect(pagina.get_by_role("button", name="g 0:01")).to_have_attribute("aria-pressed", "true")


def test_regravar_confirmado_com_fluxos_aberta_leva_a_gravacoes_e_tira_a_marca_do_fluxo(abrir_parado, criar, criar_fluxo, dispositivo, app):
    criar("g")
    criar_fluxo("f")
    pagina = abrir_parado()
    aba(pagina, "Fluxos").click()
    pagina.get_by_role("button", name="f 1 gravação").click()
    expect(pagina.get_by_role("button", name="f 1 gravação")).to_have_attribute("aria-pressed", "true")
    aba(pagina, "Gravações").click()
    regravar_pelo_menu(pagina, "g", dispositivo)
    aba(pagina, "Fluxos").click()
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    dispositivo.atalho_de_gravar()
    pagina.get_by_role("dialog", name="Substituir gravação").get_by_role("button", name="Substituir").click()
    expect(aba(pagina, "Gravações")).to_have_attribute("aria-selected", "true")
    expect(pagina.locator("#lista-fluxos .selecionar[aria-pressed=true]")).to_have_count(0)
    assert app.listar()["selecionada"] == "g"


def test_regravar_cancelar_pede_confirmacao_e_a_antiga_fica(abrir_parado, criar, dispositivo, app, tmp_path):
    criar("g")
    antes = (tmp_path / "gravacoes" / "g.json").read_bytes()
    pagina = abrir_parado()
    modal = regravando(pagina, dispositivo)
    descartar = pagina.get_by_role("dialog", name="Descartar gravação")
    modal.get_by_role("button", name="Cancelar").click()
    descartar.get_by_role("button", name="Voltar").click()
    expect(modal).to_be_visible()
    pagina.keyboard.press("Escape")
    descartar.get_by_role("button", name="Descartar").click()
    expect(descartar).to_be_hidden()
    assert (tmp_path / "gravacoes" / "g.json").read_bytes() == antes
    pagina.wait_for_timeout(300)  # o descartar chega ao App depois de o modal fechar
    assert app.substituir()  # nada pendente
    dispositivo.atalho_de_gravar()  # a próxima gravação volta a ser normal
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    dispositivo.atalho_de_gravar()
    expect(pagina.get_by_role("dialog", name="Nova gravação")).to_be_visible()


def test_regravar_com_falha_ao_salvar_mostra_o_motivo_e_deixa_tentar_de_novo(abrir_parado, criar, dispositivo, tmp_path):
    criar("g")
    antes = (tmp_path / "gravacoes" / "g.json").read_bytes()
    pagina = abrir_parado()
    modal = regravando(pagina, dispositivo)
    with open(tmp_path / "gravacoes" / "g.json.tmp", "w"):  # o temporário em uso faz o salvar falhar
        modal.get_by_role("button", name="Substituir").click()
        expect(modal.get_by_role("alert")).to_contain_text("Não foi possível")
    assert (tmp_path / "gravacoes" / "g.json").read_bytes() == antes
    modal.get_by_role("button", name="Substituir").click()
    expect(modal).to_be_hidden()
    assert lido(tmp_path, "g")["duracao"] == 1


def test_regravar_sem_nada_gravado_avisa_e_nao_pergunta(abrir_parado, criar, dispositivo):
    criar("g")
    pagina = abrir_parado()
    regravar_pelo_menu(pagina, "g", dispositivo)
    dispositivo.atalho_de_gravar()
    expect(pagina.get_by_role("status")).to_contain_text("Nada foi gravado")
    expect(pagina.get_by_role("dialog", name="Substituir gravação")).to_be_hidden()


def test_regravar_recusado_avisa_na_tela(abrir_parado, criar, dispositivo):
    criar("g")
    pagina = abrir_parado()
    dispositivo.atalho_de_gravar()
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    dispositivo.atalho_de_gravar()  # a nova espera o nome
    pagina.evaluate("regravar('g')")
    expect(pagina.get_by_role("status")).to_contain_text("antes de regravar")
