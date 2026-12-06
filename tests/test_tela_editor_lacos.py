"""Os laços no editor: a torre, a moldura com o resumo e a seta de volta, o painel (vezes, condições e limite), arrastar para dentro e para fora e apagar."""

import pytest
from playwright.sync_api import expect

from conftest import salvar
from test_decisao import aberto, decisao
from test_lacos import ate_, repetir
from test_tela_editor import fluxo_salvo, pronto, titulos
from test_tela_editor_acoes import adicionar_acao, resumos
from test_tela_editor_decisao import G, arrastar_para, cartao_de, com_app, condicoes, salvar_como, salvo


def adicionar_laco(pagina, oferta):
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Laços").click()
    pagina.get_by_role("button", name=f"Adicionar {oferta}", exact=True).click()
    expect(pagina.locator("#torre")).to_be_hidden()


def corpo(pagina, n=0):
    return pagina.locator(".laco > .corpo-laco").nth(n)


@pytest.fixture
def abertos(dispositivo):
    dispositivo.abertos = ["notepad.exe", "chrome.exe"]
    return dispositivo


# ---- a torre e o desenho ----


def test_a_categoria_lacos_oferece_repetir_n_vezes_e_repetir_ate(abrir_editor):
    pagina = pronto(abrir_editor())
    pagina.get_by_role("button", name="Adicionar bloco").click()
    expect(pagina.locator("[data-categoria=lacos]")).to_be_enabled()
    pagina.get_by_role("menuitem", name="Laços").click()
    assert [o.strip() for o in pagina.locator("#lista-lacos .opcao").all_inner_texts()] == ["repeat\nRepetir N vezes", "autorenew\nRepetir até"]
    pagina.get_by_role("button", name="Voltar às categorias").click()
    expect(pagina.get_by_role("menuitem", name="Laços")).to_be_visible()


def test_o_laco_novo_e_uma_moldura_com_o_resumo_no_topo_a_seta_de_volta_e_a_area_tracejada(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_laco(pagina, "Repetir N vezes")
    laco = pagina.locator(".bloco.laco")
    assert titulos(pagina) == ["Repetir"] and resumos(pagina)[0] == "2 vezes"
    expect(laco.locator(".seta-volta")).to_be_attached()
    expect(corpo(pagina).get_by_text("solte um bloco aqui")).to_be_visible()
    moldura, cartao = laco.bounding_box(), laco.locator(".cartao").first.bounding_box()
    assert moldura["y"] <= cartao["y"] and cartao["y"] + cartao["height"] < corpo(pagina).bounding_box()["y"]  # o resumo fica no topo, acima do corpo
    assert moldura["x"] < cartao["x"] and cartao["x"] + cartao["width"] < moldura["x"] + moldura["width"]  # e a moldura o envolve


def test_o_laco_com_blocos_nao_mostra_a_area_tracejada_e_reabre_do_arquivo(app, abrir_editor, criar):
    criar("a")
    assert salvar(app, "f", [repetir(G("a"), vezes=1), ate_(G("a"), condicoes=[aberto("x.exe")], limite={"voltas": 5})]) is None
    pagina = pronto(abrir_editor("f"), "f")
    assert titulos(pagina) == ["Repetir", "a", "Repetir até", "a"]
    assert resumos(pagina)[0] == "1 vez" and resumos(pagina)[2] == "até x.exe aberto · limite de 5 voltas"
    expect(pagina.get_by_text("solte um bloco aqui")).to_have_count(0)


# ---- o painel ----


def test_repetir_n_vezes_muda_o_numero_e_so_aceita_de_1_a_999(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_laco(pagina, "Repetir N vezes")
    campo = pagina.locator("#vezes")
    campo.fill("7")
    assert resumos(pagina)[0] == "7 vezes"
    campo.fill("1000")
    assert resumos(pagina)[0] == "7 vezes"  # fora do aceito, vale o último bom
    campo.fill("1")
    assert resumos(pagina)[0] == "1 vez"
    campo.fill("12")
    corpo(pagina).get_by_role("button", name="Dentro do laço").click()
    adicionar_acao(pagina, "Print guardado")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [repetir({"tipo": "print"}, vezes=12)]


def test_repetir_ate_usa_o_mesmo_painel_de_condicoes_da_decisao(abrir_editor, abertos, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_laco(pagina, "Repetir até")
    assert resumos(pagina)[0] == "Adicione uma condição"
    pagina.get_by_role("button", name="Adicionar condição").click()
    com_app(pagina, "notepad.exe")
    condicoes(pagina).first.get_by_text("Negar").click()
    pagina.get_by_role("button", name="Adicionar condição").click()
    com_app(pagina, "chrome.exe", 1)
    pagina.get_by_role("radio", name="Ou").check()
    assert resumos(pagina)[0] == "até notepad.exe não aberto ou chrome.exe aberto"
    expect(pagina.get_by_role("button", name="Condição de cor")).to_be_visible()
    corpo(pagina).get_by_role("button", name="Dentro do laço").click()
    adicionar_acao(pagina, "Print guardado")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [ate_({"tipo": "print"}, condicoes=[aberto("notepad.exe", True), aberto("chrome.exe")], juncao="ou")]


def test_o_limite_do_repetir_ate_e_opcional_e_pode_ser_de_voltas_ou_de_segundos(abrir_editor, abertos, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_laco(pagina, "Repetir até")
    expect(pagina.get_by_role("radio", name="Sem limite")).to_be_checked()
    expect(pagina.locator("#limite-valor")).to_be_hidden()
    pagina.get_by_role("radio", name="Por voltas").check()
    pagina.locator("#limite-valor").fill("3")
    assert resumos(pagina)[0].endswith("limite de 3 voltas")
    pagina.locator("#limite-valor").fill("0")
    assert resumos(pagina)[0].endswith("limite de 3 voltas")
    pagina.get_by_role("radio", name="Por duração").check()
    pagina.locator("#limite-valor").fill("90")
    assert resumos(pagina)[0].endswith("limite de 90 segundos")
    pagina.get_by_role("button", name="Adicionar condição").click()
    com_app(pagina, "notepad.exe")
    pagina.get_by_role("button", name="Dentro do laço").click()
    adicionar_acao(pagina, "Print guardado")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["limite"] == {"segundos": 90}
    pagina.locator(".laco > .cartao .selecionar-bloco").click()
    pagina.get_by_role("radio", name="Sem limite").check()
    assert not resumos(pagina)[0].count("limite")


# ---- salvar ----


def test_salvar_recusa_laco_vazio_e_repetir_ate_sem_condicao_destacando_o_bloco(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_laco(pagina, "Repetir N vezes")
    salvar_como(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("dentro do laço")
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)
    pagina.locator("#fila").get_by_role("button", name="Ações de Repetir").click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    adicionar_laco(pagina, "Repetir até")
    salvar_como(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("condição")
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)
    assert not (tmp_path / "fluxos" / "f.json").exists()


# ---- blocos entram e saem do laço ----


@pytest.fixture
def com_laco(app, abrir_editor, criar):
    """O fluxo f: a, um "Repetir 2 vezes" com b dentro e c."""
    for nome in "abc":
        criar(nome)
    assert salvar(app, "f", [G("a"), repetir(G("b")), G("c")]) is None
    return pronto(abrir_editor("f"), "f")


def test_com_o_corpo_selecionado_o_mais_poe_o_bloco_dentro_do_laco(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_laco(pagina, "Repetir N vezes")
    pagina.get_by_role("button", name="Dentro do laço").click()
    expect(corpo(pagina)).to_have_attribute("data-selecionado", "")
    adicionar_acao(pagina, "Esperar")
    assert corpo(pagina).locator(".titulo-bloco").all_inner_texts() == ["Esperar"]
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [repetir({"tipo": "esperar", "segundos": 1})]


def test_abaixo_do_laco_o_bloco_entra_depois_da_moldura(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_laco(pagina, "Repetir N vezes")
    adicionar_acao(pagina, "Print guardado")
    assert titulos(pagina) == ["Repetir", "Print"]
    expect(pagina.locator(".laco .bloco")).to_have_count(0)


def test_arrastar_um_bloco_para_dentro_do_laco_vazio(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Print guardado")
    adicionar_laco(pagina, "Repetir N vezes")
    arrastar_para(pagina, cartao_de(pagina, "Print"), corpo(pagina).get_by_text("solte um bloco aqui"))
    assert corpo(pagina).locator(".titulo-bloco").all_inner_texts() == ["Print"] and titulos(pagina) == ["Repetir", "Print"]
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [repetir({"tipo": "print"})]


def test_arrastar_um_bloco_de_fora_para_dentro_de_um_laco_com_blocos(com_laco, tmp_path):
    pagina = com_laco
    arrastar_para(pagina, cartao_de(pagina, "a"), cartao_de(pagina, "b").locator(".cartao"))
    assert corpo(pagina).locator(".titulo-bloco").all_inner_texts() == ["a", "b"] or corpo(pagina).locator(".titulo-bloco").all_inner_texts() == ["b", "a"]
    assert titulos(pagina)[-1] == "c"


def test_arrastar_um_bloco_para_fora_do_laco(com_laco, tmp_path):
    pagina = com_laco
    arrastar_para(pagina, cartao_de(pagina, "b"), cartao_de(pagina, "c").locator(".cartao"))
    assert corpo(pagina).locator(".bloco").count() == 0
    salvar_como(pagina)
    assert pagina.locator("#aviso").inner_text()  # um laço que ficou vazio é recusado ao salvar
    expect(pagina.locator("#aviso")).to_contain_text("dentro do laço")


def test_o_laco_nao_entra_em_si_mesmo(com_laco):
    pagina = com_laco
    antes = titulos(pagina)
    arrastar_para(pagina, cartao_de(pagina, "Repetir"), corpo(pagina).locator(".cartao"))
    assert titulos(pagina) == antes


def test_lacos_e_decisoes_ficam_uns_dentro_dos_outros(app, abrir_editor, criar, tmp_path):
    criar("a")
    blocos = [repetir(decisao([ate_(G("a"), limite={"voltas": 2})], [repetir(G("a"), vezes=3)]), vezes=2)]
    assert salvar(app, "f", blocos) is None
    pagina = pronto(abrir_editor("f"), "f")
    assert titulos(pagina) == ["Repetir", "Decisão", "Repetir até", "a", "Repetir", "a"]
    expect(pagina.locator(".laco .laco")).to_have_count(2)
    pagina.get_by_label("Nome do fluxo").press("Control+s")
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == blocos


# ---- apagar e duplicar ----


def test_apagar_um_laco_vazio_nao_pergunta(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_laco(pagina, "Repetir até")
    pagina.get_by_role("button", name="Ações de Repetir até").click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    expect(pagina.locator("#fila .bloco")).to_have_count(0)


def test_apagar_um_laco_com_blocos_pede_confirmacao(com_laco):
    pagina = com_laco
    pagina.get_by_role("button", name="Ações de Repetir", exact=True).click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    janela = pagina.locator("dialog#apagar-decisao")
    expect(janela).to_be_visible()
    expect(janela).to_contain_text("dentro deste laço")
    janela.get_by_role("button", name="Cancelar").click()
    assert titulos(pagina) == ["a", "Repetir", "b", "c"]
    pagina.get_by_role("button", name="Ações de Repetir", exact=True).click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    janela.get_by_role("button", name="Apagar").click()
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["a", "c"])


def test_duplicar_o_laco_copia_o_corpo_sem_ligar_as_copias(com_laco):
    pagina = com_laco
    pagina.get_by_role("button", name="Ações de Repetir", exact=True).click()
    pagina.get_by_role("menuitem", name="Duplicar").click()
    assert titulos(pagina) == ["a", "Repetir", "b", "Repetir", "b", "c"]
    pagina.locator(".laco > .cartao .selecionar-bloco").nth(1).click()
    pagina.locator("#vezes").fill("5")
    assert [resumos(pagina)[i] for i in (1, 3)] == ["2 vezes", "5 vezes"]
