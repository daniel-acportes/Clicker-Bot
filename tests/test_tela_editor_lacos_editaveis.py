"""Laço editável no editor: a opção no painel do laço, o cartão, e o valor próprio no painel do bloco do fluxo de dentro."""

from playwright.sync_api import expect

from conftest import salvar
from test_decisao import texto
from test_lacos import ate_, repetir
from test_lacos_editaveis import com_lacos, ed
from test_tela_editor import cartao, fluxo_salvo, menu_do_editor, pronto
from test_tela_editor_valores_proprios import abrir_bloco, secao


def abrir_laco(pagina, titulo):
    cartao(pagina, titulo).locator(".selecionar-bloco").first.click()
    expect(pagina.locator("#painel")).to_be_visible()
    return pagina.locator("#painel")


def salvar_no_editor(pagina):
    menu_do_editor(pagina, "Salvar")
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")


def test_editavel_por_fora_comeca_desligado_da_um_nome_e_vai_no_arquivo(abrir_editor, app, tmp_path):
    assert salvar(app, "f", [repetir(texto("x"))]) is None
    pagina = pronto(abrir_editor("f"), "f")
    painel = abrir_laco(pagina, "Repetir")
    opcao = painel.get_by_label("Editável por fora")
    expect(opcao).not_to_be_checked()
    expect(painel.get_by_label("Nome do laço")).to_be_hidden()
    opcao.check()
    painel.get_by_label("Nome do laço").fill("Volta")
    expect(cartao(pagina, "Repetir").locator(".resumo-bloco").first).to_contain_text("editável: Volta")
    salvar_no_editor(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [ed(repetir(texto("x")), "Volta")]


def test_o_repetir_ate_sem_limite_nao_oferece_e_tirar_o_limite_desmarca(abrir_editor, app, tmp_path):
    assert salvar(app, "f", [ed(ate_(texto("x"), limite={"voltas": 3}))]) is None
    pagina = pronto(abrir_editor("f"), "f")
    painel = abrir_laco(pagina, "Repetir até")
    expect(painel.get_by_label("Editável por fora")).to_be_checked()
    expect(painel.get_by_label("Nome do laço")).to_have_value("L")
    painel.get_by_role("radio", name="Sem limite").check()
    expect(painel.get_by_label("Editável por fora")).to_be_hidden()
    painel.get_by_role("radio", name="Por voltas").check()
    expect(painel.get_by_label("Editável por fora")).not_to_be_checked()


def test_o_painel_do_bloco_lista_os_lacos_com_o_numero_do_fluxo(abrir_editor, app, tmp_path):
    assert salvar(app, "B", [ed(repetir(texto("x"), vezes=3), "V"), ed(ate_(texto("y"), limite={"segundos": 20}), "U")]) is None
    assert salvar(app, "A", [{"tipo": "fluxo", "nome": "B"}]) is None
    pagina = pronto(abrir_editor("A"), "A")
    abrir_bloco(pagina)
    expect(secao(pagina, "V")).to_contain_text("3 vezes")
    expect(secao(pagina, "U")).to_contain_text("limite de 20 segundos")
    expect(secao(pagina, "V").get_by_role("radio", name="Usar o do fluxo")).to_be_checked()
    secao(pagina, "U").get_by_role("radio", name="Valor próprio").check()
    secao(pagina, "U").get_by_label("Segundos").fill("45")
    expect(cartao(pagina, "B").locator(".resumo-bloco")).to_contain_text("valores próprios")
    salvar_no_editor(pagina)
    assert fluxo_salvo(tmp_path, "A")["blocos"] == [com_lacos("B", U={"segundos": 45})]
    secao(pagina, "U").get_by_role("radio", name="Usar o do fluxo").check()
    salvar_no_editor(pagina)
    assert fluxo_salvo(tmp_path, "A")["blocos"] == [{"tipo": "fluxo", "nome": "B"}]


def test_valor_proprio_fora_do_limite_e_recusado_ao_salvar(abrir_editor, app):
    assert salvar(app, "B", [ed(repetir(texto("x")), "V")]) is None
    assert salvar(app, "A", [com_lacos("B", V={"vezes": 4})]) is None
    pagina = pronto(abrir_editor("A"), "A")
    abrir_bloco(pagina)
    expect(secao(pagina, "V").get_by_role("radio", name="Valor próprio")).to_be_checked()
    expect(secao(pagina, "V").get_by_label("Vezes")).to_have_value("4")
    secao(pagina, "V").get_by_label("Vezes").fill("1000")
    menu_do_editor(pagina, "Salvar")
    expect(pagina.locator("#aviso")).to_contain_text("Repetir vai de 1 a 999 vezes")


def test_renomear_o_laco_no_editor_leva_o_valor_junto(abrir_editor, app, tmp_path):
    assert salvar(app, "B", [ed(repetir(texto("x")), "V")]) is None
    assert salvar(app, "A", [com_lacos("B", V={"vezes": 4})]) is None
    pagina = pronto(abrir_editor("B"), "B")
    abrir_laco(pagina, "Repetir").get_by_label("Nome do laço").fill("Volta")
    salvar_no_editor(pagina)
    assert fluxo_salvo(tmp_path, "A")["blocos"] == [com_lacos("B", Volta={"vezes": 4})]
