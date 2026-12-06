"""A decisão no editor: a torre, os ramos lado a lado, o painel das condições, arrastar para dentro e para fora e o "Testar agora"."""

import re

import pytest
from playwright.sync_api import expect

from conftest import salvar
from test_decisao import aberto, decisao
from test_tela_editor import fluxo_salvo, pronto, titulos
from test_tela_editor_acoes import adicionar_acao, resumos

G = lambda nome: {"tipo": "gravacao", "nome": nome, "velocidade": 1, "ciclos": 1}  # noqa: E731


def adicionar_decisao(pagina):
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Decisões").click()
    pagina.get_by_role("button", name="Adicionar Decisão", exact=True).click()
    expect(pagina.locator("#torre")).to_be_hidden()


def ramo(pagina, qual):
    return pagina.locator(f".ramo[data-ramo={qual}]").first  # com decisões dentro de ramos, o de fora


def salvar_como(pagina, nome="f"):
    pagina.get_by_label("Nome do fluxo").fill(nome)
    pagina.keyboard.press("Control+s")


def salvo(pagina):
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")


def condicoes(pagina):
    return pagina.locator("#condicoes .condicao")


def com_app(pagina, nome, n=0):
    """Escolhe o app da condição `n` do painel."""
    condicoes(pagina).nth(n).get_by_label("App").select_option(nome)


def arrastar_para(pagina, origem, destino, depois=(14, 14)):
    """Pega o cartão `origem` (um locator) e o solta no meio do elemento `destino`."""
    c = origem.locator(".cartao").first.bounding_box()
    x, y = c["x"] + 100, c["y"] + c["height"] / 2
    pagina.mouse.move(x, y)
    pagina.mouse.down()
    pagina.mouse.move(x + depois[0], y + depois[1], steps=3)
    d = destino.bounding_box()
    pagina.mouse.move(d["x"] + d["width"] / 2, d["y"] + d["height"] / 2, steps=10)
    pagina.mouse.up()


@pytest.fixture
def abertos(dispositivo):
    dispositivo.abertos = ["notepad.exe", "chrome.exe"]
    return dispositivo


# ---- a torre ----


def test_a_categoria_decisoes_esta_ativa_e_oferece_a_decisao(abrir_editor):
    pagina = pronto(abrir_editor())
    pagina.get_by_role("button", name="Adicionar bloco").click()
    expect(pagina.locator("[data-categoria=decisoes]")).to_be_enabled()
    pagina.get_by_role("menuitem", name="Decisões").click()
    assert [o.strip() for o in pagina.locator("#lista-decisoes .opcao").all_inner_texts()] == ["call_split\nDecisão"]
    pagina.get_by_role("button", name="Voltar às categorias").click()
    expect(pagina.get_by_role("menuitem", name="Decisões")).to_be_visible()


# ---- o desenho ----


def test_a_decisao_nova_abre_os_ramos_entao_e_senao_lado_a_lado_e_vazios(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    assert titulos(pagina) == ["Decisão"] and resumos(pagina)[0] == "Adicione uma condição"
    entao, senao = ramo(pagina, "entao"), ramo(pagina, "senao")
    expect(entao).to_contain_text("ENTÃO")
    expect(senao).to_contain_text("SENÃO")
    a, b = entao.bounding_box(), senao.bounding_box()
    assert a["x"] + a["width"] <= b["x"] and abs(a["y"] - b["y"]) < 2
    expect(pagina.get_by_text("solte um bloco aqui")).to_have_count(2)
    expect(entao.get_by_text("solte um bloco aqui")).to_be_visible()


def test_ramo_com_bloco_nao_mostra_a_area_tracejada(app, abrir_editor, criar):
    criar("a")
    assert salvar(app, "f", [decisao([G("a")], [])]) is None
    pagina = pronto(abrir_editor("f"), "f")
    expect(ramo(pagina, "entao").get_by_text("solte um bloco aqui")).to_have_count(0)
    expect(ramo(pagina, "senao").get_by_text("solte um bloco aqui")).to_be_visible()
    assert titulos(pagina) == ["Decisão", "a"]


def test_a_decisao_salva_reabre_com_os_ramos_e_as_condicoes(app, abrir_editor, criar):
    criar("a")
    criar("b")
    assert salvar(app, "f", [decisao([G("a")], [decisao([], [G("b")], [aberto("x.exe", True)])], [aberto(), aberto("y.exe")], "ou"), G("b")]) is None
    pagina = pronto(abrir_editor("f"), "f")
    assert resumos(pagina)[0] == "notepad.exe aberto ou y.exe aberto"
    assert resumos(pagina)[2] == "x.exe não aberto"
    expect(ramo(pagina, "senao").locator(".ramo")).to_have_count(2)
    pagina.locator("#fila .selecionar-bloco").first.click()
    expect(pagina.get_by_role("radio", name="Ou")).to_be_checked()
    expect(condicoes(pagina)).to_have_count(2)


# ---- o painel ----


def test_adicionar_condicao_escolher_o_app_e_negar_atualizam_o_cartao(abrir_editor, abertos):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    expect(condicoes(pagina)).to_have_count(0)
    pagina.get_by_role("button", name="Adicionar condição").click()
    expect(condicoes(pagina)).to_have_count(1)
    assert resumos(pagina)[0] == "Escolha o app"
    assert condicoes(pagina).first.get_by_label("App").locator("option").all_inner_texts() == ["Escolha um app", "chrome.exe", "notepad.exe"]
    com_app(pagina, "notepad.exe")
    assert resumos(pagina)[0] == "notepad.exe aberto"
    condicoes(pagina).first.get_by_text("Negar").click()
    assert resumos(pagina)[0] == "notepad.exe não aberto"
    condicoes(pagina).first.get_by_text("Negar").click()
    assert resumos(pagina)[0] == "notepad.exe aberto"


def test_varias_condicoes_com_e_ou_com_ou_e_cada_uma_negavel(abrir_editor, abertos, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    for _ in range(2):
        pagina.get_by_role("button", name="Adicionar condição").click()
    com_app(pagina, "notepad.exe", 0)
    com_app(pagina, "chrome.exe", 1)
    condicoes(pagina).nth(1).get_by_text("Negar").click()
    expect(pagina.get_by_label("E", exact=True)).to_be_checked()
    assert resumos(pagina)[0] == "notepad.exe aberto e chrome.exe não aberto"
    pagina.get_by_text("Ou", exact=True).click()
    assert resumos(pagina)[0] == "notepad.exe aberto ou chrome.exe não aberto"
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [decisao([], [], [aberto("notepad.exe"), aberto("chrome.exe", True)], "ou")]


def test_remover_uma_condicao(abrir_editor, abertos):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    for _ in range(2):
        pagina.get_by_role("button", name="Adicionar condição").click()
    com_app(pagina, "notepad.exe", 0)
    com_app(pagina, "chrome.exe", 1)
    condicoes(pagina).first.get_by_role("button", name="Remover condição").click()
    expect(condicoes(pagina)).to_have_count(1)
    assert resumos(pagina)[0] == "chrome.exe aberto"


def test_o_app_salvo_que_nao_esta_aberto_agora_continua_na_lista(app, abrir_editor, abertos):
    assert salvar(app, "f", [decisao(condicoes=[aberto("fechado.exe")])]) is None
    pagina = pronto(abrir_editor("f"), "f")
    pagina.locator("#fila .selecionar-bloco").click()
    expect(condicoes(pagina).first.get_by_label("App")).to_have_value("fechado.exe")


def test_sem_nenhum_app_aberto_a_lista_so_tem_o_convite(abrir_editor, dispositivo):
    dispositivo.falhar_ao_listar = True
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Adicionar condição").click()
    assert condicoes(pagina).first.get_by_label("App").locator("option").all_inner_texts() == ["Escolha um app"]


# ---- Testar agora ----


@pytest.mark.parametrize("app_escolhido, texto", [("notepad.exe", "Verdadeiro"), ("chrome.exe", "Falso")])
def test_testar_agora_esconde_o_editor_e_mostra_verdadeiro_ou_falso(abrir_editor, dispositivo, editor, app_escolhido, texto):
    dispositivo.abertos = ["notepad.exe", "chrome.exe"]
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Adicionar condição").click()
    com_app(pagina, app_escolhido)
    dispositivo.abertos = [app_escolhido] if texto == "Verdadeiro" else ["notepad.exe"]
    pagina.get_by_role("button", name="Testar agora").click()
    expect(condicoes(pagina).first.locator(".resultado-teste")).to_have_text(texto)
    assert editor.pedidos == ["abrir", "esconder", "mostrar"]


def test_testar_agora_com_a_condicao_negada_inverte_o_resultado(abrir_editor, abertos):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Adicionar condição").click()
    com_app(pagina, "notepad.exe")
    pagina.get_by_role("button", name="Testar agora").click()
    expect(condicoes(pagina).first.locator(".resultado-teste")).to_have_text("Verdadeiro")
    condicoes(pagina).first.get_by_text("Negar").click()
    expect(condicoes(pagina).first.locator(".resultado-teste")).to_have_text("")  # mudou a condição: o resultado de antes não vale
    pagina.get_by_role("button", name="Testar agora").click()
    expect(condicoes(pagina).first.locator(".resultado-teste")).to_have_text("Falso")


def test_testar_agora_sem_app_avisa_e_nao_esconde_o_editor(abrir_editor, abertos, editor):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Adicionar condição").click()
    pagina.get_by_role("button", name="Testar agora").click()
    expect(pagina.locator("#aviso")).to_contain_text("app")
    assert editor.pedidos == ["abrir"]


# ---- salvar ----


def test_salvar_recusa_decisao_sem_condicao_destacando_o_bloco(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    salvar_como(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("condição")
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)
    assert not (tmp_path / "fluxos" / "f.json").exists()


def test_salvar_destaca_o_bloco_incompleto_dentro_do_ramo(abrir_editor, abertos):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Adicionar condição").click()
    com_app(pagina, "notepad.exe")
    ramo(pagina, "senao").get_by_role("button", name="Ramo SENÃO").click()
    adicionar_acao(pagina, "Digitar texto")
    pagina.get_by_label("Texto", exact=True).fill("")
    salvar_como(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("texto")
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)
    expect(ramo(pagina, "senao").locator(".cartao.recusado")).to_have_count(1)


# ---- blocos nos ramos: "+" ----


def test_com_o_ramo_selecionado_o_mais_poe_o_bloco_dentro_dele(abrir_editor, abertos, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Adicionar condição").click()
    com_app(pagina, "notepad.exe")
    ramo(pagina, "entao").get_by_role("button", name="Ramo ENTÃO").click()
    expect(ramo(pagina, "entao")).to_have_attribute("data-selecionado", "")
    adicionar_acao(pagina, "Esperar")
    adicionar_acao(pagina, "Print guardado")  # o bloco selecionado agora é o esperar: entra abaixo dele, no mesmo ramo
    assert ramo(pagina, "entao").locator(".titulo-bloco").all_inner_texts() == ["Esperar", "Print"]
    expect(ramo(pagina, "senao").locator(".bloco")).to_have_count(0)
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [decisao([{"tipo": "esperar", "segundos": 1}, {"tipo": "print"}], [], [aberto("notepad.exe")])]


def test_sem_selecao_o_bloco_vai_para_o_fim_do_fluxo_e_nao_para_um_ramo(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.keyboard.press("Escape")
    adicionar_acao(pagina, "Print guardado")
    assert titulos(pagina) == ["Decisão", "Print"]
    expect(pagina.locator(".ramo .bloco")).to_have_count(0)


def test_abaixo_de_uma_decisao_o_bloco_entra_depois_dos_ramos(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    adicionar_acao(pagina, "Print guardado")
    assert titulos(pagina) == ["Decisão", "Print"]
    expect(pagina.locator(".ramo .bloco")).to_have_count(0)


# ---- blocos nos ramos: arrastar ----


@pytest.fixture
def com_decisao(app, abrir_editor, criar):
    """O fluxo f: a, a decisão (ENTÃO com b, SENÃO vazio) e c."""
    for nome in "abc":
        criar(nome)
    assert salvar(app, "f", [G("a"), decisao([G("b")], []), G("c")]) is None
    return pronto(abrir_editor("f"), "f")


def cartao_de(pagina, nome):
    return pagina.locator(".bloco", has=pagina.locator(".titulo-bloco", has_text=re.compile(f"^{nome}$"))).last


def test_arrastar_um_bloco_para_o_ramo_vazio(com_decisao, tmp_path):
    pagina = com_decisao
    arrastar_para(pagina, cartao_de(pagina, "a"), ramo(pagina, "senao").get_by_text("solte um bloco aqui"))
    assert ramo(pagina, "senao").locator(".titulo-bloco").all_inner_texts() == ["a"]
    assert titulos(pagina) == ["Decisão", "b", "a", "c"]
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["senao"] == [G("a")]


def test_arrastar_de_um_ramo_para_o_outro(com_decisao):
    pagina = com_decisao
    arrastar_para(pagina, cartao_de(pagina, "b"), ramo(pagina, "senao").get_by_text("solte um bloco aqui"))
    assert ramo(pagina, "senao").locator(".titulo-bloco").all_inner_texts() == ["b"]
    expect(ramo(pagina, "entao").get_by_text("solte um bloco aqui")).to_be_visible()


def test_arrastar_um_bloco_para_fora_do_ramo(com_decisao, tmp_path):
    pagina = com_decisao
    arrastar_para(pagina, cartao_de(pagina, "b"), cartao_de(pagina, "c").locator(".cartao"))
    assert titulos(pagina)[:2] == ["a", "Decisão"] and ramo(pagina, "entao").locator(".bloco").count() == 0
    salvar_como(pagina)
    salvo(pagina)
    blocos = fluxo_salvo(tmp_path, "f")["blocos"]
    assert blocos[1]["entao"] == [] and sorted(b.get("nome") for b in blocos if b["tipo"] == "gravacao") == ["a", "b", "c"]


def test_a_decisao_nao_entra_nos_proprios_ramos(com_decisao):
    pagina = com_decisao
    antes = titulos(pagina)
    arrastar_para(pagina, cartao_de(pagina, "Decisão"), ramo(pagina, "senao").get_by_text("solte um bloco aqui"))
    assert titulos(pagina) == antes
    expect(ramo(pagina, "senao").get_by_text("solte um bloco aqui")).to_be_visible()


def test_arrastar_a_decisao_leva_os_blocos_de_dentro(com_decisao):
    pagina = com_decisao
    arrastar_para(pagina, cartao_de(pagina, "Decisão"), cartao_de(pagina, "c").locator(".cartao"))
    assert titulos(pagina) == ["a", "c", "Decisão", "b"]
    assert ramo(pagina, "entao").locator(".titulo-bloco").all_inner_texts() == ["b"]


# ---- apagar ----


def test_apagar_uma_decisao_vazia_nao_pergunta(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Ações de Decisão").click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    expect(pagina.locator("#fila .bloco")).to_have_count(0)


def test_apagar_uma_decisao_com_blocos_pede_confirmacao(com_decisao):
    pagina = com_decisao
    pagina.get_by_role("button", name="Ações de Decisão").click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    janela = pagina.locator("dialog#apagar-decisao")
    expect(janela).to_be_visible()
    janela.get_by_role("button", name="Cancelar").click()
    assert titulos(pagina) == ["a", "Decisão", "b", "c"]
    pagina.get_by_role("button", name="Ações de Decisão").click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    janela.get_by_role("button", name="Apagar").click()
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["a", "c"])


def test_delete_apaga_o_bloco_de_dentro_do_ramo_sem_perguntar(com_decisao):
    pagina = com_decisao
    pagina.locator(".ramo .selecionar-bloco").click()
    pagina.keyboard.press("Delete")
    assert titulos(pagina) == ["a", "Decisão", "c"]
    expect(ramo(pagina, "entao").get_by_text("solte um bloco aqui")).to_be_visible()


def test_duplicar_a_decisao_copia_os_ramos_e_as_condicoes_sem_ligar_as_copias(abrir_editor, abertos):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Adicionar condição").click()
    com_app(pagina, "notepad.exe")
    pagina.get_by_role("button", name="Ações de Decisão").click()
    pagina.get_by_role("menuitem", name="Duplicar").click()
    assert resumos(pagina) == ["notepad.exe aberto", "notepad.exe aberto"]
    condicoes(pagina).first.get_by_text("Negar").click()
    assert sorted(resumos(pagina)) == ["notepad.exe aberto", "notepad.exe não aberto"]
