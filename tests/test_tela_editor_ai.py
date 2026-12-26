"""O bloco AI no editor: a torre, os ramos, o painel, o cartão, o salvar e o aviso de quando nenhum modelo foi baixado."""

import re

import pytest
from playwright.sync_api import expect

from conftest import salvar
from test_ai import VARIAVEIS, bloco_ai, certo
from test_tela_editor import adicionar, fluxo_salvo, gravacoes, pronto, titulos
from test_tela_editor_acoes import resumos
from test_tela_editor_clicar_em import arrastar
from test_tela_editor_decisao import G, arrastar_para, cartao_de, ramo, salvar_como, salvo
from test_tela_editor_selecao import caixa, sobre
from test_tela_editor_variaveis import abrir_variaveis, criar_variavel, painel
from test_tela_fluxos import ate


def adicionar_ai(pagina):
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="AI", exact=True).click()
    expect(pagina.locator("#torre")).to_be_hidden()


def do_painel(pagina):
    return pagina.locator("#painel [data-tipo=ai]")


def respostas(pagina):
    return pagina.locator("#respostas-ai .condicao")


def escolher_modo(pagina, nome):
    pagina.locator("#modo-ai").click()
    pagina.locator("#lista-de-modos .escolher-modo", has_text=nome).click()


def com_ai(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "lido", "string", Valor="x")
    criar_variavel(pagina, "loja", "string", Valor="y")
    criar_variavel(pagina, "n", Valor="3")
    painel(pagina).get_by_role("button", name="Fechar o painel").click()
    adicionar_ai(pagina)
    return pagina


@pytest.fixture
def com_fluxo(app, abrir_editor, criar, modelo):
    """O fluxo f: a, o AI (RESPONDEU com b, EM DÚVIDA vazio) e c."""
    gravacoes(criar, "a", "b", "c")
    assert salvar(app, "f", [G("a"), bloco_ai(respondeu=[G("b")]), G("c")], variaveis=VARIAVEIS) is None
    pagina = pronto(abrir_editor("f"), "f")
    pagina.set_viewport_size({"width": 1280, "height": 1200})
    return pagina


def test_o_ai_fica_logo_abaixo_de_gravacoes_na_torre(abrir_editor, modelo):
    pagina = pronto(abrir_editor())
    pagina.get_by_role("button", name="Adicionar bloco").click()
    assert pagina.locator("#torre .categorias .titulo").all_inner_texts()[-2:] == ["Gravações", "AI"]
    pagina.keyboard.press("Escape")
    adicionar_ai(pagina)
    assert titulos(pagina) == ["AI"] and resumos(pagina) == ["Escolha o texto a ler"]
    expect(pagina.get_by_role("button", name="Ramo RESPONDEU")).to_be_visible()
    expect(pagina.get_by_role("button", name="Ramo EM DÚVIDA")).to_be_visible()
    expect(do_painel(pagina)).to_be_visible()
    expect(pagina.locator("#sem-transcritor")).to_be_hidden()


def test_preencher_o_painel_o_cartao_mostra_e_salva(abrir_editor, modelo, tmp_path):
    pagina = com_ai(abrir_editor)
    ler = pagina.get_by_label("Texto a ler", exact=True)
    assert ler.locator("option").all_inner_texts() == ["Escolha a variável", "lido", "loja"]
    ler.select_option("lido")
    assert resumos(pagina) == ["lido → ?"]
    pagina.get_by_label("Contexto", exact=True).fill("É um recibo.")
    destino = respostas(pagina).get_by_label("Variável que recebe")
    assert destino.locator("option").all_inner_texts() == ["Escolha a variável", "lido", "loja", "n"]
    destino.select_option("loja")
    respostas(pagina).get_by_label("O que entra nela").fill("o nome da loja")
    pagina.get_by_label("Prazo da resposta (min)").fill("30")
    assert resumos(pagina) == ["lido → loja"]
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [bloco_ai(contexto="É um recibo.", prazo=1800)]


def test_varias_respostas_se_adicionam_e_se_tiram(abrir_editor, modelo):
    pagina = com_ai(abrir_editor)
    pagina.get_by_label("Texto a ler", exact=True).select_option("lido")
    tirar = lambda n: respostas(pagina).nth(n).get_by_role("button", name=re.compile("^Tirar"))  # noqa: E731
    expect(tirar(0)).to_be_hidden()  # uma resposta tem de haver
    respostas(pagina).nth(0).get_by_label("Variável que recebe").select_option("loja")
    mais = pagina.get_by_role("button", name="Adicionar resposta")
    mais.click()
    expect(respostas(pagina)).to_have_count(2)
    expect(respostas(pagina).nth(1).get_by_label("Variável que recebe")).to_be_focused()
    respostas(pagina).nth(1).get_by_label("Variável que recebe").select_option("lido")
    assert resumos(pagina) == ["lido → loja, lido"]
    tirar(0).click()
    assert resumos(pagina) == ["lido → lido"]
    for _ in range(9):
        mais.click()
    expect(respostas(pagina)).to_have_count(10)
    expect(mais).to_be_hidden()


def test_o_exemplo_do_contexto_some_ao_escrever_e_nao_vai_no_bloco(abrir_editor, modelo):
    pagina = com_ai(abrir_editor)
    contexto = pagina.get_by_label("Contexto", exact=True)
    assert "recibo" in contexto.get_attribute("placeholder") and contexto.input_value() == ""
    assert "loja" in respostas(pagina).get_by_label("O que entra nela").get_attribute("placeholder")
    salvar_como(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("variável de texto que a AI lê")
    pagina.get_by_label("Texto a ler", exact=True).select_option("lido")
    salvar_como(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("escreva o contexto")


def test_o_prazo_fora_do_limite_nao_vale_e_volta_ao_sair_do_campo(abrir_editor, modelo):
    prazo = do_painel(com_ai(abrir_editor)).get_by_label("Prazo da resposta (min)")
    prazo.fill("4")
    prazo.blur()
    expect(prazo).to_have_value("5")


def test_a_conferencia_a_duvida_e_o_raciocinio_se_escolhem_no_bloco(abrir_editor, modelo, tmp_path):
    pagina = com_ai(abrir_editor)
    raciocinio, conferir = pagina.get_by_label("Usar raciocínio"), pagina.get_by_label("Conferir com três respostas")
    duvida, votada = pagina.get_by_label("Seguir por EM DÚVIDA"), pagina.get_by_label("Usar a mais votada")
    expect(raciocinio).not_to_be_checked()
    expect(conferir).to_be_checked()
    expect(duvida).to_be_checked()
    expect(do_painel(pagina)).to_contain_text("RESPONDEU não garante que a resposta está certa")
    pagina.get_by_label("Texto a ler", exact=True).select_option("lido")
    pagina.get_by_label("Contexto", exact=True).fill("É um recibo.")
    respostas(pagina).get_by_label("Variável que recebe").select_option("loja")
    raciocinio.check()
    votada.check()
    conferir.uncheck()
    expect(votada).to_be_hidden()  # sem conferência não há voto
    conferir.check()
    expect(votada).to_be_checked()
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [bloco_ai(("loja", ""), contexto="É um recibo.", raciocinio=True, na_duvida="mais_votada")]


def test_os_valores_possiveis_so_aparecem_na_variavel_de_texto(abrir_editor, modelo, tmp_path):
    pagina = com_ai(abrir_editor)
    destino, valores = respostas(pagina).get_by_label("Variável que recebe"), respostas(pagina).get_by_label("Valores possíveis")
    expect(valores).to_be_hidden()
    destino.select_option("loja")
    valores.fill("sim\n\n não ")
    pagina.get_by_label("Texto a ler", exact=True).select_option("lido")
    pagina.get_by_label("Contexto", exact=True).fill("É um recibo.")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [bloco_ai(("loja", "", ["sim", "não"]), contexto="É um recibo.")]
    destino.select_option("n")
    expect(valores).to_be_hidden()
    pagina.keyboard.press("Control+s")
    ate(pagina, lambda: fluxo_salvo(tmp_path, "f")["blocos"] == [bloco_ai(("n", ""), contexto="É um recibo.")])


def test_que_tela_e_esta_ja_vem_preenchido_e_editavel(abrir_editor, modelo, tmp_path):
    pagina = com_ai(abrir_editor)
    modo, contexto = pagina.locator("#modo-ai"), pagina.get_by_label("Contexto", exact=True)
    assert do_painel(pagina).locator("select, input, textarea").first.get_attribute("id") == "ler-ai"
    modo.click()
    assert pagina.locator("#lista-de-modos .escolher-modo").all_inner_texts() == ["Livre", "Múltipla escolha", "Texto em cálculo", "Que tela é esta?"]
    modo.click()
    escolher_modo(pagina, "Que tela é esta?")  # nada foi escrito: não pergunta
    expect(pagina.locator("#trocar-modo")).to_be_hidden()
    assert "tela" in contexto.input_value()
    expect(pagina.locator("#painel header .tipo")).to_have_text("Que tela é esta?")
    respostas(pagina).get_by_label("Variável que recebe").select_option("loja")
    valores = respostas(pagina).get_by_label("Valores possíveis")
    expect(valores).to_have_value("questão\npede valor\nterminou\noutra")
    valores.fill("questão\nfim")
    pagina.get_by_label("Texto a ler", exact=True).select_option("lido")
    salvar_como(pagina)
    salvo(pagina)
    [b] = fluxo_salvo(tmp_path, "f")["blocos"]
    assert b["modo"] == "tela" and b["resposta"][0]["valores"] == ["questão", "fim"]


def test_multipla_escolha_pede_o_que_cada_variavel_recebe(abrir_editor, modelo, tmp_path):
    pagina = com_ai(abrir_editor)
    modo, opcoes = pagina.locator("#modo-ai"), pagina.get_by_label("Quantas opções a questão tem")
    expect(opcoes).to_be_hidden()
    escolher_modo(pagina, "Múltipla escolha")
    expect(opcoes).to_have_value("")
    expect(do_painel(pagina)).to_contain_text("Leia só a área da questão")
    expect(pagina.get_by_label("Usar raciocínio")).not_to_be_checked()
    expect(respostas(pagina).get_by_label("O que entra nela")).to_be_hidden()
    recebe, destino = respostas(pagina).nth(0).get_by_label("O que guardar"), respostas(pagina).nth(0).get_by_label("Variável que recebe")
    assert destino.locator("option").all_inner_texts() == ["Escolha a variável", "lido", "loja"]
    destino.select_option("loja")
    expect(respostas(pagina).get_by_label("Valores possíveis")).to_be_hidden()
    recebe.select_option("A posição (1 é a primeira)")
    expect(destino).to_have_value("")  # a posição é um número
    assert destino.locator("option").all_inner_texts() == ["Escolha a variável", "n"]
    destino.select_option("n")
    pagina.get_by_role("button", name="Adicionar resposta").click()
    expect(respostas(pagina).nth(1).get_by_label("O que guardar")).to_have_value("texto")
    respostas(pagina).nth(1).get_by_label("Variável que recebe").select_option("loja")
    opcoes.select_option("4")
    pagina.get_by_label("Texto a ler", exact=True).select_option("lido")
    salvar_como(pagina)
    salvo(pagina)
    [b] = fluxo_salvo(tmp_path, "f")["blocos"]
    assert b["modo"] == "escolha" and b["opcoes"] == 4 and b["resposta"] == [{"variavel": "n", "recebe": "posicao"}, {"variavel": "loja", "recebe": "texto"}]
    escolher_modo(pagina, "Livre")
    pagina.locator("#trocar-modo").get_by_role("button", name="Trocar", exact=True).click()
    expect(opcoes).to_be_hidden()
    pagina.get_by_label("Contexto", exact=True).fill("É um recibo.")
    respostas(pagina).get_by_label("Variável que recebe").select_option("loja")
    pagina.keyboard.press("Control+s")
    ate(pagina, lambda: fluxo_salvo(tmp_path, "f")["blocos"] == [bloco_ai(("loja", ""), contexto="É um recibo.")])  # nada da escolha fica no bloco


def test_texto_em_calculo_guarda_a_conta_numa_variavel_de_texto(abrir_editor, modelo, tmp_path):
    pagina = com_ai(abrir_editor)
    modo, abreviacoes = pagina.locator("#modo-ai"), pagina.get_by_label("Explicar números abreviados")
    expect(abreviacoes).not_to_be_checked()
    expect(pagina.locator("#da-conta-ai")).to_be_hidden()
    escolher_modo(pagina, "Texto em cálculo")
    expect(abreviacoes).to_be_checked()
    expect(pagina.get_by_label("Usar raciocínio")).to_be_checked()
    expect(pagina.locator("#da-conta-ai")).to_contain_text("Usar a conta da AI")
    expect(pagina.get_by_role("button", name="Adicionar resposta")).to_be_hidden()
    for campo in ("O que entra nela", "Valores possíveis", "O que guardar"):
        expect(respostas(pagina).get_by_label(campo)).to_be_hidden()
    destino = respostas(pagina).get_by_label("Variável que recebe")
    assert destino.locator("option").all_inner_texts() == ["Escolha a variável", "lido", "loja"]
    destino.select_option("loja")
    expect(respostas(pagina).get_by_label("Valores possíveis")).to_be_hidden()
    pagina.get_by_label("Texto a ler", exact=True).select_option("lido")
    abreviacoes.uncheck()
    salvar_como(pagina)
    salvo(pagina)
    [b] = fluxo_salvo(tmp_path, "f")["blocos"]
    assert b["modo"] == "calculo" and b["abreviacoes"] is False and b["resposta"] == [{"variavel": "loja"}]


def test_trocar_de_modo_num_bloco_editado_pergunta_antes(abrir_editor, modelo):
    pagina = com_ai(abrir_editor)
    modo, contexto = pagina.locator("#modo-ai"), pagina.get_by_label("Contexto", exact=True)
    pagina.get_by_label("Texto a ler", exact=True).select_option("lido")
    contexto.fill("Meu contexto.")
    escolher_modo(pagina, "Que tela é esta?")
    dialogo = pagina.locator("#trocar-modo")
    dialogo.get_by_role("button", name="Cancelar").click()
    expect(dialogo).to_be_hidden()
    expect(modo).to_contain_text("Livre")
    expect(contexto).to_have_value("Meu contexto.")
    escolher_modo(pagina, "Que tela é esta?")
    dialogo.get_by_role("button", name="Trocar", exact=True).click()
    expect(modo).to_contain_text("Que tela é esta?")
    expect(contexto).not_to_have_value("Meu contexto.")
    expect(pagina.get_by_label("Texto a ler", exact=True)).to_have_value("lido")  # o texto a ler não é do modo
    pagina.keyboard.press("Control+z")
    pagina.locator("#fila .cartao").first.click()
    expect(contexto).to_have_value("Meu contexto.")


# ---- os ramos ----


def test_o_mais_poe_o_bloco_no_ramo_escolhido_e_um_cartao_se_arrasta_para_o_outro(com_fluxo, tmp_path):
    pagina = com_fluxo
    arrastar_para(pagina, cartao_de(pagina, "c"), ramo(pagina, "duvida").locator(".vazio-ramo"))
    expect(ramo(pagina, "duvida").locator(".titulo-bloco")).to_have_text(["c"])
    pagina.get_by_role("button", name="Ramo RESPONDEU").click()
    adicionar(pagina, "a")
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [G("a"), bloco_ai(respondeu=[G("b"), G("a")], duvida=[G("c")])]


def test_duplicar_copia_os_ramos_e_apagar_pergunta_e_o_desfazer_devolve(com_fluxo):
    pagina = com_fluxo
    acoes = lambda: pagina.get_by_role("button", name="Ações de AI").first  # noqa: E731
    acoes().click()
    pagina.get_by_role("menuitem", name="Duplicar").click()
    assert titulos(pagina) == ["a", "AI", "b", "AI", "b", "c"]
    acoes().click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    dialogo = pagina.locator("#apagar-decisao")
    expect(dialogo.get_by_role("heading")).to_have_text("Apagar o bloco AI")
    dialogo.get_by_role("button", name="Apagar", exact=True).click()
    expect(pagina.locator(".titulo-bloco")).to_have_text(["a", "AI", "b", "c"])
    pagina.keyboard.press("Control+z")
    expect(pagina.locator(".titulo-bloco")).to_have_text(["a", "AI", "b", "AI", "b", "c"])


def test_a_selecao_em_caixa_alcanca_o_bloco_de_um_ramo(com_fluxo):
    pagina = com_fluxo
    caixa(pagina, *sobre(pagina, "b"))
    expect(pagina.locator(".cartao[data-selecionado] .titulo-bloco")).to_have_text(["b"])
    pagina.keyboard.press("Delete")
    expect(pagina.locator(".titulo-bloco")).to_have_text(["a", "AI", "c"])


# ---- sem modelo ----


def test_sem_modelo_avisa_e_leva_a_tela_de_download_sem_perder_o_fluxo(abrir_editor, principal, notificadas):
    pagina = pronto(abrir_editor())
    adicionar_ai(pagina)
    aviso = pagina.locator("#sem-transcritor")
    expect(aviso.get_by_role("heading")).to_have_text("Falta um modelo")
    aviso.get_by_role("button", name="Ir para o download").click()
    expect(aviso).to_be_hidden()
    assert titulos(pagina) == ["AI"]
    ate(pagina, lambda: principal.pedidos)
    assert principal.pedidos == ["mostrar"] and ["abrir_ia", None] in notificadas()


def test_o_aviso_do_transcritor_continua_com_o_texto_dele(abrir_editor, modelo):
    pagina = pronto(abrir_editor())
    pagina.evaluate("() => { avisarSemModelo('transcrever'); }")
    expect(pagina.locator("#sem-transcritor").get_by_role("heading")).to_have_text("Falta o transcritor")


# ---- testar ----


@pytest.fixture
def com_teste(app, abrir_editor, modelo):
    """O fluxo f, só com o AI, e o painel dele aberto."""
    assert salvar(app, "f", [bloco_ai(), {"tipo": "esperar", "segundos": 1}], variaveis=VARIAVEIS) is None
    pagina = pronto(abrir_editor("f"), "f")
    pagina.locator("#fila .cartao").first.click()
    return pagina


def pedir_teste(pagina, texto="PADARIA SOL"):
    pagina.get_by_label("Texto do teste").fill(texto)
    pagina.get_by_role("button", name="Testar", exact=True).click()


def test_testar_mostra_as_respostas_e_avisa_quando_o_bloco_mudou_depois(com_teste, motor):
    pagina, resultado = com_teste, com_teste.locator("#resultado-teste-ai")
    motor.respostas = [[certo(loja="Sol"), certo(loja="Lua"), certo(loja="Sol")]]
    pedir_teste(pagina)
    expect(resultado.locator(".ramo-do-teste")).to_have_text("EM DÚVIDA")
    expect(resultado).to_contain_text("As respostas não bateram")
    expect(resultado.locator(".valor-do-teste")).to_have_text(["loja = Sol", "loja = Lua", "loja = Sol"])
    expect(resultado.get_by_text("Motivo: Está no topo.")).to_have_count(3)
    expect(resultado.get_by_text("Texto lido")).to_have_count(0)
    antigo = resultado.locator(".teste-antigo")
    expect(antigo).to_be_hidden()
    pagina.get_by_label("Contexto", exact=True).fill("Outro contexto.")  # ainda sem salvar
    expect(antigo).to_be_visible()
    motor.respostas = [certo(loja="Sol")]
    pedir_teste(pagina)
    expect(resultado.locator(".ramo-do-teste")).to_have_text("RESPONDEU")
    assert motor.pedidos[-1]["instrucao"].startswith("Outro contexto.")
    pagina.locator("#fila .cartao").nth(1).click()
    pagina.locator("#fila .cartao").first.click()
    expect(resultado).to_be_visible()  # o resultado é do bloco, e volta com ele


def test_testar_um_bloco_incompleto_diz_o_motivo(com_teste, motor):
    com_teste.get_by_label("Contexto", exact=True).fill("")
    pedir_teste(com_teste)
    expect(com_teste.locator("#aviso")).to_contain_text("escreva o contexto")
    assert motor.pedidos == []


def test_o_teste_se_cancela_e_fechar_o_painel_tambem_cancela(com_teste, motor, app):
    pagina = com_teste
    motor.demorar = True
    fechar_painel = pagina.locator("#painel").get_by_role("button", name="Fechar o painel")
    for vez, parar in enumerate([pagina.get_by_role("button", name="Cancelar o teste"), fechar_painel], 1):
        pedir_teste(pagina)
        expect(pagina.locator("#andamento-teste-ai")).to_be_visible()
        parar.click()
        expect(pagina.locator("#andamento-teste-ai")).to_be_hidden()
        ate(pagina, lambda: motor.fechamentos == vez and not app._teste)
        expect(pagina.locator("#resultado-teste-ai")).to_be_hidden()
    pagina.locator("#fila .cartao").first.click()
    expect(pagina.get_by_role("button", name="Testar", exact=True)).to_be_visible()


def test_a_area_do_teste_mostra_o_texto_lido_e_nao_muda_o_fluxo(com_teste, abrir_marcar, motor, transcritor, dispositivo, png_de_teste):
    pagina = com_teste
    dispositivo.imagem, dispositivo.tela = png_de_teste, [640, 360]
    dispositivo.recortes[(50, 30, 50, 40)] = png_de_teste
    pagina.get_by_role("radio", name="Área da tela").check(force=True)
    pagina.get_by_role("button", name="Testar", exact=True).click()
    expect(pagina.locator("#aviso")).to_contain_text("Marque a área")
    pagina.get_by_role("button", name="Marcar a área do teste").click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    arrastar(janela, (101, 61), (201, 141))
    expect(pagina.locator("#miniatura-teste-ai")).to_be_visible()
    motor.respostas = ["PADARIA <b>SOL</b>", certo(loja="Sol")]
    pagina.get_by_role("button", name="Testar", exact=True).click()
    expect(pagina.locator("#resultado-teste-ai .texto-lido")).to_have_text("PADARIA <b>SOL</b>")
    assert motor.pedidos[0]["imagem"] == png_de_teste
    assert pagina.evaluate("[sujo(), estado.resolucao]") == [False, None]


def test_testar_sem_o_modelo_ou_sem_o_transcritor_leva_ao_download(com_teste, app, monkeypatch, principal):
    pagina, aviso = com_teste, com_teste.locator("#sem-transcritor")
    pagina.get_by_role("radio", name="Área da tela").check(force=True)
    pagina.get_by_role("button", name="Testar", exact=True).click()
    expect(aviso.get_by_role("heading")).to_have_text("Falta o transcritor")
    expect(aviso).to_contain_text("Para testar com uma área da tela")
    aviso.get_by_role("button", name="Agora não").click()
    monkeypatch.setattr(app._modelos, "_pronto", lambda arquivo: False)
    pagina.get_by_role("radio", name="Texto colado").check(force=True)
    pedir_teste(pagina)
    expect(aviso.get_by_role("heading")).to_have_text("Falta um modelo")
    aviso.get_by_role("button", name="Ir para o download").click()
    ate(pagina, lambda: principal.pedidos == ["mostrar"])


# ---- a sugestão do Livre ----

SUGERIDO = {"pergunta": "Há desconto?", "contexto": "É um recibo. Ache a loja e o total.",
            "variaveis": [{"nome": "loja", "tipo": "texto", "descricao": "o nome da loja"}, {"nome": "lido", "tipo": "decimal", "descricao": "o valor pago"}]}  # fmt: skip


def pedir_sugestao(pagina, objetivo="a loja e quanto paguei"):
    pagina.get_by_role("button", name="Sugerir a partir do objetivo").click()
    modal = pagina.locator("#sugestao-ai")
    modal.get_by_label("Objetivo").fill(objetivo)
    modal.get_by_role("button", name="Sugerir", exact=True).click()
    return modal


def test_a_sugestao_aparece_antes_e_usar_preenche_o_bloco_num_passo_so_do_desfazer(com_teste, motor):
    pagina = com_teste
    motor.respostas = [SUGERIDO]
    modal, contexto = pedir_sugestao(pagina), pagina.get_by_label("Contexto", exact=True)
    expect(modal).to_contain_text("É um recibo. Ache a loja e o total.")
    expect(modal).to_contain_text("lido_2nova, double. O nome lido já é de outra variável")
    expect(modal).to_contain_text("lojajá existe no fluxo")
    expect(modal).to_contain_text("Há desconto?")  # é só uma dica
    expect(modal).to_contain_text("troca o contexto e as respostas")
    expect(contexto).to_have_value("O texto é um recibo.")
    antes = pagina.evaluate("foto()")
    modal.get_by_role("button", name="Usar a sugestão").click()
    expect(contexto).to_have_value("É um recibo. Ache a loja e o total.")
    assert [d.input_value() for d in respostas(pagina).get_by_label("Variável que recebe").all()] == ["loja", "lido_2"]
    assert pagina.evaluate("estado.variaveis.at(-1)") == {"nome": "lido_2", "tipo": "double", "regra": "fixo", "valor": 0}
    pagina.locator("#painel header h2").click()
    pagina.keyboard.press("Control+z")
    ate(pagina, lambda: pagina.evaluate("foto()") == antes)


def test_recusar_ou_fechar_a_sugestao_nao_muda_nada(com_teste, motor):
    pagina = com_teste
    antes = pagina.evaluate("foto()")
    for fechar in (lambda m: m.get_by_role("button", name="Cancelar", exact=True).click(), lambda m: pagina.keyboard.press("Escape")):
        motor.respostas = [SUGERIDO]
        modal = pedir_sugestao(pagina)
        expect(modal.get_by_role("button", name="Usar a sugestão")).to_be_visible()
        fechar(modal)
        expect(modal).to_be_hidden()
        assert pagina.evaluate("foto()") == antes


def test_a_sugestao_se_cancela_e_a_falha_mostra_o_motivo(com_teste, motor, app):
    pagina = com_teste
    motor.demorar = True
    modal = pedir_sugestao(pagina)
    expect(modal.locator("#andamento-sugestao")).to_be_visible()
    modal.get_by_role("button", name="Cancelar o pedido").click()
    expect(modal.locator("#andamento-sugestao")).to_be_hidden()
    ate(pagina, lambda: app._teste is None)
    motor.demorar, motor.respostas = False, ["nada"]
    modal.get_by_role("button", name="Sugerir", exact=True).click()
    expect(modal.get_by_role("alert")).to_contain_text("fora da forma")
    expect(modal.get_by_role("button", name="Usar a sugestão")).to_be_hidden()
    motor.demorar = True
    modal.get_by_role("button", name="Sugerir", exact=True).click()
    expect(modal.locator("#andamento-sugestao")).to_be_visible()
    pagina.keyboard.press("Escape")
    ate(pagina, lambda: app._teste is None)
    assert motor.fechado


def test_a_sugestao_e_so_do_livre_e_sem_modelo_leva_ao_download(com_teste, app, monkeypatch):
    pagina = com_teste
    botao = pagina.get_by_role("button", name="Sugerir a partir do objetivo")
    monkeypatch.setattr(app._modelos, "_pronto", lambda arquivo: False)
    botao.click()
    expect(pagina.locator("#sem-transcritor")).to_contain_text("Para sugerir, baixe antes um modelo")
    expect(pagina.locator("#sugestao-ai")).to_be_hidden()
    pagina.locator("#sem-transcritor .cancelar").click()
    escolher_modo(pagina, "Que tela é esta?")
    pagina.locator("#trocar-modo .principal").click()
    expect(botao).to_be_hidden()


# ---- os modos salvos ----

def salvar_o_modo(pagina, nome):
    pagina.get_by_role("button", name="Salvar como modo").click()
    modal = pagina.locator("#nomear-modo")
    modal.get_by_label("Nome").fill(nome)
    modal.get_by_role("button", name="Salvar", exact=True).click()
    return modal


def acao_do_modo(pagina, nome, acao):
    pagina.locator("#modo-ai").click()
    pagina.get_by_role("button", name=f"Ações do modo {nome}").click()
    pagina.get_by_role("menuitem", name=acao).click()


def test_salvar_como_modo_e_usar_noutro_fluxo_cria_o_que_falta_num_passo_so(com_teste, app, abrir_editor):
    pagina = com_teste
    expect(salvar_o_modo(pagina, "Recibo")).to_be_hidden()
    expect(pagina.locator("#aviso")).to_contain_text("Modo salvo")
    pagina.locator("#modo-ai").click()
    assert [t.split("\n")[0] for t in pagina.locator("#lista-de-modos .escolher-modo").all_inner_texts()] == ["Livre", "Múltipla escolha", "Texto em cálculo", "Que tela é esta?", "Recibo"]
    app.fechar_editor()
    pagina = pronto(abrir_editor())
    adicionar_ai(pagina)
    antes = pagina.evaluate("foto()")
    modal = pagina.locator("#trocar-modo")
    escolher_modo(pagina, "Recibo")
    expect(modal).to_contain_text("lojanova, string")
    expect(modal).not_to_contain_text("será trocado")
    modal.get_by_role("button", name="Cancelar").click()
    assert pagina.evaluate("foto()") == antes
    escolher_modo(pagina, "Recibo")
    modal.get_by_role("button", name="Trocar", exact=True).click()
    expect(pagina.get_by_label("Contexto", exact=True)).to_have_value("O texto é um recibo.")
    expect(respostas(pagina).get_by_label("Variável que recebe")).to_have_value("loja")
    assert pagina.evaluate("estado.variaveis") == [{"nome": "loja", "tipo": "string", "regra": "fixo", "valor": ""}]
    pagina.keyboard.press("Control+z")
    ate(pagina, lambda: pagina.evaluate("foto()") == antes)


def test_um_nome_repetido_pergunta_antes_de_substituir(com_teste):
    pagina = com_teste
    expect(salvar_o_modo(pagina, "Recibo")).to_be_hidden()
    pagina.get_by_label("Contexto", exact=True).fill("Outro contexto.")
    modal = salvar_o_modo(pagina, "recibo")
    expect(modal).to_contain_text("Já existe um modo chamado Recibo")
    modal.get_by_label("Nome").fill("livre")  # mudar o nome desfaz a pergunta
    modal.get_by_role("button", name="Salvar", exact=True).click()
    expect(modal.get_by_role("alert")).to_contain_text("modo do app")
    modal.get_by_label("Nome").fill("recibo")
    modal.get_by_role("button", name="Salvar", exact=True).click()
    modal.get_by_role("button", name="Substituir").click()
    expect(modal).to_be_hidden()
    ate(pagina, lambda: pagina.evaluate("modosSalvos.map((m) => m.nome)") == ["recibo"])


def test_o_menu_renomeia_e_apaga_so_os_salvos_sem_mudar_o_bloco(com_teste):
    pagina = com_teste
    expect(salvar_o_modo(pagina, "Recibo")).to_be_hidden()
    antes = pagina.evaluate("foto()")
    acao_do_modo(pagina, "Recibo", "Renomear modo")
    modal = pagina.locator("#nomear-modo")
    expect(modal.get_by_label("Nome")).to_have_value("Recibo")
    modal.get_by_label("Nome").fill("Nota")
    modal.get_by_role("button", name="Renomear").click()
    expect(pagina.locator("#lista-de-modos .mais-modo")).to_have_count(1)
    expect(pagina.locator("#lista-de-modos .escolher-modo").last).to_contain_text("Nota")
    pagina.locator("#modo-ai").click()
    acao_do_modo(pagina, "Nota", "Apagar modo")
    dialogo = pagina.locator("#apagar-decisao")
    expect(dialogo).to_contain_text("“Nota” sai da lista")
    dialogo.get_by_role("button", name="Cancelar").click()
    expect(pagina.locator("#lista-de-modos .mais-modo")).to_have_count(1)
    pagina.locator("#modo-ai").click()
    acao_do_modo(pagina, "Nota", "Apagar modo")
    dialogo.get_by_role("button", name="Apagar").click()
    expect(pagina.locator("#lista-de-modos .mais-modo")).to_have_count(0)
    assert pagina.evaluate("foto()") == antes


def test_modos_danificados_avisam_e_o_editor_abre(app, abrir_editor, modelo, tmp_path):
    (tmp_path / "modos.json").write_text("{", encoding="utf-8")
    pagina = pronto(abrir_editor())
    expect(pagina.locator("#aviso")).to_contain_text("danificada")
    adicionar_ai(pagina)
    expect(do_painel(pagina)).to_be_visible()
