"""A área de montagem do editor: um quadro infinito (rolar, zoom, mover a vista, centralizar) e os blocos que mudam de lugar arrastando."""

from conftest import salvar
from playwright.sync_api import expect
from test_tela_editor import adicionar, cartao, cartoes, fluxo_salvo, gravacoes, pronto, titulos

JANELA = {"width": 1280, "height": 800}


def aberto(abrir_editor, criar, criar_fluxo, itens, nome="f"):
    gravacoes(criar, *dict.fromkeys(itens))
    criar_fluxo(nome, itens)
    return pronto(abrir_editor(nome), nome)


def caixa(pagina, nome):
    return cartao(pagina, nome).locator(".cartao").bounding_box()


def pegar(pagina, nome, depois=(14, 14)):
    """Aperta o mouse no cartão (longe do ⋯) e o arrasta além dos 10px que iniciam o arraste."""
    c = caixa(pagina, nome)
    x, y = c["x"] + 100, c["y"] + c["height"] / 2
    pagina.mouse.move(x, y)
    pagina.mouse.down()
    pagina.mouse.move(x + depois[0], y + depois[1], steps=3)
    return x, y


def levar_para_baixo_de(pagina, nome, folga=10):
    c = caixa(pagina, nome)
    pagina.mouse.move(c["x"] + 100, c["y"] + c["height"] + folga, steps=10)


def zoom(pagina):
    return int(pagina.locator("#zoom-valor").inner_text().rstrip("%"))


def dentro_da_janela(c):
    return c["x"] >= 0 and c["y"] >= 75 and c["x"] + c["width"] <= JANELA["width"] and c["y"] + c["height"] <= JANELA["height"]


# ---- a vista ----


def test_o_editor_abre_com_o_fluxo_inteiro_enquadrado(abrir_editor, criar, criar_fluxo):
    itens = [f"g{i}" for i in range(14)]  # alto demais para caber a 100%
    pagina = aberto(abrir_editor, criar, criar_fluxo, itens)
    assert zoom(pagina) < 100
    for nome in itens:
        assert dentro_da_janela(caixa(pagina, nome)), nome


def test_um_fluxo_pequeno_abre_a_100_por_cento_e_no_meio(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b"])
    assert zoom(pagina) == 100
    c = caixa(pagina, "a")
    assert abs((c["x"] + c["width"] / 2) - JANELA["width"] / 2) < 3
    assert abs(c["width"] - 560) < 3


def test_a_roda_do_mouse_rola_a_vista(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b"])
    antes = caixa(pagina, "a")
    pagina.mouse.move(100, 400)
    pagina.mouse.wheel(0, 120)
    depois = caixa(pagina, "a")
    assert abs((antes["y"] - depois["y"]) - 120) < 2 and abs(antes["x"] - depois["x"]) < 1
    assert zoom(pagina) == 100


def test_ctrl_mais_roda_da_zoom_em_torno_do_cursor_entre_25_e_200_por_cento(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b"])
    c = caixa(pagina, "a")
    x, y = c["x"] + 120, c["y"] + 30  # um ponto do cartão
    pagina.mouse.move(x, y)
    pagina.keyboard.down("Control")
    pagina.mouse.wheel(0, -200)
    depois = caixa(pagina, "a")
    assert zoom(pagina) > 100
    assert abs((depois["x"] + (x - c["x"]) * depois["width"] / c["width"]) - x) < 2  # o ponto sob o cursor não saiu do lugar
    assert abs((depois["y"] + (y - c["y"]) * depois["width"] / c["width"]) - y) < 6  # o cartão sob o cursor sobe uns px no hover
    for _ in range(12):
        pagina.mouse.wheel(0, -300)
    assert zoom(pagina) == 200
    for _ in range(30):
        pagina.mouse.wheel(0, 300)
    assert zoom(pagina) == 25
    pagina.keyboard.up("Control")
    assert caixa(pagina, "a")["width"] < 560 * 0.3


def test_arrastar_o_fundo_move_a_vista(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b"])
    antes = caixa(pagina, "a")
    pagina.mouse.move(60, 400)  # fora da fila
    pagina.mouse.down()
    pagina.mouse.move(60 + 90, 400 + 55, steps=5)
    pagina.mouse.up()
    depois = caixa(pagina, "a")
    assert abs(depois["x"] - antes["x"] - 90) < 2 and abs(depois["y"] - antes["y"] - 55) < 2
    assert titulos(pagina) == ["a", "b"]


def test_centralizar_enquadra_de_novo_o_fluxo(abrir_editor, criar, criar_fluxo):
    itens = [f"g{i}" for i in range(14)]
    pagina = aberto(abrir_editor, criar, criar_fluxo, itens)
    inicial, zoom_inicial = caixa(pagina, "g0"), zoom(pagina)
    pagina.mouse.move(60, 400)
    pagina.mouse.wheel(0, 900)
    pagina.keyboard.down("Control")
    pagina.mouse.wheel(0, -400)
    pagina.keyboard.up("Control")
    assert zoom(pagina) != zoom_inicial
    pagina.get_by_role("button", name="Centralizar o fluxo").click()
    assert zoom(pagina) == zoom_inicial
    depois = caixa(pagina, "g0")
    assert abs(depois["x"] - inicial["x"]) < 2 and abs(depois["y"] - inicial["y"]) < 2


def test_o_indicador_de_zoom_fica_junto_do_botao_centralizar(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a"])
    expect(pagina.locator("#zoom-valor")).to_have_text("100%")
    botao, valor = pagina.get_by_role("button", name="Centralizar o fluxo").bounding_box(), pagina.locator("#zoom-valor").bounding_box()
    assert abs(botao["y"] - valor["y"]) < 40 and abs(botao["x"] - valor["x"]) < 140


def test_a_vista_nao_rola_a_pagina(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b", "c"])
    pagina.mouse.move(100, 400)
    pagina.mouse.wheel(0, 500)
    assert pagina.evaluate("scrollY === 0 && scrollX === 0")


# ---- arrastar os cartões ----


def test_arrastar_um_cartao_mostra_onde_ele_entra_e_ao_soltar_muda_a_ordem(abrir_editor, criar, criar_fluxo, tmp_path):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b", "c"])
    pegar(pagina, "a")
    levar_para_baixo_de(pagina, "c")
    marcador, c = pagina.locator("#marcador-bloco"), caixa(pagina, "c")
    expect(marcador).to_be_visible()
    assert marcador.bounding_box()["y"] > c["y"] + c["height"]  # a barra marca o fim da fila
    assert titulos(pagina) == ["a", "b", "c"]  # a fila só muda ao soltar
    pagina.mouse.up()
    assert titulos(pagina) == ["b", "c", "a"]
    expect(marcador).to_be_hidden()
    expect(pagina.locator("#painel")).to_be_hidden()  # o clique que sobra do soltar não seleciona
    expect(pagina.locator("[data-selecionado]")).to_have_count(0)
    assert caixa(pagina, "b")["y"] < caixa(pagina, "c")["y"] < caixa(pagina, "a")["y"]
    pagina.keyboard.press("Control+s")
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert [b["nome"] for b in fluxo_salvo(tmp_path, "f")["blocos"]] == ["b", "c", "a"]


def test_soltar_no_meio_da_fila_poe_o_cartao_entre_os_vizinhos(abrir_editor, criar, criar_fluxo, tmp_path):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b", "c"])
    pegar(pagina, "c")
    levar_para_baixo_de(pagina, "a")
    pagina.mouse.up()
    assert titulos(pagina) == ["a", "c", "b"]


def test_o_alvo_da_soltura_ganha_contorno_tracejado_so_durante_o_arraste(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b"])
    assert pagina.locator("#fila").evaluate("e => getComputedStyle(e).outlineStyle") == "none"
    pegar(pagina, "a")
    assert pagina.locator("#fila").evaluate("e => getComputedStyle(e).outlineStyle") == "dashed"
    pagina.mouse.up()
    assert pagina.locator("#fila").evaluate("e => getComputedStyle(e).outlineStyle") == "none"


def test_esc_cancela_o_arraste_e_o_cartao_volta(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b", "c"])
    antes = caixa(pagina, "a")
    pegar(pagina, "a")
    levar_para_baixo_de(pagina, "c")
    pagina.keyboard.press("Escape")
    pagina.mouse.up()
    assert titulos(pagina) == ["a", "b", "c"]
    expect(pagina.locator("#marcador-bloco")).to_be_hidden()
    depois = caixa(pagina, "a")
    assert abs(depois["x"] - antes["x"]) < 2 and abs(depois["y"] - antes["y"]) < 6  # o hover o ergue uns px
    expect(pagina.locator("[data-selecionado]")).to_have_count(0)


def test_mover_menos_de_10px_nao_arrasta_e_o_clique_seleciona(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b"])
    pegar(pagina, "a", depois=(4, 4))
    expect(pagina.locator("#marcador-bloco")).to_be_hidden()
    pagina.mouse.up()
    assert titulos(pagina) == ["a", "b"]
    expect(cartao(pagina, "a").locator(".cartao")).to_have_attribute("data-selecionado", "")


def test_arrastar_com_zoom_diferente_de_100_tambem_muda_a_ordem(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b", "c"])
    pagina.mouse.move(60, 400)
    pagina.keyboard.down("Control")
    pagina.mouse.wheel(0, 300)
    pagina.keyboard.up("Control")
    assert zoom(pagina) < 100
    pegar(pagina, "a")
    levar_para_baixo_de(pagina, "c", folga=6)
    pagina.mouse.up()
    assert titulos(pagina) == ["b", "c", "a"]


def test_o_cartao_arrastado_acompanha_o_ponteiro(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b"])
    antes = caixa(pagina, "a")
    x, y = pegar(pagina, "a", depois=(60, 150))
    depois = caixa(pagina, "a")
    assert abs((depois["x"] - antes["x"]) - 60) < 14 and abs((depois["y"] - antes["y"]) - 150) < 14  # levantado: sobe e cresce um pouco
    pagina.mouse.up()


def test_arrastar_perto_da_borda_rola_a_vista(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b"])
    antes = caixa(pagina, "b")
    pegar(pagina, "a")
    pagina.mouse.move(640, 790, steps=5)  # a borda de baixo
    pagina.wait_for_timeout(300)
    assert caixa(pagina, "b")["y"] < antes["y"] - 20
    pagina.mouse.up()


# ---- teclado ----


def test_delete_e_esc_nao_agem_com_o_foco_num_campo_de_texto(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b"])
    cartao(pagina, "a").get_by_role("button", name="a.", exact=False).click()
    painel = pagina.get_by_role("complementary", name="Configurar o bloco")
    for campo in (pagina.get_by_label("Ciclos", exact=True), pagina.get_by_label("Nome do fluxo")):
        campo.click()
        pagina.keyboard.press("Delete")
        pagina.keyboard.press("Escape")
        expect(cartoes(pagina)).to_have_count(2)
        expect(painel).to_be_visible()
        expect(pagina.locator("[data-selecionado]")).to_have_count(1)
    pagina.mouse.click(60, 400)  # clicar no fundo tira a seleção
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Gravações").click()
    pagina.get_by_label("Buscar gravação").fill("a")
    pagina.keyboard.press("Escape")
    expect(pagina.get_by_label("Buscar gravação")).to_be_visible()  # a pesquisa fica como está


def test_esc_com_o_foco_no_cartao_tira_a_selecao_e_fecha_o_painel(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b"])
    cartao(pagina, "a").get_by_role("button", name="a.", exact=False).click()
    pagina.keyboard.press("Escape")
    expect(pagina.get_by_role("complementary", name="Configurar o bloco")).to_be_hidden()
    expect(pagina.locator("[data-selecionado]")).to_have_count(0)


def test_abrir_o_painel_nao_deixa_o_cartao_escondido_atras_dele(abrir_editor, criar, criar_fluxo):
    pagina = aberto(abrir_editor, criar, criar_fluxo, ["a", "b"])
    cartao(pagina, "a").get_by_role("button", name="a.", exact=False).click()
    painel = pagina.get_by_role("complementary", name="Configurar o bloco")
    expect(painel).to_be_visible()
    assert caixa(pagina, "a")["x"] + caixa(pagina, "a")["width"] <= painel.bounding_box()["x"]


def test_adicionar_um_bloco_leva_a_vista_ate_ele(abrir_editor, criar, criar_fluxo):
    itens = [f"g{i}" for i in range(14)]
    pagina = aberto(abrir_editor, criar, criar_fluxo, itens)
    criar("novo")
    pagina.mouse.move(60, 400)
    pagina.keyboard.down("Control")
    pagina.mouse.wheel(0, -2000)  # perto: o fim da fila sai da janela
    pagina.keyboard.up("Control")
    adicionar(pagina, "novo")
    assert dentro_da_janela(caixa(pagina, "novo"))
