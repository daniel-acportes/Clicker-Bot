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


# --- menu de ações (renomear e excluir) ---


def item(pagina, nome):
    return pagina.locator(f'.gravacao[data-nome="{nome}"]')


def engrenagem(pagina, nome):
    return item(pagina, nome).get_by_role("button", name="Ações")


def menu(pagina):
    return pagina.get_by_role("menu")


@pytest.fixture
def abrir_parado(abrir):
    """Abre a tela com reduced-motion: sem animação o Playwright não espera os elementos assentarem.
    Os testes da animação e do reduced-motion em si usam `abrir` direto."""
    return lambda **opcoes: abrir(reduced_motion="reduce", **opcoes)


def abrir_menu(pagina, nome, rolar=False):
    item(pagina, nome).get_by_role("button", name=f"{nome} 1:12").hover()
    if rolar:
        engrenagem(pagina, nome).scroll_into_view_if_needed()
        pagina.wait_for_timeout(150)  # rolar fecha o menu: deixa o evento de rolagem passar antes do clique
    engrenagem(pagina, nome).click()
    expect(menu(pagina).get_by_role("menuitem", name="Renomear")).to_be_visible()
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


def test_engrenagem_abre_renomear_e_excluir_com_a_destrutiva_em_vermelho(abrir, criar):
    criar("g")
    pagina = abrir()
    aberto = abrir_menu(pagina, "g")
    expect(engrenagem(pagina, "g")).to_have_attribute("aria-expanded", "true")
    expect(aberto.get_by_role("menuitem")).to_have_text(["editRenomear", "deleteExcluir"])
    excluir = aberto.get_by_role("menuitem", name="Excluir")
    expect(excluir).to_have_css("border-color", "rgb(229, 72, 77)")
    expect(aberto.get_by_role("menuitem", name="Renomear")).not_to_have_css("border-color", "rgb(229, 72, 77)")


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
    expect(menu(pagina).get_by_role("menuitem", name="Renomear")).to_be_visible()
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
    renomear = menu(pagina).get_by_role("menuitem", name="Renomear")
    excluir = menu(pagina).get_by_role("menuitem", name="Excluir")
    expect(renomear).to_be_focused()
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
    pagina = abrir_parado(viewport={"width": 400, "height": 700})
    # duas por linha: g1 é o último da linha e fica rente à borda direita
    abrir_menu(pagina, "g1")
    caixa = menu(pagina).bounding_box()
    assert 0 <= caixa["x"] and caixa["x"] + caixa["width"] <= 400


def test_renomear_pelo_menu_mantem_selecao_e_ordem(abrir_parado, criar, app, tmp_path):
    criar("b", ajustes={"velocidade": 2, "ciclos": 4})
    criar("c")
    pagina = abrir_parado()
    pagina.get_by_role("button", name="b 1:12").click()
    abrir_menu(pagina, "b").get_by_role("menuitem", name="Renomear").click()
    modal = pagina.get_by_role("dialog", name="Renomear gravação")
    campo = modal.get_by_label("Nome")
    expect(campo).to_have_value("b")
    expect(campo).to_be_focused()
    assert campo.evaluate("c => [c.selectionStart, c.selectionEnd]") == [0, 1]
    campo.fill("z")
    modal.get_by_role("button", name="Renomear").click()
    expect(modal).to_be_hidden()
    expect(pagina.locator(".gravacao .nome")).to_have_text(["c", "z"])
    expect(pagina.get_by_role("button", name="z 1:12")).to_have_attribute("aria-pressed", "true")
    assert (tmp_path / "gravacoes" / "z.json").exists() and not (tmp_path / "gravacoes" / "b.json").exists()
    assert app.listar()["selecionada"] == "z"
    assert app.ajustes() == {"velocidade": 2, "ciclos": 4}


def test_renomear_recusado_fica_no_modal_com_erro(abrir_parado, criar, tmp_path):
    criar("g")
    criar("outra")
    pagina = abrir_parado()
    abrir_menu(pagina, "g").get_by_role("menuitem", name="Renomear").click()
    modal = pagina.get_by_role("dialog", name="Renomear gravação")
    for novo, trecho in (("", "Informe um nome"), ("a:b", "Windows"), ("OUTRA", "Já existe")):
        modal.get_by_label("Nome").fill(novo)
        modal.get_by_role("button", name="Renomear").click()
        expect(modal.get_by_role("alert")).to_contain_text(trecho)
        expect(modal).to_be_visible()
        assert (tmp_path / "gravacoes" / "g.json").exists()


def test_renomear_cancelar_nao_muda_nada(abrir_parado, criar, tmp_path):
    criar("g")
    pagina = abrir_parado()
    abrir_menu(pagina, "g").get_by_role("menuitem", name="Renomear").click()
    modal = pagina.get_by_role("dialog", name="Renomear gravação")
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
    pagina = abrir_parado(viewport={"width": 400, "height": 700})  # duas por linha: g1 é o último e fica rente à borda
    for nome, vizinho in (("g0", "g1"), ("g1", "g3")):
        item(pagina, nome).get_by_role("button", name=f"{nome} 1:12").hover()
        gota = engrenagem(pagina, nome).bounding_box()
        tile = item(pagina, nome).locator(".tile").bounding_box()
        assert gota["x"] >= tile["x"] + tile["width"] * 0.7 and gota["y"] >= tile["y"] + tile["height"] - 8, (gota, tile)
        assert gota["x"] + gota["width"] <= 400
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
