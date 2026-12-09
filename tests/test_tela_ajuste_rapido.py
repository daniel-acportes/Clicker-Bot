"""O popup do ajuste rápido na engrenagem do fluxo: a trilha com os editáveis, os campos e o salvar."""

from playwright.sync_api import expect

from conftest import salvar
from test_ajuste_rapido import criar
from test_decisao import texto
from test_lacos import ate_, repetir
from test_lacos_editaveis import ed
from test_tela_fluxos import abrir_fluxos, ate
from test_valores_proprios import editavel, lido
from test_variaveis import aleatoria, fixa


def menu_do(pagina, nome):
    pagina.locator(f'#lista-fluxos .gravacao[data-nome="{nome}"] .selecionar').click(button="right")
    return pagina.get_by_role("menu")


def abrir_ajuste(pagina, nome="B"):
    menu_do(pagina, nome).get_by_role("menuitem", name="Ajuste rápido").click()
    modal = pagina.get_by_role("dialog", name="Ajuste rápido")
    expect(modal).to_be_visible()
    return modal


def com_tudo(app):
    criar(app, [editavel(fixa("n", 5)), editavel(aleatoria("r", 1, 3))], [texto("{n}"), ed(repetir(texto("x"), vezes=2), "Voltas"), ed(ate_(texto("y"), limite={"segundos": 30}), "Espera")])


def test_o_menu_so_oferece_o_ajuste_ao_fluxo_com_editavel(abrir_parado, app):
    com_tudo(app)
    assert salvar(app, "C", [texto("x")]) is None
    pagina = abrir_fluxos(abrir_parado)
    expect(menu_do(pagina, "B").get_by_role("menuitem")).to_have_text(["editEditar fluxo", "tuneAjuste rápido", "deleteExcluir fluxo"])
    pagina.keyboard.press("Escape")
    expect(menu_do(pagina, "C").get_by_role("menuitem")).to_have_text(["editEditar fluxo", "deleteExcluir fluxo"])


def test_a_trilha_e_as_secoes_tem_os_nomes_dos_editaveis(abrir_parado, app):
    com_tudo(app)
    modal = abrir_ajuste(abrir_fluxos(abrir_parado))
    expect(modal.locator(".trilha-rolagem button")).to_have_text(["n", "r", "Voltas", "Espera"])
    expect(modal.locator(".secao-ajuste h3")).to_have_text(["n", "r", "Voltas", "Espera"])
    expect(modal.locator(".trilha-rolagem button").first).to_have_attribute("aria-current", "true")
    expect(modal.get_by_label("Valor", exact=True)).to_have_value("5")
    expect(modal.get_by_label("Mínimo")).to_have_value("1")
    expect(modal.get_by_label("Vezes")).to_have_value("2")
    expect(modal.get_by_label("Segundos")).to_have_value("30")


def test_clicar_na_pilula_leva_a_secao(abrir_parado, app):
    com_tudo(app)
    modal = abrir_ajuste(abrir_fluxos(abrir_parado))
    modal.locator(".trilha-rolagem button", has_text="Espera").click()
    expect(modal.locator(".trilha-rolagem button", has_text="Espera")).to_have_attribute("aria-current", "true")
    expect(modal.locator(".secao-ajuste", has_text="Espera")).to_be_in_viewport()


def test_salvar_muda_o_proprio_fluxo(abrir_parado, app, tmp_path):
    com_tudo(app)
    pagina = abrir_fluxos(abrir_parado)
    modal = abrir_ajuste(pagina)
    modal.get_by_label("Valor", exact=True).fill("9")
    modal.get_by_label("Máximo").fill("8")
    modal.get_by_label("Vezes").fill("4")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    salvo = lido(tmp_path, "B")
    assert [v["valor"] if "valor" in v else v["maximo"] for v in salvo["variaveis"]] == [9, 8]
    assert salvo["blocos"][1]["vezes"] == 4 and salvo["blocos"][2]["limite"] == {"segundos": 30}


def test_recusa_mostra_o_motivo_e_nao_fecha(abrir_parado, app, tmp_path):
    com_tudo(app)
    modal = abrir_ajuste(abrir_fluxos(abrir_parado))
    modal.get_by_label("Vezes").fill("5000")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal.locator(".erro")).to_contain_text("999")
    expect(modal).to_be_visible()
    assert lido(tmp_path, "B")["blocos"][1]["vezes"] == 2


def test_cancelar_nao_muda_nada(abrir_parado, app, tmp_path):
    com_tudo(app)
    pagina = abrir_fluxos(abrir_parado)
    modal = abrir_ajuste(pagina)
    modal.get_by_label("Valor", exact=True).fill("9")
    pagina.keyboard.press("Escape")
    expect(modal).to_be_hidden()
    assert lido(tmp_path, "B")["variaveis"][0]["valor"] == 5


def test_fluxo_aberto_no_editor_e_recusado(abrir_parado, app):
    com_tudo(app)
    pagina = abrir_fluxos(abrir_parado)
    modal = abrir_ajuste(pagina)
    assert app.abrir_editor("B") is None
    modal.get_by_role("button", name="Salvar").click()
    expect(modal.locator(".erro")).to_have_text("Feche o editor antes de ajustar este fluxo.")


# ---- condição editável ----

from test_condicoes_editaveis import OUTRA, OUTRA_TELA, b  # noqa: E402, F401 (fixture)
from test_imagem import tirar  # noqa: E402, F401 (fixture)


def test_a_condicao_mostra_a_imagem_e_marcar_troca_a_area_e_a_imagem(abrir_parado, app, dispositivo, principal, tmp_path, b):
    antiga, _ = b
    app.fechar_editor()
    pagina = abrir_fluxos(abrir_parado)
    modal = abrir_ajuste(pagina)
    secao = modal.locator(".secao-ajuste", has_text="C")
    expect(secao.get_by_role("img", name="Imagem de referência de C")).to_be_visible()
    texto_antes = secao.locator(".texto-area").inner_text()
    dispositivo.recortes[tuple(OUTRA)] = OUTRA_TELA
    secao.get_by_role("button", name="Marcar outra área").click()
    ate(pagina, lambda: principal.pedidos == ["esconder"])
    assert app.marcado({"area": OUTRA}) is None
    expect(secao.locator(".texto-area")).to_have_text(f"X {OUTRA[0]} · Y {OUTRA[1]} · {OUTRA[2]}×{OUTRA[3]}")
    assert secao.locator(".texto-area").inner_text() != texto_antes
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    condicao = lido(tmp_path, "B")["blocos"][0]["condicoes"][0]
    assert [condicao[k] for k in ("x", "y", "largura", "altura")] == OUTRA and condicao["referencia"] != antiga


def test_marcar_com_o_editor_aberto_mostra_o_motivo(abrir_parado, app, b):
    pagina = abrir_fluxos(abrir_parado)
    app.fechar_editor()
    modal = abrir_ajuste(pagina)
    assert app.abrir_editor() is None
    modal.get_by_role("button", name="Marcar outra área").click()
    expect(modal.locator(".erro")).to_have_text("Feche o editor para marcar na tela pelo ajuste rápido.")


def test_fechar_no_meio_da_marcacao_cancela_e_o_proximo_popup_marca(abrir_parado, app, principal, b):
    app.fechar_editor()
    pagina = abrir_fluxos(abrir_parado)
    modal = abrir_ajuste(pagina)
    modal.get_by_role("button", name="Marcar outra área").click()
    ate(pagina, lambda: principal.pedidos == ["esconder"])
    pagina.keyboard.press("Escape")
    ate(pagina, lambda: principal.pedidos == ["esconder", "mostrar"])  # a marcação foi cancelada
    modal = abrir_ajuste(pagina)
    modal.get_by_role("button", name="Marcar outra área").click()
    ate(pagina, lambda: principal.pedidos == ["esconder", "mostrar", "esconder"])
