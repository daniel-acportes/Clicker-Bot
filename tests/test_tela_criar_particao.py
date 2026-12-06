"""O botão "+" das abas Gravações e Fluxos cria uma partição vazia com o nome já em edição."""

import json

from playwright.sync_api import expect


def secao(pagina, nome, lista="#lista"):
    return pagina.locator(f'{lista} .particao[data-particao="{nome}"]')


def organizacao(tmp_path):
    arquivo = tmp_path / "organizacao.json"
    return json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else {}


def mais(pagina, aba="#aba-gravacoes"):
    return pagina.locator(aba).get_by_role("button", name="Nova partição")


def campo(pagina):
    return pagina.get_by_role("textbox", name="Nome da nova partição")


def test_o_mais_abre_uma_particao_logo_abaixo_das_outras_com_o_nome_em_edicao(abrir_parado, criar, app):
    criar("a")
    app.renomear("a", "a", None, "Casa")
    pagina = abrir_parado()
    mais(pagina).click()
    expect(campo(pagina)).to_be_focused()
    expect(mais(pagina)).to_be_hidden()
    # aberta, depois das partições que já existem
    assert pagina.locator("#lista > .particao").last.evaluate("s => s.classList.contains('criando') && !s.classList.contains('vazia')")


def test_confirmar_cria_a_particao_vazia_minimizada_no_fim(abrir_parado, criar, app, tmp_path):
    criar("a")
    app.renomear("a", "a", None, "Casa")
    pagina = abrir_parado()
    mais(pagina).click()
    campo(pagina).fill("Trabalho")
    campo(pagina).press("Enter")
    expect(secao(pagina, "Trabalho")).to_have_class("particao vazia")
    expect(pagina.locator("#lista > .particao").last).to_have_attribute("data-particao", "Trabalho")
    expect(secao(pagina, "Trabalho").get_by_role("button", name="Renomear partição Trabalho")).to_be_focused()
    expect(mais(pagina)).to_be_visible()
    assert organizacao(tmp_path)["gravacao"]["particoes"] == ["Casa", "Trabalho"]


def test_sem_nome_a_particao_e_descartada(abrir_parado, criar, tmp_path):
    criar("a")
    pagina = abrir_parado()
    mais(pagina).click()
    campo(pagina).press("Enter")
    expect(campo(pagina)).to_have_count(0)
    expect(mais(pagina)).to_be_visible()
    mais(pagina).click()
    campo(pagina).fill("Casa")
    campo(pagina).press("Escape")  # Esc também descarta
    expect(campo(pagina)).to_have_count(0)
    mais(pagina).click()
    campo(pagina).fill("   ")
    pagina.locator("h1").first.click()  # sair do campo sem nome
    expect(campo(pagina)).to_have_count(0)
    assert organizacao(tmp_path).get("gravacao", {}).get("particoes", []) == []


def test_sair_do_campo_com_nome_confirma(abrir_parado, criar, tmp_path):
    criar("a")
    pagina = abrir_parado()
    mais(pagina).click()
    campo(pagina).fill("Casa")
    pagina.locator("h1").first.click()
    expect(secao(pagina, "Casa")).to_be_visible()
    assert organizacao(tmp_path)["gravacao"]["particoes"] == ["Casa"]


def test_nome_repetido_e_recusado_como_no_renomear(abrir_parado, criar, app, tmp_path):
    criar("a")
    app.renomear("a", "a", None, "Casa")
    pagina = abrir_parado()
    mais(pagina).click()
    campo(pagina).fill("casa")
    campo(pagina).press("Enter")
    expect(pagina.locator("#lista .particao.criando .erro")).to_have_text("Já existe uma partição com esse nome nesta aba.")
    expect(campo(pagina)).to_be_focused()
    campo(pagina).fill("Casa 2")  # corrigir e confirmar
    expect(pagina.locator("#lista .particao.criando .erro")).to_be_hidden()
    campo(pagina).press("Enter")
    expect(secao(pagina, "Casa 2")).to_be_visible()


def test_a_particao_criada_recebe_um_item_arrastado(abrir_parado, criar, app):
    criar("a")
    pagina = abrir_parado()
    mais(pagina).click()
    campo(pagina).fill("Casa")
    campo(pagina).press("Enter")
    alvo = secao(pagina, "Casa")
    expect(alvo).to_have_class("particao vazia")
    item = pagina.locator('#lista .gravacao[data-nome="a"]').bounding_box()
    x, y = item["x"] + item["width"] / 2, item["y"] + item["height"] / 2
    pagina.mouse.move(x, y)
    pagina.mouse.down()
    pagina.mouse.move(x + 14, y + 14, steps=3)
    caixa = alvo.bounding_box()
    pagina.mouse.move(caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2, steps=10)
    pagina.mouse.up()
    expect(secao(pagina, "Casa").locator('.gravacao[data-nome="a"]')).to_be_visible()
    assert app.listar()["gravacoes"][0]["particao"] == "Casa"


def test_o_mais_dos_fluxos_cria_nas_particoes_dos_fluxos(abrir_parado, criar, criar_fluxo, app, tmp_path):
    criar("a")
    criar_fluxo("f", ["a"])
    pagina = abrir_parado()
    pagina.get_by_role("tab", name="Fluxos").click()
    mais(pagina, "#aba-fluxos").click()
    campo(pagina).fill("Casa")
    campo(pagina).press("Enter")
    expect(secao(pagina, "Casa", "#lista-fluxos")).to_be_visible()
    assert app.listar_fluxos()["particoes"] == ["Casa"]
    assert app.listar()["particoes"] == []
