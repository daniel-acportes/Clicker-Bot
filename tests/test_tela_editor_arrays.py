"""Arrays no painel de variáveis do editor: lista, junção, percorrer, apagar e renomear."""

from playwright.sync_api import expect

from test_arrays import juncao, lista, percorre
from test_tela_editor import fluxo_salvo, pronto
from test_tela_editor_acoes import adicionar_acao
from test_tela_editor_decisao import adicionar_decisao, condicoes, salvar_como, salvo
from test_tela_editor_variaveis import abrir_variaveis, criar_variavel, painel, ver_nomes, ver_resumos
from test_variaveis import fixa


def nova(pagina, nome, tipo, regra, **campos):
    criar_variavel(pagina, nome, tipo, regra, **campos)


def percorrer(pagina, nome, tipo, array, ordem="progressivo"):
    p = painel(pagina)
    p.get_by_role("button", name="Nova variável").click()
    p.get_by_label("Nome da variável").fill(nome)
    p.get_by_label("Tipo", exact=True).select_option(tipo)
    p.get_by_role("radio", name="Percorrer array").check()
    p.get_by_label("Array", exact=True).select_option(array)
    p.get_by_label("Ordem").select_option(ordem)
    p.get_by_role("button", name="Salvar variável").click()


def abrir_edicao(pagina, nome):
    painel(pagina).get_by_role("button", name=f"Editar {nome}").click()


def test_lista_digitada_mostra_o_resumo_e_salva_com_cada_item_no_tipo(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    nova(pagina, "a", "int", "Lista", Itens="2\n3\n6\n4\n8\n1")
    nova(pagina, "d", "double", "Lista", Itens="1,5\n2")
    nova(pagina, "s", "string", "Lista", Itens="um, dois\n\ntrês")
    nova(pagina, "dt", "date", "Lista", Itens="05/03/26\n06/03/26")
    ver_resumos(pagina, ["array int · 2, 3, 6, 4, 8, 1", "array double · 1,5, 2", "array string · um, dois, três", "array date · 05/03/26, 06/03/26"])
    adicionar_acao(pagina, "Digitar texto")
    pagina.get_by_label("Texto", exact=True).fill("x")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["variaveis"] == [lista("a", [2, 3, 6, 4, 8, 1]), lista("d", [1.5, 2], "double"), lista("s", ["um, dois", "três"], "string"), lista("dt", ["05/03/26", "06/03/26"], "date")]


def test_item_ruim_e_recusado_com_o_motivo_e_nada_e_criado(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    nova(pagina, "a", "int", "Lista", Itens="2\nx\n3")
    expect(pagina.locator("#erro-variavel")).to_contain_text("inteiros")
    painel(pagina).get_by_label("Itens").fill("")
    painel(pagina).get_by_role("button", name="Salvar variável").click()
    expect(pagina.locator("#erro-variavel")).to_contain_text("1 a 1000")
    ver_nomes(pagina, [])


def test_juncao_e_percorrer_salvam_e_o_formulario_so_oferece_arrays_do_tipo(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    nova(pagina, "a", "int", "Lista", Itens="1\n2")
    nova(pagina, "b", "int", "Lista", Itens="3")
    nova(pagina, "t", "string", "Lista", Itens="x")
    nova(pagina, "j", "int", "Junção", Arrays_a_juntar="b, a")
    p = painel(pagina)
    p.get_by_role("button", name="Nova variável").click()
    p.get_by_role("radio", name="Percorrer array").check()
    assert p.get_by_label("Array", exact=True).locator("option").all_inner_texts() == ["Escolha o array", "a", "b", "j"]
    p.get_by_role("button", name="Cancelar").click()
    percorrer(pagina, "n", "int", "j", "regressivo")
    ver_resumos(pagina, ["array int · 1, 2", "array int · 3", "array string · x", "array int · junção de b + a", "int · percorre j, regressiva"])
    adicionar_acao(pagina, "Digitar texto")
    pagina.get_by_label("Texto", exact=True).fill("x")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["variaveis"][3:] == [juncao("j", ["b", "a"]), percorre("n", "j", "regressivo")]


def test_juntar_um_array_a_si_mesmo_e_recusado_com_o_motivo(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    nova(pagina, "a", "int", "Lista", Itens="1")
    nova(pagina, "j", "int", "Junção", Arrays_a_juntar="a, a")
    nova(pagina, "k", "int", "Junção", Arrays_a_juntar="a, j")
    abrir_edicao(pagina, "j")
    painel(pagina).get_by_label("Arrays a juntar").fill("a, k")
    painel(pagina).get_by_role("button", name="Salvar variável").click()
    expect(pagina.locator("#erro-variavel")).to_contain_text("a si mesmo")


def test_array_nao_tem_proximo_valor_nem_aparece_na_condicao_e_a_string_so_percorre(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    nova(pagina, "a", "int", "Lista", Itens="1\n2")
    percorrer(pagina, "n", "int", "a")
    expect(painel(pagina).get_by_role("button", name="Adicionar Próximo valor de a")).to_be_hidden()
    expect(painel(pagina).get_by_role("button", name="Adicionar Próximo valor de n")).to_be_visible()
    p = painel(pagina)
    p.get_by_role("button", name="Nova variável").click()
    p.get_by_label("Tipo", exact=True).select_option("string")
    for regra in ("Progressiva", "Regressiva", "Aleatória"):
        expect(p.get_by_role("radio", name=regra)).to_be_hidden()
    for regra in ("Fixa", "Lista", "Junção", "Percorrer array"):
        expect(p.get_by_role("radio", name=regra)).to_be_visible()
    p.get_by_role("button", name="Cancelar").click()
    p.get_by_role("button", name="Fechar o painel").click()
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Condição de variável").click()
    assert condicoes(pagina).first.get_by_label("Variável", exact=True).locator("option").all_inner_texts() == ["Escolha a variável", "n"]


def test_apagar_array_usado_e_recusado_listando_onde_e_renomear_troca_nos_usos(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    nova(pagina, "a", "int", "Lista", Itens="1")
    nova(pagina, "b", "int", "Lista", Itens="2")
    nova(pagina, "j", "int", "Junção", Arrays_a_juntar="a, b")
    percorrer(pagina, "n", "int", "a")
    painel(pagina).get_by_role("button", name="Apagar a", exact=True).click()
    recusa = pagina.locator("#recusa-variavel")
    expect(recusa).to_be_visible()
    expect(recusa.locator("li")).to_have_text(["Junção do array j", "Variável n, que percorre o array"])
    ver_nomes(pagina, ["a", "b", "j", "n"])
    abrir_edicao(pagina, "a")
    painel(pagina).get_by_label("Nome da variável").fill("lista_a")
    painel(pagina).get_by_role("button", name="Salvar variável").click()
    ver_resumos(pagina, ["array int · 1", "array int · 2", "array int · junção de lista_a + b", "int · percorre lista_a, progressiva"])
    assert pagina.evaluate("() => estado.variaveis.slice(2)") == [juncao("j", ["lista_a", "b"]), percorre("n", "lista_a")]
