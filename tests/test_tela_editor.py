"""A janela do editor de fluxos, vista como o usuário a vê: a página do editor sobre o App real."""

import json
import time

import pytest
from playwright.sync_api import expect


def pronto(pagina, nome=None):
    """Espera a página do editor receber o fluxo do App (um editor novo só termina de abrir com o nome em foco)."""
    campo = pagina.get_by_label("Nome do fluxo")
    if nome is None:
        expect(campo).to_be_focused()
    else:
        expect(campo).to_have_value(nome)
    return pagina


def cartoes(pagina):
    return pagina.locator("#fila .bloco")


def titulos(pagina):
    return pagina.locator("#fila .titulo-bloco").all_inner_texts()


def adicionar(pagina, *nomes):
    for nome in nomes:
        pagina.get_by_role("button", name="Adicionar bloco").click()
        pagina.get_by_role("menuitem", name="Gravações").click()
        pagina.get_by_role("button", name=f"Adicionar {nome}", exact=True).click()
        expect(pagina.locator("#torre")).to_be_hidden()


def cartao(pagina, nome):
    return pagina.locator("#fila .bloco", has=pagina.locator(".titulo-bloco", has_text=nome)).first


def menu_do_editor(pagina, acao):
    pagina.get_by_role("button", name="Mais ações").click()
    pagina.get_by_role("menuitem", name=acao).click()


def pedir_fechar(pagina):
    """O que o __main__ faz no ×: não espera a resposta (a pergunta só termina quando o usuário responde)."""
    pagina.evaluate("() => { pedirFechar(); }")


def pedidos(pagina, editor, esperado):
    """O que o App recebeu da página: o pedido chega um instante depois do clique."""
    prazo = time.monotonic() + 3
    while editor.pedidos != esperado and time.monotonic() < prazo:
        pagina.wait_for_timeout(10)
    assert editor.pedidos == esperado


def fluxo_salvo(tmp_path, nome):
    return json.loads((tmp_path / "fluxos" / f"{nome}.json").read_text(encoding="utf-8"))


def aviso(pagina):
    return pagina.locator("#aviso")


def gravacoes(criar, *nomes):
    for nome in nomes:
        criar(nome)


# ---- abrir ----


def test_o_editor_novo_abre_vazio_e_convida_a_adicionar_o_primeiro_bloco(abrir_editor, criar):
    criar("a")
    pagina = pronto(abrir_editor())
    expect(pagina.get_by_text("Nenhum bloco ainda")).to_be_visible()
    expect(cartoes(pagina)).to_have_count(0)
    expect(pagina.get_by_label("Nome do fluxo")).to_have_value("")
    expect(pagina.locator("#trocar-icone .icone")).to_have_text("account_tree")


def test_o_editor_abre_o_fluxo_escolhido_com_o_nome_o_icone_e_os_blocos_em_fila(abrir_editor, criar, criar_fluxo, app):
    gravacoes(criar, "a", "b")
    criar_fluxo("Rotina", ["a", "b", "a"])
    app.salvar_fluxo("Rotina", app.listar_fluxos()["fluxos"][0]["blocos"], "Rotina", "mail")
    pagina = pronto(abrir_editor("Rotina"), "Rotina")
    expect(pagina.locator("#trocar-icone .icone")).to_have_text("mail")
    expect(cartoes(pagina)).to_have_count(3)
    assert titulos(pagina) == ["a", "b", "a"]
    expect(pagina.locator("#fila .ligacao")).to_have_count(2)  # uma seta entre cada par
    expect(pagina.get_by_text("Nenhum bloco ainda")).to_be_hidden()


def test_gravacao_que_nao_existe_mais_aparece_marcada_no_cartao(abrir_editor, criar, criar_fluxo):
    criar("a")
    criar_fluxo("f", ["a", "sumiu"])
    pagina = pronto(abrir_editor("f"), "f")
    expect(cartao(pagina, "sumiu").get_by_text("Essa gravação não existe mais")).to_be_visible()
    expect(cartao(pagina, "a").get_by_text("Essa gravação não existe mais")).to_be_hidden()


# ---- a torre do "+" ----


def test_o_mais_abre_a_torre_com_a_decisao_e_as_cinco_categorias_todas_ativas(abrir_editor, criar):
    criar("a")
    pagina = pronto(abrir_editor())
    pagina.get_by_role("button", name="Adicionar bloco").click()
    torre = pagina.get_by_role("menu", name="Tipos de bloco")
    expect(torre).to_be_visible()
    assert [t.strip() for t in torre.get_by_role("menuitem").all_inner_texts()] == [
        "call_split\nDecisão", "data_object\nVariáveis", "repeat\nLaços", "touch_app\nAções", "account_tree\nFluxos", "ads_click\nGravações", "neurology\nAI",
    ]
    expect(torre.locator("[data-categoria=variaveis]")).to_be_enabled()
    for categoria in ("decisao", "variaveis", "lacos", "acoes", "fluxos", "gravacoes", "ai"):
        expect(torre.locator(f"[data-categoria={categoria}]")).to_be_enabled()


def test_a_torre_lista_as_gravacoes_com_pesquisa(abrir_editor, criar):
    gravacoes(criar, "Abrir planilha", "Baixar notas", "Relatório")
    pagina = pronto(abrir_editor())
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Gravações").click()
    opcoes = pagina.locator("#lista-gravacoes .opcao")
    expect(opcoes).to_have_count(3)
    pagina.get_by_label("Buscar gravação").fill("relatorio")  # sem acento
    expect(pagina.locator("#lista-gravacoes .opcao:visible")).to_have_count(1)
    pagina.get_by_label("Buscar gravação").fill("zzz")
    expect(pagina.get_by_text("Nenhuma gravação encontrada")).to_be_visible()
    pagina.get_by_role("button", name="Voltar às categorias").click()
    expect(pagina.get_by_role("menuitem", name="Gravações")).to_be_visible()


def abrir_categoria(pagina, nome):
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name=nome, exact=True).click()


@pytest.mark.parametrize("categoria, busca, digitar, primeira", [
    ("Gravações", "Buscar gravação", "RELATORIO", "Relatório"),
    ("Fluxos", "Buscar fluxo", "ROTINA diaria", "Rotina diária"),
    ("Ações", "Buscar ação", "COMBINACAO", "Teclas"),
    ("Laços", "Buscar laço", "ATE", "Repetir até"),
])
def test_cada_categoria_abre_na_busca_vazia_ignora_acentos_e_o_enter_adiciona_a_primeira(abrir_editor, criar, criar_fluxo, categoria, busca, digitar, primeira):
    gravacoes(criar, "Abrir planilha", "Relatório")
    criar_fluxo("Conferir estoque", ["Relatório"])
    criar_fluxo("Rotina diária", ["Relatório"])
    pagina = pronto(abrir_editor())
    abrir_categoria(pagina, categoria)
    campo = pagina.get_by_label(busca)
    expect(campo).to_be_focused()
    campo.fill("zzz")
    expect(pagina.locator("#torre .sem-resultado:visible")).to_have_count(1)
    pagina.get_by_role("button", name="Voltar às categorias").click()
    pagina.get_by_role("menuitem", name=categoria, exact=True).click()
    expect(campo).to_be_focused()
    expect(campo).to_have_value("")
    expect(pagina.locator("#torre .sem-resultado:visible")).to_have_count(0)
    campo.fill(digitar)
    expect(pagina.locator("#torre .opcao:visible")).to_have_count(1)
    campo.press("Enter")
    expect(pagina.locator("#torre")).to_be_hidden()
    assert titulos(pagina) == [primeira]


def test_com_mais_de_seis_opcoes_seis_aparecem_inteiras_e_o_resto_rola(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_categoria(pagina, "Ações")
    lista = pagina.locator("#lista-acoes")
    inteiras = """(l) => { const c = l.getBoundingClientRect(); return [...l.children].filter((o) => { const r = o.getBoundingClientRect();
        return r.top >= c.top && r.bottom <= c.bottom; }).length; }"""
    assert lista.evaluate(inteiras) == 6
    assert lista.evaluate("(l) => l.scrollHeight > l.clientHeight && l.scrollWidth === l.clientWidth")


def test_numa_janela_baixa_a_lista_encolhe_e_a_torre_cabe(abrir_editor):
    pagina = pronto(abrir_editor())
    pagina.set_viewport_size({"width": 700, "height": 420})
    abrir_categoria(pagina, "Ações")
    expect(pagina.get_by_label("Buscar ação")).to_be_focused()
    assert pagina.locator("#torre").bounding_box()["y"] >= 0
    assert pagina.locator("#lista-acoes").bounding_box()["height"] >= 100


@pytest.mark.parametrize("categoria, busca, convite", [
    ("Gravações", "Buscar gravação", "Nenhuma gravação salva ainda"), ("Fluxos", "Buscar fluxo", "Nenhum outro fluxo salvo"),
])
def test_sem_nada_salvo_a_busca_some_e_fica_o_convite(abrir_editor, categoria, busca, convite):
    pagina = pronto(abrir_editor())
    abrir_categoria(pagina, categoria)
    expect(pagina.get_by_text(convite)).to_be_visible()
    expect(pagina.get_by_label(busca)).to_be_hidden()
    expect(pagina.locator("#torre .sem-resultado:visible")).to_have_count(0)


def test_esc_e_clicar_fora_fecham_a_torre(abrir_editor, criar):
    criar("a")
    pagina = pronto(abrir_editor())
    torre = pagina.get_by_role("menu", name="Tipos de bloco")
    pagina.get_by_role("button", name="Adicionar bloco").click()
    expect(torre).to_be_visible()
    pagina.keyboard.press("Escape")
    expect(torre).to_be_hidden()
    pagina.get_by_role("button", name="Adicionar bloco").click()
    expect(torre).to_be_visible()
    pagina.mouse.click(300, 300)
    expect(torre).to_be_hidden()


def test_uma_gravacao_feita_com_o_editor_aberto_aparece_na_torre(abrir_editor, criar):
    criar("a")
    pagina = pronto(abrir_editor())
    criar("nova")
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Gravações").click()
    expect(pagina.get_by_role("button", name="Adicionar nova", exact=True)).to_be_visible()


# ---- montar a fila ----


def test_escolher_uma_gravacao_poe_o_bloco_no_fim_com_icone_e_resumo(abrir_editor, criar):
    gravacoes(criar, "a", "b")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a", "b")
    assert titulos(pagina) == ["a", "b"]
    expect(cartao(pagina, "a")).to_contain_text("ads_click")
    expect(cartao(pagina, "a")).to_contain_text("Gravação · 1× · 1 ciclo")
    expect(pagina.locator("#fila .ligacao")).to_have_count(1)


def test_o_bloco_entra_abaixo_do_selecionado_e_sem_selecao_no_fim(abrir_editor, criar):
    gravacoes(criar, "a", "b", "c", "d")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a", "b")
    cartao(pagina, "a").get_by_role("button", name="a.", exact=False).click()
    adicionar(pagina, "c")
    assert titulos(pagina) == ["a", "c", "b"]
    pagina.keyboard.press("Escape")  # tira a seleção
    pagina.keyboard.press("Escape")
    adicionar(pagina, "d")
    assert titulos(pagina) == ["a", "c", "b", "d"]


def test_o_cartao_so_mostra_o_menu_de_acoes_no_hover(abrir_editor, criar):
    criar("a")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a")
    pagina.mouse.move(5, 400)
    mais = pagina.get_by_role("button", name="Ações de a")
    expect(mais).to_have_css("opacity", "0")
    cartao(pagina, "a").hover()
    expect(mais).to_have_css("opacity", "1")


def test_o_menu_do_cartao_tem_duplicar_e_apagar(abrir_editor, criar):
    gravacoes(criar, "a", "b")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a", "b")
    cartao(pagina, "a").hover()
    pagina.get_by_role("button", name="Ações de a").click()
    assert [t.strip().split("\n")[-1] for t in pagina.get_by_role("menu", name="Ações de a").get_by_role("menuitem").all_inner_texts()] == ["Duplicar", "Apagar"]
    pagina.get_by_role("menuitem", name="Duplicar").click()
    expect(cartoes(pagina)).to_have_count(3)
    assert titulos(pagina) == ["a", "a", "b"]
    cartao(pagina, "b").hover()
    pagina.get_by_role("button", name="Ações de b").click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    expect(cartoes(pagina)).to_have_count(2)
    assert titulos(pagina) == ["a", "a"]
    expect(pagina.locator("#fila .ligacao")).to_have_count(1)


def test_apagar_o_ultimo_bloco_volta_ao_convite(abrir_editor, criar):
    criar("a")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a")
    cartao(pagina, "a").hover()
    pagina.get_by_role("button", name="Ações de a").click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    expect(pagina.get_by_text("Nenhum bloco ainda")).to_be_visible()


def test_delete_apaga_o_bloco_selecionado(abrir_editor, criar):
    gravacoes(criar, "a", "b")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a", "b")
    cartao(pagina, "a").get_by_role("button", name="a.", exact=False).click()
    pagina.keyboard.press("Delete")
    expect(cartoes(pagina)).to_have_count(1)
    assert titulos(pagina) == ["b"]


# ---- selecionar e o painel ----


def test_clicar_no_cartao_o_seleciona_e_abre_o_painel_com_velocidade_e_ciclos(abrir_editor, criar):
    criar("a")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a")
    painel = pagina.get_by_role("complementary", name="Configurar o bloco")
    expect(painel).to_be_hidden()
    cartao(pagina, "a").get_by_role("button", name="a.", exact=False).click()
    expect(cartao(pagina, "a").locator(".cartao")).to_have_attribute("data-selecionado", "")
    expect(painel).to_be_visible()
    expect(painel.get_by_label("Velocidade")).to_have_value("1")
    expect(painel.get_by_label("Ciclos", exact=True)).to_have_value("1")
    expect(painel.get_by_role("checkbox", name="Até avançar")).not_to_be_checked()


def test_o_painel_reflete_velocidade_e_ciclos_no_cartao_na_hora(abrir_editor, criar):
    criar("a")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a")
    cartao(pagina, "a").get_by_role("button", name="a.", exact=False).click()
    pagina.locator("#velocidade").evaluate("(e) => { e.value = 2.5; e.dispatchEvent(new Event('input')); }")
    pagina.get_by_label("Ciclos", exact=True).fill("3")
    expect(cartao(pagina, "a")).to_contain_text("Gravação · 2,5× · 3 ciclos")
    pagina.get_by_role("checkbox", name="Até avançar").check(force=True)
    expect(cartao(pagina, "a")).to_contain_text("Gravação · 2,5× · até avançar")
    expect(pagina.get_by_label("Ciclos", exact=True)).to_be_disabled()
    pagina.get_by_role("checkbox", name="Até avançar").uncheck(force=True)
    expect(cartao(pagina, "a")).to_contain_text("1 ciclo")
    expect(pagina.get_by_label("Ciclos", exact=True)).to_be_enabled()


def test_ciclos_fora_do_limite_nao_mudam_o_bloco(abrir_editor, criar):
    criar("a")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a")
    cartao(pagina, "a").get_by_role("button", name="a.", exact=False).click()
    campo = pagina.get_by_label("Ciclos", exact=True)
    campo.fill("5")
    for ruim in ("0", "100", ""):
        campo.fill(ruim)
        expect(cartao(pagina, "a")).to_contain_text("5 ciclos")
    pagina.get_by_label("Nome do fluxo").click()  # sair do campo mostra de novo o valor valido
    expect(campo).to_have_value("5")


def test_o_painel_segue_o_cartao_escolhido_e_esc_o_fecha_tirando_a_selecao(abrir_editor, criar):
    gravacoes(criar, "a", "b")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a", "b")
    painel = pagina.get_by_role("complementary", name="Configurar o bloco")
    cartao(pagina, "a").get_by_role("button", name="a.", exact=False).click()
    pagina.get_by_label("Ciclos", exact=True).fill("7")
    cartao(pagina, "b").get_by_role("button", name="b.", exact=False).click()
    expect(painel.get_by_label("Ciclos", exact=True)).to_have_value("1")
    expect(painel).to_contain_text("b")
    pagina.keyboard.press("Escape")
    expect(painel).to_be_hidden()
    expect(pagina.locator("[data-selecionado]")).to_have_count(0)


# ---- salvar ----


def test_salvar_pelo_menu_grava_o_fluxo_sem_particao_e_o_editor_continua_aberto(abrir_editor, criar, tmp_path, app, editor):
    gravacoes(criar, "a", "b")
    pagina = pronto(abrir_editor())
    pagina.get_by_label("Nome do fluxo").fill("  Minha rotina ")
    adicionar(pagina, "a", "b")
    cartao(pagina, "b").get_by_role("button", name="b.", exact=False).click()
    pagina.get_by_role("checkbox", name="Até avançar").check(force=True)
    menu_do_editor(pagina, "Salvar")
    expect(aviso(pagina)).to_contain_text("Fluxo salvo")
    assert fluxo_salvo(tmp_path, "Minha rotina") == {
        "versao": 2, "repeticao": 1,
        "blocos": [{"tipo": "gravacao", "nome": "a", "velocidade": 1, "ciclos": 1}, {"tipo": "gravacao", "nome": "b", "velocidade": 1, "ciclos": None}],
    }
    assert app.listar_fluxos()["fluxos"][0]["particao"] is None
    pagina.wait_for_timeout(100)
    assert editor.pedidos == ["abrir"]  # não fechou
    assert app.dados_do_editor()["original"] == "Minha rotina"


def test_salvar_de_novo_edita_o_mesmo_fluxo_em_vez_de_recusar_nome_repetido(abrir_editor, criar, tmp_path):
    gravacoes(criar, "a", "b")
    pagina = pronto(abrir_editor())
    pagina.get_by_label("Nome do fluxo").fill("f")
    adicionar(pagina, "a")
    pagina.keyboard.press("Control+s")
    expect(aviso(pagina)).to_contain_text("Fluxo salvo")
    adicionar(pagina, "b")
    pagina.keyboard.press("Control+s")
    expect(aviso(pagina)).to_contain_text("Fluxo salvo")
    assert [b["nome"] for b in fluxo_salvo(tmp_path, "f")["blocos"]] == ["a", "b"]


def test_editar_e_salvar_mantem_a_repeticao_a_particao_e_renomeia(abrir_editor, criar, criar_fluxo, tmp_path, app):
    gravacoes(criar, "a", "b")
    criar_fluxo("velho", ["a"], repeticao=7)
    app.criar_particao("fluxo", "Casa")
    app.mover_item("fluxo", "velho", "Casa", 0)
    pagina = pronto(abrir_editor("velho"), "velho")
    pagina.get_by_label("Nome do fluxo").fill("novo")
    adicionar(pagina, "b")
    menu_do_editor(pagina, "Salvar")
    expect(aviso(pagina)).to_contain_text("Fluxo salvo")
    assert not (tmp_path / "fluxos" / "velho.json").exists()
    assert fluxo_salvo(tmp_path, "novo")["repeticao"] == 7
    assert app.listar_fluxos()["fluxos"][0]["particao"] == "Casa"


def test_o_fluxo_salvo_aparece_na_janela_principal(abrir_editor, abrir_parado, criar):
    criar("a")
    principal = abrir_parado()
    principal.get_by_role("tab", name="Fluxos").click()
    expect(principal.locator("#lista-fluxos .gravacao")).to_have_count(0)
    pagina = pronto(abrir_editor())
    pagina.get_by_label("Nome do fluxo").fill("Rotina")
    adicionar(pagina, "a")
    menu_do_editor(pagina, "Salvar")
    expect(principal.locator('#lista-fluxos .gravacao[data-nome="Rotina"]')).to_be_visible()


def test_bloco_de_gravacao_que_nao_existe_mais_recusa_o_salvar_e_destaca_o_bloco(abrir_editor, criar, criar_fluxo, tmp_path):
    criar("a")
    criar_fluxo("f", ["a", "sumiu", "a"])
    pagina = pronto(abrir_editor("f"), "f")
    antes = (tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8")
    menu_do_editor(pagina, "Salvar")
    expect(aviso(pagina)).to_contain_text("sumiu")
    expect(aviso(pagina)).to_have_class("perigo")
    expect(pagina.locator(".cartao.recusado")).to_have_count(1)
    expect(cartao(pagina, "sumiu").locator(".cartao")).to_have_class("cartao ausente recusado")
    assert (tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8") == antes


def test_fluxo_sem_blocos_e_recusado_com_o_motivo(abrir_editor, criar, tmp_path):
    criar("a")
    pagina = pronto(abrir_editor())
    pagina.get_by_label("Nome do fluxo").fill("f")
    menu_do_editor(pagina, "Salvar")
    expect(aviso(pagina)).to_contain_text("Adicione ao menos")
    assert not (tmp_path / "fluxos").exists()


def test_nome_vazio_ou_repetido_e_recusado_como_hoje(abrir_editor, criar, criar_fluxo):
    criar("a")
    criar_fluxo("existe")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a")
    menu_do_editor(pagina, "Salvar")
    expect(aviso(pagina)).to_contain_text("Informe um nome para o fluxo")
    expect(pagina.get_by_label("Nome do fluxo")).to_be_focused()
    pagina.get_by_label("Nome do fluxo").fill("EXISTE")
    menu_do_editor(pagina, "Salvar")
    expect(aviso(pagina)).to_contain_text("Já existe um fluxo")


def test_o_menu_do_cabecalho_revela_salvar_e_descartar(abrir_editor, criar):
    criar("a")
    pagina = pronto(abrir_editor())
    pagina.get_by_role("button", name="Mais ações").click()
    menu = pagina.get_by_role("menu", name="Mais ações")
    expect(menu).to_be_visible()
    assert [t.strip().split("\n")[-1] for t in menu.get_by_role("menuitem").all_inner_texts()] == ["Salvar", "Descartar"]
    pagina.keyboard.press("Escape")
    expect(menu).to_be_hidden()


# ---- ícone ----


def test_o_icone_do_cabecalho_abre_o_seletor_de_icones_e_vai_para_o_fluxo(abrir_editor, criar, app):
    criar("a")
    pagina = pronto(abrir_editor())
    pagina.get_by_label("Nome do fluxo").fill("f")
    adicionar(pagina, "a")
    pagina.get_by_role("button", name="Trocar o ícone do fluxo").click()
    modal = pagina.get_by_role("dialog", name="Ícone do fluxo")
    expect(modal).to_be_visible()
    modal.get_by_label("Buscar ícone").fill("mail")
    modal.locator('.ic[data-nome="mail"]').click()
    modal.get_by_role("button", name="Escolher").click()
    expect(modal).to_be_hidden()
    expect(pagina.locator("#trocar-icone .icone")).to_have_text("mail")
    menu_do_editor(pagina, "Salvar")
    expect(aviso(pagina)).to_contain_text("Fluxo salvo")
    assert app.listar_fluxos()["fluxos"][0]["icone"] == "mail"


def test_cancelar_o_seletor_de_icones_mantem_o_icone(abrir_editor, criar):
    pagina = pronto(abrir_editor())
    pagina.get_by_role("button", name="Trocar o ícone do fluxo").click()
    modal = pagina.get_by_role("dialog", name="Ícone do fluxo")
    modal.get_by_label("Buscar ícone").fill("mail")
    modal.locator('.ic[data-nome="mail"]').click()
    modal.get_by_role("button", name="Cancelar").click()
    expect(pagina.locator("#trocar-icone .icone")).to_have_text("account_tree")


# ---- fechar e descartar ----


def test_fechar_sem_alteracoes_fecha_direto(abrir_editor, criar_fluxo, editor, criar):
    criar("g")
    criar_fluxo("f")
    pagina = pronto(abrir_editor("f"), "f")
    pedir_fechar(pagina)
    expect(pagina.get_by_role("dialog")).to_have_count(0)
    pedidos(pagina, editor, ["abrir", "fechar"])


def test_fechar_com_alteracoes_pergunta_salvar_descartar_ou_cancelar(abrir_editor, criar, tmp_path, editor):
    gravacoes(criar, "a", "b")
    pagina = pronto(abrir_editor())
    pagina.get_by_label("Nome do fluxo").fill("f")
    adicionar(pagina, "a")
    pedir_fechar(pagina)
    modal = pagina.get_by_role("dialog", name="Salvar o fluxo?")
    expect(modal).to_be_visible()
    assert [b.strip() for b in modal.get_by_role("button").all_inner_texts() if b.strip() != "close"] == ["Cancelar", "Descartar", "Salvar"]
    modal.get_by_role("button", name="Cancelar").click()  # nada acontece
    expect(modal).to_be_hidden()
    assert editor.pedidos == ["abrir"] and not (tmp_path / "fluxos").exists()
    pedir_fechar(pagina)
    expect(modal).to_be_visible()
    pagina.keyboard.press("Escape")
    expect(modal).to_be_hidden()
    pagina.wait_for_timeout(150)  # o Edge entrega o evento "close" do Esc um instante depois de esconder o modal
    pedidos(pagina, editor, ["abrir"])
    pedir_fechar(pagina)
    expect(modal).to_be_visible()
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    pedidos(pagina, editor, ["abrir", "fechar"])
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["nome"] == "a"


def test_descartar_do_fechar_nao_salva_e_fecha(abrir_editor, criar, tmp_path, editor):
    criar("a")
    pagina = pronto(abrir_editor())
    pagina.get_by_label("Nome do fluxo").fill("f")
    adicionar(pagina, "a")
    pedir_fechar(pagina)
    pagina.get_by_role("dialog", name="Salvar o fluxo?").get_by_role("button", name="Descartar").click()
    pedidos(pagina, editor, ["abrir", "fechar"])
    assert not (tmp_path / "fluxos").exists()


def test_salvar_recusado_no_fechar_mantem_o_editor_aberto(abrir_editor, criar, editor):
    criar("a")
    pagina = pronto(abrir_editor())
    adicionar(pagina, "a")  # sem nome
    pedir_fechar(pagina)
    pagina.get_by_role("dialog", name="Salvar o fluxo?").get_by_role("button", name="Salvar").click()
    expect(aviso(pagina)).to_contain_text("Informe um nome")
    pedidos(pagina, editor, ["abrir"])


def test_alterar_e_desfazer_a_alteracao_nao_conta_como_alteracao(abrir_editor, criar, criar_fluxo, editor):
    gravacoes(criar, "a", "b")
    criar_fluxo("f", ["a"])
    pagina = pronto(abrir_editor("f"), "f")
    adicionar(pagina, "b")
    cartao(pagina, "b").hover()
    pagina.get_by_role("button", name="Ações de b").click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    expect(cartoes(pagina)).to_have_count(1)
    pedir_fechar(pagina)
    pedidos(pagina, editor, ["abrir", "fechar"])


def test_descartar_do_menu_sem_alteracoes_fecha_e_com_alteracoes_confirma_em_vermelho(abrir_editor, criar, criar_fluxo, editor):
    gravacoes(criar, "a")
    criar_fluxo("f", ["a"])
    pagina = pronto(abrir_editor("f"), "f")
    adicionar(pagina, "a")
    menu_do_editor(pagina, "Descartar")
    modal = pagina.get_by_role("dialog", name="Descartar alterações")
    expect(modal).to_be_visible()
    expect(modal).to_have_class("perigo")
    modal.get_by_role("button", name="Cancelar").click()
    pedidos(pagina, editor, ["abrir"])
    menu_do_editor(pagina, "Descartar")
    modal.get_by_role("button", name="Descartar").click()
    pedidos(pagina, editor, ["abrir", "fechar"])


def test_descartar_do_menu_sem_alteracoes_fecha_direto(abrir_editor, criar, criar_fluxo, editor):
    criar("g")
    criar_fluxo("f")
    pagina = pronto(abrir_editor("f"), "f")
    menu_do_editor(pagina, "Descartar")
    expect(pagina.get_by_role("dialog")).to_have_count(0)
    pedidos(pagina, editor, ["abrir", "fechar"])


# ---- tema ----


def test_o_editor_abre_no_tema_e_na_cor_de_destaque_da_janela_principal(abrir_editor, app):
    app.salvar_tema("claro", "#3b7ef0")
    pagina = pronto(abrir_editor())
    expect(pagina.locator("html")).to_have_attribute("data-theme", "light")
    expect(pagina.locator("html")).to_have_attribute("data-accent", "")


def test_trocar_o_tema_com_o_editor_aberto_muda_o_editor(abrir_editor):
    pagina = pronto(abrir_editor(color_scheme="dark"))
    expect(pagina.locator("html")).to_have_attribute("data-theme", "dark")
    pagina.evaluate("aoNotificar('tema', { modo: 'claro', cor: '#e5484d' })")
    expect(pagina.locator("html")).to_have_attribute("data-theme", "light")
    expect(pagina.locator("html")).to_have_attribute("data-accent", "")
    pagina.evaluate("aoNotificar('tema', { modo: 'escuro', cor: null })")
    expect(pagina.locator("html")).to_have_attribute("data-theme", "dark")
    expect(pagina.locator("html")).not_to_have_attribute("data-accent", "")


# ---- layout ----


def test_o_editor_nao_estoura_a_largura_nem_com_o_painel_aberto_e_nomes_longos(abrir_editor, criar):
    nome = "Uma gravação com um nome bem comprido para testar o corte do título " * 2
    criar(nome[:100])
    pagina = pronto(abrir_editor(), None)
    pagina.set_viewport_size({"width": 700, "height": 600})
    adicionar(pagina, nome[:100])
    cartao(pagina, nome[:20]).locator(".selecionar-bloco").click()
    assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth")
