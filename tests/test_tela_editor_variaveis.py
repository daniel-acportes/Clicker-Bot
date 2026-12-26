"""As variáveis no editor: a torre, o painel de variáveis (criar, editar, renomear, apagar), o bloco "Próximo valor", `{nome}` nos textos e a condição de variável."""

from playwright.sync_api import expect

from conftest import salvar
from test_decisao import decisao, texto
from test_tela_editor import fluxo_salvo, pronto, titulos
from test_tela_editor_acoes import adicionar_acao, resumos
from test_tela_editor_decisao import adicionar_decisao, condicoes, salvar_como, salvo
from test_variaveis import aleatoria, compara, fixa, progressiva, proximo


def painel(pagina):
    return pagina.locator("#painel-variaveis")


def abrir_variaveis(pagina):
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Variáveis").click()
    expect(pagina.locator("#torre")).to_be_hidden()
    expect(painel(pagina)).to_be_visible()


def criar_variavel(pagina, nome, tipo="int", regra="Fixa", Casas_decimais=None, Formato_do_numero=None, **campos):
    """Preenche o formulário do painel e salva; `campos`: rótulo (com _ no lugar de espaço) -> valor."""
    p = painel(pagina)
    p.get_by_role("button", name="Nova variável").click()
    p.get_by_label("Nome da variável").fill(nome)
    p.get_by_label("Tipo", exact=True).select_option(tipo)
    p.get_by_role("radio", name=regra).check()
    if Casas_decimais:
        p.get_by_label("Casas decimais").select_option(Casas_decimais)
    if Formato_do_numero:
        p.get_by_label("Formato do número").select_option(Formato_do_numero)
    for rotulo, valor in campos.items():
        p.get_by_label(rotulo.replace("_", " ").replace("Limite opcional", "Limite (opcional)"), exact=True).fill(valor)
    p.get_by_role("button", name="Salvar variável").click()


def ver_resumos(pagina, esperado):
    expect(painel(pagina).locator(".variavel .resumo-bloco")).to_have_text(esperado)


def ver_nomes(pagina, esperado):
    expect(painel(pagina).locator(".variavel .titulo-bloco")).to_have_text(esperado)


# ---- a torre e o painel ----


def test_variaveis_na_torre_abre_o_painel_de_variaveis_do_fluxo(abrir_editor):
    pagina = pronto(abrir_editor())
    pagina.get_by_role("button", name="Adicionar bloco").click()
    expect(pagina.locator("[data-categoria=variaveis]")).to_be_enabled()
    pagina.get_by_role("menuitem", name="Variáveis").click()
    expect(painel(pagina)).to_be_visible()
    expect(painel(pagina).get_by_text("Nenhuma variável ainda")).to_be_visible()
    expect(pagina.locator("#form-variavel")).to_be_hidden()
    painel(pagina).get_by_role("button", name="Fechar o painel").click()
    expect(painel(pagina)).to_be_hidden()


def test_criar_variaveis_de_cada_regra_mostra_o_resumo_e_salva_no_fluxo(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "fixa", Valor="5")
    criar_variavel(pagina, "sobe", "double", "Progressiva", Valor_inicial="0,5", Passo="0,25", Limite_opcional="2")
    criar_variavel(pagina, "desce", "int", "Regressiva", Valor_inicial="10", Passo="2")
    criar_variavel(pagina, "sorte", "int", "Aleatória", Mínimo="1", Máximo="6")
    ver_nomes(pagina, ["fixa", "sobe", "desce", "sorte"])
    ver_resumos(pagina, ["int · fixa em 5", "double · progressiva de 0,5, +0,25, até 2", "int · regressiva de 10, -2", "int · aleatória de 1 a 6"])
    adicionar_acao(pagina, "Digitar texto")
    pagina.get_by_label("Texto", exact=True).fill("{fixa}")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["variaveis"] == [
        fixa("fixa", 5), progressiva("sobe", 0.5, 0.25, 2, "double"), progressiva("desce", 10, 2, None, regra="regressivo"), aleatoria("sorte", 1, 6),
    ]


def test_o_formulario_so_mostra_os_campos_da_regra(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    p = painel(pagina)
    p.get_by_role("button", name="Nova variável").click()
    expect(p.get_by_label("Valor", exact=True)).to_be_visible()
    expect(p.get_by_label("Passo")).to_be_hidden()
    p.get_by_role("radio", name="Progressiva").check()
    expect(p.get_by_label("Valor", exact=True)).to_be_hidden()
    for rotulo in ("Valor inicial", "Passo", "Limite (opcional)"):
        expect(p.get_by_label(rotulo, exact=True)).to_be_visible()
    p.get_by_role("radio", name="Aleatória").check()
    expect(p.get_by_label("Mínimo")).to_be_visible()
    expect(p.get_by_label("Passo")).to_be_hidden()


def test_nome_ruim_ou_repetido_e_recusado_acima_dos_botoes_sem_fechar_o_formulario(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "Total", Valor="1")
    for nome, trecho in (("1a", "letra"), ("a b", "letra"), ("total", "Já existe")):
        criar_variavel(pagina, nome, Valor="1")
        expect(pagina.locator("#erro-variavel")).to_contain_text(trecho)
        assert pagina.locator("#erro-variavel").bounding_box()["y"] < pagina.get_by_role("button", name="Salvar variável").bounding_box()["y"]
        expect(pagina.locator("#form-variavel")).to_be_visible()
        painel(pagina).get_by_role("button", name="Cancelar").click()
    ver_nomes(pagina, ["Total"])


def test_valor_fora_da_regra_e_recusado_com_o_motivo(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "x", "int", "Progressiva", Valor_inicial="1", Passo="0")
    expect(pagina.locator("#erro-variavel")).to_contain_text("passo")
    painel(pagina).get_by_label("Passo").fill("1")
    painel(pagina).get_by_label("Valor inicial").fill("1,5")
    painel(pagina).get_by_role("button", name="Salvar variável").click()
    expect(pagina.locator("#erro-variavel")).to_contain_text("inteiros")
    painel(pagina).get_by_label("Valor inicial").fill("1")
    painel(pagina).get_by_role("button", name="Salvar variável").click()
    expect(pagina.locator("#form-variavel")).to_be_hidden()
    ver_nomes(pagina, ["x"])


def test_editar_muda_a_regra_e_os_valores(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "x", Valor="1")
    painel(pagina).get_by_role("button", name="Editar x").click()
    expect(painel(pagina).get_by_label("Nome da variável")).to_have_value("x")
    expect(painel(pagina).get_by_label("Valor", exact=True)).to_have_value("1")
    painel(pagina).get_by_role("radio", name="Regressiva").check()
    painel(pagina).get_by_label("Valor inicial").fill("9")
    painel(pagina).get_by_label("Passo").fill("3")
    painel(pagina).get_by_label("Limite (opcional)").fill("0")
    painel(pagina).get_by_role("button", name="Salvar variável").click()
    ver_resumos(pagina, ["int · regressiva de 9, -3, até 0"])
    adicionar_acao(pagina, "Esperar")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["variaveis"] == [progressiva("x", 9, 3, 0, regra="regressivo")]


# ---- o bloco Próximo valor ----


def test_so_variavel_que_muda_oferece_o_proximo_valor_e_o_bloco_entra_na_fila(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "fixa", Valor="1")
    criar_variavel(pagina, "n", "int", "Progressiva", Valor_inicial="1", Passo="1")
    expect(painel(pagina).get_by_role("button", name="Adicionar Próximo valor de fixa")).to_have_count(0)
    painel(pagina).get_by_role("button", name="Adicionar Próximo valor de n").click()
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text(["de n"])
    assert titulos(pagina) == ["Próximo valor"]
    expect(painel(pagina)).to_be_visible()  # o painel segue aberto: dá para pôr mais de um
    painel(pagina).get_by_role("button", name="Adicionar Próximo valor de n").click()
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["Próximo valor", "Próximo valor"])
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [proximo("n"), proximo("n")]


def test_o_proximo_valor_entra_abaixo_do_bloco_selecionado(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Esperar")
    adicionar_acao(pagina, "Rolar")
    pagina.locator("#fila .bloco").first.get_by_role("button", name="Esperar", exact=False).first.click()
    abrir_variaveis(pagina)
    criar_variavel(pagina, "n", "int", "Progressiva", Valor_inicial="1", Passo="1")
    painel(pagina).get_by_role("button", name="Adicionar Próximo valor de n").click()
    expect(pagina.locator("#fila .titulo-bloco")).to_have_text(["Esperar", "Próximo valor", "Rolar"])


def test_clicar_no_bloco_proximo_valor_abre_o_painel_do_bloco_e_fecha_o_de_variaveis(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "n", "int", "Progressiva", Valor_inicial="1", Passo="1")
    painel(pagina).get_by_role("button", name="Adicionar Próximo valor de n").click()
    pagina.get_by_role("button", name="Próximo valor. de n").click()
    expect(pagina.locator("#painel")).to_be_visible()
    expect(painel(pagina)).to_be_hidden()
    expect(pagina.locator("#painel .alvo-titulo")).to_have_text("Próximo valor")


# ---- {nome} no texto e no nome do print ----


def test_nome_do_print_e_opcional_e_so_vai_ao_arquivo_quando_escrito(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "n", Valor="1")
    adicionar_acao(pagina, "Print guardado")
    pagina.get_by_role("button", name="Print. Print guardado").click()
    assert resumos(pagina) == ["Print guardado"]
    pagina.get_by_label("Nome do arquivo").fill("foto {n}")
    assert resumos(pagina) == ["Print guardado 'foto {n}'"]
    adicionar_acao(pagina, "Print guardado")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "print", "nome": "foto {n}"}, {"tipo": "print"}]


def test_nome_de_variavel_que_nao_existe_no_texto_impede_salvar_e_marca_o_cartao(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Digitar texto")
    pagina.get_by_label("Texto", exact=True).fill("oi {sumiu}")
    salvar_como(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("sumiu")
    expect(pagina.locator(".cartao.recusado")).to_have_count(1)
    assert not (tmp_path / "fluxos" / "f.json").exists()


# ---- apagar e renomear ----


def com_fluxo_de_variaveis(app, abrir_editor):
    assert salvar(app, "f", [texto("a {n}"), proximo("n"), decisao([texto("{n} e {m}")], [], [compara("n", "<", outra="m")])], variaveis=[progressiva("n"), fixa("m", 9), fixa("livre", 0)]) is None
    return pronto(abrir_editor("f"), "f")


def test_o_painel_mostra_as_variaveis_do_fluxo_salvo(app, abrir_editor):
    pagina = com_fluxo_de_variaveis(app, abrir_editor)
    abrir_variaveis(pagina)
    ver_nomes(pagina, ["n", "m", "livre"])


def test_apagar_variavel_em_uso_e_recusado_listando_onde(app, abrir_editor):
    pagina = com_fluxo_de_variaveis(app, abrir_editor)
    abrir_variaveis(pagina)
    painel(pagina).get_by_role("button", name="Apagar n").click()
    recusa = pagina.locator("#recusa-variavel")
    expect(recusa).to_contain_text("n")
    assert recusa.locator("li").all_inner_texts() == [
        "Digitar texto (bloco 1)", "Próximo valor (bloco 2)", "Condição da decisão (bloco 3)", "Digitar texto (bloco 3 › ENTÃO › 1)",
    ]
    expect(pagina.locator("dialog[open]")).to_have_count(0)
    ver_nomes(pagina, ["n", "m", "livre"])


def test_apagar_variavel_sem_uso_pede_confirmacao_em_tom_de_perigo(app, abrir_editor, tmp_path):
    pagina = com_fluxo_de_variaveis(app, abrir_editor)
    abrir_variaveis(pagina)
    painel(pagina).get_by_role("button", name="Apagar livre").click()
    janela = pagina.locator("dialog#apagar-decisao[open]")
    expect(janela).to_have_class("perigo")
    janela.get_by_role("button", name="Cancelar").click()
    ver_nomes(pagina, ["n", "m", "livre"])
    painel(pagina).get_by_role("button", name="Apagar livre").click()
    janela.get_by_role("button", name="Apagar").click()
    ver_nomes(pagina, ["n", "m"])
    salvar_como(pagina, "f")
    salvo(pagina)
    assert [v["nome"] for v in fluxo_salvo(tmp_path, "f")["variaveis"]] == ["n", "m"]


def test_renomear_troca_o_nome_nos_blocos_textos_e_condicoes(app, abrir_editor, tmp_path):
    pagina = com_fluxo_de_variaveis(app, abrir_editor)
    abrir_variaveis(pagina)
    painel(pagina).get_by_role("button", name="Editar n").click()
    painel(pagina).get_by_label("Nome da variável").fill("total")
    painel(pagina).get_by_role("button", name="Salvar variável").click()
    ver_nomes(pagina, ["total", "m", "livre"])
    expect(pagina.locator("#fila .resumo-bloco").nth(0)).to_have_text("Digitar 'a {total}'")
    expect(pagina.locator("#fila .resumo-bloco").nth(1)).to_have_text("de total")
    pagina.keyboard.press("Control+s")
    salvo(pagina)
    salvo_ = fluxo_salvo(tmp_path, "f")
    assert salvo_["blocos"] == [texto("a {total}"), proximo("total"), decisao([texto("{total} e {m}")], [], [compara("total", "<", outra="m")])]
    assert salvo_["variaveis"][0]["nome"] == "total"


def test_renomear_para_um_nome_que_ja_existe_e_recusado(app, abrir_editor):
    pagina = com_fluxo_de_variaveis(app, abrir_editor)
    abrir_variaveis(pagina)
    painel(pagina).get_by_role("button", name="Editar n").click()
    painel(pagina).get_by_label("Nome da variável").fill("M")
    painel(pagina).get_by_role("button", name="Salvar variável").click()
    expect(pagina.locator("#erro-variavel")).to_contain_text("Já existe")
    assert resumos(pagina)[0] == "Digitar 'a {n}'"


# ---- a condição de variável ----


def test_condicao_de_variavel_compara_com_valor_fixo_ou_com_outra_variavel(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "n", "int", "Progressiva", Valor_inicial="1", Passo="1")
    criar_variavel(pagina, "limite", Valor="9")
    adicionar_decisao(pagina)
    assert resumos(pagina)[0] == "Adicione uma condição"
    pagina.get_by_role("button", name="Condição de variável").click()
    c = condicoes(pagina).first
    assert resumos(pagina)[0] == "Escolha a variável"
    c.get_by_label("Variável", exact=True).select_option("n")
    c.get_by_label("Operador").select_option("≥")
    c.get_by_label("Valor", exact=True).fill("3,5")
    assert resumos(pagina)[0] == "n ≥ 3,5"
    expect(c.get_by_role("button", name="Testar agora")).to_be_hidden()
    pagina.get_by_role("button", name="Condição de variável").click()
    c2 = condicoes(pagina).nth(1)
    c2.get_by_label("Variável", exact=True).select_option("n")
    c2.get_by_label("Operador").select_option("≠")
    c2.get_by_role("radio", name="Comparar com outra variável").check()
    c2.get_by_label("Outra variável", exact=True).select_option("limite")
    c2.get_by_text("Negar").click()
    assert resumos(pagina)[0] == "n ≥ 3,5 e não n ≠ limite"
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["condicoes"] == [compara("n", "≥", 3.5), compara("n", "≠", outra="limite", negar=True)]


def test_a_condicao_de_variavel_reabre_do_arquivo(app, abrir_editor):
    assert salvar(app, "f", [decisao([texto("a")], [], [compara("n", "≤", 2)])], variaveis=[fixa("n")]) is None
    pagina = pronto(abrir_editor("f"), "f")
    assert resumos(pagina)[0] == "n ≤ 2"
    pagina.get_by_role("button", name="Decisão.").click()
    c = condicoes(pagina).first
    expect(c.get_by_label("Variável", exact=True)).to_have_value("n")
    expect(c.get_by_label("Operador")).to_have_value("≤")
    expect(c.get_by_label("Valor", exact=True)).to_have_value("2")


def test_repetir_ate_tambem_aceita_a_condicao_de_variavel(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "n", "int", "Progressiva", Valor_inicial="1", Passo="1")
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Laços").click()
    pagina.get_by_role("button", name="Adicionar Repetir até", exact=True).click()
    pagina.get_by_role("button", name="Condição de variável").click()
    c = condicoes(pagina).first
    c.get_by_label("Variável", exact=True).select_option("n")
    c.get_by_label("Valor", exact=True).fill("5")
    assert resumos(pagina)[0] == "até n = 5"


# ---- casas decimais ----


def test_casas_decimais_so_na_double_comeca_em_2_e_vai_ao_arquivo(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    p = painel(pagina)
    p.get_by_role("button", name="Nova variável").click()
    casas = p.get_by_label("Casas decimais")
    expect(casas).to_be_hidden()
    p.get_by_label("Tipo", exact=True).select_option("double")
    expect(casas).to_have_value("2")
    p.get_by_role("button", name="Cancelar").click()
    criar_variavel(pagina, "a", "double", Valor="0,5")
    criar_variavel(pagina, "b", "double", Casas_decimais="5", Valor="0,00001")
    ver_resumos(pagina, ["double · fixa em 0,5", "double · fixa em 0,00001"])
    p.get_by_role("button", name="Editar b").click()
    expect(casas).to_have_value("5")
    p.get_by_role("button", name="Salvar variável").click()
    adicionar_acao(pagina, "Esperar")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["variaveis"] == [fixa("a", 0.5, "double"), fixa("b", 0.00001, "double") | {"casas": 5}]


# ---- formato do número ----


def test_o_formato_comeca_em_numero_so_nas_numericas_e_guarda_o_texto(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    p = painel(pagina)
    p.get_by_role("button", name="Nova variável").click()
    formato = p.get_by_label("Formato do número")
    expect(formato).to_have_value("numero")
    p.get_by_label("Tipo", exact=True).select_option("string")
    expect(formato).to_be_hidden()
    p.get_by_role("button", name="Cancelar").click()
    criar_variavel(pagina, "ouro", Formato_do_numero="letras", Valor="1,5M")
    ver_resumos(pagina, ["int · letras · fixa em 1,5M"])
    adicionar_acao(pagina, "Esperar")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["variaveis"] == [fixa("ouro", "1,5M") | {"formato": "letras"}]


def test_a_condicao_de_variavel_em_letras_guarda_o_texto(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "ouro", Formato_do_numero="letras", Valor="1M")
    painel(pagina).get_by_role("button", name="Fechar o painel").click()
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Condição de variável").click()
    pagina.get_by_label("Variável", exact=True).select_option("ouro")
    pagina.locator("#condicoes").get_by_label("Valor", exact=True).fill("5Qa")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["condicoes"][0]["valor"] == "5Qa"


def test_a_pagina_e_o_app_aceitam_e_recusam_os_mesmos_textos(abrir_editor, app):
    pagina = pronto(abrir_editor())
    for escrito in ("1M", "1,5B", "1.5B", "5Qa", "10k", "2 × 10^6", "2e6", "5m", "x", "", "1,5"):
        lido = pagina.evaluate("t => lerTexto(t, 'valor', 'int', 'letras')", escrito)
        v = {"nome": "n", "tipo": "int", "regra": "fixo", "valor": lido, "formato": "letras"}
        do_python = app.motivo_da_variavel(v | {"valor": escrito.strip() or None}, []) is None
        assert (app.motivo_da_variavel(v, []) is None) == do_python, escrito
