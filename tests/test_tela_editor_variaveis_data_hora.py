"""String, Date e Time no painel de variáveis e na condição de variável do editor."""

from playwright.sync_api import expect

from test_decisao import decisao, texto  # noqa: F401
from test_tela_editor import fluxo_salvo, pronto
from test_tela_editor_acoes import adicionar_acao, resumos
from test_tela_editor_decisao import adicionar_decisao, condicoes, salvar_como, salvo
from test_tela_editor_variaveis import abrir_variaveis, criar_variavel, painel, ver_resumos
from test_variaveis import compara, fixa
from test_variaveis_data_hora import data, hora


def test_criar_string_date_e_time_mostra_o_resumo_e_salva_como_texto(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "s", "string", "Fixa", Valor="1,5 e {x}")
    criar_variavel(pagina, "hj", "date", "Fixa", Valor="hoje")
    criar_variavel(pagina, "d", "date", "Progressiva", Valor_inicial="30/12/26", Passo="2", Limite_opcional="05/01/27")
    painel(pagina).get_by_role("button", name="Nova variável").click()
    painel(pagina).get_by_label("Nome da variável").fill("h")
    painel(pagina).get_by_label("Tipo", exact=True).select_option("time")
    painel(pagina).get_by_role("radio", name="Regressiva").check()
    painel(pagina).get_by_label("Valor inicial").fill("agora")
    painel(pagina).get_by_label("Passo", exact=True).fill("30")
    painel(pagina).get_by_label("Contar em").select_option("minutos")
    painel(pagina).get_by_role("button", name="Salvar variável").click()
    criar_variavel(pagina, "a", "time", "Aleatória", Mínimo="10:00:00", Máximo="11:30:15")
    ver_resumos(pagina, [
        "string · fixa em 1,5 e {x}", "date · fixa em hoje", "date · progressiva de 30/12/26, +2 dias, até 05/01/27",
        "time · regressiva de agora, -30 minutos", "time · aleatória de 10:00:00 a 11:30:15",
    ])  # fmt: skip
    adicionar_acao(pagina, "Digitar texto")
    pagina.get_by_label("Texto", exact=True).fill("{s} {hj}")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["variaveis"] == [
        fixa("s", "1,5 e {x}", "string"), data("hj", valor="hoje"), data("d", "progressivo", inicial="30/12/26", passo=2, limite="05/01/27"),
        hora("h", "regressivo", inicial="agora", passo=30, unidade="minutos", limite=None), hora("a", "aleatorio", minimo="10:00:00", maximo="11:30:15"),
    ]  # fmt: skip


def test_o_formulario_so_oferece_o_que_o_tipo_aceita(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    p = painel(pagina)
    p.get_by_role("button", name="Nova variável").click()
    expect(p.get_by_label("Contar em")).to_be_hidden()
    p.get_by_label("Tipo", exact=True).select_option("string")
    for regra in ("Progressiva", "Regressiva", "Aleatória"):
        expect(p.get_by_role("radio", name=regra)).to_be_hidden()
    expect(p.get_by_role("radio", name="Fixa")).to_be_checked()
    p.get_by_label("Tipo", exact=True).select_option("time")
    p.get_by_role("radio", name="Progressiva").check()
    expect(p.get_by_label("Contar em")).to_be_visible()
    p.get_by_role("radio", name="Aleatória").check()
    expect(p.get_by_label("Contar em")).to_be_hidden()


def test_data_e_hora_invalidas_sao_recusadas_com_o_motivo(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "d", "date", "Fixa", Valor="31/02/26")
    expect(pagina.locator("#erro-variavel")).to_contain_text("dd/mm/aa")
    painel(pagina).get_by_label("Tipo", exact=True).select_option("time")
    painel(pagina).get_by_label("Valor", exact=True).fill("25:00:00")
    painel(pagina).get_by_role("button", name="Salvar variável").click()
    expect(pagina.locator("#erro-variavel")).to_contain_text("hh:mm:ss")
    painel(pagina).get_by_label("Valor", exact=True).fill("23:59:59")
    painel(pagina).get_by_role("button", name="Salvar variável").click()
    ver_resumos(pagina, ["time · fixa em 23:59:59"])


def test_condicao_oferece_contem_so_para_string_e_guarda_o_valor_como_texto(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "s", "string", "Fixa", Valor="abc")
    criar_variavel(pagina, "d", "date", "Fixa", Valor="05/03/26")
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Condição de variável").click()
    c = condicoes(pagina).first
    c.get_by_label("Variável", exact=True).select_option("s")
    assert c.get_by_label("Operador").locator("option").all_inner_texts() == ["=", "≠", "contém"]
    c.get_by_label("Operador").select_option("contém")
    c.get_by_label("Valor", exact=True).fill("1,5")
    assert resumos(pagina)[0] == "s contém 1,5"
    c.get_by_label("Variável", exact=True).select_option("d")
    assert c.get_by_label("Operador").locator("option").all_inner_texts() == ["=", "≠", "<", ">", "≤", "≥"]
    c.get_by_label("Operador").select_option("<")
    c.get_by_label("Valor", exact=True).fill("06/03/26")
    assert resumos(pagina)[0] == "d < 06/03/26"
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["condicoes"] == [compara("d", "<", "06/03/26")]


def test_condicao_com_valor_de_outro_tipo_nao_salva_e_diz_o_motivo(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "d", "date", "Fixa", Valor="05/03/26")
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Condição de variável").click()
    c = condicoes(pagina).first
    c.get_by_label("Variável", exact=True).select_option("d")
    c.get_by_label("Valor", exact=True).fill("31/02/26")
    salvar_como(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("mesmo tipo")
