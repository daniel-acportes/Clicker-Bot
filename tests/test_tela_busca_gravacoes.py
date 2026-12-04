from playwright.sync_api import expect


def abrir_novo(pagina):
    pagina.get_by_role("tab", name="Fluxos").click()
    pagina.get_by_role("button", name="Novo fluxo").click()
    modal = pagina.get_by_role("dialog", name="Novo fluxo")
    expect(modal).to_be_visible()
    return modal


def busca(modal):
    return modal.get_by_role("searchbox", name="Buscar gravação")


def filtro(modal):
    return modal.get_by_label("Filtrar por partição", exact=True)


def oferecidas(modal):
    return modal.locator("#gravacoes-salvas .opcao:visible .texto").all_inner_texts()


def item(nome):
    return {"nome": nome, "velocidade": 1, "ciclos": 1}


def particionar(app):
    app.renomear("Abrir planilha", "Abrir planilha", None, "Trabalho")
    app.renomear("Relatório", "Relatório", None, "Trabalho")
    app.renomear("Baixar notas", "Baixar notas", None, "Casa")


def tres(criar):
    for nome in ("Abrir planilha", "Baixar notas", "Relatório", "Backup"):
        criar(nome)


def test_a_busca_filtra_enquanto_digita_sem_maiusculas_nem_acentos(abrir_parado, criar):
    tres(criar)
    modal = abrir_novo(abrir_parado())
    assert oferecidas(modal) == ["Abrir planilha", "Backup", "Baixar notas", "Relatório"]
    busca(modal).press_sequentially("RELATORI")
    assert oferecidas(modal) == ["Relatório"]
    busca(modal).fill("ba")
    assert oferecidas(modal) == ["Backup", "Baixar notas"]
    busca(modal).fill("")
    assert len(oferecidas(modal)) == 4


def test_cada_gravacao_aparece_com_o_seu_icone(abrir_parado, criar, app):
    criar("g")
    app.renomear("g", "g", "home", None)
    modal = abrir_novo(abrir_parado())
    expect(modal.locator("#gravacoes-salvas .opcao .icone")).to_have_text("home")


def test_o_filtro_de_particao_combina_com_a_busca_e_inclui_sem_particao(abrir_parado, criar, app):
    tres(criar)
    particionar(app)
    modal = abrir_novo(abrir_parado())
    assert filtro(modal).locator("option").all_inner_texts() == ["Todas as partições", "Sem partição", "Trabalho", "Casa"]  # na ordem da criação
    filtro(modal).select_option(label="Trabalho")
    assert oferecidas(modal) == ["Abrir planilha", "Relatório"]
    busca(modal).fill("rel")
    assert oferecidas(modal) == ["Relatório"]
    filtro(modal).select_option(label="Sem partição")
    assert oferecidas(modal) == []
    busca(modal).fill("")
    assert oferecidas(modal) == ["Backup"]
    filtro(modal).select_option(label="Todas as partições")
    assert len(oferecidas(modal)) == 4


def test_sem_particoes_o_filtro_nao_aparece_mas_a_busca_sim(abrir_parado, criar):
    tres(criar)
    modal = abrir_novo(abrir_parado())
    expect(busca(modal)).to_be_visible()
    expect(filtro(modal)).to_be_hidden()


def test_sem_gravacoes_salvas_nao_ha_busca_e_a_dica_de_gravar_continua(abrir_parado):
    modal = abrir_novo(abrir_parado())
    expect(busca(modal)).to_be_hidden()
    expect(modal.get_by_text("Nenhuma gravação salva ainda")).to_be_visible()


def test_sem_resultado_a_lista_diz_isso_e_limpar_traz_tudo_de_volta(abrir_parado, criar, app):
    tres(criar)
    particionar(app)
    modal = abrir_novo(abrir_parado())
    filtro(modal).select_option(label="Casa")
    busca(modal).fill("zzz")
    expect(modal.get_by_text("Nenhuma gravação encontrada.")).to_be_visible()
    modal.get_by_role("button", name="Limpar busca").click()
    expect(modal.get_by_text("Nenhuma gravação encontrada.")).to_be_hidden()
    assert busca(modal).input_value() == ""
    assert filtro(modal).input_value() == ""
    assert len(oferecidas(modal)) == 4


def test_com_resultado_nao_ha_mensagem_de_vazio(abrir_parado, criar):
    tres(criar)
    modal = abrir_novo(abrir_parado())
    busca(modal).fill("rel")
    expect(modal.get_by_text("Nenhuma gravação encontrada.")).to_be_hidden()
    expect(modal.get_by_role("button", name="Limpar busca")).to_be_hidden()


def test_filtrar_nao_mexe_nas_gravacoes_que_ja_estao_no_fluxo(abrir_parado, criar):
    tres(criar)
    modal = abrir_novo(abrir_parado())
    modal.get_by_role("button", name="Adicionar Relatório", exact=True).click()
    modal.get_by_role("button", name="Adicionar Backup", exact=True).click()
    busca(modal).fill("planilha")
    assert modal.locator("#itens-fluxo .nome-item").all_inner_texts() == ["Relatório", "Backup"]
    busca(modal).fill("zzz")
    assert modal.locator("#itens-fluxo .nome-item").all_inner_texts() == ["Relatório", "Backup"]


def test_adicionar_depois_de_filtrar_funciona(abrir_parado, criar):
    tres(criar)
    modal = abrir_novo(abrir_parado())
    busca(modal).fill("baix")
    modal.get_by_role("button", name="Adicionar Baixar notas", exact=True).click()
    assert modal.locator("#itens-fluxo .nome-item").all_inner_texts() == ["Baixar notas"]


def test_enter_na_busca_nao_salva_a_janela(abrir_parado, criar, tmp_path):
    tres(criar)
    modal = abrir_novo(abrir_parado())
    modal.get_by_label("Nome", exact=True).fill("Meu fluxo")
    busca(modal).fill("rel")
    busca(modal).press("Enter")
    expect(modal).to_be_visible()
    assert not (tmp_path / "fluxos" / "Meu fluxo.json").exists()


def test_abrir_de_novo_comeca_sem_busca_nem_filtro(abrir_parado, criar, app):
    tres(criar)
    particionar(app)
    pagina = abrir_parado()
    modal = abrir_novo(pagina)
    busca(modal).fill("rel")
    filtro(modal).select_option(label="Trabalho")
    modal.get_by_role("button", name="Cancelar").click()
    expect(modal).to_be_hidden()
    modal = abrir_novo(pagina)
    assert busca(modal).input_value() == ""
    assert filtro(modal).input_value() == ""
    assert len(oferecidas(modal)) == 4


def test_os_controles_cabem_em_720px_com_os_botoes_do_rodape_a_vista(abrir_parado, criar, app):
    tres(criar)
    particionar(app)
    modal = abrir_novo(abrir_parado(viewport={"width": 1000, "height": 720}))
    for controle in (busca(modal), filtro(modal)):
        expect(controle).to_be_visible()
    caixa = busca(modal).bounding_box(), filtro(modal).bounding_box()
    assert caixa[0]["height"] <= 44 and caixa[1]["y"] == caixa[0]["y"]  # lado a lado e compactos
    for nome in ("Salvar", "Cancelar"):
        b = modal.get_by_role("button", name=nome).bounding_box()
        assert 0 <= b["y"] and b["y"] + b["height"] <= 720
    modal.get_by_role("button", name="Salvar").hover()
    busca(modal).fill("zzz")
    for nome in ("Salvar", "Cancelar"):
        b = modal.get_by_role("button", name=nome).bounding_box()
        assert 0 <= b["y"] and b["y"] + b["height"] <= 720
