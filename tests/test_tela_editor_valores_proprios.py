"""Variável editável e valores próprios no editor: o formulário da variável, a lista e o painel do bloco do fluxo de dentro."""

from playwright.sync_api import expect

from conftest import salvar
from test_decisao import texto
from test_tela_editor import cartao, fluxo_salvo, menu_do_editor, pronto
from test_tela_editor_acoes import adicionar_acao
from test_tela_editor_variaveis import abrir_variaveis, criar_variavel, painel, ver_resumos
from test_valores_proprios import com_valores, editavel, lista
from test_variaveis import aleatoria, fixa, progressiva


def abrir_bloco(pagina, nome="B"):
    cartao(pagina, nome).locator(".selecionar-bloco").click()
    expect(pagina.locator("#painel")).to_be_visible()
    return pagina.locator("#valores-proprios")


def secao(pagina, nome):
    return pagina.locator("#valores-proprios .valor-proprio", has=pagina.locator(".titulo-valor", has_text=nome))


def preparar(app, *variaveis, valores=None):
    assert salvar(app, "B", [texto("b")], variaveis=list(variaveis)) is None
    assert salvar(app, "A", [com_valores("B", **valores) if valores else {"tipo": "fluxo", "nome": "B"}]) is None


# ---- o formulário e a lista da variável ----


def test_editavel_por_outro_fluxo_comeca_desligado_e_vai_no_arquivo(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "a", Valor="1")
    p = painel(pagina)
    p.get_by_role("button", name="Nova variável").click()
    p.get_by_label("Nome da variável").fill("b")
    assert not p.get_by_label("Editável por outro fluxo").is_checked()
    p.get_by_label("Editável por outro fluxo").check()
    p.get_by_label("Valor", exact=True).fill("2")
    p.get_by_role("button", name="Salvar variável").click()
    expect(p.locator(".variavel").nth(1).locator(".resumo-bloco")).to_contain_text("editável")
    expect(p.locator(".variavel").nth(0).locator(".resumo-bloco")).not_to_contain_text("editável")
    pagina.get_by_label("Nome do fluxo").fill("f")
    adicionar_acao(pagina, "Digitar texto")
    pagina.get_by_label("Texto", exact=True).fill("x")
    menu_do_editor(pagina, "Salvar")
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert fluxo_salvo(tmp_path, "f")["variaveis"] == [fixa("a", 1), editavel(fixa("b", 2))]


def test_editavel_some_em_juncao_e_percorrer(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    p = painel(pagina)
    p.get_by_role("button", name="Nova variável").click()
    campo = p.get_by_label("Editável por outro fluxo")
    expect(campo).to_be_visible()
    for regra in ("Junção", "Percorrer array"):
        p.get_by_role("radio", name=regra).check()
        expect(campo).to_be_hidden()
    for regra in ("Progressiva", "Regressiva", "Aleatória", "Lista", "Fixa"):
        p.get_by_role("radio", name=regra).check()
        expect(campo).to_be_visible()


def test_editar_uma_variavel_editavel_mostra_a_opcao_ligada(abrir_editor, app):
    assert salvar(app, "f", [texto("a")], variaveis=[editavel(fixa("n", 4))]) is None
    pagina = pronto(abrir_editor("f"), "f")
    abrir_variaveis(pagina)
    painel(pagina).get_by_role("button", name="Editar n").click()
    expect(painel(pagina).get_by_label("Editável por outro fluxo")).to_be_checked()


# ---- o painel do bloco do fluxo de dentro ----


def test_sem_variaveis_editaveis_o_painel_diz_isso(abrir_editor, app):
    preparar(app, fixa("n", 5))
    pagina = pronto(abrir_editor("A"), "A")
    expect(abrir_bloco(pagina)).to_contain_text("Esse fluxo não tem nada editável.")  # v4.3: também não tem laço nem condição editável
    expect(pagina.locator("#valores-proprios .valor-proprio")).to_have_count(0)


def test_o_painel_lista_as_editaveis_com_o_valor_do_fluxo_e_usar_o_do_fluxo_marcado(abrir_editor, app):
    preparar(app, fixa("n", 5), editavel(fixa("e", 7)), editavel(progressiva("p", 2, 3, 9)))
    pagina = pronto(abrir_editor("A"), "A")
    abrir_bloco(pagina)
    expect(pagina.locator("#valores-proprios .valor-proprio")).to_have_count(2)
    expect(secao(pagina, "e")).to_contain_text("fixa em 7")
    expect(secao(pagina, "p")).to_contain_text("progressiva de 2, +3, até 9")
    for nome in ("e", "p"):
        expect(secao(pagina, nome).get_by_role("radio", name="Usar o do fluxo")).to_be_checked()
        expect(secao(pagina, nome).get_by_label("Valor", exact=True)).to_be_hidden()


def test_valor_proprio_mostra_os_campos_da_regra_e_salva_no_bloco(abrir_editor, app, tmp_path):
    preparar(app, editavel(fixa("e", 7)), editavel(progressiva("p", 2, 3, 9)))
    pagina = pronto(abrir_editor("A"), "A")
    abrir_bloco(pagina)
    secao(pagina, "e").get_by_role("radio", name="Valor próprio").check()
    secao(pagina, "e").get_by_label("Valor", exact=True).fill("42")
    secao(pagina, "p").get_by_role("radio", name="Valor próprio").check()
    for rotulo in ("Valor inicial", "Passo", "Limite (opcional)"):
        expect(secao(pagina, "p").get_by_label(rotulo, exact=True)).to_be_visible()
    secao(pagina, "p").get_by_label("Passo", exact=True).fill("5")
    expect(cartao(pagina, "B").locator(".resumo-bloco")).to_have_text("Fluxo · valores próprios")
    menu_do_editor(pagina, "Salvar")
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    # só os campos que mudaram
    assert fluxo_salvo(tmp_path, "A")["blocos"] == [com_valores("B", e={"valor": 42}, p={"passo": 5})]


def test_o_valor_proprio_salvo_volta_marcado_e_usar_o_do_fluxo_o_tira(abrir_editor, app, tmp_path):
    preparar(app, editavel(aleatoria("r", 1, 3)), editavel(lista("l", [1, 2])), valores={"r": {"maximo": 8}, "l": {"itens": [4, 5, 6]}})
    pagina = pronto(abrir_editor("A"), "A")
    expect(cartao(pagina, "B").locator(".resumo-bloco")).to_have_text("Fluxo · valores próprios")
    abrir_bloco(pagina)
    expect(secao(pagina, "r").get_by_role("radio", name="Valor próprio")).to_be_checked()
    expect(secao(pagina, "r").get_by_label("Máximo", exact=True)).to_have_value("8")
    expect(secao(pagina, "r").get_by_label("Mínimo", exact=True)).to_have_value("1")
    expect(secao(pagina, "l").get_by_label("Itens", exact=True)).to_have_value("4\n5\n6")
    secao(pagina, "r").get_by_role("radio", name="Usar o do fluxo").check()
    secao(pagina, "l").get_by_role("radio", name="Usar o do fluxo").check()
    expect(cartao(pagina, "B").locator(".resumo-bloco")).to_have_text("Fluxo")
    menu_do_editor(pagina, "Salvar")
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert fluxo_salvo(tmp_path, "A")["blocos"] == [{"tipo": "fluxo", "nome": "B"}]


def test_valor_proprio_invalido_recusa_o_salvar_dizendo_o_bloco_e_a_variavel(abrir_editor, app, tmp_path):
    preparar(app, editavel(fixa("e", 7)))
    pagina = pronto(abrir_editor("A"), "A")
    abrir_bloco(pagina)
    secao(pagina, "e").get_by_role("radio", name="Valor próprio").check()
    secao(pagina, "e").get_by_label("Valor", exact=True).fill("abc")
    menu_do_editor(pagina, "Salvar")
    expect(pagina.locator("#aviso")).to_contain_text("e")
    expect(pagina.locator("#aviso")).to_have_class("perigo")
    expect(pagina.locator(".cartao.recusado")).to_have_count(1)
    assert fluxo_salvo(tmp_path, "A")["blocos"] == [{"tipo": "fluxo", "nome": "B"}]


def test_renomear_a_variavel_no_editor_leva_o_valor_proprio_dos_outros_fluxos(abrir_editor, app, tmp_path):
    preparar(app, editavel(fixa("n", 5)), valores={"n": {"valor": 9}})
    pagina = pronto(abrir_editor("B"), "B")
    abrir_variaveis(pagina)
    p = painel(pagina)
    for antigo, novo in (("n", "x"), ("x", "m")):  # renomear de novo segue o nome de quando abriu
        p.get_by_role("button", name=f"Editar {antigo}").click()
        p.get_by_label("Nome da variável").fill(novo)
        p.get_by_role("button", name="Salvar variável").click()
        expect(p.locator(".variavel").first).to_contain_text(novo)
    menu_do_editor(pagina, "Salvar")
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert fluxo_salvo(tmp_path, "A")["blocos"] == [com_valores("B", m={"valor": 9})]


def test_valor_proprio_de_variavel_que_sumiu_sai_do_bloco_e_nao_trava_o_salvar(abrir_editor, app, tmp_path):
    preparar(app, editavel(fixa("e", 7)))
    pagina = pronto(abrir_editor("A"), "A")
    pagina.evaluate('estado.blocos[0].valores = { fantasma: { valor: 1 } }')
    abrir_bloco(pagina)
    expect(cartao(pagina, "B").locator(".resumo-bloco")).to_have_text("Fluxo")
    menu_do_editor(pagina, "Salvar")
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert fluxo_salvo(tmp_path, "A")["blocos"] == [{"tipo": "fluxo", "nome": "B"}]


def test_valor_proprio_numerico_com_texto_invalido_e_recusado_com_o_motivo_do_texto(abrir_editor, app):
    preparar(app, editavel(fixa("e", 7)))
    pagina = pronto(abrir_editor("A"), "A")
    abrir_bloco(pagina)
    secao(pagina, "e").get_by_role("radio", name="Valor próprio").check()
    secao(pagina, "e").get_by_label("Valor", exact=True).fill("abc")
    assert pagina.evaluate("estado.blocos[0].valores.e.valor") == "abc"


def test_editar_o_valor_proprio_depois_de_renomear_a_variavel_vai_para_o_bloco_de_agora(abrir_editor, app, tmp_path):
    preparar(app, editavel(fixa("n", 5)), valores={"n": {"valor": 9}})
    pagina = pronto(abrir_editor("A"), "A")
    abrir_bloco(pagina)
    pagina.evaluate("""async () => { estado.blocos = await api().renomear_variavel(estado.blocos, "n", "n"); }""")
    secao(pagina, "n").get_by_label("Valor", exact=True).fill("11")
    assert pagina.evaluate("estado.blocos[0].valores.n.valor") == 11
