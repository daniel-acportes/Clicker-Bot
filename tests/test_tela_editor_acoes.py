"""As ações no editor: a categoria Ações da torre, o resumo no cartão, o painel de cada uma e a recusa ao salvar."""

import time

from playwright.sync_api import expect

from test_tela_editor import cartoes, fluxo_salvo, pronto


def adicionar_acao(pagina, nome):
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Ações", exact=True).click()
    pagina.get_by_role("button", name=f"Adicionar {nome}", exact=True).click()
    expect(pagina.locator("#torre")).to_be_hidden()


def resumos(pagina):
    return pagina.locator("#fila .resumo-bloco").all_inner_texts()


def salvar(pagina):
    pagina.keyboard.press("Control+s")


def test_a_categoria_acoes_oferece_as_nove_acoes(abrir_editor):
    pagina = pronto(abrir_editor())
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Ações", exact=True).click()
    assert [o.strip() for o in pagina.locator("#lista-acoes .opcao").all_inner_texts()] == [
        "mouse\nClique", "touch_app\nClicar em", "keyboard\nCombinação de teclas", "text_fields\nDigitar texto", "timer\nEsperar", "swap_vert\nRolar", "screenshot_monitor\nPrint guardado", "document_scanner\nTranscrever", "calculate\nCalcular",
    ]
    pagina.get_by_role("button", name="Voltar às categorias").click()
    expect(pagina.get_by_role("menuitem", name="Ações", exact=True)).to_be_visible()


def test_digitar_texto_resume_o_texto_no_cartao_e_salva(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Digitar texto")
    pagina.get_by_label("Texto", exact=True).fill("Olá, ação")
    assert resumos(pagina) == ["Digitar 'Olá, ação'"]
    pagina.get_by_label("Nome do fluxo").fill("f")
    salvar(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "texto", "texto": "Olá, ação"}]


def test_esperar_aceita_decimos_e_resume_com_virgula(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Esperar")
    assert resumos(pagina) == ["Esperar 1 s"]
    pagina.get_by_label("Segundos").fill("2.5")
    assert resumos(pagina) == ["Esperar 2,5 s"]
    pagina.get_by_label("Nome do fluxo").fill("f")
    salvar(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "esperar", "segundos": 2.5}]


def test_rolar_escolhe_a_direcao_e_os_cliques(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Rolar")
    pagina.get_by_label("Cliques da roda").fill("3")
    pagina.get_by_text("Para cima").click()
    assert resumos(pagina) == ["Rolar 3 para cima"]
    pagina.get_by_text("Para baixo").click()
    assert resumos(pagina) == ["Rolar 3 para baixo"]
    pagina.get_by_label("Nome do fluxo").fill("f")
    salvar(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "rolar", "direcao": "baixo", "cliques": 3}]


def test_print_guardado_nao_tem_ajustes(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Print guardado")
    assert resumos(pagina) == ["Print guardado"]
    pagina.get_by_label("Nome do fluxo").fill("f")
    salvar(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "print"}]


def esperar_escolha(dispositivo):
    prazo = time.monotonic() + 3
    while dispositivo.ao_escolher is None:
        assert time.monotonic() < prazo, "a página não pediu a escolha das teclas"
        time.sleep(0.01)


def test_combinacao_de_teclas_e_escolhida_apertando_as_teclas(abrir_editor, dispositivo, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Combinação de teclas")
    assert resumos(pagina) == ["Escolha as teclas"]
    pagina.get_by_role("button", name="Escolher teclas").click()
    expect(pagina.get_by_role("button", name="Aperte as teclas…")).to_be_visible()
    esperar_escolha(dispositivo)
    dispositivo.pressionar_atalho("Ctrl+C", 0x43, "ctrl")
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text("Ctrl+C")
    pagina.get_by_label("Nome do fluxo").fill("f")
    salvar(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "teclas", "atalho": {"nome": "Ctrl+C", "vk": 0x43, "modificadores": ["ctrl"]}}]


def test_esc_cancela_a_escolha_das_teclas(abrir_editor, dispositivo):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Combinação de teclas")
    pagina.get_by_role("button", name="Escolher teclas").click()
    esperar_escolha(dispositivo)
    pagina.keyboard.press("Escape")
    expect(pagina.get_by_role("button", name="Escolher teclas")).to_be_visible()
    assert dispositivo.ao_escolher is None
    assert resumos(pagina) == ["Escolha as teclas"]


def test_salvar_recusa_a_acao_incompleta_e_destaca_o_cartao(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Combinação de teclas")
    pagina.get_by_label("Nome do fluxo").fill("f")
    salvar(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Escolha as teclas da combinação")
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)
    assert not (tmp_path / "fluxos" / "f.json").exists()


def test_um_fluxo_salvo_com_acoes_volta_com_os_resumos(abrir_editor, app):
    blocos = [
        {"tipo": "teclas", "atalho": {"nome": "Ctrl+C", "vk": 0x43, "modificadores": ["ctrl"]}},
        {"tipo": "texto", "texto": "Olá"},
        {"tipo": "esperar", "segundos": 2.5},
        {"tipo": "rolar", "direcao": "baixo", "cliques": 3},
        {"tipo": "print"},
    ]
    assert app.salvar_fluxo("f", blocos) is None
    pagina = pronto(abrir_editor("f"), "f")
    expect(cartoes(pagina)).to_have_count(5)
    assert resumos(pagina) == ["Ctrl+C", "Digitar 'Olá'", "Esperar 2,5 s", "Rolar 3 para baixo", "Print guardado"]
