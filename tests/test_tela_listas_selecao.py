"""A seleção por caixa nas abas de gravações e fluxos: botão direito arrastado, Ctrl, a barra, mover e excluir em lote."""

import pytest
from playwright.sync_api import expect

from test_tela_arrastar import antes_de, levar, montar, nomes, organizacao, pegar, tile


@pytest.fixture
def pagina(app, criar, abrir_parado):
    """Sem partição: a. Casa: b, c. Trabalho: d. Estudos: vazia."""
    montar(app, criar)
    return abrir_parado(viewport={"width": 1000, "height": 1600})


def marcados(pagina, lista="#lista"):
    return pagina.locator(f"{lista} .gravacao.marcado .nome").all_inner_texts()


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


def sobre(pagina, primeiro, ultimo, lista="#lista"):
    """Do fundo, acima e à esquerda do primeiro, até o meio do último: toca o último em parte."""
    a = tile(pagina, primeiro, lista).locator(".tile").bounding_box()
    b = tile(pagina, ultimo, lista).locator(".tile").bounding_box()
    return (a["x"] - 6, a["y"] - 10), (b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)


def barra(pagina):
    return pagina.locator("#barra-selecao")


def test_a_caixa_pega_itens_de_varias_particoes_e_mostra_a_barra(pagina):
    def no_meio():
        expect(pagina.locator("#caixa-selecao")).to_be_visible()
        assert marcados(pagina) == ["a", "b", "c"]

    caixa(pagina, *sobre(pagina, "a", "c"), antes_de_soltar=no_meio)
    expect(pagina.locator("#caixa-selecao")).to_be_hidden()
    assert marcados(pagina) == ["a", "b", "c"]
    expect(tile(pagina, "a").locator(".selo")).to_have_css("opacity", "1")
    expect(barra(pagina)).to_be_visible()
    expect(barra(pagina).locator(".contagem")).to_have_text("3 selecionados")
    expect(pagina.locator("#menu")).to_be_hidden()  # soltar a caixa sobre um item não abre o menu dele


def test_clique_direito_sem_arrastar_abre_o_menu(pagina):
    tile(pagina, "b").locator(".selecionar").click(button="right")
    expect(pagina.locator("#menu").get_by_role("menuitem", name="Excluir gravação")).to_be_visible()
    assert marcados(pagina) == []
    expect(barra(pagina)).to_be_hidden()


def test_com_ctrl_soma_e_esc_limpa(pagina):
    caixa(pagina, *sobre(pagina, "a", "a"))
    caixa(pagina, *sobre(pagina, "d", "d"), ctrl=True)
    assert marcados(pagina) == ["a", "d"]
    expect(barra(pagina).locator(".contagem")).to_have_text("2 selecionados")
    caixa(pagina, *sobre(pagina, "b", "b"))  # sem Ctrl, começa de novo
    assert marcados(pagina) == ["b"]
    expect(barra(pagina).locator(".contagem")).to_have_text("1 selecionado")
    pagina.keyboard.press("Escape")
    assert marcados(pagina) == []
    expect(barra(pagina)).to_be_hidden()


def test_ctrl_clique_alterna_sem_selecionar_para_executar(pagina, app):
    tile(pagina, "a").locator(".selecionar").click(modifiers=["Control"])
    tile(pagina, "d").locator(".selecionar").click(modifiers=["Control"])
    assert marcados(pagina) == ["a", "d"]
    tile(pagina, "a").locator(".selecionar").click(modifiers=["Control"])
    assert marcados(pagina) == ["d"]
    assert app.listar()["selecionada"] is None


def test_clique_fora_o_x_da_barra_e_trocar_de_aba_limpam(pagina):
    caixa(pagina, *sobre(pagina, "a", "c"))
    pagina.mouse.click(900, 1500)
    assert marcados(pagina) == []
    caixa(pagina, *sobre(pagina, "a", "c"))
    barra(pagina).get_by_role("button", name="Limpar seleção").click()
    assert marcados(pagina) == []
    caixa(pagina, *sobre(pagina, "a", "c"))
    pagina.get_by_role("tab", name="Fluxos").click()
    pagina.get_by_role("tab", name="Gravações").click()
    expect(pagina.locator("#lista .gravacao.marcado")).to_have_count(0)
    expect(barra(pagina)).to_be_hidden()


def test_arrastar_um_selecionado_leva_todos_na_ordem(pagina, tmp_path):
    caixa(pagina, *sobre(pagina, "a", "a"))
    caixa(pagina, *sobre(pagina, "d", "d"), ctrl=True)
    pegar(pagina, tile(pagina, "d"))
    levar(pagina, *antes_de(tile(pagina, "c")))
    pagina.mouse.up()
    expect(nomes(pagina, '.particao[data-particao="Casa"]')).to_have_text(["b", "a", "d", "c"])
    assert organizacao(tmp_path)["gravacao"]["itens"]["d"]["particao"] == "Casa"
    assert marcados(pagina) == ["a", "d"]  # a seleção continua depois de mover


def test_excluir_pela_barra_pede_uma_confirmacao_com_a_contagem_e_avisa_dos_fluxos(pagina, app, criar_fluxo):
    criar_fluxo("f", ["b"])
    pagina.reload()
    caixa(pagina, *sobre(pagina, "a", "c"))
    barra(pagina).get_by_role("button", name="Excluir").click()
    modal = pagina.locator("#excluir")
    expect(modal.locator("h2")).to_have_text("Excluir gravações")
    expect(modal.locator("p").first).to_have_text("As 3 gravações selecionadas serão excluídas e não poderão ser recuperadas.")
    expect(modal.locator(".nota-excluir")).to_have_text("Elas também saem destes fluxos: f.")
    modal.locator(".principal").click()
    expect(modal).to_be_hidden()
    expect(pagina.locator("#lista .gravacao .nome")).to_have_text(["d"])
    assert [g["nome"] for g in app.listar()["gravacoes"]] == ["d"]
    expect(barra(pagina)).to_be_hidden()


def test_delete_exclui_e_voltar_nao_exclui_nada(pagina, app):
    caixa(pagina, *sobre(pagina, "b", "c"))
    pagina.keyboard.press("Delete")
    expect(pagina.locator("#excluir")).to_be_visible()
    pagina.locator("#excluir .cancelar").click()
    expect(pagina.locator("#excluir")).to_be_hidden()  # o Delete com o modal ainda saindo não chega à lista
    assert len(app.listar()["gravacoes"]) == 4
    assert marcados(pagina) == ["b", "c"]
    pagina.keyboard.press("Delete")
    expect(pagina.locator("#excluir")).to_be_visible()
    pagina.locator("#excluir .principal").click()
    expect(pagina.locator("#lista .gravacao .nome")).to_have_text(["a", "d"])


def test_funciona_igual_na_aba_de_fluxos(app, criar, criar_fluxo, abrir_parado):
    criar("g")
    for n in ("f1", "f2", "f3"):
        criar_fluxo(n, ["g"])
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    pagina.get_by_role("tab", name="Fluxos").click()
    caixa(pagina, *sobre(pagina, "f1", "f2", "#lista-fluxos"))
    assert marcados(pagina, "#lista-fluxos") == ["f1", "f2"]
    expect(barra(pagina).locator(".contagem")).to_have_text("2 selecionados")
    pagina.keyboard.press("Delete")
    modal = pagina.locator("#excluir")
    expect(modal.locator("h2")).to_have_text("Excluir fluxos")
    expect(modal.locator("p").first).to_have_text("Os 2 fluxos selecionados serão excluídos e não poderão ser recuperados.")
    modal.locator(".principal").click()
    expect(pagina.locator("#lista-fluxos .gravacao .nome")).to_have_text(["f3"])
    assert [f["nome"] for f in app.listar_fluxos()["fluxos"]] == ["f3"]


def test_o_dialogo_reaberto_antes_do_aviso_de_fechamento_ainda_confirma(pagina):
    """O navegador avisa que o diálogo fechou só depois: esse aviso atrasado não pode responder pela abertura seguinte."""
    respostas = pagina.evaluate("""async () => {
      const modal = $("#excluir"), primeira = abrir(modal);
      modal.close("");
      const segunda = abrir(modal);
      setTimeout(() => modal.close("ok"), 100);
      return [await primeira, await segunda];
    }""")
    assert respostas == ["", "ok"]
