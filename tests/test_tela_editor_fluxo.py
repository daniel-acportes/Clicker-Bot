"""O bloco Fluxo no editor: a categoria Fluxos da torre, o cartão e a recusa ao salvar."""

from playwright.sync_api import expect

from conftest import salvar
from test_decisao import texto
from test_tela_editor import cartao, cartoes, fluxo_salvo, menu_do_editor, pronto, titulos


def abrir_fluxos(pagina):
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Fluxos", exact=True).click()


def criar_fluxos(app, **usos):
    """Salva um fluxo por nome; o valor é a lista dos fluxos que ele usa."""
    for nome, dentro in usos.items():
        assert salvar(app, nome, [texto(nome)] + [{"tipo": "fluxo", "nome": d} for d in dentro]) is None


def test_a_lista_de_fluxos_tira_o_proprio_e_os_que_o_contem(abrir_editor, app):
    criar_fluxos(app, A=[], B=["A"], C=["B"], D=[])
    pagina = pronto(abrir_editor("B"), "B")
    abrir_fluxos(pagina)
    assert [o.strip() for o in pagina.locator("#lista-fluxos .opcao").all_inner_texts()] == ["account_tree\nA", "account_tree\nD"]


def test_adicionar_um_fluxo_poe_o_cartao_com_o_nome_e_salva(abrir_editor, app, tmp_path):
    criar_fluxos(app, A=[], B=[])
    pagina = pronto(abrir_editor())
    abrir_fluxos(pagina)
    pagina.get_by_role("button", name="Adicionar A", exact=True).click()
    expect(cartoes(pagina)).to_have_count(1)
    assert titulos(pagina) == ["A"]
    expect(cartao(pagina, "A").locator(".resumo-bloco")).to_have_text("Fluxo")
    pagina.get_by_label("Nome do fluxo").fill("novo")
    menu_do_editor(pagina, "Salvar")
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert fluxo_salvo(tmp_path, "novo")["blocos"] == [{"tipo": "fluxo", "nome": "A"}]


def test_fluxo_de_dentro_que_nao_existe_mais_aparece_marcado_e_recusa_o_salvar(abrir_editor, app, tmp_path):
    criar_fluxos(app, B=[])
    criar_fluxos(app, A=["B"])
    (tmp_path / "fluxos" / "B.json").unlink()
    pagina = pronto(abrir_editor("A"), "A")
    expect(cartao(pagina, "B").get_by_text("Esse fluxo não existe mais")).to_be_visible()
    menu_do_editor(pagina, "Salvar")
    expect(pagina.locator("#aviso")).to_contain_text("B")
    expect(pagina.locator("#aviso")).to_have_class("perigo")
    expect(pagina.locator(".cartao.recusado")).to_have_count(1)
