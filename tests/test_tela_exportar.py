import zipfile

import pytest
from playwright.sync_api import expect


@pytest.fixture
def destino(tmp_path, escolha):
    escolha.caminho = str(tmp_path / "levar.clicker")
    return tmp_path / "levar.clicker"


def abrir_exportar(pagina):
    pagina.get_by_role("button", name="Exportar", exact=True).click()
    modal = pagina.get_by_role("dialog", name="Exportar")
    expect(modal).to_be_visible()
    return modal


def caixa(modal, nome):
    return modal.get_by_role("checkbox", name=nome, exact=True)


def oferecidos(modal):
    return modal.locator(".opcao:visible .texto").all_inner_texts()


def montar(criar, criar_fluxo):
    for nome in ("Abrir planilha", "Baixar notas", "Relatório"):
        criar(nome)
    criar_fluxo("Fechamento", ["Abrir planilha", "Relatório"])


def test_lista_gravacoes_e_fluxos_desmarcados(abrir_parado, criar, criar_fluxo):
    montar(criar, criar_fluxo)
    modal = abrir_exportar(abrir_parado())
    assert oferecidos(modal) == ["Abrir planilha", "Baixar notas", "Relatório", "Fechamento"]
    expect(modal.locator("[aria-checked=true]")).to_have_count(0)


def test_marcar_e_exportar_salva_o_arquivo_e_avisa(abrir_parado, criar, criar_fluxo, destino):
    montar(criar, criar_fluxo)
    pagina = abrir_parado()
    modal = abrir_exportar(pagina)
    caixa(modal, "Baixar notas").click()
    caixa(modal, "Fechamento").click()
    expect(caixa(modal, "Baixar notas")).to_be_checked()
    modal.get_by_label("Nome").fill("Meu pacote")
    modal.get_by_role("button", name="Exportar", exact=True).click()
    expect(modal).not_to_be_visible()
    expect(pagina.locator("#aviso")).to_contain_text("levar.clicker")
    with zipfile.ZipFile(destino) as z:
        assert set(z.namelist()) == {
            "exportacao.json", "gravacoes/Baixar notas.json", "gravacoes/Abrir planilha.json",
            "gravacoes/Relatório.json", "fluxos/Fechamento.json",
        }


def test_busca_e_filtro_de_particao_so_escondem_opcoes(abrir_parado, criar, criar_fluxo, app):
    montar(criar, criar_fluxo)
    app.renomear("Abrir planilha", "Abrir planilha", None, "Trabalho")
    app.renomear("Relatório", "Relatório", None, "Trabalho")
    modal = abrir_exportar(abrir_parado())
    caixa(modal, "Baixar notas").click()
    modal.get_by_role("searchbox", name="Buscar").fill("RELATORI")
    assert oferecidos(modal) == ["Relatório"]
    modal.get_by_role("searchbox", name="Buscar").fill("")
    modal.get_by_label("Filtrar por partição", exact=True).select_option("Trabalho")
    assert oferecidos(modal) == ["Abrir planilha", "Relatório"]
    modal.get_by_label("Filtrar por partição", exact=True).select_option("")
    expect(caixa(modal, "Baixar notas")).to_be_checked()  # escondido ou não, continua marcado


def test_sem_nada_marcado_ou_sem_nome_mostra_o_erro_e_nao_fecha(abrir_parado, criar, criar_fluxo, destino, escolha):
    montar(criar, criar_fluxo)
    modal = abrir_exportar(abrir_parado())
    modal.get_by_label("Nome").fill("P")
    modal.get_by_role("button", name="Exportar", exact=True).click()
    expect(modal.get_by_role("alert")).to_contain_text("Marque")
    caixa(modal, "Baixar notas").click()
    modal.get_by_label("Nome").fill("a/b")
    modal.get_by_role("button", name="Exportar", exact=True).click()
    expect(modal.get_by_role("alert")).to_contain_text("Windows")
    expect(modal).to_be_visible()
    assert escolha.pedidos == []


def test_cancelar_a_janela_de_salvar_deixa_a_janela_aberta_sem_erro(abrir_parado, criar, criar_fluxo, escolha):
    montar(criar, criar_fluxo)
    escolha.caminho = None
    modal = abrir_exportar(abrir_parado())
    caixa(modal, "Baixar notas").click()
    modal.get_by_label("Nome").fill("P")
    modal.get_by_role("button", name="Exportar", exact=True).click()
    expect(modal).to_be_visible()
    expect(modal.get_by_role("alert")).to_be_hidden()
    assert escolha.pedidos


def test_esc_e_o_x_fecham(abrir_parado, criar, criar_fluxo):
    montar(criar, criar_fluxo)
    pagina = abrir_parado()
    modal = abrir_exportar(pagina)
    pagina.keyboard.press("Escape")
    expect(modal).not_to_be_visible()
    modal = abrir_exportar(pagina)
    modal.get_by_role("button", name="Fechar").click()
    expect(modal).not_to_be_visible()


def test_sem_nada_salvo_convida_a_gravar(abrir_parado):
    modal = abrir_exportar(abrir_parado())
    expect(modal).to_contain_text("Nenhuma gravação nem fluxo")


def todos(modal, grupo):
    return modal.get_by_role("checkbox", name=f"Marcar {grupo}", exact=True)


def test_caixa_do_grupo_marca_e_desmarca_todos(abrir_parado, criar, criar_fluxo):
    montar(criar, criar_fluxo)
    modal = abrir_exportar(abrir_parado())
    gravacoes = todos(modal, "todas as gravações")
    expect(gravacoes).to_have_attribute("aria-checked", "false")
    gravacoes.click()
    for nome in ("Abrir planilha", "Baixar notas", "Relatório"):
        expect(caixa(modal, nome)).to_be_checked()
    expect(caixa(modal, "Fechamento")).not_to_be_checked()
    expect(gravacoes).to_have_attribute("aria-checked", "true")
    gravacoes.click()
    expect(modal.locator(".opcao[aria-checked=true]")).to_have_count(0)
    expect(gravacoes).to_have_attribute("aria-checked", "false")


def test_caixa_do_grupo_fica_intermediaria_e_acompanha_os_itens(abrir_parado, criar, criar_fluxo):
    montar(criar, criar_fluxo)
    modal = abrir_exportar(abrir_parado())
    gravacoes = todos(modal, "todas as gravações")
    caixa(modal, "Baixar notas").click()
    expect(gravacoes).to_have_attribute("aria-checked", "mixed")
    gravacoes.click()  # intermediária marca todos
    expect(gravacoes).to_have_attribute("aria-checked", "true")
    caixa(modal, "Relatório").click()
    expect(gravacoes).to_have_attribute("aria-checked", "mixed")
    caixa(modal, "Relatório").click()
    expect(gravacoes).to_have_attribute("aria-checked", "true")
    fluxos = todos(modal, "todos os fluxos")
    caixa(modal, "Fechamento").click()
    expect(fluxos).to_have_attribute("aria-checked", "true")  # o único fluxo


def test_caixa_do_grupo_age_so_nos_visiveis(abrir_parado, criar, criar_fluxo, app):
    montar(criar, criar_fluxo)
    app.renomear("Abrir planilha", "Abrir planilha", None, "Trabalho")
    app.renomear("Relatório", "Relatório", None, "Trabalho")
    modal = abrir_exportar(abrir_parado())
    gravacoes = todos(modal, "todas as gravações")
    modal.get_by_label("Filtrar por partição", exact=True).select_option("Trabalho")
    gravacoes.click()
    expect(gravacoes).to_have_attribute("aria-checked", "true")
    modal.get_by_label("Filtrar por partição", exact=True).select_option("")
    expect(caixa(modal, "Baixar notas")).not_to_be_checked()
    expect(gravacoes).to_have_attribute("aria-checked", "mixed")
    modal.get_by_role("searchbox", name="Buscar").fill("baixar")
    expect(gravacoes).to_have_attribute("aria-checked", "false")  # só a visível conta
    gravacoes.click()
    modal.get_by_role("searchbox", name="Buscar").fill("")
    for nome in ("Abrir planilha", "Baixar notas", "Relatório"):
        expect(caixa(modal, nome)).to_be_checked()


def test_caixa_do_grupo_pelo_teclado(abrir_parado, criar, criar_fluxo):
    montar(criar, criar_fluxo)
    modal = abrir_exportar(abrir_parado())
    fluxos = todos(modal, "todos os fluxos")
    fluxos.focus()
    fluxos.press("Space")
    expect(caixa(modal, "Fechamento")).to_be_checked()
    fluxos.press("Enter")
    expect(caixa(modal, "Fechamento")).not_to_be_checked()
    expect(modal).to_be_visible()  # Enter não exporta
