import json
import time

import pytest
from playwright.sync_api import expect
from conftest import fila_de_gravacoes


def aba(pagina, nome):
    return pagina.get_by_role("tab", name=nome)


def abrir_fluxos(abrir_parado, **opcoes):
    pagina = abrir_parado(**opcoes)
    aba(pagina, "Fluxos").click()
    return pagina


def ate(pagina, condicao):
    """Espera o pedido da página chegar ao App (sem parar a ponte, que o leva)."""
    prazo = time.monotonic() + 3
    while not condicao():
        assert time.monotonic() < prazo, "o App não recebeu o pedido"
        pagina.wait_for_timeout(10)


def tile(pagina, nome):
    return pagina.locator(f'#lista-fluxos .gravacao[data-nome="{nome}"]')


def salvo(tmp_path, nome):
    return fila_de_gravacoes(json.loads((tmp_path / "fluxos" / f"{nome}.json").read_text(encoding="utf-8")))


def arquivos(tmp_path):
    pasta = tmp_path / "fluxos"
    return sorted(a.name for a in pasta.iterdir()) if pasta.exists() else []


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


# ---- ordem ----


# ---- editar, renomear, excluir ----


def test_botao_direito_no_tile_abre_o_menu_com_editar_e_excluir(abrir_parado, criar_fluxo):
    criar_fluxo("F")
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click(button="right")
    menu = pagina.get_by_role("menu")
    expect(menu.get_by_role("menuitem")).to_have_text(["editEditar fluxo", "deleteExcluir fluxo"])
    expect(menu.get_by_role("menuitem", name="Excluir")).to_have_class("acao destrutiva")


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


def test_fluxos_continuam_la_ao_reabrir_e_o_danificado_avisa_sem_travar_os_outros(abrir_parado, criar, criar_fluxo, tmp_path, app):
    criar("a")
    criar_fluxo("Bom", gravacoes=("a",))
    (tmp_path / "fluxos" / "Ruim.json").write_text("{", encoding="utf-8")
    pagina = abrir_fluxos(abrir_parado)
    expect(tile(pagina, "Bom")).to_be_visible()
    expect(pagina.locator("#aviso")).to_contain_text("Ruim")
    expect(tile(pagina, "Ruim")).to_have_count(0)
    assert [f["nome"] for f in app.listar_fluxos()["fluxos"]] == ["Bom"]


# ---- o editor abre numa janela própria (o popup deixou de existir) ----


def test_o_mais_pede_o_editor_vazio_e_nenhuma_janela_do_fluxo_abre_na_pagina(abrir_parado, criar, editor, app):
    pagina = abrir_fluxos(abrir_parado)
    pagina.get_by_role("button", name="Novo fluxo").click()
    ate(pagina, lambda: editor.pedidos == ["abrir"])
    assert app.dados_do_editor()["original"] is None
    expect(pagina.get_by_role("dialog")).to_have_count(0)


def test_o_editar_da_gota_abre_o_editor_com_o_fluxo(abrir_parado, criar, criar_fluxo, editor, app):
    criar("a")
    criar_fluxo("F", gravacoes=("a",))
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F").click(button="right")
    pagina.get_by_role("menuitem", name="Editar").click()
    ate(pagina, lambda: editor.pedidos == ["abrir"])
    assert app.dados_do_editor()["original"] == "F"
    expect(pagina.get_by_role("dialog")).to_have_count(0)


def test_pedir_outro_editor_traz_o_aberto_para_a_frente(abrir_parado, criar_fluxo, editor):
    criar_fluxo("F")
    criar_fluxo("G")
    pagina = abrir_fluxos(abrir_parado)
    pagina.get_by_role("button", name="Novo fluxo").click()
    tile(pagina, "G").get_by_role("button", name="G").click(button="right")
    pagina.get_by_role("menuitem", name="Editar").click()
    ate(pagina, lambda: editor.pedidos == ["abrir", "trazer"])


def test_com_o_editor_aberto_a_janela_principal_recusa_executar_e_excluir_o_fluxo_em_edicao(abrir_parado, criar, criar_fluxo, dispositivo, app):
    criar("a")
    criar_fluxo("F", gravacoes=("a",))
    criar_fluxo("G", gravacoes=("a",))
    app.abrir_editor("F")
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F").click()
    pagina.get_by_role("button", name="Executar", exact=True).click()
    expect(pagina.locator("#aviso")).to_contain_text("Feche o editor antes de executar")
    assert dispositivo.enviadas == []
    tile(pagina, "F").get_by_role("button", name="F").click(button="right")
    pagina.get_by_role("menuitem", name="Excluir").click()
    modal = pagina.get_by_role("dialog", name="Excluir fluxo")
    modal.get_by_role("button", name="Excluir").click()
    expect(modal.get_by_role("alert")).to_contain_text("Feche o editor antes de excluir")
    expect(tile(pagina, "F")).to_be_visible()
    modal.get_by_role("button", name="Voltar").click()
    tile(pagina, "G").get_by_role("button", name="G").click(button="right")  # outro fluxo continua livre
    pagina.get_by_role("menuitem", name="Excluir").click()
    modal.get_by_role("button", name="Excluir").click()
    expect(tile(pagina, "G")).to_have_count(0)


def test_detalhe_do_tile_aparece_so_no_hover(abrir_parado, criar_fluxo):
    criar_fluxo("F", gravacoes=("a", "b", "c"))
    pagina = abrir_fluxos(abrir_parado)
    detalhes = tile(pagina, "F").locator(".detalhes")
    expect(detalhes).to_have_text("3 gravações")
    expect(detalhes).to_have_css("opacity", "0")
    tile(pagina, "F").get_by_role("button", name="F 3 gravações").hover()
    expect(detalhes).to_have_css("opacity", "1")


# ---- cabe e rola por dentro ----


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


def test_excluir_fluxo_lista_os_fluxos_que_o_usam(abrir_parado, criar_fluxo, tmp_path):
    criar_fluxo("B")
    criar_fluxo("Um", gravacoes=())
    (tmp_path / "fluxos" / "Um.json").write_text(json.dumps({"versao": 2, "repeticao": 1, "blocos": [{"tipo": "fluxo", "nome": "B"}]}), encoding="utf-8")
    criar_fluxo("Outro")
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "B").get_by_role("button", name="B 1 gravação").click(button="right")
    pagina.get_by_role("menuitem", name="Excluir").click()
    nota = pagina.get_by_role("dialog", name="Excluir fluxo").locator(".nota-excluir")
    expect(nota).to_contain_text("Um")
    expect(nota).not_to_contain_text("Outro")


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


def test_excluir_gravacao_atualiza_a_aba_fluxos(abrir_parado, criar, criar_fluxo, tmp_path):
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


def test_gravacao_e_fluxo_danificados_aparecem_no_mesmo_aviso(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("ruim", etapas=None)
    criar_fluxo("bom")
    (tmp_path / "fluxos" / "torto.json").write_text("{", encoding="utf-8")
    pagina = abrir_parado()
    expect(pagina.get_by_role("status").filter(has_text="ruim")).to_contain_text("torto")




# ---- pausa entre blocos ----


def test_o_campo_da_pausa_mostra_e_salva_o_tempo(abrir_parado, app):
    assert app.salvar_pausa(1) is None
    pagina = abrir_fluxos(abrir_parado)
    campo = pagina.get_by_label("Pausa entre blocos, em segundos")
    expect(campo).to_have_value("1")
    campo.fill("2.5")
    campo.press("Enter")
    ate(pagina, lambda: app.pausa() == 2.5)


def test_se_o_app_recusa_a_pausa_o_campo_volta_e_avisa(abrir_parado, app):
    pagina = abrir_fluxos(abrir_parado)
    campo = pagina.get_by_label("Pausa entre blocos, em segundos")
    expect(campo).to_have_value("0")
    campo.fill("90")
    campo.press("Enter")
    expect(pagina.locator("#aviso")).to_contain_text("A pausa vai de 0 a 60 segundos.")
    expect(campo).to_have_value("0")
