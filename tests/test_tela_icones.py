import json

from playwright.sync_api import expect
from conftest import salvar


def tile(pagina, nome, lista="#lista"):
    return pagina.locator(f'{lista} .gravacao[data-nome="{nome}"]')


def icone_do_tile(pagina, nome, lista="#lista"):
    return tile(pagina, nome, lista).locator(".face .icone")


def abrir_editar(pagina, nome):
    pagina.get_by_role("button", name=f"{nome} 1:12").click(button="right")
    pagina.get_by_role("menuitem", name="Editar gravação").click()
    modal = pagina.get_by_role("dialog", name="Editar gravação")
    expect(modal).to_be_visible()
    return modal


def abrir_editar_fluxo(abrir_editor, nome=None):
    """O editor de fluxos (janela própria) e o seletor de ícones aberto pelo ícone do cabeçalho."""
    pagina = abrir_editor(nome)
    if nome:
        expect(pagina.get_by_label("Nome do fluxo")).to_have_value(nome)
    return pagina


def abrir_icones(pagina):
    pagina.get_by_role("button", name="Trocar o ícone do fluxo").click()
    modal = pagina.get_by_role("dialog", name="Ícone do fluxo")
    expect(modal).to_be_visible()
    return modal


def salvar_no_editor(pagina):
    pagina.get_by_role("button", name="Mais ações").click()
    pagina.get_by_role("menuitem", name="Salvar").click()


def busca(modal):
    return modal.get_by_role("searchbox", name="Buscar ícone")


def icone(modal, nome):
    return modal.get_by_role("button", name=nome, exact=True)


def organizacao(tmp_path):
    arquivo = tmp_path / "organizacao.json"
    return json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else None


# --- o menu ---


def test_menu_da_gravacao_tem_excluir_em_cima_e_editar_embaixo(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    pagina.get_by_role("button", name="g 1:12").click(button="right")
    menu = pagina.get_by_role("menu")
    expect(menu.get_by_role("menuitem")).to_have_text(["editEditar gravação", "deleteExcluir gravação"])
    excluir, editar = (menu.get_by_role("menuitem", name=n).bounding_box() for n in ("Excluir gravação", "Editar gravação"))
    assert excluir["y"] < editar["y"]


def test_menu_do_fluxo_tem_excluir_fluxo_e_editar_fluxo(abrir_parado, criar_fluxo):
    criar_fluxo("f")
    pagina = abrir_parado()
    pagina.get_by_role("tab", name="Fluxos").click()
    pagina.get_by_role("button", name="f 1 gravação").click(button="right")
    expect(pagina.get_by_role("menuitem")).to_have_text(["editEditar fluxo", "deleteExcluir fluxo"])


# --- editar gravação ---


def test_janela_de_editar_tem_nome_icone_com_busca_e_regravar(abrir_parado, criar):
    criar("g")
    modal = abrir_editar(abrir_parado(), "g")
    expect(modal.get_by_label("Nome")).to_have_value("g")
    expect(modal.get_by_label("Nome")).to_be_focused()
    expect(busca(modal)).to_be_visible()
    expect(icone(modal, "home")).to_be_visible()
    expect(modal.get_by_role("button", name="Regravar")).to_be_visible()
    expect(modal.get_by_role("button", name="Salvar")).to_be_visible()
    expect(icone(modal, "ads_click")).to_have_attribute("aria-pressed", "true")  # o de hoje


def test_escolher_o_icone_e_salvar_muda_o_tile_e_o_arquivo(abrir_parado, criar, app, tmp_path):
    criar("g")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    icone(modal, "home").click()
    expect(icone(modal, "home")).to_have_attribute("aria-pressed", "true")
    expect(icone(modal, "ads_click")).to_have_attribute("aria-pressed", "false")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(icone_do_tile(pagina, "g")).to_have_text("home")
    assert organizacao(tmp_path) == {"gravacao": {"itens": {"g": {"icone": "home"}}}}


def test_a_janela_mostra_o_icone_atual_da_gravacao(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", "mail")
    modal = abrir_editar(abrir_parado(), "g")
    expect(icone(modal, "mail")).to_have_attribute("aria-pressed", "true")
    expect(modal.locator(".previa .icone")).to_have_text("mail")


def test_icone_atual_raro_aparece_escolhido_ao_abrir_sem_despejar_a_fonte(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", "zoom_out_map")  # o último da fonte
    modal = abrir_editar(abrir_parado(), "g")
    expect(icone(modal, "zoom_out_map")).to_have_attribute("aria-pressed", "true")
    assert modal.locator(".grade .ic").count() <= 300


def test_renomear_e_trocar_o_icone_de_uma_vez_mantem_selecao_e_ajustes(abrir_parado, criar, app, tmp_path):
    criar("b", ajustes={"velocidade": 2, "ciclos": 4})
    pagina = abrir_parado()
    pagina.get_by_role("button", name="b 1:12").click()
    modal = abrir_editar(pagina, "b")
    modal.get_by_label("Nome").fill("z")
    icone(modal, "mail").click()
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(icone_do_tile(pagina, "z")).to_have_text("mail")
    expect(pagina.get_by_role("button", name="z 1:12")).to_have_attribute("aria-pressed", "true")
    assert app.ajustes() == {"nome": "z", "velocidade": 2, "ciclos": 4}


def test_renomear_sem_mexer_no_icone_leva_o_icone_junto(abrir_parado, criar, app):
    criar("a")
    app.renomear("a", "a", "home")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "a")
    modal.get_by_label("Nome").fill("b")
    modal.get_by_role("button", name="Salvar").click()
    expect(icone_do_tile(pagina, "b")).to_have_text("home")


def test_nome_recusado_deixa_a_janela_aberta_e_nao_aplica_o_icone(abrir_parado, criar, tmp_path):
    criar("g")
    criar("outra")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    icone(modal, "home").click()
    for novo, trecho in (("", "Informe um nome"), ("a:b", "Windows"), ("OUTRA", "Já existe")):
        modal.get_by_label("Nome").fill(novo)
        modal.get_by_role("button", name="Salvar").click()
        expect(modal.get_by_role("alert")).to_contain_text(trecho)
        expect(modal).to_be_visible()
    assert organizacao(tmp_path) is None
    assert (tmp_path / "gravacoes" / "g.json").exists()


def test_cancelar_e_esc_nao_alteram_nada(abrir_parado, criar, tmp_path):
    criar("g")
    pagina = abrir_parado()
    for fechar in (lambda m: m.get_by_role("button", name="Cancelar").click(), lambda m: pagina.keyboard.press("Escape")):
        modal = abrir_editar(pagina, "g")
        modal.get_by_label("Nome").fill("outro")
        icone(modal, "home").click()
        fechar(modal)
        expect(modal).to_be_hidden()
        expect(icone_do_tile(pagina, "g")).to_have_text("ads_click")
        assert organizacao(tmp_path) is None
        assert (tmp_path / "gravacoes" / "g.json").exists()
    modal = abrir_editar(pagina, "g")  # a escolha cancelada não fica para a próxima vez
    expect(modal.get_by_label("Nome")).to_have_value("g")
    expect(icone(modal, "ads_click")).to_have_attribute("aria-pressed", "true")


def test_regravar_pela_janela_comeca_a_gravar_e_mantem_nome_icone_e_ajustes(abrir_parado, criar, app, dispositivo, tmp_path):
    criar("g", ajustes={"velocidade": 2, "ciclos": 4})
    app.renomear("g", "g", "home")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    modal.get_by_role("button", name="Regravar").click()
    expect(modal).to_be_hidden()
    for _ in range(100):  # o pedido ao App sai depois de a janela fechar
        if dispositivo.ao_capturar:
            break
        pagina.wait_for_timeout(20)
    assert dispositivo.ao_capturar is not None
    dispositivo.passar(1)
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    dispositivo.atalho_de_gravar()
    confirmar = pagina.get_by_role("dialog", name="Substituir gravação")
    confirmar.get_by_role("button", name="Substituir").click()
    expect(confirmar).to_be_hidden()
    gravado = json.loads((tmp_path / "gravacoes" / "g.json").read_text(encoding="utf-8"))
    assert gravado["ajustes"] == {"velocidade": 2, "ciclos": 4} and gravado["duracao"] != 72.4
    expect(icone_do_tile(pagina, "g")).to_have_text("home")
    assert organizacao(tmp_path) == {"gravacao": {"itens": {"g": {"icone": "home"}}}}


def test_regravar_recusado_pela_janela_avisa_na_tela(abrir_parado, criar, app):
    criar("g")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    app.gravar()  # já gravando
    modal.get_by_role("button", name="Regravar").click()
    expect(pagina.get_by_role("status")).to_contain_text("regravar")


# --- a busca ---


def test_busca_pelo_nome_em_ingles_entre_todos_os_icones_da_fonte(abrir_parado, criar):
    criar("g")
    modal = abrir_editar(abrir_parado(), "g")
    busca(modal).fill("wallet")  # fora dos mais comuns
    expect(icone(modal, "wallet")).to_be_visible()
    expect(icone(modal, "account_balance_wallet")).to_be_visible()
    expect(icone(modal, "home")).to_have_count(0)


def test_busca_em_portugues_os_mais_comuns_sem_diferenciar_maiusculas_nem_acentos(abrir_parado, criar):
    criar("g")
    modal = abrir_editar(abrir_parado(), "g")
    for texto, esperado in (("casa", "home"), ("CASA", "home"), ("planilha", "table_chart"), ("Início", "home"), ("ligação", "call"), ("LIGACAO", "call")):
        busca(modal).fill(texto)
        expect(icone(modal, esperado)).to_be_visible()


def test_busca_pelo_nome_com_espaco_ou_maiuscula_e_o_resultado_exato_vem_primeiro(abrir_parado, criar):
    criar("g")
    modal = abrir_editar(abrir_parado(), "g")
    busca(modal).fill("Account Tree")
    expect(modal.locator(".grade .ic").first).to_have_attribute("aria-label", "account_tree")
    busca(modal).fill("mail")
    expect(modal.locator(".grade .ic").first).to_have_attribute("aria-label", "mail")


def test_busca_sem_resultado_diz_e_apagar_a_busca_volta_aos_comuns(abrir_parado, criar):
    criar("g")
    modal = abrir_editar(abrir_parado(), "g")
    busca(modal).fill("zzzzzzzz")
    expect(modal.locator(".grade .ic")).to_have_count(0)
    expect(modal.get_by_text("Nenhum ícone")).to_be_visible()
    busca(modal).fill("")
    expect(modal.get_by_text("Nenhum ícone")).to_be_hidden()
    expect(icone(modal, "home")).to_be_visible()


def test_o_icone_escolhido_continua_escolhido_depois_de_buscar_outra_coisa(abrir_parado, criar, tmp_path):
    criar("g")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    icone(modal, "home").click()
    busca(modal).fill("wallet")
    icone(modal, "wallet").click()
    busca(modal).fill("mail")
    expect(icone(modal, "mail")).to_have_attribute("aria-pressed", "false")
    expect(modal.locator(".previa .icone")).to_have_text("wallet")
    modal.get_by_role("button", name="Salvar").click()
    expect(icone_do_tile(pagina, "g")).to_have_text("wallet")


def test_a_grade_nao_renderiza_os_milhares_de_icones_de_uma_vez_e_carrega_ao_rolar(abrir_parado, criar):
    criar("g")
    modal = abrir_editar(abrir_parado(), "g")
    celulas = modal.locator(".grade .ic")
    expect(celulas.first).to_be_visible()
    inicio = celulas.count()
    assert 20 <= inicio <= 300
    grade = modal.locator(".grade")
    for _ in range(3):
        grade.evaluate("g => { g.scrollTop = g.scrollHeight; g.dispatchEvent(new Event('scroll')); }")
        modal.page.wait_for_timeout(50)
    assert celulas.count() > inicio
    assert celulas.count() < 1500  # três rolagens não bastam para despejar os 4 mil
    assert grade.evaluate("g => g.scrollHeight > g.clientHeight")


def test_um_icone_raro_aparece_ao_buscar_mesmo_sem_rolar(abrir_parado, criar, tmp_path):
    criar("g")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    busca(modal).fill("zoom_out_map")  # o último da fonte
    icone(modal, "zoom_out_map").click()
    modal.get_by_role("button", name="Salvar").click()
    expect(icone_do_tile(pagina, "g")).to_have_text("zoom_out_map")


def test_grade_funciona_so_pelo_teclado(abrir_parado, criar):
    criar("g")
    modal = abrir_editar(abrir_parado(), "g")
    busca(modal).fill("home")
    primeiro = modal.locator(".grade .ic").first
    primeiro.focus()
    pagina = modal.page
    pagina.keyboard.press("ArrowRight")
    expect(modal.locator(".grade .ic").nth(1)).to_be_focused()
    pagina.keyboard.press("Enter")
    expect(modal.locator(".grade .ic").nth(1)).to_have_attribute("aria-pressed", "true")
    pagina.keyboard.press("ArrowLeft")
    expect(primeiro).to_be_focused()
    pagina.keyboard.press("Space")
    expect(primeiro).to_have_attribute("aria-pressed", "true")


# --- fluxo (no editor, em janela própria) ---


def adicionar_a(pagina):
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Gravações").click()
    pagina.get_by_role("button", name="Adicionar a", exact=True).click()
    expect(pagina.locator("#fila .bloco")).to_have_count(1)


def test_editor_novo_fluxo_tem_o_icone_padrao_account_tree_e_o_escolhido_vai_para_o_fluxo(abrir_editor, criar, tmp_path, app):
    criar("a")
    pagina = abrir_editar_fluxo(abrir_editor)
    modal = abrir_icones(pagina)
    expect(busca(modal)).to_be_visible()
    expect(icone(modal, "account_tree")).to_have_attribute("aria-pressed", "true")
    icone(modal, "mail").click()
    modal.get_by_role("button", name="Escolher").click()
    pagina.get_by_label("Nome do fluxo").fill("F")
    adicionar_a(pagina)
    salvar_no_editor(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert app.listar_fluxos()["fluxos"][0]["icone"] == "mail"
    assert organizacao(tmp_path) == {"fluxo": {"itens": {"F": {"icone": "mail"}}}}


def test_novo_fluxo_sem_escolher_icone_nao_deixa_rastro(abrir_editor, criar, tmp_path, app):
    criar("a")
    pagina = abrir_editar_fluxo(abrir_editor)
    pagina.get_by_label("Nome do fluxo").fill("F")
    adicionar_a(pagina)
    salvar_no_editor(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert app.listar_fluxos()["fluxos"][0]["icone"] == "account_tree"
    assert organizacao(tmp_path) is None


def test_editar_fluxo_mostra_troca_e_mantem_o_icone(abrir_editor, criar, criar_fluxo, app, tmp_path, editor):
    criar("g")
    criar_fluxo("F")
    salvar(app, "F", [{"nome": "g", "velocidade": 1, "ciclos": 1}], "F", "mail")
    pagina = abrir_editar_fluxo(abrir_editor, "F")
    modal = abrir_icones(pagina)
    expect(icone(modal, "mail")).to_have_attribute("aria-pressed", "true")
    icone(modal, "home").click()
    modal.get_by_role("button", name="Escolher").click()
    pagina.get_by_label("Nome do fluxo").fill("G")
    salvar_no_editor(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert [f["icone"] for f in app.listar_fluxos()["fluxos"]] == ["home"]
    assert organizacao(tmp_path) == {"fluxo": {"itens": {"G": {"icone": "home"}}}}
    app.fechar_editor()  # só renomear leva o ícone junto
    pagina = abrir_editar_fluxo(abrir_editor, "G")
    pagina.get_by_label("Nome do fluxo").fill("H")
    salvar_no_editor(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert [(f["nome"], f["icone"]) for f in app.listar_fluxos()["fluxos"]] == [("H", "home")]


def test_editar_fluxo_cancelar_o_seletor_nao_altera_nada(abrir_editor, criar, criar_fluxo, tmp_path):
    criar("g")
    criar_fluxo("F", gravacoes=("g",))
    pagina = abrir_editar_fluxo(abrir_editor, "F")
    modal = abrir_icones(pagina)
    icone(modal, "home").click()
    modal.get_by_role("button", name="Cancelar").click()
    expect(modal).to_be_hidden()
    expect(pagina.locator("#trocar-icone .icone")).to_have_text("account_tree")
    assert organizacao(tmp_path) is None


def test_fluxo_recusado_nao_aplica_o_icone(abrir_editor, criar, criar_fluxo, tmp_path):
    criar("g")
    criar_fluxo("F", gravacoes=("g",))
    pagina = abrir_editar_fluxo(abrir_editor, "F")
    modal = abrir_icones(pagina)
    icone(modal, "home").click()
    modal.get_by_role("button", name="Escolher").click()
    pagina.get_by_label("Nome do fluxo").fill("")
    salvar_no_editor(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Informe um nome")
    assert organizacao(tmp_path) is None


# --- excluir e arquivo danificado ---


def test_excluir_gravacao_tira_o_icone_dela(abrir_parado, criar, app, tmp_path):
    criar("g")
    app.renomear("g", "g", "home")
    pagina = abrir_parado()
    pagina.get_by_role("button", name="g 1:12").click(button="right")
    pagina.get_by_role("menuitem", name="Excluir gravação").click()
    pagina.get_by_role("dialog", name="Excluir gravação").get_by_role("button", name="Excluir").click()
    expect(tile(pagina, "g")).to_have_count(0)
    assert "home" not in json.dumps(organizacao(tmp_path))


def test_organizacao_danificada_nao_impede_a_tela(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("g")
    criar_fluxo("F")
    (tmp_path / "organizacao.json").write_text("{ isto não é json", encoding="utf-8")
    pagina = abrir_parado()
    expect(icone_do_tile(pagina, "g")).to_have_text("ads_click")
    modal = abrir_editar(pagina, "g")
    icone(modal, "home").click()
    modal.get_by_role("button", name="Salvar").click()
    expect(icone_do_tile(pagina, "g")).to_have_text("home")
