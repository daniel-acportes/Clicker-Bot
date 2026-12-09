"""O autocompletar de `{` no editor: a lista de variáveis no "Digitar texto" e no nome do print guardado."""

import pytest
from playwright.sync_api import expect

from test_tela_editor import fluxo_salvo, pronto
from test_tela_editor_acoes import adicionar_acao
from test_tela_editor_decisao import salvar_como, salvo
from test_tela_editor_variaveis import abrir_variaveis, criar_variavel, painel


def lista(pagina):
    return pagina.get_by_role("listbox")


def opcoes(pagina):
    return lista(pagina).get_by_role("option")


def campo_texto(pagina):
    return pagina.get_by_label("Texto", exact=True)


def com_variaveis(abrir_editor, acao="Digitar texto"):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "Contagem", Valor="1")
    criar_variavel(pagina, "conta", Valor="2")
    criar_variavel(pagina, "nome", "string", Valor="x")
    criar_variavel(pagina, "itens", "int", "Lista", Itens="1\n2")
    painel(pagina).get_by_role("button", name="Fechar o painel").click()
    adicionar_acao(pagina, acao)
    return pagina


def abrir_lista(pagina, texto="{"):
    campo = campo_texto(pagina)
    campo.focus()
    pagina.keyboard.type(texto)
    return campo


def test_chave_abre_a_lista_so_com_as_variaveis_sem_os_arrays(abrir_editor):
    pagina = com_variaveis(abrir_editor)
    campo = abrir_lista(pagina)
    expect(lista(pagina)).to_be_visible()
    assert [o.split()[0] for o in opcoes(pagina).all_inner_texts()] == ["Contagem", "conta", "nome"]
    expect(campo).to_have_attribute("aria-expanded", "true")
    expect(campo).to_have_attribute("role", "combobox")


def test_continuar_digitando_filtra_pelo_comeco_sem_diferenciar_maiusculas(abrir_editor):
    pagina = com_variaveis(abrir_editor)
    abrir_lista(pagina, "{CON")
    assert [o.split()[0] for o in opcoes(pagina).all_inner_texts()] == ["Contagem", "conta"]
    pagina.keyboard.type("TA")
    assert [o.split()[0] for o in opcoes(pagina).all_inner_texts()] == ["Contagem", "conta"]
    pagina.keyboard.type("G")
    assert [o.split()[0] for o in opcoes(pagina).all_inner_texts()] == ["Contagem"]


def test_nenhum_nome_bate_fecha_a_lista_sem_mexer_no_texto(abrir_editor):
    pagina = com_variaveis(abrir_editor)
    campo = abrir_lista(pagina, "{zz")
    expect(lista(pagina)).to_be_hidden()
    expect(campo).to_have_value("{zz")
    expect(campo).to_have_attribute("aria-expanded", "false")


def test_setas_mudam_a_escolha_e_o_campo_anuncia_a_opcao_ativa(abrir_editor):
    pagina = com_variaveis(abrir_editor)
    campo = abrir_lista(pagina)
    expect(opcoes(pagina).nth(0)).to_have_attribute("aria-selected", "true")
    expect(campo).to_have_attribute("aria-activedescendant", opcoes(pagina).nth(0).get_attribute("id"))
    pagina.keyboard.press("ArrowDown")
    expect(opcoes(pagina).nth(1)).to_have_attribute("aria-selected", "true")
    expect(opcoes(pagina).nth(0)).to_have_attribute("aria-selected", "false")
    expect(campo).to_have_attribute("aria-activedescendant", opcoes(pagina).nth(1).get_attribute("id"))
    pagina.keyboard.press("ArrowUp")
    pagina.keyboard.press("ArrowUp")
    expect(opcoes(pagina).nth(2)).to_have_attribute("aria-selected", "true")  # dá a volta


@pytest.mark.parametrize("tecla", ["Enter", "Tab"])
def test_enter_ou_tab_inserem_no_lugar_do_que_foi_digitado_e_o_bloco_recebe(abrir_editor, tmp_path, tecla):
    pagina = com_variaveis(abrir_editor)
    campo = abrir_lista(pagina, "oi {co")
    pagina.keyboard.press("ArrowDown")
    pagina.keyboard.press(tecla)
    expect(campo).to_have_value("oi {conta}")
    expect(lista(pagina)).to_be_hidden()
    expect(campo).to_be_focused()
    pagina.keyboard.type("!")  # o cursor ficou depois do }
    expect(campo).to_have_value("oi {conta}!")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["texto"] == "oi {conta}!"


def test_inserir_no_meio_do_texto_mantem_o_que_vem_depois(abrir_editor):
    pagina = com_variaveis(abrir_editor)
    campo = campo_texto(pagina)
    campo.fill("ab cd")
    campo.focus()
    for _ in range(2):
        pagina.keyboard.press("ArrowLeft")
    pagina.keyboard.type("{n")
    pagina.keyboard.press("Enter")
    expect(campo).to_have_value("ab {nome}cd")


def test_clique_insere(abrir_editor):
    pagina = com_variaveis(abrir_editor)
    campo = abrir_lista(pagina)
    opcoes(pagina).nth(2).click()
    expect(campo).to_have_value("{nome}")
    expect(lista(pagina)).to_be_hidden()
    expect(campo).to_be_focused()


def test_esc_fecha_a_lista_sem_perder_o_texto_e_sem_fechar_o_painel(abrir_editor):
    pagina = com_variaveis(abrir_editor)
    campo = abrir_lista(pagina, "a{c")
    pagina.keyboard.press("Escape")
    expect(lista(pagina)).to_be_hidden()
    expect(campo).to_have_value("a{c")
    expect(campo).to_be_visible()
    pagina.keyboard.press("Enter")  # sem a lista, o Enter não insere
    expect(campo).to_have_value("a{c")


def test_sem_variaveis_a_lista_nao_abre(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Digitar texto")
    abrir_lista(pagina)
    expect(lista(pagina)).to_be_hidden()


def test_so_arrays_no_fluxo_a_lista_nao_abre(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "itens", "int", "Lista", Itens="1\n2")
    painel(pagina).get_by_role("button", name="Fechar o painel").click()
    adicionar_acao(pagina, "Digitar texto")
    abrir_lista(pagina)
    expect(lista(pagina)).to_be_hidden()


def test_o_nome_do_print_guardado_tambem_autocompleta(abrir_editor, tmp_path):
    pagina = com_variaveis(abrir_editor, "Print guardado")
    pagina.get_by_role("button", name="Print. Print guardado").click()
    campo = pagina.get_by_label("Nome do arquivo (opcional)")
    campo.focus()
    pagina.keyboard.type("foto {n")
    expect(lista(pagina)).to_be_visible()
    pagina.keyboard.press("Enter")
    expect(campo).to_have_value("foto {nome}")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["nome"] == "foto {nome}"


def test_o_nome_do_print_temporario_nao_autocompleta(abrir_editor):
    pagina = com_variaveis(abrir_editor, "Print guardado")
    pagina.get_by_role("button", name="Print. Print guardado").click()
    pagina.get_by_role("radio", name="Temporário").check()
    pagina.get_by_label("Nome do print temporário").focus()
    pagina.keyboard.type("{")
    expect(lista(pagina)).to_be_hidden()


def test_a_lista_serve_nos_dois_temas(abrir_editor):
    pagina = com_variaveis(abrir_editor)
    for tema in ("dark", "light"):
        pagina.evaluate("t => document.documentElement.dataset.theme = t", tema)
        campo_texto(pagina).fill("")
        abrir_lista(pagina)
        expect(lista(pagina)).to_be_visible()
        fundo = lista(pagina).evaluate("e => getComputedStyle(e).backgroundColor")
        assert fundo != "rgba(0, 0, 0, 0)"
        pagina.keyboard.press("Escape")
