"""A aba Inteligência artificial: o transcritor, o tamanho, o estado e os botões."""

from playwright.sync_api import expect


def abrir_ia(abrir):
    pagina = abrir()
    pagina.get_by_role("tab", name="Inteligência artificial").click()
    expect(pagina.locator("#aba-ia .estado")).to_have_text("Não baixado")  # a leitura do App já chegou
    return pagina


def estado(pagina, **campos):
    base = {"estado": "nao_baixado", "progresso": 0, "tamanho": 1848731113, "ocupa": 0, "erro": ""} | campos
    pagina.evaluate("d => aoNotificar('modelos', d)", base)


def test_mostra_o_transcritor_o_tamanho_e_o_estado(abrir):
    pagina = abrir_ia(abrir)
    painel = pagina.locator("#aba-ia")
    expect(painel).to_be_visible()
    expect(painel).to_contain_text("Transcritor")
    expect(painel).to_contain_text("1,8 GB")
    expect(painel).to_contain_text("Não baixado")
    expect(painel.get_by_role("button", name="Baixar")).to_be_visible()
    expect(painel.get_by_role("button", name="Cancelar")).to_be_hidden()
    expect(painel.get_by_role("button", name="Apagar")).to_be_hidden()
    expect(pagina.locator("#flutuantes button:visible")).to_have_count(0)


def test_os_quatro_estados(abrir):
    pagina = abrir_ia(abrir)
    painel = pagina.locator("#aba-ia")
    estado(pagina, estado="baixando", progresso=37, ocupa=100)
    expect(painel).to_contain_text("37%")
    expect(painel.get_by_role("button", name="Cancelar")).to_be_visible()
    expect(painel.get_by_role("button", name="Baixar")).to_be_hidden()
    estado(pagina, estado="pronto", ocupa=1848731113)
    expect(painel).to_contain_text("Pronto")
    expect(painel.get_by_role("button", name="Apagar")).to_be_visible()
    estado(pagina, estado="erro", erro="A internet caiu.", ocupa=10)
    expect(painel.get_by_role("alert")).to_have_text("A internet caiu.")
    expect(painel.get_by_role("button", name="Baixar")).to_be_visible()


def test_apagar_pede_confirmacao_dizendo_o_espaco(abrir, app, monkeypatch):
    pedidos = []
    monkeypatch.setattr(app, "apagar_transcritor", lambda: pedidos.append(1))
    pagina = abrir_ia(abrir)
    estado(pagina, estado="pronto", ocupa=1848731113)
    pagina.locator("#aba-ia").get_by_role("button", name="Apagar").click()
    dialogo = pagina.get_by_role("dialog")
    expect(dialogo).to_contain_text("1,8 GB")
    dialogo.get_by_role("button", name="Cancelar").click()
    assert not pedidos
    pagina.locator("#aba-ia").get_by_role("button", name="Apagar").click()
    pagina.get_by_role("dialog").get_by_role("button", name="Apagar").click()
    expect(pagina.locator("#aviso")).to_contain_text("1,8 GB")
    assert pedidos
