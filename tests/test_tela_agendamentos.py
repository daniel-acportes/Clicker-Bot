"""A aba Agendamentos: lista, janela de criar e editar, chave de ligar, excluir. A hora do App é a do DispositivoFalso
(sexta, 4/12/2026, 7:00); a página usa a do navegador, que o `clock` do Playwright iguala."""

import re
from datetime import datetime

import pytest
from playwright.sync_api import expect
from conftest import salvar

AGORA = datetime(2026, 12, 4, 7, 0)
CAMPOS = ("hora", "dias", "data", "tipo", "nome", "repeticoes", "antecedencia")


def dados(**campos):
    return {"hora": "08:00", "dias": [4], "data": None, "tipo": "gravacao", "nome": "g", "repeticoes": 1, "antecedencia": 5} | campos


@pytest.fixture
def agendar(app, criar):
    """Cria a gravação "g" e agenda; devolve o id do agendamento novo."""
    criar("g")

    def agendar(**campos):
        assert app.salvar_agendamento(dados(**campos)) is None
        return app.agendamentos()[-1]["id"]

    return agendar


@pytest.fixture
def abrir_agenda(abrir_parado):
    def abrir_agenda():
        pagina = abrir_parado()
        pagina.clock.install(time=AGORA)
        pagina.get_by_role("tab", name="Agendamentos").click()
        return pagina

    return abrir_agenda


def cartoes(pagina):
    return pagina.locator("#lista-agendamentos .agendamento")


def cartao(pagina, hora):
    return cartoes(pagina).filter(has=pagina.locator(".hora", has_text=hora))


def abrir_novo(pagina):
    pagina.get_by_role("button", name="Novo agendamento").click()
    modal = pagina.get_by_role("dialog", name="Novo agendamento")
    expect(modal).to_be_visible()
    return modal


def abrir_edicao(pagina, hora):
    cartao(pagina, hora).get_by_role("button", name=re.compile("^Editar")).click()
    modal = pagina.get_by_role("dialog", name="Editar agendamento")
    expect(modal).to_be_visible()
    return modal


def hora_de(modal):
    return modal.get_by_role("spinbutton", name="Hora")


def minuto_de(modal):
    return modal.get_by_role("spinbutton", name="Minuto")


def escolher(modal, nome):
    modal.get_by_role("button", name=nome, exact=True).click()


def salvos(app):
    return [{c: a[c] for c in CAMPOS} for a in app.agendamentos()]


# ---- a aba ----


def test_a_aba_existe_e_sem_agendamentos_convida_a_criar(abrir_agenda):
    pagina = abrir_agenda()
    expect(pagina.get_by_role("heading", name="Agendamentos")).to_be_visible()
    expect(pagina.locator("#vazio-agendamentos")).to_contain_text("Use o botão +")
    expect(pagina.locator("#proximo")).to_be_hidden()
    expect(pagina.get_by_role("button", name="Novo agendamento")).to_be_visible()
    # os botões das outras abas saem de cena
    expect(pagina.get_by_role("button", name="Gravar")).to_be_hidden()
    expect(pagina.get_by_role("button", name="Executar")).to_be_hidden()


def test_com_agendamentos_o_convite_some(abrir_agenda, agendar):
    agendar()
    pagina = abrir_agenda()
    expect(pagina.locator("#vazio-agendamentos")).to_be_hidden()


def test_cartao_mostra_hora_dias_o_que_roda_com_o_icone_e_a_chave(abrir_agenda, agendar, app):
    assert app.renomear("g", "g", "home") is None
    agendar(dias=[0, 2, 4])
    pagina = abrir_agenda()
    um = cartoes(pagina)
    expect(um).to_have_count(1)
    expect(um.locator(".hora")).to_have_text("08:00")
    expect(um.locator(".dias")).to_have_text("Seg · Qua · Sex")
    expect(um.locator(".alvo-nome")).to_have_text("g")
    expect(um.locator(".alvo-tile .icone")).to_have_text("home")
    expect(um.get_by_role("switch", name="Agendamento de g às 08:00")).to_be_checked()


@pytest.mark.parametrize(
    "campos, texto",
    [
        ({"dias": [0, 1, 2, 3, 4, 5, 6]}, "Todos os dias"),
        ({"dias": [0, 1, 2, 3, 4]}, "Dias úteis"),
        ({"dias": [5, 6]}, "Fins de semana"),
        ({"dias": None, "data": "2026-12-11"}, "11 de dez"),
    ],
)
def test_texto_dos_dias_ou_da_data(abrir_agenda, agendar, campos, texto):
    agendar(**campos)
    expect(cartoes(abrir_agenda()).locator(".dias")).to_contain_text(texto)


def test_cartao_de_um_fluxo_usa_o_icone_do_fluxo(abrir_agenda, app, criar):
    criar("g")
    assert salvar(app, "f", [{"nome": "g", "velocidade": 1, "ciclos": 1}], None, "bolt", None) is None
    assert app.salvar_agendamento(dados(tipo="fluxo", nome="f")) is None
    pagina = abrir_agenda()
    expect(cartoes(pagina).locator(".alvo-nome")).to_have_text("f")
    expect(cartoes(pagina).locator(".alvo-tile .icone")).to_have_text("bolt")


def test_antecedencia_e_repeticoes_aparecem_so_no_hover(abrir_agenda, agendar):
    agendar(repeticoes=3, antecedencia=5)
    pagina = abrir_agenda()
    mais = cartoes(pagina).locator(".mais")
    expect(mais).to_have_css("opacity", "0")
    cartoes(pagina).hover()
    expect(mais).to_have_css("opacity", "1")
    expect(mais).to_contain_text("3 repetições")
    expect(mais).to_contain_text("aviso 5 min antes")


def test_cartoes_ficam_em_ordem_de_horario(abrir_agenda, agendar):
    agendar(hora="18:00")
    agendar(hora="06:30")
    agendar(hora="12:00")
    expect(abrir_agenda().locator(".agendamento .hora")).to_have_text(["06:30", "12:00", "18:00"])


# ---- quanto falta ----


def test_o_topo_mostra_quanto_falta_para_o_proximo(abrir_agenda, agendar):
    agendar(hora="10:20")
    agendar(hora="12:00", dias=[4, 5])
    pagina = abrir_agenda()
    expect(pagina.locator("#proximo .texto")).to_have_text("Próximo em 3 h 20 min")
    expect(cartao(pagina, "10:20").locator(".falta")).to_have_text("Em 3 h 20 min")
    expect(cartao(pagina, "12:00").locator(".falta")).to_have_text("Em 5 h")


def test_o_proximo_ignora_desligados_e_pausados_e_some_sem_nenhum(abrir_agenda, agendar, app):
    desligado = agendar(hora="08:00")
    pausado = agendar(hora="09:00", dias=[4, 0])
    agendar(hora="10:00", dias=[4, 0])
    app.ligar_agendamento(desligado, False)
    app.pular_agendamento(pausado)
    pagina = abrir_agenda()
    expect(pagina.locator("#proximo .texto")).to_have_text("Próximo em 3 h")
    for a in app.agendamentos():
        app.ligar_agendamento(a["id"], False)
    pagina.get_by_role("tab", name="Gravações").click()
    pagina.get_by_role("tab", name="Agendamentos").click()
    expect(pagina.locator("#proximo")).to_be_hidden()


def test_quanto_falta_se_atualiza_com_o_tempo(abrir_agenda, agendar):
    agendar(hora="10:20")
    pagina = abrir_agenda()
    expect(pagina.locator("#proximo .texto")).to_have_text("Próximo em 3 h 20 min")
    pagina.clock.fast_forward("01:00:00")
    expect(pagina.locator("#proximo .texto")).to_have_text("Próximo em 2 h 20 min")
    expect(cartoes(pagina).locator(".falta")).to_have_text("Em 2 h 20 min")


def test_a_lista_se_atualiza_quando_uma_execucao_agendada_termina(abrir_agenda, agendar, app, dispositivo):
    agendar(hora="08:00")
    pagina = abrir_agenda()
    expect(cartoes(pagina).locator(".falta")).to_have_text("Em 1 h")
    dispositivo.hora_local = datetime(2026, 12, 4, 8, 0)
    app.conferir_agendamentos()  # roda e termina; a página recebe o "fim" e pede a lista de novo
    expect(cartoes(pagina).locator(".falta")).to_have_text("Em 7 d 1 h")


def test_ao_abrir_a_aba_a_lista_se_atualiza(abrir_agenda, agendar, app):
    pagina = abrir_agenda()
    expect(cartoes(pagina)).to_have_count(0)
    agendar(hora="09:00")
    pagina.get_by_role("tab", name="Gravações").click()
    pagina.get_by_role("tab", name="Agendamentos").click()
    expect(cartoes(pagina)).to_have_count(1)


# ---- a chave ----


def test_ligar_um_desligado(abrir_agenda, agendar, app):
    id = agendar()
    app.ligar_agendamento(id, False)
    pagina = abrir_agenda()
    chave = cartoes(pagina).get_by_role("switch")
    expect(chave).not_to_be_checked()
    expect(cartoes(pagina).locator(".falta")).to_be_hidden()
    chave.click()
    expect(chave).to_be_checked()
    assert app.agendamentos()[0]["ligado"] is True
    expect(cartoes(pagina).locator(".falta")).to_have_text("Em 1 h")


def test_desligar_um_de_data_unica_desliga_direto(abrir_agenda, agendar, app):
    agendar(dias=None, data="2026-12-10")
    pagina = abrir_agenda()
    cartoes(pagina).get_by_role("switch").click()
    expect(cartoes(pagina)).to_have_class(re.compile("desligado"))  # o App já respondeu e a lista foi lida de novo
    expect(cartoes(pagina).get_by_role("switch")).not_to_be_checked()
    expect(pagina.get_by_role("dialog")).to_have_count(0)
    assert app.agendamentos()[0]["ligado"] is False


def test_semanal_que_ainda_roda_hoje_pergunta_se_e_so_por_hoje(abrir_agenda, agendar, app):
    agendar(hora="08:00", dias=[4, 0])
    pagina = abrir_agenda()
    cartoes(pagina).get_by_role("switch").click()
    pergunta = pagina.get_by_role("dialog", name="Desligar agendamento")
    expect(pergunta).to_be_visible()
    expect(pergunta).to_contain_text("Desabilitar só por hoje?")
    pergunta.get_by_role("button", name="Só desta vez").click()
    um = cartoes(pagina)
    expect(um.locator(".pausa")).to_contain_text("segunda, 8:00")
    expect(um.get_by_role("switch")).to_be_checked()
    atual = app.agendamentos()[0]
    assert atual["ligado"] is True and atual["pular"] is not None
    expect(pagina.locator("#proximo .texto")).to_have_text("Próximo em 3 d 1 h")


def test_responder_nao_desliga_o_semanal_de_vez(abrir_agenda, agendar, app):
    agendar(hora="08:00", dias=[4, 0])
    pagina = abrir_agenda()
    cartoes(pagina).get_by_role("switch").click()
    pagina.get_by_role("dialog", name="Desligar agendamento").get_by_role("button", name="Desligar de vez").click()
    expect(cartoes(pagina)).to_have_class(re.compile("desligado"))
    atual = app.agendamentos()[0]
    assert atual["ligado"] is False and atual["pular"] is None


def test_semanal_que_nao_roda_mais_hoje_pergunta_pela_proxima_vez_com_o_dia_e_a_hora(abrir_agenda, agendar, app):
    agendar(hora="08:00", dias=[0])
    pagina = abrir_agenda()
    cartoes(pagina).get_by_role("switch").click()
    pergunta = pagina.get_by_role("dialog", name="Desligar agendamento")
    expect(pergunta).to_contain_text("Só na próxima vez (segunda, 8:00)?")
    pergunta.get_by_role("button", name="Só desta vez").click()
    expect(cartoes(pagina).locator(".pausa")).to_be_visible()
    assert app.agendamentos()[0]["pular"] is not None


def test_a_pergunta_usa_o_dia_e_a_hora_reais_da_proxima_vez(abrir_agenda, agendar):
    agendar(hora="14:30", dias=[2])
    pagina = abrir_agenda()
    cartoes(pagina).get_by_role("switch").click()
    expect(pagina.get_by_role("dialog", name="Desligar agendamento")).to_contain_text("(quarta, 14:30)")


@pytest.mark.parametrize("como", ["esc", "fechar"])
def test_fechar_a_pergunta_nao_muda_nada_e_a_chave_volta(abrir_agenda, agendar, app, como):
    agendar(hora="08:00", dias=[4, 0])
    pagina = abrir_agenda()
    chave = cartoes(pagina).get_by_role("switch")
    chave.click()
    pergunta = pagina.get_by_role("dialog", name="Desligar agendamento")
    expect(pergunta).to_be_visible()
    if como == "esc":
        pagina.keyboard.press("Escape")
    else:
        pergunta.get_by_role("button", name="Fechar").click()
    expect(pergunta).to_be_hidden()
    expect(chave).to_be_checked()
    atual = app.agendamentos()[0]
    assert atual["ligado"] is True and atual["pular"] is None


def test_pausado_so_na_proxima_vez_mostra_quando_volta_e_pode_ser_religado(abrir_agenda, agendar, app):
    id = agendar(hora="08:00", dias=[4, 0])
    app.pular_agendamento(id)
    pagina = abrir_agenda()
    um = cartoes(pagina)
    expect(um.locator(".pausa")).to_contain_text("Pausado")
    expect(um.locator(".pausa")).to_contain_text("volta segunda, 8:00")
    expect(um.locator(".falta")).to_be_hidden()
    um.get_by_role("button", name="Religar").click()
    expect(um.locator(".pausa")).to_be_hidden()
    expect(um.locator(".falta")).to_have_text("Em 1 h")
    assert app.agendamentos()[0]["pular"] is None


def test_desligar_um_pausado_desliga_direto(abrir_agenda, agendar, app):
    id = agendar(hora="08:00", dias=[4, 0])
    app.pular_agendamento(id)
    pagina = abrir_agenda()
    cartoes(pagina).get_by_role("switch").click()
    expect(cartoes(pagina)).to_have_class(re.compile("desligado"))  # o App já respondeu e a lista foi lida de novo
    expect(cartoes(pagina).get_by_role("switch")).not_to_be_checked()
    expect(pagina.get_by_role("dialog")).to_have_count(0)
    assert app.agendamentos()[0]["ligado"] is False


def test_ligar_de_data_que_ja_passou_mostra_o_motivo_e_a_chave_volta(abrir_agenda, agendar, app, dispositivo):
    id = agendar(dias=None, data="2026-12-10")
    app.ligar_agendamento(id, False)
    dispositivo.hora_local = datetime(2026, 12, 11, 7, 0)
    pagina = abrir_agenda()
    cartoes(pagina).get_by_role("switch").click()
    expect(pagina.locator("#aviso")).to_contain_text("Essa data já passou")
    expect(cartoes(pagina).get_by_role("switch")).not_to_be_checked()


# ---- a janela: novo ----


def test_o_mais_abre_a_janela_com_os_valores_iniciais(abrir_agenda, agendar):
    pagina = abrir_agenda()
    modal = abrir_novo(pagina)
    expect(hora_de(modal)).to_have_attribute("aria-valuetext", "08")  # a próxima hora cheia
    expect(minuto_de(modal)).to_have_attribute("aria-valuetext", "00")
    expect(modal.get_by_label("Repetições")).to_have_value("1")
    expect(modal.get_by_label("Aviso")).to_have_value("5")
    expect(modal.get_by_role("radio", name="Semanal")).to_be_checked()
    expect(modal.get_by_role("checkbox", name="Sex", exact=True)).to_be_checked()  # o dia de hoje
    expect(modal.get_by_role("checkbox", name="Seg", exact=True)).not_to_be_checked()
    expect(modal.locator(".calendario")).to_be_hidden()
    expect(modal.get_by_role("button", name="Excluir")).to_be_hidden()
    for nome in ("Cancelar", "Salvar"):
        expect(modal.get_by_role("button", name=nome)).to_be_visible()


def test_a_janela_oferece_as_gravacoes_e_troca_para_os_fluxos(abrir_agenda, criar, criar_fluxo):
    criar("g")
    criar("h")
    criar_fluxo("f", ["g"])
    modal = abrir_novo(abrir_agenda())
    expect(modal.locator(".opcao .texto")).to_have_text(["g", "h"])
    modal.get_by_role("radio", name="Fluxo").check()
    expect(modal.locator(".opcao .texto")).to_have_text(["f"])


def test_salvar_semanal_cria_o_agendamento_e_o_cartao(abrir_agenda, app, criar):
    criar("g")
    pagina = abrir_agenda()
    modal = abrir_novo(pagina)
    modal.get_by_role("checkbox", name="Seg", exact=True).check()
    escolher(modal, "g")
    modal.get_by_label("Repetições").fill("3")
    modal.get_by_label("Aviso").fill("0")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    assert salvos(app) == [dados(dias=[0, 4], repeticoes=3, antecedencia=0)]
    expect(cartoes(pagina)).to_have_count(1)
    expect(cartoes(pagina).locator(".dias")).to_have_text("Seg · Sex")


def test_salvar_um_fluxo(abrir_agenda, app, criar, criar_fluxo):
    criar("g")
    criar_fluxo("f", ["g"])
    modal = abrir_novo(abrir_agenda())
    modal.get_by_role("radio", name="Fluxo").check()
    escolher(modal, "f")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    assert salvos(app) == [dados(tipo="fluxo", nome="f")]


def test_salvar_sem_escolher_o_que_executar_mostra_o_erro_acima_dos_botoes(abrir_agenda, app, criar):
    criar("g")
    modal = abrir_novo(abrir_agenda())
    modal.get_by_role("button", name="Salvar").click()
    erro = modal.locator(".erro")
    expect(erro).to_have_text("Escolha o que executar.")
    assert erro.bounding_box()["y"] + erro.bounding_box()["height"] <= modal.locator("footer").bounding_box()["y"]
    assert app.agendamentos() == []
    expect(modal).to_be_visible()


def test_o_aviso_vazio_e_recusado(abrir_agenda, app, criar):
    criar("g")
    modal = abrir_novo(abrir_agenda())
    escolher(modal, "g")
    modal.get_by_label("Aviso").fill("")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal.locator(".erro")).to_contain_text("antecedência")
    assert app.agendamentos() == []


def test_cancelar_nao_cria_nada(abrir_agenda, app, criar):
    criar("g")
    modal = abrir_novo(abrir_agenda())
    escolher(modal, "g")
    modal.get_by_role("button", name="Cancelar").click()
    expect(modal).to_be_hidden()
    assert app.agendamentos() == []


# ---- as colunas da hora ----


def test_roda_do_mouse_gira_a_coluna(abrir_agenda):
    modal = abrir_novo(abrir_agenda())
    hora = hora_de(modal)
    hora.hover()
    modal.page.mouse.wheel(0, 100)
    expect(hora).to_have_attribute("aria-valuetext", "09")
    modal.page.mouse.wheel(0, -100)
    modal.page.mouse.wheel(0, -100)
    expect(hora).to_have_attribute("aria-valuetext", "07")


def test_arrastar_a_coluna_para_cima_avanca(abrir_agenda):
    pagina = abrir_agenda()
    modal = abrir_novo(pagina)
    minuto = minuto_de(modal)
    caixa = minuto.bounding_box()
    x, y = caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2
    pagina.mouse.move(x, y)
    pagina.mouse.down()
    pagina.mouse.move(x, y - 90, steps=6)
    pagina.mouse.up()
    expect(minuto).to_have_attribute("aria-valuetext", "02")
    pagina.mouse.move(x, y)
    pagina.mouse.down()
    pagina.mouse.move(x, y + 130, steps=6)  # para baixo volta
    pagina.mouse.up()
    expect(minuto).to_have_attribute("aria-valuetext", "59")  # dá a volta: 02 - 3


def test_clicar_num_vizinho_escolhe_o_valor(abrir_agenda):
    modal = abrir_novo(abrir_agenda())
    hora_de(modal).locator('.n[data-o="2"]').click()
    expect(hora_de(modal)).to_have_attribute("aria-valuetext", "10")
    hora_de(modal).locator('.n[data-o="-1"]').click()
    expect(hora_de(modal)).to_have_attribute("aria-valuetext", "09")


def test_setas_giram_e_dao_a_volta(abrir_agenda):
    modal = abrir_novo(abrir_agenda())
    hora = hora_de(modal)
    hora.focus()
    hora.press("ArrowDown")
    expect(hora).to_have_attribute("aria-valuetext", "09")
    hora.press("ArrowUp")
    hora.press("ArrowUp")
    expect(hora).to_have_attribute("aria-valuetext", "07")
    hora.press("Home")
    hora.press("ArrowUp")
    expect(hora).to_have_attribute("aria-valuetext", "23")  # dá a volta
    expect(hora).to_have_attribute("aria-valuenow", "23")


def test_digitar_numeros_preenche_a_hora_e_passa_para_os_minutos(abrir_agenda, app, criar):
    criar("g")
    pagina = abrir_agenda()
    modal = abrir_novo(pagina)
    hora_de(modal).focus()
    pagina.keyboard.type("0930")
    expect(hora_de(modal)).to_have_attribute("aria-valuetext", "09")
    expect(minuto_de(modal)).to_have_attribute("aria-valuetext", "30")
    escolher(modal, "g")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    assert app.agendamentos()[0]["hora"] == "09:30"


def test_digito_grande_demais_para_a_dezena_completa_sozinho(abrir_agenda):
    pagina = abrir_agenda()
    modal = abrir_novo(pagina)
    hora_de(modal).focus()
    pagina.keyboard.type("7")  # nenhuma hora começa com 7 e passa de 23: já vale 07
    expect(hora_de(modal)).to_have_attribute("aria-valuetext", "07")
    expect(minuto_de(modal)).to_be_focused()


# ---- o calendário ----


def test_data_unica_troca_os_dias_pelo_calendario(abrir_agenda):
    modal = abrir_novo(abrir_agenda())
    modal.get_by_role("radio", name="Data única").check()
    expect(modal.locator(".calendario")).to_be_visible()
    expect(modal.get_by_role("checkbox", name="Seg", exact=True)).to_be_hidden()
    modal.get_by_role("radio", name="Semanal").check()
    expect(modal.locator(".calendario")).to_be_hidden()
    expect(modal.get_by_role("checkbox", name="Seg", exact=True)).to_be_visible()


def test_calendario_nao_deixa_data_passada_nem_a_mais_de_um_ano(abrir_agenda):
    modal = abrir_novo(abrir_agenda())
    modal.get_by_role("radio", name="Data única").check()
    cal = modal.locator(".calendario")
    expect(cal.locator(".mes-ano")).to_have_text("dezembro de 2026")
    expect(cal.locator('.dia[data-data="2026-12-03"]')).to_be_disabled()
    expect(cal.locator('.dia[data-data="2026-12-04"]')).to_be_enabled()
    expect(cal.get_by_role("button", name="Mês anterior")).to_be_disabled()
    for _ in range(12):
        cal.get_by_role("button", name="Próximo mês").click()
    expect(cal.locator(".mes-ano")).to_have_text("dezembro de 2027")
    expect(cal.locator('.dia[data-data="2027-12-04"]')).to_be_enabled()
    expect(cal.locator('.dia[data-data="2027-12-05"]')).to_be_disabled()
    expect(cal.get_by_role("button", name="Próximo mês")).to_be_disabled()


def test_salvar_com_data_unica(abrir_agenda, app, criar):
    criar("g")
    modal = abrir_novo(abrir_agenda())
    modal.get_by_role("radio", name="Data única").check()
    modal.locator('.dia[data-data="2026-12-10"]').click()
    expect(modal.locator('.dia[data-data="2026-12-10"]')).to_have_attribute("aria-pressed", "true")
    modal.locator('.dia[data-data="2026-12-11"]').click()  # trocar a escolha
    expect(modal.locator('.dia[aria-pressed="true"]')).to_have_count(1)
    escolher(modal, "g")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    assert salvos(app) == [dados(dias=None, data="2026-12-11")]


def test_data_unica_sem_data_pede_a_data(abrir_agenda, app, criar):
    criar("g")
    modal = abrir_novo(abrir_agenda())
    modal.get_by_role("radio", name="Data única").check()
    escolher(modal, "g")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal.locator(".erro")).to_have_text("Escolha a data no calendário.")
    assert app.agendamentos() == []


def test_calendario_pelo_teclado(abrir_agenda):
    pagina = abrir_agenda()
    modal = abrir_novo(pagina)
    modal.get_by_role("radio", name="Data única").check()
    hoje = modal.locator('.dia[data-data="2026-12-04"]')
    hoje.focus()
    hoje.press("ArrowRight")
    expect(modal.locator('.dia[data-data="2026-12-05"]')).to_be_focused()
    pagina.keyboard.press("ArrowDown")
    expect(modal.locator('.dia[data-data="2026-12-12"]')).to_be_focused()
    pagina.keyboard.press("ArrowLeft")
    pagina.keyboard.press("ArrowUp")
    pagina.keyboard.press("ArrowUp")
    pagina.keyboard.press("ArrowUp")  # não passa de hoje
    expect(modal.locator('.dia[data-data="2026-12-04"]')).to_be_focused()
    for _ in range(4):
        pagina.keyboard.press("ArrowDown")  # atravessa o mês
    expect(modal.locator(".mes-ano")).to_have_text("janeiro de 2027")
    expect(modal.locator('.dia[data-data="2027-01-01"]')).to_be_focused()
    pagina.keyboard.press("Enter")
    expect(modal.locator('.dia[data-data="2027-01-01"]')).to_have_attribute("aria-pressed", "true")


# ---- editar e excluir ----


def test_clicar_no_cartao_abre_a_edicao_com_os_valores_dele(abrir_agenda, agendar):
    agendar(hora="14:45", dias=[1, 3], repeticoes=7, antecedencia=15)
    modal = abrir_edicao(abrir_agenda(), "14:45")
    expect(hora_de(modal)).to_have_attribute("aria-valuetext", "14")
    expect(minuto_de(modal)).to_have_attribute("aria-valuetext", "45")
    expect(modal.get_by_role("checkbox", name="Ter", exact=True)).to_be_checked()
    expect(modal.get_by_role("checkbox", name="Qui", exact=True)).to_be_checked()
    expect(modal.get_by_role("checkbox", name="Sex", exact=True)).not_to_be_checked()
    expect(modal.get_by_role("button", name="g", exact=True)).to_have_attribute("aria-pressed", "true")
    expect(modal.get_by_label("Repetições")).to_have_value("7")
    expect(modal.get_by_label("Aviso")).to_have_value("15")
    expect(modal.get_by_role("button", name="Excluir")).to_be_visible()


def test_editar_uma_data_unica_abre_no_calendario_com_a_data(abrir_agenda, agendar):
    agendar(dias=None, data="2026-12-24")
    modal = abrir_edicao(abrir_agenda(), "08:00")
    expect(modal.get_by_role("radio", name="Data única")).to_be_checked()
    expect(modal.locator('.dia[data-data="2026-12-24"]')).to_have_attribute("aria-pressed", "true")


def test_salvar_a_edicao_muda_o_agendamento_e_reordena_o_cartao(abrir_agenda, agendar, app):
    agendar(hora="08:00")
    agendar(hora="12:00")
    pagina = abrir_agenda()
    modal = abrir_edicao(pagina, "08:00")
    hora_de(modal).locator('.n[data-o="2"]').click()
    hora_de(modal).locator('.n[data-o="2"]').click()
    hora_de(modal).locator('.n[data-o="2"]').click()
    hora_de(modal).locator('.n[data-o="2"]').click()
    expect(hora_de(modal)).to_have_attribute("aria-valuetext", "16")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    assert [a["hora"] for a in salvos(app)] == ["16:00", "12:00"]
    expect(pagina.locator(".agendamento .hora")).to_have_text(["12:00", "16:00"])


def test_esc_na_janela_nao_muda_nada(abrir_agenda, agendar, app):
    agendar()
    pagina = abrir_agenda()
    modal = abrir_edicao(pagina, "08:00")
    hora_de(modal).locator('.n[data-o="2"]').click()
    pagina.keyboard.press("Escape")
    expect(modal).to_be_hidden()
    assert app.agendamentos()[0]["hora"] == "08:00"


def test_excluir_pede_confirmacao_em_perigo(abrir_agenda, agendar, app):
    agendar()
    pagina = abrir_agenda()
    modal = abrir_edicao(pagina, "08:00")
    modal.get_by_role("button", name="Excluir").click()
    confirmar = pagina.get_by_role("dialog", name="Excluir agendamento")
    expect(confirmar).to_be_visible()
    expect(confirmar).to_have_class(re.compile("perigo"))
    expect(confirmar).to_contain_text("g (08:00)")
    confirmar.get_by_role("button", name="Voltar").click()
    expect(confirmar).to_be_hidden()
    assert len(app.agendamentos()) == 1
    expect(cartoes(pagina)).to_have_count(1)
    abrir_edicao(pagina, "08:00").get_by_role("button", name="Excluir").click()
    confirmar.get_by_role("button", name="Excluir", exact=True).click()
    expect(cartoes(pagina)).to_have_count(0)
    assert app.agendamentos() == []
    expect(pagina.locator("#vazio-agendamentos")).to_be_visible()


def test_excluir_gravacao_agendada_lista_os_agendamentos_que_saem_junto(abrir_agenda, agendar, app):
    agendar(hora="08:00", dias=[0, 2])
    agendar(hora="09:15", dias=None, data="2026-12-10")
    pagina = abrir_agenda()
    pagina.get_by_role("tab", name="Gravações").click()
    pagina.locator("#lista .gravacao[data-nome=g] .selecionar").click(button="right")
    pagina.get_by_role("menuitem", name="Excluir gravação").click()
    nota = pagina.locator("#excluir .nota-excluir")
    expect(nota).to_contain_text("08:00")
    expect(nota).to_contain_text("09:15")
    pagina.get_by_role("dialog", name="Excluir gravação").get_by_role("button", name="Excluir", exact=True).click()
    expect(pagina.locator("#lista .gravacao")).to_have_count(0)
    assert app.agendamentos() == []


def test_excluir_gravacao_sem_agendamentos_nao_fala_deles(abrir_agenda, criar):
    criar("g")
    pagina = abrir_agenda()
    pagina.get_by_role("tab", name="Gravações").click()
    pagina.locator("#lista .gravacao[data-nome=g] .selecionar").click(button="right")
    pagina.get_by_role("menuitem", name="Excluir gravação").click()
    expect(pagina.locator("#excluir .nota-excluir")).to_be_hidden()


def test_excluir_fluxo_agendado_lista_os_agendamentos_que_saem_junto(abrir_agenda, app, criar, criar_fluxo):
    criar("g")
    criar_fluxo("f", ["g"])
    assert app.salvar_agendamento(dados(tipo="fluxo", nome="f", hora="21:40")) is None
    pagina = abrir_agenda()
    pagina.get_by_role("tab", name="Fluxos").click()
    pagina.locator("#lista-fluxos .gravacao[data-nome=f] .selecionar").click(button="right")
    pagina.get_by_role("menuitem", name="Excluir fluxo").click()
    nota = pagina.locator("#excluir .nota-excluir")
    expect(nota).to_contain_text("As gravações dele continuam salvas.")
    expect(nota).to_contain_text("21:40")


# ---- foco e acessibilidade ----


def test_colunas_e_chave_tem_foco_visivel(abrir_agenda, agendar):
    agendar()
    pagina = abrir_agenda()
    modal = abrir_novo(pagina)
    hora_de(modal).focus()
    pagina.keyboard.press("Shift+Tab")
    pagina.keyboard.press("Tab")
    expect(hora_de(modal)).to_be_focused()
    assert hora_de(modal).evaluate("e => getComputedStyle(e).outlineStyle") == "solid"


def test_salvar_a_edicao_liga_o_agendamento(abrir_parado, app, criar):
    criar("g")
    app.salvar_agendamento({"hora": "08:00", "dias": [0], "data": None, "tipo": "gravacao", "nome": "g", "repeticoes": 1, "antecedencia": 5})
    app.ligar_agendamento(app.agendamentos()[0]["id"], False)
    pagina = abrir_parado()
    pagina.locator("#botao-agendamentos").click()
    pagina.locator("#lista-agendamentos .abrir").click()
    pagina.locator("#agendamento .principal").click()
    expect(pagina.locator("#agendamento")).to_be_hidden()
    assert app.agendamentos()[0]["ligado"] is True


def test_data_unica_cancelada_pelo_aviso_nao_promete_voltar(abrir_parado, app, criar):
    criar("g")
    app.salvar_agendamento({"hora": "08:00", "dias": None, "data": "2026-12-10", "tipo": "gravacao", "nome": "g", "repeticoes": 1, "antecedencia": 5})
    app.pular_agendamento(app.agendamentos()[0]["id"])
    pagina = abrir_parado()
    pagina.locator("#botao-agendamentos").click()
    expect(pagina.locator("#lista-agendamentos .pausa .texto")).to_have_text("Não vai rodar")


def test_novo_depois_das_23h_sugere_o_dia_seguinte(abrir_parado, criar):
    criar("g")
    pagina = abrir_parado()
    pagina.clock.set_fixed_time("2026-12-04T23:30:00")  # sexta
    pagina.locator("#botao-agendamentos").click()
    pagina.locator("#novo-agendamento").click()
    assert pagina.evaluate("[...document.querySelector('#agendamento form').dia].filter((d) => d.checked).map((d) => d.value)") == ["5"]
