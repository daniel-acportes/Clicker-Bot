import json

from playwright.sync_api import expect


def tile(pagina, nome, lista="#lista"):
    return pagina.locator(f'{lista} .gravacao[data-nome="{nome}"]')


def secao(pagina, nome, lista="#lista"):
    return pagina.locator(f'{lista} .particao[data-particao="{nome}"]')


def trilha(pagina, lista="#lista"):
    return pagina.locator(f"{'#aba-fluxos' if lista == '#lista-fluxos' else '#aba-gravacoes'} .trilha")


def organizacao(tmp_path):
    arquivo = tmp_path / "organizacao.json"
    return json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else None


def abrir_editar(pagina, nome):
    pagina.get_by_role("button", name=f"{nome} 1:12").click(button="right")
    pagina.get_by_role("menuitem", name="Editar gravação").click()
    modal = pagina.get_by_role("dialog", name="Editar gravação")
    expect(modal).to_be_visible()
    return modal


def abrir_editar_fluxo(pagina, nome):
    pagina.get_by_role("tab", name="Fluxos").click()
    tile(pagina, nome, "#lista-fluxos").get_by_role("button", name=nome).click(button="right")
    pagina.get_by_role("menuitem", name="Editar fluxo").click()
    modal = pagina.get_by_role("dialog", name="Editar fluxo")
    expect(modal).to_be_visible()
    return modal


def escolha(modal):
    return modal.get_by_label("Partição", exact=True)


def titulo(pagina, nome, lista="#lista"):
    return secao(pagina, nome, lista).get_by_role("button", name=f"Renomear partição {nome}")


def item(nome="g"):
    return {"nome": nome, "velocidade": 1, "ciclos": 1}


# --- sem partições: como hoje ---


def test_sem_particoes_a_aba_fica_como_hoje(abrir_parado, criar, criar_fluxo):
    criar("a")
    criar("b")
    criar_fluxo("f", ["a"])
    pagina = abrir_parado()
    expect(pagina.locator("#lista .gravacao")).to_have_count(2)
    expect(pagina.locator(".particao")).to_have_count(0)
    expect(pagina.locator(".trilha")).to_have_count(2)
    expect(pagina.locator(".trilha:visible")).to_have_count(0)
    # as duas lado a lado, na mesma linha, como antes
    a, b = (tile(pagina, n).bounding_box() for n in "ab")
    assert a["y"] == b["y"] and a["x"] < b["x"]


# --- seções ---


def test_cada_particao_e_uma_secao_com_titulo_e_os_sem_particao_vem_antes(abrir_parado, criar, app):
    for n in "abcd":
        criar(n)
    app.renomear("b", "b", None, "Trabalho")
    app.renomear("c", "c", None, "Casa")
    app.renomear("d", "d", None, "Trabalho")
    pagina = abrir_parado()
    expect(pagina.locator("#lista .particao")).to_have_count(2)
    expect(pagina.locator("#lista .titulo-particao .texto")).to_have_text(["Trabalho", "Casa"])  # a ordem da criação
    expect(secao(pagina, "Trabalho").locator(".gravacao")).to_have_count(2)
    expect(secao(pagina, "Casa").locator(".gravacao .nome")).to_have_text(["c"])
    a, trabalho = tile(pagina, "a").bounding_box(), secao(pagina, "Trabalho").bounding_box()
    assert a["y"] < trabalho["y"]  # o sem partição vem antes
    assert pagina.locator("#lista .particao .gravacao[data-nome=a]").count() == 0
    expect(pagina.locator("#lista .selecionar")).to_have_count(4)  # os seletores de sempre seguem valendo


def test_selecionar_funciona_dentro_de_uma_secao(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    pagina = abrir_parado()
    pagina.get_by_role("button", name="g 1:12").click()
    expect(pagina.locator("#lista .selecionar")).to_have_attribute("aria-pressed", "true")
    assert app.listar()["selecionada"] == "g"


def test_as_particoes_de_gravacoes_e_de_fluxos_ficam_cada_uma_na_sua_aba(abrir_parado, criar, criar_fluxo, app):
    criar("g")
    criar_fluxo("f", ["g"])
    app.renomear("g", "g", None, "Casa")
    app.salvar_fluxo("f", [item()], "f", None, "Lazer")
    pagina = abrir_parado()
    expect(pagina.locator("#lista .titulo-particao .texto")).to_have_text(["Casa"])
    expect(pagina.locator("#lista-fluxos .titulo-particao .texto")).to_have_text(["Lazer"])
    expect(trilha(pagina)).to_contain_text("Casa")
    expect(trilha(pagina)).not_to_contain_text("Lazer")


def test_a_particao_continua_ao_reabrir_a_tela(abrir_parado, criar, app):
    criar("g")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    escolha(modal).select_option(" nova")
    modal.get_by_label("Título novo").fill("Casa")
    modal.get_by_role("button", name="Salvar").click()
    expect(secao(pagina, "Casa")).to_be_visible()
    outra = abrir_parado()
    expect(secao(outra, "Casa").locator(".gravacao")).to_have_count(1)


# --- escolher a partição ao editar ---


def test_a_janela_oferece_nenhuma_as_existentes_e_criar_e_mostra_a_atual(abrir_parado, criar, criar_fluxo, app):
    criar("a")
    criar("b")
    app.renomear("a", "a", None, "Casa")
    app.renomear("b", "b", None, "Trabalho")
    app.salvar_fluxo("f", [item("a")], None, None, "Só dos fluxos")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "a")
    expect(escolha(modal)).to_have_value("Casa")
    opcoes = modal.get_by_label("Partição", exact=True).locator("option")
    expect(opcoes).to_have_text(["Nenhuma", "Casa", "Trabalho", "Nova partição…"])  # as dos fluxos não entram
    expect(modal.get_by_label("Título novo")).to_be_hidden()
    escolha(modal).select_option(" nova")
    expect(modal.get_by_label("Título novo")).to_be_visible()


def test_escolher_outra_particao_move_a_gravacao_e_grava_no_arquivo(abrir_parado, criar, app, tmp_path):
    criar("a")
    criar("b")
    app.renomear("a", "a", None, "Casa")
    app.renomear("b", "b", None, "Trabalho")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "a")
    escolha(modal).select_option("Trabalho")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(secao(pagina, "Trabalho").locator(".gravacao .nome")).to_have_text(["a", "b"])
    assert organizacao(tmp_path)["gravacao"]["itens"]["a"]["particao"] == "Trabalho"


def test_criar_a_particao_digitando_o_nome_e_salvar_nome_icone_e_particao_juntos(abrir_parado, criar, tmp_path):
    criar("g")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    modal.get_by_label("Nome", exact=True).fill("novo")
    modal.get_by_role("button", name="home", exact=True).click()
    escolha(modal).select_option(" nova")
    modal.get_by_label("Título novo").fill("  Escritório ")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(secao(pagina, "Escritório").locator(".gravacao .nome")).to_have_text(["novo"])
    assert organizacao(tmp_path) == {
        "gravacao": {"itens": {"novo": {"icone": "home", "particao": "Escritório"}}, "particoes": ["Escritório"]}
    }


def test_escolher_nenhuma_tira_a_gravacao_da_particao(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    escolha(modal).select_option("")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(pagina.locator("#lista .particao .gravacao")).to_have_count(0)
    expect(tile(pagina, "g")).to_be_visible()
    expect(secao(pagina, "Casa")).to_have_class("particao vazia")


def test_so_renomear_nao_mexe_na_particao(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    modal.get_by_label("Nome", exact=True).fill("h")
    modal.get_by_role("button", name="Salvar").click()
    expect(secao(pagina, "Casa").locator(".gravacao .nome")).to_have_text(["h"])


def test_nome_de_particao_nova_vazio_ou_longo_e_recusado_e_nada_muda(abrir_parado, criar, tmp_path):
    criar("g")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    modal.get_by_label("Nome", exact=True).fill("outro")
    escolha(modal).select_option(" nova")
    for texto, trecho in (("", "Informe um nome"), ("   ", "Informe um nome"), ("x" * 41, "40")):
        modal.get_by_label("Título novo").fill(texto)
        modal.get_by_role("button", name="Salvar").click()
        expect(modal.get_by_role("alert")).to_contain_text(trecho)
        expect(modal).to_be_visible()
    assert organizacao(tmp_path) is None and (tmp_path / "gravacoes" / "g.json").exists()


def test_cancelar_nao_deixa_a_escolha_para_a_proxima_vez(abrir_parado, criar, app, tmp_path):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    escolha(modal).select_option(" nova")
    modal.get_by_label("Título novo").fill("Outra")
    modal.get_by_role("button", name="Cancelar").click()
    expect(modal).to_be_hidden()
    modal = abrir_editar(pagina, "g")
    expect(escolha(modal)).to_have_value("Casa")
    expect(modal.get_by_label("Título novo")).to_be_hidden()
    assert organizacao(tmp_path)["gravacao"]["particoes"] == ["Casa"]


def test_editar_fluxo_escolhe_cria_e_tira_a_particao(abrir_parado, criar, criar_fluxo, tmp_path):
    criar("g")
    criar_fluxo("F", ["g"])
    pagina = abrir_parado()
    modal = abrir_editar_fluxo(pagina, "F")
    escolha(modal).select_option(" nova")
    modal.get_by_label("Título novo").fill("Rotinas")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(secao(pagina, "Rotinas", "#lista-fluxos").locator(".gravacao")).to_have_count(1)
    assert organizacao(tmp_path)["fluxo"]["particoes"] == ["Rotinas"]
    modal = abrir_editar_fluxo(pagina, "F")
    expect(escolha(modal)).to_have_value("Rotinas")
    escolha(modal).select_option("")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(pagina.locator("#lista-fluxos .particao .gravacao")).to_have_count(0)
    expect(secao(pagina, "Rotinas", "#lista-fluxos")).to_have_class("particao vazia")


def test_novo_fluxo_tambem_escolhe_a_particao(abrir_parado, criar, tmp_path):
    criar("a")
    pagina = abrir_parado()
    pagina.get_by_role("tab", name="Fluxos").click()
    pagina.get_by_role("button", name="Novo fluxo").click()
    modal = pagina.get_by_role("dialog", name="Novo fluxo")
    modal.get_by_label("Nome", exact=True).fill("F")
    modal.get_by_role("button", name="Adicionar a", exact=True).click()
    escolha(modal).select_option(" nova")
    modal.get_by_label("Título novo").fill("Rotinas")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(secao(pagina, "Rotinas", "#lista-fluxos").locator(".gravacao .nome")).to_have_text(["F"])


def test_a_escolha_cabe_nos_modais_de_720px_sem_esconder_os_botoes(abrir_parado, criar, criar_fluxo, app):
    criar("g")
    criar_fluxo("F", ["g"])
    app.renomear("g", "g", None, "Casa")
    pagina = abrir_parado(viewport={"width": 1000, "height": 720})
    for modal in (abrir_editar(pagina, "g"), None):
        if modal is None:
            pagina.keyboard.press("Escape")
            modal = abrir_editar_fluxo(pagina, "F")
        expect(escolha(modal)).to_be_visible()
        for nome in ("Salvar", "Cancelar"):
            caixa = modal.get_by_role("button", name=nome).bounding_box()
            assert 0 <= caixa["y"] and caixa["y"] + caixa["height"] <= 720
        caixa = modal.bounding_box()
        assert caixa["y"] >= 0 and caixa["y"] + caixa["height"] <= 720


# --- renomear a partição ---


def test_clicar_no_titulo_renomeia_a_particao_para_todos_os_itens(abrir_parado, criar, app, tmp_path):
    criar("a")
    criar("b")
    app.renomear("a", "a", None, "Casa")
    app.renomear("b", "b", None, "Casa")
    pagina = abrir_parado()
    titulo(pagina, "Casa").click()
    modal = pagina.get_by_role("dialog", name="Renomear partição")
    expect(modal.get_by_label("Nome")).to_have_value("Casa")
    expect(modal.get_by_label("Nome")).to_be_focused()
    modal.get_by_label("Nome").fill("Lar")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(pagina.locator("#lista .titulo-particao .texto")).to_have_text(["Lar"])
    expect(secao(pagina, "Lar").locator(".gravacao")).to_have_count(2)
    assert organizacao(tmp_path)["gravacao"]["particoes"] == ["Lar"]
    assert {i["particao"] for i in organizacao(tmp_path)["gravacao"]["itens"].values()} == {"Lar"}
    expect(trilha(pagina)).to_contain_text("Lar")


def test_renomear_a_particao_de_um_fluxo(abrir_parado, criar, criar_fluxo, app):
    criar("g")
    criar_fluxo("F", ["g"])
    app.salvar_fluxo("F", [item()], "F", None, "Rotinas")
    pagina = abrir_parado()
    pagina.get_by_role("tab", name="Fluxos").click()
    titulo(pagina, "Rotinas", "#lista-fluxos").click()
    modal = pagina.get_by_role("dialog", name="Renomear partição")
    modal.get_by_label("Nome").fill("Diárias")
    modal.get_by_role("button", name="Salvar").click()
    expect(pagina.locator("#lista-fluxos .titulo-particao .texto")).to_have_text(["Diárias"])


def test_nome_vazio_ou_repetido_e_recusado_com_explicacao(abrir_parado, criar, app, tmp_path):
    criar("a")
    criar("b")
    app.renomear("a", "a", None, "Casa")
    app.renomear("b", "b", None, "Lazer")
    pagina = abrir_parado()
    titulo(pagina, "Casa").click()
    modal = pagina.get_by_role("dialog", name="Renomear partição")
    for novo, trecho in (("", "Informe um nome"), ("  ", "Informe um nome"), ("lazer", "Já existe")):
        modal.get_by_label("Nome").fill(novo)
        modal.get_by_role("button", name="Salvar").click()
        expect(modal.get_by_role("alert")).to_contain_text(trecho)
        expect(modal).to_be_visible()
    assert organizacao(tmp_path)["gravacao"]["particoes"] == ["Casa", "Lazer"]


def test_o_mesmo_nome_em_outra_aba_nao_conta_como_repetido(abrir_parado, criar, criar_fluxo, app):
    criar("g")
    criar_fluxo("F", ["g"])
    app.renomear("g", "g", None, "Casa")
    app.salvar_fluxo("F", [item()], "F", None, "Lazer")
    pagina = abrir_parado()
    titulo(pagina, "Casa").click()
    modal = pagina.get_by_role("dialog", name="Renomear partição")
    modal.get_by_label("Nome").fill("Lazer")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(pagina.locator("#lista .titulo-particao .texto")).to_have_text(["Lazer"])


def test_cancelar_e_esc_nao_renomeiam(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    pagina = abrir_parado()
    for fechar in (lambda m: m.get_by_role("button", name="Cancelar").click(), lambda m: pagina.keyboard.press("Escape")):
        titulo(pagina, "Casa").click()
        modal = pagina.get_by_role("dialog", name="Renomear partição")
        modal.get_by_label("Nome").fill("Outra")
        fechar(modal)
        expect(modal).to_be_hidden()
        expect(pagina.locator("#lista .titulo-particao .texto")).to_have_text(["Casa"])


# --- partição vazia ---


def test_particao_vazia_fica_minimizada_translucida_e_no_fim(abrir_parado, criar, app):
    for n in "ab":
        criar(n)
    app.renomear("a", "a", None, "Vazia")
    app.renomear("a", "a", None, "Cheia")  # "Vazia" nasceu primeiro e ficou sem itens
    app.renomear("b", "b", None, "Outra")
    pagina = abrir_parado()
    expect(pagina.locator("#lista .titulo-particao .texto")).to_have_text(["Cheia", "Outra", "Vazia"])  # a vazia vai para o fim
    expect(secao(pagina, "Vazia")).to_have_class("particao vazia")
    assert float(secao(pagina, "Vazia").evaluate("e => getComputedStyle(e).opacity")) < 1
    assert secao(pagina, "Vazia").bounding_box()["height"] < secao(pagina, "Outra").bounding_box()["height"] / 2
    expect(trilha(pagina).get_by_role("button")).to_have_text(["Cheia", "Outra", "Vazia"])


def test_particao_vazia_volta_ao_normal_ao_receber_um_item(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", None, "Vazia")
    app.renomear("g", "g", None, "Cheia")
    pagina = abrir_parado()
    modal = abrir_editar(pagina, "g")
    escolha(modal).select_option("Vazia")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    expect(secao(pagina, "Vazia")).to_have_class("particao")
    expect(secao(pagina, "Vazia").locator(".gravacao")).to_have_count(1)
    expect(secao(pagina, "Cheia")).to_have_class("particao vazia")
    assert float(secao(pagina, "Vazia").evaluate("e => getComputedStyle(e).opacity")) == 1


def test_excluir_particao_vazia_pede_confirmacao_em_tom_de_perigo(abrir_parado, criar, app, tmp_path):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    app.renomear("g", "g", None, "Lazer")
    pagina = abrir_parado()
    expect(secao(pagina, "Casa").get_by_role("button", name="Excluir partição Casa")).to_be_visible()
    expect(secao(pagina, "Lazer").get_by_role("button", name="Excluir partição Lazer")).to_have_count(0)  # só as vazias
    secao(pagina, "Casa").get_by_role("button", name="Excluir partição Casa").click()
    modal = pagina.get_by_role("dialog", name="Excluir partição")
    expect(modal).to_have_class("perigo")
    expect(modal).to_contain_text("Casa")
    expect(modal).to_contain_text("continuam")
    modal.get_by_role("button", name="Voltar").click()
    expect(modal).to_be_hidden()
    expect(secao(pagina, "Casa")).to_be_visible()
    assert "Casa" in organizacao(tmp_path)["gravacao"]["particoes"]
    secao(pagina, "Casa").get_by_role("button", name="Excluir partição Casa").click()
    modal.get_by_role("button", name="Excluir").click()
    expect(modal).to_be_hidden()
    expect(secao(pagina, "Casa")).to_have_count(0)
    assert organizacao(tmp_path)["gravacao"]["particoes"] == ["Lazer"]


def test_excluir_a_ultima_gravacao_de_uma_particao_deixa_a_particao_minimizada(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    pagina = abrir_parado()
    pagina.get_by_role("button", name="g 1:12").click(button="right")
    pagina.get_by_role("menuitem", name="Excluir gravação").click()
    pagina.get_by_role("dialog", name="Excluir gravação").get_by_role("button", name="Excluir").click()
    expect(tile(pagina, "g")).to_have_count(0)
    expect(secao(pagina, "Casa")).to_have_class("particao vazia")


# --- a trilha ---


def criar_muitas(criar, app, nomes):
    for i, nome in enumerate(nomes):
        criar(f"g{i}")
        app.renomear(f"g{i}", f"g{i}", None, nome)


def test_a_trilha_leva_ate_a_secao_e_marca_a_atual_em_face_cheia(abrir_parado, criar, app):
    criar_muitas(criar, app, ["Um", "Dois", "Três", "Quatro"])
    pagina = abrir_parado(viewport={"width": 1000, "height": 500})
    barra = trilha(pagina)
    expect(barra).to_be_visible()
    expect(barra.get_by_role("button")).to_have_text(["Um", "Dois", "Três", "Quatro"])
    expect(barra.get_by_role("button", name="Um")).to_have_attribute("aria-current", "true")
    barra.get_by_role("button", name="Quatro").click()
    expect(barra.get_by_role("button", name="Quatro")).to_have_attribute("aria-current", "true")
    expect(barra.get_by_role("button", name="Um")).not_to_have_attribute("aria-current", "true")
    pagina.wait_for_function("scrollY > 300")
    caixa = secao(pagina, "Quatro").bounding_box()
    assert 0 <= caixa["y"] < 250  # logo abaixo da trilha
    barra.get_by_role("button", name="Dois").click()
    expect(barra.get_by_role("button", name="Dois")).to_have_attribute("aria-current", "true")
    assert 0 <= secao(pagina, "Dois").bounding_box()["y"] < 250


def test_a_secao_atual_acompanha_a_rolagem(abrir_parado, criar, app):
    criar_muitas(criar, app, ["Um", "Dois", "Três", "Quatro"])
    pagina = abrir_parado(viewport={"width": 1000, "height": 500})
    barra = trilha(pagina)
    expect(barra).to_be_visible()
    pagina.mouse.wheel(0, 700)
    pagina.wait_for_function("scrollY > 600")
    atual = barra.locator("[aria-current=true]")
    expect(atual).to_have_count(1)
    expect(atual).not_to_have_text("Um")


def test_a_trilha_fica_a_vista_ao_rolar_e_so_a_da_aba_aberta_aparece(abrir_parado, criar, criar_fluxo, app):
    criar_muitas(criar, app, ["Um", "Dois", "Três", "Quatro"])
    pagina = abrir_parado(viewport={"width": 1000, "height": 500})
    expect(trilha(pagina)).to_be_visible()
    pagina.evaluate("scrollTo(0, 500)")
    pagina.wait_for_function("scrollY > 400")
    assert 0 <= trilha(pagina).bounding_box()["y"] < 40
    expect(trilha(pagina, "#lista-fluxos")).to_be_hidden()


def test_a_trilha_que_estoura_ganha_setas_com_contador_e_rola_suave(abrir_parado, criar, app):
    criar_muitas(criar, app, [f"Partição número {i}" for i in range(1, 9)])
    pagina = abrir_parado(viewport={"width": 700, "height": 600})
    barra = trilha(pagina)
    anterior, proxima = barra.get_by_role("button", name="Partições anteriores"), barra.get_by_role("button", name="Próximas partições")
    expect(anterior).to_be_hidden()
    expect(proxima).to_be_visible()
    escondidas = int(proxima.locator(".contador").inner_text())
    assert 1 <= escondidas <= 7
    assert barra.evaluate("b => getComputedStyle(b.querySelector('.trilha-rolagem')).maskImage") != "none"
    proxima.click()
    expect(anterior).to_be_visible()
    assert int(anterior.locator(".contador").inner_text()) >= 1
    assert int(proxima.locator(".contador").inner_text()) < escondidas
    for _ in range(10):  # a seta some quando a ponta chega; o clique direto não corre com isso
        barra.locator(".seta.dir").evaluate("b => b.click()")
        pagina.wait_for_timeout(30)
    expect(proxima).to_be_hidden()
    anterior.click()
    expect(proxima).to_be_visible()


def test_a_trilha_que_cabe_nao_tem_setas(abrir_parado, criar, app):
    criar_muitas(criar, app, ["Um", "Dois"])
    pagina = abrir_parado(viewport={"width": 1000, "height": 600})
    expect(trilha(pagina).get_by_role("button", name="Próximas partições")).to_be_hidden()
    expect(trilha(pagina).get_by_role("button", name="Partições anteriores")).to_be_hidden()


def test_a_trilha_some_quando_a_ultima_particao_e_excluida(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    app.renomear("g", "g", None, None)
    pagina = abrir_parado()
    expect(trilha(pagina)).to_be_visible()
    secao(pagina, "Casa").get_by_role("button", name="Excluir partição Casa").click()
    pagina.get_by_role("dialog", name="Excluir partição").get_by_role("button", name="Excluir").click()
    expect(secao(pagina, "Casa")).to_have_count(0)
    expect(trilha(pagina)).to_be_hidden()
    expect(tile(pagina, "g")).to_be_visible()


# --- tema, foco, movimento ---


def test_titulo_da_particao_e_pilula_vazada_na_cor_de_destaque_e_a_trilha_usa_a_face(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    pagina = abrir_parado()
    expect(trilha(pagina)).to_be_visible()
    estilo = pagina.evaluate(
        """() => {
            const t = getComputedStyle(document.querySelector('.titulo-particao button'));
            const p = getComputedStyle(document.querySelector('.trilha-rolagem button[aria-current=true]'));
            const raiz = getComputedStyle(document.documentElement);
            return { raio: t.borderTopLeftRadius, borda: t.borderTopWidth, corBorda: t.borderTopColor, primaria: raiz.getPropertyValue('--primary-color').trim(),
                     traco: t.webkitTextStrokeWidth, sombra: t.textShadow, fundoPilula: p.backgroundColor, face: raiz.getPropertyValue('--face-color').trim() };
        }"""
    )
    assert estilo["borda"] == "2px" and estilo["traco"] == "1px" and estilo["sombra"] != "none"
    assert float(estilo["raio"].removesuffix("px")) >= 30
    assert estilo["fundoPilula"] != "rgba(0, 0, 0, 0)"


def test_titulo_e_botoes_da_secao_tem_foco_visivel(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    app.renomear("g", "g", None, None)
    pagina = abrir_parado()
    for botao in (titulo(pagina, "Casa"), secao(pagina, "Casa").get_by_role("button", name="Excluir partição Casa")):
        botao.focus()
        pagina.keyboard.press("Shift+Tab")
        pagina.keyboard.press("Tab")
        assert botao.evaluate("b => getComputedStyle(b).outlineStyle") == "solid"
