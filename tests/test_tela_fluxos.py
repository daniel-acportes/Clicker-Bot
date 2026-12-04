import json
import re
import time

import pytest
from playwright.sync_api import expect


def aba(pagina, nome):
    return pagina.get_by_role("tab", name=nome)


def abrir_fluxos(abrir_parado, **opcoes):
    pagina = abrir_parado(**opcoes)
    aba(pagina, "Fluxos").click()
    return pagina


def tile(pagina, nome):
    return pagina.locator(f'#lista-fluxos .gravacao[data-nome="{nome}"]')


def janela(pagina, nome="Novo fluxo"):
    return pagina.get_by_role("dialog", name=nome)


def itens(modal):
    return modal.locator("#itens-fluxo > li")


def ordem(modal):
    return itens(modal).locator(".nome-item").all_inner_texts()


def adicionar(modal, *nomes):
    for nome in nomes:
        modal.get_by_role("button", name=f"Adicionar {nome}", exact=True).click()


def novo_fluxo(pagina):
    pagina.get_by_role("button", name="Novo fluxo").click()
    modal = janela(pagina)
    expect(modal).to_be_visible()
    return modal


def abrir_edicao(pagina, nome):
    tile(pagina, nome).get_by_role("button", name=nome).click(button="right")
    pagina.get_by_role("menuitem", name="Editar").click()
    modal = janela(pagina, "Editar fluxo")
    expect(modal).to_be_visible()
    return modal


def salvo(tmp_path, nome):
    return json.loads((tmp_path / "fluxos" / f"{nome}.json").read_text(encoding="utf-8"))


def arquivos(tmp_path):
    pasta = tmp_path / "fluxos"
    return sorted(a.name for a in pasta.iterdir()) if pasta.exists() else []


def ajustes_do_item(modal, i):
    """Abre os ajustes do item e devolve (velocidade, ciclos, até avançar)."""
    item = itens(modal).nth(i)
    if item.get_by_role("button", name="Ajustar").get_attribute("aria-expanded") != "true":
        item.get_by_role("button", name="Ajustar").click()
    return item.get_by_label("Velocidade"), item.get_by_label("Ciclos", exact=True), item.get_by_label("Até avançar")


def salvar(modal):
    modal.get_by_role("button", name="Salvar").click()


# ---- botão + e lista ----


def test_o_botao_mais_so_existe_em_fluxos_e_ocupa_o_lugar_do_gravar(abrir_parado):
    pagina = abrir_parado()
    mais, gravar = pagina.get_by_role("button", name="Novo fluxo"), pagina.get_by_role("button", name="Gravar", exact=True)
    expect(mais).to_be_hidden()
    expect(gravar).to_be_visible()
    lugar = gravar.bounding_box()
    aba(pagina, "Fluxos").click()
    expect(mais).to_be_visible()
    expect(gravar).to_be_hidden()
    assert mais.bounding_box() == lugar
    expect(pagina.get_by_role("button", name="Executar", exact=True)).to_be_visible()
    aba(pagina, "Gravações").click()
    expect(mais).to_be_hidden()
    assert gravar.bounding_box() == lugar


def test_fluxos_vazio_convida_a_criar_o_primeiro(abrir_parado):
    pagina = abrir_fluxos(abrir_parado)
    expect(pagina.get_by_text("Nenhum fluxo ainda")).to_be_visible()


def test_o_mais_abre_a_janela_com_nome_e_convite_quando_nao_ha_gravacoes(abrir_parado):
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    expect(modal.get_by_label("Nome")).to_be_focused()
    expect(modal.get_by_text("Nenhuma gravação salva ainda")).to_be_visible()
    expect(modal.get_by_text("Nenhuma gravação no fluxo")).to_be_visible()


def test_fluxo_sem_gravacoes_nao_e_salvo_e_a_janela_explica_acima_dos_botoes(abrir_parado, criar, tmp_path):
    criar("a")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    modal.get_by_label("Nome").fill("F")
    salvar(modal)
    erro = modal.get_by_role("alert")
    expect(erro).to_contain_text("ao menos uma gravação")
    assert erro.bounding_box()["y"] + erro.bounding_box()["height"] <= modal.get_by_role("button", name="Salvar").bounding_box()["y"]
    expect(modal).to_be_visible()
    assert arquivos(tmp_path) == []


def test_cria_um_fluxo_com_a_mesma_gravacao_mais_de_uma_vez(abrir_parado, criar, tmp_path):
    criar("a")
    criar("b")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    modal.get_by_label("Nome").fill("Abrir tudo")
    adicionar(modal, "a", "b", "a")
    assert ordem(modal) == ["a", "b", "a"]
    salvar(modal)
    expect(modal).to_be_hidden()
    assert salvo(tmp_path, "Abrir tudo") == {
        "repeticao": 1,
        "gravacoes": [{"nome": n, "velocidade": 1, "ciclos": 1} for n in ("a", "b", "a")],
    }
    expect(tile(pagina, "Abrir tudo").get_by_role("button", name="Abrir tudo 3 gravações")).to_be_visible()
    expect(pagina.get_by_text("Nenhum fluxo ainda")).to_be_hidden()


def test_cada_gravacao_entra_com_1x_e_1_ciclo_e_o_ajuste_fica_discreto_ate_mudar(abrir_parado, criar):
    criar("a")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    adicionar(modal, "a")
    item = itens(modal).first
    expect(item.locator(".resumo")).to_be_hidden()
    velocidade, ciclos, ate_avancar = ajustes_do_item(modal, 0)
    expect(velocidade).to_have_value("1")
    expect(ciclos).to_have_value("1")
    expect(ate_avancar).not_to_be_checked()
    velocidade.fill("2.5")
    ciclos.fill("3")
    expect(item.locator(".resumo")).to_contain_text("2,5×")
    expect(item.locator(".resumo")).to_contain_text("3 ciclos")


def test_ajustes_do_ponto_do_fluxo_sao_salvos_sem_mexer_no_arquivo_da_gravacao(abrir_parado, criar, tmp_path):
    criar("a")
    antes = (tmp_path / "gravacoes" / "a.json").read_text(encoding="utf-8")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    modal.get_by_label("Nome").fill("F")
    adicionar(modal, "a", "a", "a")
    velocidade, ciclos, _ = ajustes_do_item(modal, 0)
    velocidade.fill("2.5")
    ciclos.fill("3")
    _, ciclos, ate_avancar = ajustes_do_item(modal, 1)
    ate_avancar.check()
    expect(ciclos).to_be_disabled()
    expect(itens(modal).nth(1).locator(".resumo")).to_contain_text("até avançar")
    salvar(modal)
    expect(modal).to_be_hidden()
    assert [(g["velocidade"], g["ciclos"]) for g in salvo(tmp_path, "F")["gravacoes"]] == [(2.5, 3), (1, None), (1, 1)]
    assert (tmp_path / "gravacoes" / "a.json").read_text(encoding="utf-8") == antes


@pytest.mark.parametrize(("campo", "valor"), [("Velocidade", "9"), ("Velocidade", "0.1"), ("Velocidade", ""), ("Ciclos", "0"), ("Ciclos", "100"), ("Ciclos", "2.5"), ("Ciclos", "")])
def test_valor_fora_do_limite_e_recusado_na_janela_e_nada_e_salvo(abrir_parado, criar, tmp_path, campo, valor):
    criar("a")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    modal.get_by_label("Nome").fill("F")
    adicionar(modal, "a")
    velocidade, ciclos, _ = ajustes_do_item(modal, 0)
    {"Velocidade": velocidade, "Ciclos": ciclos}[campo].fill(valor)
    salvar(modal)
    expect(modal.get_by_role("alert")).to_contain_text("a velocidade vai de 0,2× a 4×")
    expect(modal).to_be_visible()
    assert arquivos(tmp_path) == []


def test_enter_num_campo_do_item_nunca_salva_e_valor_invalido_e_recusado(abrir_parado, criar, tmp_path):
    criar("a")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    modal.get_by_label("Nome").fill("F")
    adicionar(modal, "a")
    velocidade, ciclos, _ = ajustes_do_item(modal, 0)
    velocidade.fill("9")
    velocidade.press("Enter")
    expect(modal.get_by_role("alert")).to_be_visible()
    expect(modal).to_be_visible()
    velocidade.fill("2")
    velocidade.press("Enter")
    expect(modal).to_be_visible()
    expect(modal.get_by_role("alert")).to_be_hidden()
    ciclos.press("Enter")
    expect(modal).to_be_visible()
    assert arquivos(tmp_path) == []


def test_enter_no_nome_salva(abrir_parado, criar, tmp_path):
    criar("a")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    adicionar(modal, "a")
    modal.get_by_label("Nome").fill("F")
    modal.get_by_label("Nome").press("Enter")
    expect(modal).to_be_hidden()
    assert arquivos(tmp_path) == ["F.json"]


def test_tirar_um_item_anima_a_saida_e_os_outros_deslizam(abrir, criar, tmp_path):
    criar("a")
    criar("b")
    pagina = abrir()
    aba(pagina, "Fluxos").click()
    modal = novo_fluxo(pagina)
    adicionar(modal, "a", "b")
    pagina.wait_for_timeout(700)
    segundo = itens(modal).nth(1).bounding_box()["y"]
    itens(modal).first.get_by_role("button", name="Tirar a do fluxo").click()
    pagina.wait_for_timeout(60)
    assert itens(modal).count() == 2  # ainda saindo
    expect(itens(modal)).to_have_count(1)
    assert ordem(modal) == ["b"]
    pagina.wait_for_timeout(700)
    assert itens(modal).first.bounding_box()["y"] < segundo


def test_tirar_o_ultimo_item_volta_ao_convite(abrir_parado, criar):
    criar("a")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    adicionar(modal, "a")
    modal.get_by_role("button", name="Tirar a do fluxo").click()
    expect(itens(modal)).to_have_count(0)
    expect(modal.get_by_text("Nenhuma gravação no fluxo")).to_be_visible()


# ---- ordem ----


def alca(modal, i):
    return itens(modal).nth(i).get_by_role("button", name="Mover")


def test_ordem_pelo_teclado_com_anuncio_e_foco_mantido(abrir_parado, criar):
    for n in "abc":
        criar(n)
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    adicionar(modal, "a", "b", "c")
    alca(modal, 0).focus()
    pagina.keyboard.press("ArrowDown")
    assert ordem(modal) == ["b", "a", "c"]
    expect(alca(modal, 1)).to_be_focused()
    expect(modal.locator("#anuncio-fluxo")).to_have_text("a: posição 2 de 3")
    pagina.keyboard.press("ArrowDown")
    pagina.keyboard.press("ArrowDown")  # já é o último: fica
    assert ordem(modal) == ["b", "c", "a"]
    expect(alca(modal, 2)).to_be_focused()
    pagina.keyboard.press("ArrowUp")
    assert ordem(modal) == ["b", "a", "c"]
    expect(modal.locator("#anuncio-fluxo")).to_have_text("a: posição 2 de 3")
    expect(modal).to_be_visible()


def arrastar(pagina, de, ate_y, passos=12):
    caixa = de.bounding_box()
    x, y = caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2
    pagina.mouse.move(x, y)
    pagina.mouse.down()
    pagina.mouse.move(x, y + 4)  # abaixo de 10px ainda não é arraste
    pagina.mouse.move(x, ate_y, steps=passos)
    return x


def test_ordem_arrastando_a_alca_e_salva_na_nova_ordem(abrir_parado, criar, tmp_path):
    for n in "abc":
        criar(n)
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    modal.get_by_label("Nome").fill("F")
    adicionar(modal, "a", "b", "c")
    ultimo = itens(modal).nth(2).bounding_box()
    arrastar(pagina, alca(modal, 0), ultimo["y"] + ultimo["height"] - 4)
    expect(modal.locator(".lugar")).to_be_visible()
    assert modal.locator(".lugar").evaluate("e => getComputedStyle(e).borderTopStyle") == "dashed"
    pagina.mouse.up()
    assert ordem(modal) == ["b", "c", "a"]
    expect(modal.locator(".lugar")).to_be_hidden()
    salvar(modal)
    assert [g["nome"] for g in salvo(tmp_path, "F")["gravacoes"]] == ["b", "c", "a"]


def test_um_movimento_pequeno_nao_e_arraste(abrir_parado, criar):
    for n in "ab":
        criar(n)
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    adicionar(modal, "a", "b")
    caixa = alca(modal, 0).bounding_box()
    pagina.mouse.move(caixa["x"] + 5, caixa["y"] + 5)
    pagina.mouse.down()
    pagina.mouse.move(caixa["x"] + 5, caixa["y"] + 12)
    expect(modal.locator(".lugar")).to_be_hidden()
    pagina.mouse.up()
    assert ordem(modal) == ["a", "b"]


def test_esc_cancela_o_arraste_sem_fechar_a_janela(abrir_parado, criar):
    for n in "abc":
        criar(n)
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    adicionar(modal, "a", "b", "c")
    ultimo = itens(modal).nth(2).bounding_box()
    arrastar(pagina, alca(modal, 0), ultimo["y"] + ultimo["height"] - 4)
    assert ordem(modal) == ["b", "c", "a"]  # a ordem já mudou durante o arraste
    pagina.keyboard.press("Escape")
    assert ordem(modal) == ["a", "b", "c"]
    expect(modal).to_be_visible()
    expect(modal.locator(".lugar")).to_be_hidden()
    pagina.mouse.up()
    assert ordem(modal) == ["a", "b", "c"]
    pagina.keyboard.press("Escape")  # fora do arraste o Esc fecha, como nas outras janelas
    expect(modal).to_be_hidden()


def test_arrastar_perto_da_borda_rola_a_janela(abrir_parado, criar):
    criar("a")
    pagina = abrir_fluxos(abrir_parado, viewport={"width": 1000, "height": 600})
    modal = novo_fluxo(pagina)
    for _ in range(14):
        adicionar(modal, "a")
    corpo = modal.locator(".corpo")
    alca(modal, 0).scroll_into_view_if_needed()  # o seletor de ícone empurra a lista para baixo
    inicio = corpo.evaluate("e => e.scrollTop")
    caixa = corpo.bounding_box()
    arrastar(pagina, alca(modal, 0), caixa["y"] + caixa["height"] - 8)
    pagina.wait_for_timeout(600)
    assert corpo.evaluate("e => e.scrollTop") > inicio + 50
    pagina.keyboard.press("Escape")
    pagina.mouse.up()


# ---- editar, renomear, excluir ----


def test_botao_direito_no_tile_abre_o_menu_com_editar_e_excluir(abrir_parado, criar_fluxo):
    criar_fluxo("F")
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click(button="right")
    menu = pagina.get_by_role("menu")
    expect(menu.get_by_role("menuitem")).to_have_text(["editEditar fluxo", "deleteExcluir fluxo"])
    expect(menu.get_by_role("menuitem", name="Excluir")).to_have_class("acao destrutiva")


def test_editar_mostra_o_fluxo_e_salva_a_nova_ordem_mantendo_a_repeticao(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("a")
    criar("b")
    criar_fluxo("F", gravacoes=("a", "b"), repeticao=5)
    pagina = abrir_fluxos(abrir_parado)
    modal = abrir_edicao(pagina, "F")
    expect(modal.get_by_label("Nome")).to_have_value("F")
    assert ordem(modal) == ["a", "b"]
    alca(modal, 0).focus()
    pagina.keyboard.press("ArrowDown")
    adicionar(modal, "a")
    salvar(modal)
    expect(modal).to_be_hidden()
    assert salvo(tmp_path, "F") == {"repeticao": 5, "gravacoes": [{"nome": n, "velocidade": 1, "ciclos": 1} for n in "baa"]}
    expect(tile(pagina, "F").get_by_role("button", name="F 3 gravações")).to_be_visible()


def test_a_mesma_janela_renomeia_o_fluxo(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("a")
    criar_fluxo("Velho", gravacoes=("a",))
    criar_fluxo("Outro", gravacoes=("a",))
    pagina = abrir_fluxos(abrir_parado)
    modal = abrir_edicao(pagina, "Velho")
    modal.get_by_label("Nome").fill("Novo")
    salvar(modal)
    expect(modal).to_be_hidden()
    assert arquivos(tmp_path) == ["Novo.json", "Outro.json"]
    expect(tile(pagina, "Novo")).to_be_visible()
    expect(tile(pagina, "Velho")).to_have_count(0)


@pytest.mark.parametrize("como", ["fechar", "cancelar", "esc", "fora"])
def test_fechar_sem_salvar_nao_altera_nada(abrir_parado, criar, criar_fluxo, tmp_path, como):
    criar("a")
    criar_fluxo("F", gravacoes=("a",))
    antes = (tmp_path / "fluxos" / "F.json").read_text(encoding="utf-8")
    pagina = abrir_fluxos(abrir_parado)
    modal = abrir_edicao(pagina, "F")
    modal.get_by_label("Nome").fill("Outro nome")
    adicionar(modal, "a")
    if como == "fechar":
        modal.get_by_role("button", name="Fechar").click()
    elif como == "cancelar":
        modal.get_by_role("button", name="Cancelar").click()
    elif como == "esc":
        pagina.keyboard.press("Escape")
    else:
        pagina.mouse.click(5, 5)
    expect(modal).to_be_hidden()
    assert (tmp_path / "fluxos" / "F.json").read_text(encoding="utf-8") == antes
    assert arquivos(tmp_path) == ["F.json"]
    modal = abrir_edicao(pagina, "F")  # a janela reabre com o que está salvo
    expect(modal.get_by_label("Nome")).to_have_value("F")
    assert ordem(modal) == ["a"]


def test_clicar_dentro_da_janela_nao_a_fecha(abrir_parado, criar):
    criar("a")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    adicionar(modal, "a")
    itens(modal).first.locator(".nome-item").click()
    modal.locator(".corpo").click(position={"x": 3, "y": 3})
    expect(modal).to_be_visible()


def test_nome_repetido_e_recusado_mas_igual_ao_de_uma_gravacao_e_aceito(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("a")
    criar_fluxo("Outro", gravacoes=("a",))
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    adicionar(modal, "a")
    modal.get_by_label("Nome").fill("outro")
    salvar(modal)
    expect(modal.get_by_role("alert")).to_contain_text("Já existe um fluxo")
    expect(modal).to_be_visible()
    modal.get_by_label("Nome").fill("a")  # igual ao de uma gravação
    salvar(modal)
    expect(modal).to_be_hidden()
    assert arquivos(tmp_path) == ["Outro.json", "a.json"]
    expect(tile(pagina, "a")).to_be_visible()
    aba(pagina, "Gravações").click()
    expect(pagina.locator('#lista .gravacao[data-nome="a"]')).to_be_visible()


@pytest.mark.parametrize("nome", ["", "   ", "a/b", "fim."])
def test_nome_vazio_ou_invalido_e_recusado_com_explicacao(abrir_parado, criar, tmp_path, nome):
    criar("a")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    adicionar(modal, "a")
    modal.get_by_label("Nome").fill(nome)
    salvar(modal)
    expect(modal.get_by_role("alert")).not_to_be_empty()
    expect(modal).to_be_visible()
    assert arquivos(tmp_path) == []


def test_gravacao_que_nao_existe_mais_fica_visivel_no_fluxo(abrir_parado, criar, criar_fluxo):
    criar("a")
    criar_fluxo("F", gravacoes=("a", "sumiu"))
    pagina = abrir_fluxos(abrir_parado)
    modal = abrir_edicao(pagina, "F")
    expect(itens(modal).nth(1)).to_have_class(re.compile("ausente"))
    expect(itens(modal).nth(1)).to_contain_text("não existe mais")
    expect(itens(modal).nth(0)).not_to_have_class(re.compile("ausente"))
    expect(itens(modal).nth(0)).not_to_contain_text("não existe mais")


def test_excluir_pede_confirmacao_em_perigo_e_nao_apaga_as_gravacoes(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("a")
    criar_fluxo("F", gravacoes=("a",))
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click(button="right")
    pagina.get_by_role("menuitem", name="Excluir").click()
    modal = pagina.get_by_role("dialog", name="Excluir fluxo")
    expect(modal).to_have_class("perigo")
    expect(modal).to_contain_text("F")
    modal.get_by_role("button", name="Voltar").click()
    expect(modal).to_be_hidden()
    assert arquivos(tmp_path) == ["F.json"]
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click(button="right")
    pagina.get_by_role("menuitem", name="Excluir").click()
    modal.get_by_role("button", name="Excluir").click()
    expect(modal).to_be_hidden()
    expect(tile(pagina, "F")).to_have_count(0)
    assert arquivos(tmp_path) == []
    assert (tmp_path / "gravacoes" / "a.json").exists()
    expect(pagina.get_by_text("Nenhum fluxo ainda")).to_be_visible()


def test_excluir_gravacao_com_o_mesmo_nome_do_fluxo_continua_certo(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("X")
    criar_fluxo("X", gravacoes=("X",))
    pagina = abrir_parado()
    expect(pagina.locator('#lista .gravacao[data-nome="X"]')).to_be_visible()
    pagina.locator('#lista .gravacao[data-nome="X"]').get_by_role("button", name="X 1:12").click()
    pagina.locator('#lista .gravacao[data-nome="X"]').hover()
    pagina.locator('#lista .gravacao[data-nome="X"]').get_by_role("button", name="Ações").click()
    expect(pagina.get_by_role("menu").get_by_role("menuitem", name="Editar gravação")).to_be_visible()
    pagina.get_by_role("menuitem", name="Excluir").click()
    pagina.get_by_role("dialog", name="Excluir gravação").get_by_role("button", name="Excluir").click()
    expect(pagina.locator('#lista .gravacao[data-nome="X"]')).to_have_count(0)
    assert (tmp_path / "fluxos" / "X.json").exists()
    assert not (tmp_path / "gravacoes" / "X.json").exists()
    aba(pagina, "Fluxos").click()
    expect(tile(pagina, "X")).to_be_visible()


def test_fluxos_continuam_la_ao_reabrir_e_o_danificado_avisa_sem_travar_os_outros(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("a")
    criar_fluxo("Bom", gravacoes=("a",))
    (tmp_path / "fluxos" / "Ruim.json").write_text("{", encoding="utf-8")
    pagina = abrir_fluxos(abrir_parado)
    expect(tile(pagina, "Bom")).to_be_visible()
    expect(pagina.locator("#aviso")).to_contain_text("Ruim")
    expect(tile(pagina, "Ruim")).to_have_count(0)
    modal = abrir_edicao(pagina, "Bom")
    assert ordem(modal) == ["a"]


def test_detalhe_do_tile_aparece_so_no_hover(abrir_parado, criar_fluxo):
    criar_fluxo("F", gravacoes=("a", "b", "c"))
    pagina = abrir_fluxos(abrir_parado)
    detalhes = tile(pagina, "F").locator(".detalhes")
    expect(detalhes).to_have_text("3 gravações")
    expect(detalhes).to_have_css("opacity", "0")
    tile(pagina, "F").get_by_role("button", name="F 3 gravações").hover()
    expect(detalhes).to_have_css("opacity", "1")


# ---- cabe e rola por dentro ----


@pytest.mark.parametrize("viewport", [{"width": 320, "height": 600}, {"width": 1000, "height": 600}])
@pytest.mark.parametrize("quantas", [1, 50])
def test_a_janela_cabe_rola_por_dentro_e_os_botoes_ficam_alcancaveis(abrir_parado, criar, viewport, quantas):
    for n in range(quantas):
        criar(f"g{n:02}")
    pagina = abrir_fluxos(abrir_parado, viewport=viewport)
    modal = novo_fluxo(pagina)
    for _ in range(12):
        adicionar(modal, "g00")
    caixa = modal.bounding_box()
    assert caixa["x"] >= 0 and caixa["y"] >= 0
    assert caixa["x"] + caixa["width"] <= viewport["width"] and caixa["y"] + caixa["height"] <= viewport["height"]
    corpo = modal.locator(".corpo")
    assert corpo.evaluate("e => e.scrollHeight > e.clientHeight")
    for nome in ("Cancelar", "Salvar", "Fechar"):
        botao = modal.get_by_role("button", name=nome).bounding_box()
        assert 0 <= botao["y"] and botao["y"] + botao["height"] <= viewport["height"]
    assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert modal.evaluate("e => e.scrollWidth <= e.clientWidth")
    corpo.evaluate("e => e.scrollTop = e.scrollHeight")
    modal.get_by_role("button", name="Salvar").click()  # ainda alcançável com o fim da lista rolado
    expect(modal.get_by_role("alert")).to_be_visible()  # sem nome: o motivo aparece, acima dos botões


def test_a_janela_fecha_animada(abrir, criar):
    criar("a")
    pagina = abrir()
    aba(pagina, "Fluxos").click()
    modal = novo_fluxo(pagina)
    modal.get_by_role("button", name="Cancelar").click()
    pagina.wait_for_function("e => 0 < getComputedStyle(e).opacity && getComputedStyle(e).opacity < 1", arg=modal.element_handle())
    expect(modal).to_be_hidden()


def test_reduced_motion_desliga_as_animacoes_da_janela(abrir_parado, criar):
    criar("a")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    adicionar(modal, "a")
    modal.get_by_role("button", name="Tirar a do fluxo").click()
    expect(itens(modal)).to_have_count(0)
    assert pagina.evaluate("document.getAnimations().filter((a) => a.effect.target.closest('.item-fluxo')).length") == 0


def test_item_tirado_nao_e_salvo_mesmo_durante_a_animacao_de_saida(abrir, criar, criar_fluxo, tmp_path):
    criar("a")
    criar_fluxo("f", gravacoes=("a", "b"))
    pagina = abrir()
    pagina.get_by_role("tab", name="Fluxos").click()
    pagina.locator("#lista-fluxos .selecionar").click(button="right")
    pagina.get_by_role("menuitem", name="Editar").click()
    expect(pagina.locator(".item-fluxo")).to_have_count(2)
    pagina.evaluate(
        "() => { document.querySelectorAll('.item-fluxo .tirar')[1].click(); document.querySelector('#fluxo form').requestSubmit(); }"
    )
    expect(pagina.locator("#fluxo")).to_be_hidden()
    salvo = json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))
    assert [g["nome"] for g in salvo["gravacoes"]] == ["a"]


# ---- selecionar e executar ----

ROLA = {"tempo": 0.1, "tipo": "rolagem", "dx": 0, "dy": -120, "x": 1, "y": 2}


def popup(pagina, tipo="fluxo"):
    pagina.get_by_role("button", name="Executar", exact=True).click()
    return pagina.get_by_role("dialog", name=f"Executar {tipo}")


def esperar_envios(pagina, dispositivo, quantidade):
    prazo = time.monotonic() + 3
    while len(dispositivo.enviadas) < quantidade:
        assert time.monotonic() < prazo, "a execução não chegou lá"
        pagina.wait_for_timeout(10)  # time.sleep pararia a ponte que leva o pedido da página ao App


def test_clicar_no_tile_seleciona_com_o_selo_e_nao_abre_o_menu(abrir_parado, criar_fluxo, app):
    criar_fluxo("F")
    pagina = abrir_fluxos(abrir_parado)
    marca = tile(pagina, "F").get_by_role("button", name="F 1 gravação")
    marca.click()
    expect(marca).to_have_attribute("aria-pressed", "true")
    expect(pagina.get_by_role("menu")).to_be_hidden()
    assert app.listar_fluxos()["selecionado"] == "F"
    expect(tile(pagina, "F").locator(".selo")).to_have_css("opacity", "1")


def test_a_selecao_e_uma_so_entre_as_duas_abas(abrir_parado, criar, criar_fluxo, app):
    criar("g")
    criar_fluxo("F")
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click()
    aba(pagina, "Gravações").click()
    gravacao = pagina.get_by_role("button", name="g 1:12")
    expect(gravacao).to_have_attribute("aria-pressed", "false")
    gravacao.click()
    expect(gravacao).to_have_attribute("aria-pressed", "true")
    aba(pagina, "Fluxos").click()
    expect(tile(pagina, "F").get_by_role("button", name="F 1 gravação")).to_have_attribute("aria-pressed", "false")
    assert app.listar_fluxos()["selecionado"] is None


def test_gravar_e_salvar_uma_gravacao_nova_tira_a_marca_do_fluxo(abrir_parado, criar_fluxo, dispositivo):
    criar_fluxo("F")
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click()
    dispositivo.atalho_de_gravar()
    dispositivo.tecla(65, True)
    dispositivo.tecla(65, False)
    dispositivo.atalho_de_gravar()
    modal = pagina.get_by_role("dialog", name="Nova gravação")
    modal.get_by_label("Nome").fill("nova")
    modal.get_by_role("button", name="Salvar").click()
    expect(pagina.get_by_role("button", name="nova 0:")).to_have_attribute("aria-pressed", "true")
    aba(pagina, "Fluxos").click()
    expect(tile(pagina, "F").get_by_role("button", name="F 1 gravação")).to_have_attribute("aria-pressed", "false")


def test_o_menu_do_tile_de_um_fluxo_nao_seleciona(abrir_parado, criar_fluxo, app):
    criar_fluxo("F")
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click(button="right")
    expect(pagina.get_by_role("menuitem", name="Editar")).to_be_visible()
    assert app.listar_fluxos()["selecionado"] is None


def test_popup_do_fluxo_mostra_so_a_repeticao_e_o_nome_no_titulo(abrir_parado, criar, criar_fluxo):
    criar("a")
    criar_fluxo("Meu fluxo", gravacoes=("a",))
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "Meu fluxo").get_by_role("button", name="Meu fluxo 1 gravação").click()
    modal = popup(pagina)
    expect(modal).to_be_visible()
    expect(modal.locator("h2")).to_have_text("Executar fluxo Meu fluxo")
    expect(modal.get_by_label("Velocidade")).to_be_hidden()
    expect(modal.get_by_role("radio", name="Quantidade")).to_be_checked()
    expect(modal.get_by_label("Quantidade de repetições")).to_have_value("1")


def test_escolher_a_repeticao_salva_no_fluxo_e_executa(abrir_parado, criar, criar_fluxo, app, dispositivo, tmp_path):
    criar("a", duracao=0.2, etapas=[ROLA])
    criar_fluxo("F", gravacoes=("a",))
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click()
    modal = popup(pagina)
    modal.get_by_label("Quantidade de repetições").fill("3")
    modal.get_by_role("button", name="Começar").click()
    expect(modal).to_be_hidden()
    esperar_envios(pagina, dispositivo, 3)
    app.fechar()
    assert salvo(tmp_path, "F")["repeticao"] == 3
    modal = popup(pagina)
    modal.get_by_role("radio", name="Até parar").check()
    modal.get_by_role("button", name="Começar").click()
    expect(modal).to_be_hidden()
    esperar_envios(pagina, dispositivo, 4)
    app.executar()
    app.fechar()
    assert salvo(tmp_path, "F")["repeticao"] is None


@pytest.mark.parametrize("valor", ["0", "100", "2.5", ""])
def test_repeticao_invalida_e_recusada_no_popup_do_fluxo(abrir_parado, criar, criar_fluxo, dispositivo, tmp_path, valor):
    criar("a")
    criar_fluxo("F", gravacoes=("a",))
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click()
    modal = popup(pagina)
    modal.get_by_label("Quantidade de repetições").fill(valor)
    modal.get_by_role("button", name="Começar").click()
    expect(modal.get_by_role("alert")).to_be_visible()
    assert salvo(tmp_path, "F")["repeticao"] == 1
    assert dispositivo.enviadas == []


def test_restaurar_no_popup_do_fluxo_volta_para_1_vez_sem_salvar(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("a")
    criar_fluxo("F", gravacoes=("a",), repeticao=None)
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click()
    modal = popup(pagina)
    expect(modal.get_by_role("radio", name="Até parar")).to_be_checked()
    modal.get_by_role("button", name="Restaurar").click()
    expect(modal.get_by_role("radio", name="Quantidade")).to_be_checked()
    expect(modal.get_by_label("Quantidade de repetições")).to_have_value("1")
    assert salvo(tmp_path, "F")["repeticao"] is None


def test_popup_da_gravacao_continua_com_velocidade_e_mostra_o_nome(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    pagina.get_by_role("button", name="g 1:12").click()
    modal = popup(pagina, "gravação")
    expect(modal.locator("h2")).to_have_text("Executar gravação g")
    expect(modal.get_by_label("Velocidade")).to_be_visible()
    expect(modal.get_by_label("Quantidade de ciclos")).to_be_attached()


def test_voltar_de_fluxo_para_gravacao_traz_a_velocidade_de_volta(abrir_parado, criar, criar_fluxo):
    criar("g")
    criar_fluxo("F", gravacoes=("g",))
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click()
    popup(pagina).get_by_role("button", name="Cancelar").click()
    aba(pagina, "Gravações").click()
    pagina.get_by_role("button", name="g 1:12").click()
    expect(popup(pagina, "gravação").get_by_label("Velocidade")).to_be_visible()


@pytest.mark.parametrize("largura", [320, 1000])
def test_titulo_longo_do_popup_cabe_sem_estourar(abrir_parado, criar, criar_fluxo, largura):
    nome = "Um nome de fluxo muito comprido " * 3 + "x" * 40
    criar("a")
    criar_fluxo(nome, gravacoes=("a",))
    pagina = abrir_fluxos(abrir_parado, viewport={"width": largura, "height": 700})
    tile(pagina, nome).get_by_role("button", name=nome).click()
    modal = popup(pagina)
    expect(modal).to_be_visible()
    caixa, titulo = modal.bounding_box(), modal.locator("h2").bounding_box()
    assert 0 <= caixa["x"] and caixa["x"] + caixa["width"] <= largura
    assert titulo["x"] + titulo["width"] <= caixa["x"] + caixa["width"]
    assert modal.evaluate("m => m.scrollWidth <= m.clientWidth")
    assert modal.locator("header .fechar").bounding_box()["x"] + 36 <= caixa["x"] + caixa["width"]


def test_o_atalho_executa_o_fluxo_selecionado_sem_popup_com_a_outra_aba_aberta(
    abrir_parado, criar, criar_fluxo, dispositivo
):
    criar("a", duracao=0.2, etapas=[ROLA])
    criar_fluxo("F", gravacoes=("a",), repeticao=2)
    pagina = abrir_parado()  # fica na aba Gravações
    aba(pagina, "Fluxos").click()
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click()
    aba(pagina, "Gravações").click()
    dispositivo.ao_atalho("executar")
    esperar_envios(pagina, dispositivo, 2)
    expect(pagina.locator("dialog[open]")).to_have_count(0)


def test_fluxo_sem_gravacoes_avisa_e_nao_abre_o_popup(abrir_parado, criar_fluxo, dispositivo):
    criar_fluxo("F", gravacoes=())
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 0 gravações").click()
    modal = popup(pagina)
    expect(pagina.get_by_role("status")).to_contain_text("não tem gravações")
    expect(modal).to_be_hidden()
    assert dispositivo.enviadas == []


def test_problema_em_uma_gravacao_do_fluxo_e_dito_no_aviso_depois_de_comecar(abrir_parado, criar, criar_fluxo, dispositivo):
    criar("a")
    criar_fluxo("F", gravacoes=("a", "sumida"))
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 2 gravações").click()
    popup(pagina).get_by_role("button", name="Começar").click()
    expect(pagina.get_by_role("status")).to_contain_text("sumida")
    assert dispositivo.enviadas == []


def test_aviso_de_nada_selecionado_fala_de_gravacao_ou_fluxo_e_o_botao_tambem(abrir_parado, criar_fluxo):
    criar_fluxo("F")
    pagina = abrir_fluxos(abrir_parado)
    expect(pagina.locator("#executar .rotulo")).to_contain_text("fluxo")
    popup(pagina)
    expect(pagina.get_by_role("status")).to_contain_text("gravação ou um fluxo")


# ---- gravações usadas em fluxos ----


def abrir_excluir_gravacao(pagina, nome):
    aba(pagina, "Gravações").click()
    pagina.get_by_role("button", name=f"{nome} 1:12").click(button="right")
    pagina.get_by_role("menuitem", name="Excluir").click()
    modal = pagina.get_by_role("dialog", name="Excluir gravação")
    expect(modal).to_be_visible()
    return modal


def test_excluir_gravacao_lista_os_fluxos_que_a_usam(abrir_parado, criar, criar_fluxo):
    criar("a")
    criar("b")
    criar_fluxo("Um", gravacoes=("a",))
    criar_fluxo("Dois", gravacoes=("a", "a", "b"))
    criar_fluxo("Outro", gravacoes=("b",))
    modal = abrir_excluir_gravacao(abrir_fluxos(abrir_parado), "a")
    expect(modal.locator(".nota-excluir")).to_be_visible()
    expect(modal.locator(".nota-excluir")).to_contain_text("Dois")
    expect(modal.locator(".nota-excluir")).to_contain_text("Um")
    expect(modal.locator(".nota-excluir")).not_to_contain_text("Outro")


def test_excluir_gravacao_sem_fluxos_fica_como_na_v1(abrir_parado, criar, criar_fluxo):
    criar("a")
    criar("b")
    criar_fluxo("F", gravacoes=("b",))
    modal = abrir_excluir_gravacao(abrir_fluxos(abrir_parado), "a")
    expect(modal.locator(".nota-excluir")).to_be_hidden()
    pagina = modal.page
    modal.get_by_role("button", name="Excluir").click()
    expect(modal).to_be_hidden()
    aba(pagina, "Fluxos").click()
    expect(tile(pagina, "F")).to_contain_text("1 gravação")


def test_excluir_gravacao_cancelado_nao_mexe_nos_fluxos(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("a")
    criar_fluxo("F", gravacoes=("a",))
    modal = abrir_excluir_gravacao(abrir_fluxos(abrir_parado), "a")
    modal.get_by_role("button", name="Voltar").click()
    expect(modal).to_be_hidden()
    assert (tmp_path / "gravacoes" / "a.json").exists()
    assert [g["nome"] for g in salvo(tmp_path, "F")["gravacoes"]] == ["a"]


def test_excluir_gravacao_atualiza_a_aba_fluxos_e_a_janela_de_edicao(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("a")
    criar("b")
    criar_fluxo("F", gravacoes=("a", "b"))
    pagina = abrir_fluxos(abrir_parado)
    modal = abrir_excluir_gravacao(pagina, "a")
    modal.get_by_role("button", name="Excluir").click()
    expect(modal).to_be_hidden()
    assert [g["nome"] for g in salvo(tmp_path, "F")["gravacoes"]] == ["b"]
    aba(pagina, "Fluxos").click()
    expect(tile(pagina, "F")).to_contain_text("1 gravação")
    assert ordem(abrir_edicao(pagina, "F")) == ["b"]


def test_renomear_gravacao_atualiza_a_janela_de_edicao_do_fluxo(abrir_parado, criar, criar_fluxo):
    criar("a")
    criar_fluxo("F", gravacoes=("a",))
    pagina = abrir_fluxos(abrir_parado)
    aba(pagina, "Gravações").click()
    pagina.get_by_role("button", name="a 1:12").click(button="right")
    pagina.get_by_role("menuitem", name="Editar gravação").click()
    renomear = pagina.get_by_role("dialog", name="Editar gravação")
    renomear.get_by_label("Nome").fill("nova")
    renomear.get_by_role("button", name="Salvar").click()
    expect(renomear).to_be_hidden()
    aba(pagina, "Fluxos").click()
    modal = abrir_edicao(pagina, "F")
    assert ordem(modal) == ["nova"]
    expect(itens(modal).first).not_to_have_class(re.compile("ausente"))


def test_lista_de_fluxos_do_excluir_nao_estoura_o_modal(abrir_parado, criar, criar_fluxo):
    criar("a")
    for i in range(60):
        criar_fluxo(f"Fluxo com um nome bem comprido numero {i} " + "x" * 40, gravacoes=("a",))
    modal = abrir_excluir_gravacao(abrir_fluxos(abrir_parado), "a")
    caixa, tela = modal.bounding_box(), modal.page.viewport_size
    assert caixa["y"] >= 0 and caixa["y"] + caixa["height"] <= tela["height"]
    assert caixa["x"] >= 0 and caixa["x"] + caixa["width"] <= tela["width"]
    expect(modal.get_by_role("button", name="Excluir")).to_be_in_viewport()


def test_setas_no_menu_do_fluxo_chegam_a_excluir(abrir_parado, criar_fluxo):
    criar_fluxo("f")
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "f").click(button="right")
    expect(pagina.get_by_role("menuitem", name="Editar")).to_be_focused()
    pagina.keyboard.press("ArrowDown")
    expect(pagina.get_by_role("menuitem", name="Excluir")).to_be_focused()


def test_gravacao_feita_com_a_janela_aberta_aparece_nela_e_a_aba_continua_em_fluxos(abrir_parado, criar, dispositivo):
    criar("a")
    pagina = abrir_fluxos(abrir_parado)
    modal = novo_fluxo(pagina)
    adicionar(modal, "a")
    dispositivo.atalho_de_gravar()
    dispositivo.tecla(65, True)
    dispositivo.tecla(65, False)
    dispositivo.atalho_de_gravar()
    nomear = janela(pagina, "Nova gravação")
    nomear.get_by_label("Nome").fill("nova")
    salvar(nomear)
    expect(nomear).to_be_hidden()
    adicionar(modal, "nova")
    assert ordem(modal) == ["a", "nova"]
    modal.get_by_label("Nome").fill("f")
    salvar(modal)
    expect(tile(pagina, "f")).to_be_visible()


def test_gravacao_e_fluxo_danificados_aparecem_no_mesmo_aviso(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("ruim", etapas=None)
    criar_fluxo("bom")
    (tmp_path / "fluxos" / "torto.json").write_text("{", encoding="utf-8")
    pagina = abrir_parado()
    expect(pagina.get_by_role("status").filter(has_text="ruim")).to_contain_text("torto")


def test_cancelar_o_arraste_nao_traz_de_volta_um_item_tirado(abrir, criar, criar_fluxo):
    criar_fluxo("f", gravacoes=("a", "b", "c"))
    pagina = abrir()
    aba(pagina, "Fluxos").click()
    modal = abrir_edicao(pagina, "f")
    pagina.wait_for_timeout(700)
    caixa = itens(modal).nth(1).locator(".alca").bounding_box()
    x, y = caixa["x"] + 10, caixa["y"] + 10
    pagina.mouse.move(x, y)
    pagina.evaluate("() => document.querySelector('.item-fluxo .tirar').click()")
    pagina.mouse.down()
    pagina.mouse.move(x, y + 20)
    expect(itens(modal)).to_have_count(2)
    pagina.keyboard.press("Escape")
    pagina.wait_for_timeout(100)
    assert ordem(modal) == ["b", "c"]
    pagina.mouse.up()


def test_opcao_nao_treme_com_o_mouse_na_borda_de_baixo(abrir_parado, criar):
    criar("a")
    pagina = abrir_fluxos(abrir_parado)
    opcao = novo_fluxo(pagina).get_by_role("button", name="Adicionar a", exact=True)
    caixa = opcao.bounding_box()
    pagina.mouse.move(caixa["x"] + 30, caixa["y"] + caixa["height"] - 1)
    posicoes = opcao.evaluate(
        """async (e) => {
            const vistas = new Set();
            for (let i = 0; i < 20; i++) { await new Promise(requestAnimationFrame); vistas.add(e.getBoundingClientRect().y); }
            return vistas.size;
        }"""
    )
    assert posicoes == 1
