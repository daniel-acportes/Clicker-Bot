from playwright.sync_api import expect


def test_pasta_vazia_convida_a_gravar(abrir):
    expect(abrir().get_by_text("para fazer a primeira")).to_be_visible()


def test_detalhes_aparecem_no_hover_e_no_foco(abrir, criar):
    criar("Relatório")
    pagina = abrir()
    tile = pagina.get_by_role("button", name="Relatório")
    detalhes = pagina.get_by_text("1:12 · 5 etapas")
    expect(pagina.get_by_text("Relatório", exact=True)).to_be_visible()
    expect(detalhes).to_have_css("opacity", "0")
    tile.hover()
    expect(detalhes).to_have_css("opacity", "1")
    pagina.mouse.move(0, 0)
    expect(detalhes).to_have_css("opacity", "0")
    pagina.keyboard.press("Tab")
    expect(detalhes).to_have_css("opacity", "1")


def test_so_uma_selecionada(abrir, criar, app):
    criar("a")
    criar("b")
    pagina = abrir()
    a, b = (pagina.get_by_role("button", name=f"{n} 1:12") for n in "ab")
    a.click()
    expect(a).to_have_attribute("aria-pressed", "true")
    b.click()
    expect(b).to_have_attribute("aria-pressed", "true")
    expect(a).to_have_attribute("aria-pressed", "false")
    assert app.listar()["selecionada"] == "b"


def test_avisa_sobre_arquivo_danificado(abrir, criar):
    criar("boa")
    criar("ruim", etapas=None)
    pagina = abrir()
    expect(pagina.get_by_role("status")).to_contain_text("ruim")
    expect(pagina.get_by_role("button", name="boa")).to_be_visible()


def test_tema_segue_o_sistema(abrir):
    pagina = abrir(color_scheme="light")
    expect(pagina.locator("body")).to_have_css("background-color", "rgb(236, 236, 236)")
    pagina.emulate_media(color_scheme="dark")
    expect(pagina.locator("body")).to_have_css("background-color", "rgb(32, 32, 32)")


def test_fontes_carregam_sem_internet(abrir, criar):
    criar("a")
    pagina = abrir()
    expect(pagina.get_by_role("button", name="a 1:12")).to_be_visible()
    carregadas = pagina.evaluate(
        "document.fonts.ready.then(f => [...f].filter(x => x.status === 'loaded').map(x => x.family))"
    )
    assert {"Rajdhani", "Material Symbols Outlined"} <= {f.strip('"') for f in carregadas}


def gravar(dispositivo):
    dispositivo.atalho_de_gravar()
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    dispositivo.atalho_de_gravar()


def test_grava_pelo_botao_e_salva(abrir, dispositivo, app):
    pagina = abrir()
    pagina.get_by_role("button", name="Gravar").click()
    expect(pagina.get_by_text("Nenhuma gravação ainda")).to_be_visible()
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    dispositivo.atalho_de_gravar()
    modal = pagina.get_by_role("dialog", name="Nova gravação")
    expect(modal).to_contain_text("senhas")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal.get_by_role("alert")).to_be_visible()
    modal.get_by_label("Nome").fill("Caixa")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(pagina.get_by_role("button", name="Caixa")).to_have_attribute("aria-pressed", "true")


def test_aviso_de_senhas_no_botao_de_gravar(abrir):
    pagina = abrir()
    aviso = pagina.locator("#gravar .rotulo")
    expect(aviso).to_have_css("opacity", "0")
    pagina.get_by_role("button", name="Gravar").hover()
    expect(aviso).to_have_css("opacity", "1")
    expect(aviso).to_contain_text("Ctrl+F9")
    expect(aviso).to_contain_text("senhas")


def test_cancelar_o_nome_pede_confirmacao(abrir, dispositivo, app):
    pagina = abrir()
    gravar(dispositivo)
    nomear = pagina.get_by_role("dialog", name="Nova gravação")
    descartar = pagina.get_by_role("dialog", name="Descartar gravação")
    nomear.get_by_label("Nome").fill("Caixa")
    pagina.keyboard.press("Escape")
    descartar.get_by_role("button", name="Voltar").click()
    expect(nomear.get_by_label("Nome")).to_have_value("Caixa")
    nomear.get_by_role("button", name="Cancelar").click()
    descartar.get_by_role("button", name="Descartar").click()
    expect(descartar).to_be_hidden()
    assert app.salvar("x")
    assert app.listar()["gravacoes"] == []


def test_avisa_que_nada_foi_gravado(abrir, dispositivo):
    pagina = abrir()
    dispositivo.atalho_de_gravar()
    dispositivo.atalho_de_gravar()
    expect(pagina.get_by_role("status")).to_contain_text("Nada foi gravado")
