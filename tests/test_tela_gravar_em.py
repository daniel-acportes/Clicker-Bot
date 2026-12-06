"""A escolha "Gravar em" na janela Atalhos."""

from playwright.sync_api import expect


def abrir_atalhos(pagina):
    pagina.get_by_role("button", name="Atalhos").click()
    return pagina.get_by_role("dialog", name="Atalhos")


def test_lista_resolucao_atual_e_so_os_modos_aceitos(abrir_parado, dispositivo):
    dispositivo.aceitos = [[1920, 1080], [1600, 900]]
    campo = abrir_atalhos(abrir_parado()).get_by_label("Gravar em")
    assert campo.locator("option").all_inner_texts() == ["Resolução atual", "1920×1080", "1600×900"]
    expect(campo).to_have_value("")


def test_escolher_salva_e_a_gravacao_troca(abrir_parado, dispositivo, app):
    dispositivo.aceitos = [[1920, 1080], [1600, 900]]
    pagina = abrir_parado()
    abrir_atalhos(pagina).get_by_label("Gravar em").select_option(label="1600×900")
    pagina.wait_for_function("true")
    for _ in range(100):
        if app.gravar_em()["escolha"]:
            break
        pagina.wait_for_timeout(20)
    assert app.gravar_em()["escolha"] == [1600, 900]
    app.gravar()
    assert dispositivo.tela == [1600, 900]


def test_a_escolha_salva_aparece_ao_reabrir(abrir_parado, dispositivo, app):
    dispositivo.aceitos = [[1920, 1080], [1600, 900]]
    app.salvar_gravar_em([1600, 900])
    campo = abrir_atalhos(abrir_parado()).get_by_label("Gravar em")
    expect(campo).to_have_value("1600x900")


def test_com_varios_monitores_o_campo_fica_so_com_resolucao_atual(abrir_parado, dispositivo):
    dispositivo.aceitos = [[1920, 1080], [1600, 900]]
    dispositivo.monitores_ligados = 2
    campo = abrir_atalhos(abrir_parado()).get_by_label("Gravar em")
    assert campo.locator("option").all_inner_texts() == ["Resolução atual"]
    expect(campo).to_be_disabled()
