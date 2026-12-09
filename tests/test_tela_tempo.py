"""O tempo de execução na tela: popup da gravação, popup do fluxo (a repetição) e janela do agendamento."""

import json

import pytest
from playwright.sync_api import expect

from test_tela_agendamentos import abrir_agenda, abrir_edicao, abrir_novo, cartoes, dados, escolher  # noqa: F401 (fixture)
from test_tela_fluxos import abrir_fluxos, esperar_envios, popup, tile


def campos(modal):
    return [modal.get_by_label(n, exact=True) for n in ("Horas", "Minutos", "Segundos")]


def preencher(modal, h, m, s):
    for campo, valor in zip(campos(modal), (h, m, s)):
        campo.fill(str(valor))


def abrir_popup(pagina):
    pagina.get_by_role("button", name="Executar", exact=True).click()
    return pagina.get_by_role("dialog", name="Executar gravação")


def abrir_gravacao(abrir_parado, duracao="1:12"):
    pagina = abrir_parado()
    pagina.get_by_role("button", name=f"g {duracao}").click()
    return pagina, abrir_popup(pagina)


# ---- popup da gravação ----


def test_popup_oferece_ate_parar_quantidade_e_tempo_e_so_o_escolhido_mostra_os_campos(abrir_parado, criar):
    criar("g")
    _, modal = abrir_gravacao(abrir_parado)
    expect(modal.get_by_role("radio")).to_have_count(3)
    expect(modal.get_by_role("radio", name="Até parar")).to_be_checked()
    expect(modal.locator(".limite")).to_have_attribute("inert", "")
    modal.get_by_role("radio", name="Tempo").check()
    expect(modal.locator(".limite")).not_to_have_attribute("inert", "")
    expect(modal.locator(".ciclos")).to_have_attribute("inert", "")
    for campo, limite in zip(campos(modal), ("23", "59", "59")):
        expect(campo).to_be_visible()
        assert campo.get_attribute("max") == limite


def test_confirmar_o_tempo_salva_e_executa_pelo_tempo(abrir_parado, criar, app, dispositivo):
    criar("g", duracao=4)
    pagina, modal = abrir_gravacao(abrir_parado, "0:04")
    modal.get_by_role("radio", name="Tempo").check()
    preencher(modal, 0, 0, 10)
    modal.get_by_role("button", name="Começar").click()
    expect(modal).to_be_hidden()
    esperar_envios(pagina, dispositivo, 3 * 5)  # 3 ciclos de 4 s cobrem 10 s
    app.fechar()
    assert app.ajustes() == {"nome": "g", "velocidade": 1, "ciclos": None, "tempo": 10}


def test_popup_abre_com_o_tempo_salvo_dividido_em_horas_minutos_e_segundos(abrir_parado, criar):
    criar("g", ajustes={"velocidade": 1, "ciclos": None, "tempo": 3725})
    _, modal = abrir_gravacao(abrir_parado)
    expect(modal.get_by_role("radio", name="Tempo")).to_be_checked()
    for campo, valor in zip(campos(modal), ("1", "2", "5")):
        expect(campo).to_have_value(valor)


@pytest.mark.parametrize("h, m, s", [(0, 0, 0), (0, 60, 0), (24, 0, 0), (0, 0, 60), ("", "", ""), (0.5, 0, 1)])
def test_tempo_fora_de_1s_a_23h59m59s_e_recusado_no_popup(abrir_parado, criar, app, dispositivo, h, m, s):
    criar("g")
    _, modal = abrir_gravacao(abrir_parado)
    modal.get_by_role("radio", name="Tempo").check()
    preencher(modal, h, m, s)
    modal.get_by_role("button", name="Começar").click()
    expect(modal.get_by_role("alert")).to_contain_text("00:00:01 a 23:59:59")
    assert app.ajustes() == {"nome": "g", "velocidade": 1, "ciclos": None}
    assert dispositivo.enviadas == []


def test_limites_do_tempo_sao_aceitos(abrir_parado, criar, app):
    criar("g")
    pagina, modal = abrir_gravacao(abrir_parado)
    modal.get_by_role("radio", name="Tempo").check()
    preencher(modal, 23, 59, 59)
    modal.get_by_role("button", name="Começar").click()
    expect(modal).to_be_hidden()
    app.fechar()
    assert app.ajustes()["tempo"] == 86399


def test_restaurar_volta_para_ate_parar_sem_salvar(abrir_parado, criar, app):
    criar("g", ajustes={"velocidade": 1, "ciclos": None, "tempo": 60})
    _, modal = abrir_gravacao(abrir_parado)
    modal.get_by_role("button", name="Restaurar").click()
    expect(modal.get_by_role("radio", name="Até parar")).to_be_checked()
    assert app.ajustes()["tempo"] == 60


def test_trocar_o_tempo_por_quantidade_tira_o_tempo_do_arquivo(abrir_parado, criar, app, tmp_path):
    criar("g", ajustes={"velocidade": 1, "ciclos": None, "tempo": 60})
    pagina, modal = abrir_gravacao(abrir_parado)
    modal.get_by_role("radio", name="Quantidade").check()
    modal.get_by_label("Ciclos").fill("2")
    modal.get_by_role("button", name="Começar").click()
    expect(modal).to_be_hidden()
    app.fechar()
    assert json.loads((tmp_path / "gravacoes" / "g.json").read_text(encoding="utf-8"))["ajustes"] == {"velocidade": 1, "ciclos": 2}


# ---- popup do fluxo ----


def test_popup_do_fluxo_tem_tempo_e_salva_na_repeticao(abrir_parado, criar, criar_fluxo, app, dispositivo, tmp_path):
    criar("a", duracao=4)
    criar_fluxo("F", gravacoes=("a",))
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").get_by_role("button", name="F 1 gravação").click()
    modal = popup(pagina)
    modal.get_by_role("radio", name="Tempo").check()
    preencher(modal, 0, 1, 0)
    modal.get_by_role("button", name="Começar").click()
    expect(modal).to_be_hidden()
    esperar_envios(pagina, dispositivo, 15 * 5)  # 15 ciclos de 4 s cobrem 60 s
    app.fechar()
    salvo = json.loads((tmp_path / "fluxos" / "F.json").read_text(encoding="utf-8"))
    assert (salvo["repeticao"], salvo["tempo"]) == (None, 60)
    modal = popup(pagina)
    expect(modal.get_by_role("radio", name="Tempo")).to_be_checked()
    for campo, valor in zip(campos(modal), ("0", "1", "0")):
        expect(campo).to_have_value(valor)


def test_o_ciclo_de_cada_gravacao_do_fluxo_nao_ganha_a_opcao_de_tempo(abrir_editor, criar, criar_fluxo):
    criar("a")
    criar_fluxo("F", gravacoes=("a",))
    pagina = abrir_editor("F")
    pagina.locator("#fila .selecionar-bloco").click()
    painel = pagina.get_by_role("complementary", name="Configurar o bloco")
    expect(painel).to_be_visible()
    expect(painel.get_by_label("Tempo", exact=True)).to_have_count(0)
    expect(painel.get_by_text("Tempo", exact=True)).to_have_count(0)  # exact: "Temporário" (print) contém "tempo"


# ---- agendamento ----


def test_agendamento_oferece_quantidade_ou_tempo(abrir_agenda, criar):
    criar("g")
    modal = abrir_novo(abrir_agenda())
    expect(modal.get_by_role("radio", name="Quantidade")).to_be_checked()
    for campo in campos(modal):
        expect(campo).to_be_hidden()
    modal.get_by_role("radio", name="Tempo").check()
    for campo in campos(modal):
        expect(campo).to_be_visible()
    expect(modal.get_by_label("Repetições")).to_be_hidden()


def test_salvar_com_tempo_cria_o_agendamento_e_o_cartao_mostra_o_tempo(abrir_agenda, app, criar):
    criar("g")
    pagina = abrir_agenda()
    modal = abrir_novo(pagina)
    escolher(modal, "g")
    modal.get_by_role("radio", name="Tempo").check()
    preencher(modal, 1, 30, 5)
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    (a,) = app.agendamentos()
    assert (a["repeticoes"], a["tempo"]) == (None, 5405)
    expect(cartoes(pagina).locator(".mais")).to_contain_text("01:30:05")


def test_editar_agendamento_com_tempo_volta_com_os_campos_e_pode_voltar_a_quantidade(abrir_agenda, app, criar):
    criar("g")
    assert app.salvar_agendamento(dados(repeticoes=None, tempo=3725)) is None
    pagina = abrir_agenda()
    modal = abrir_edicao(pagina, "08:00")
    expect(modal.get_by_role("radio", name="Tempo")).to_be_checked()
    for campo, valor in zip(campos(modal), ("1", "2", "5")):
        expect(campo).to_have_value(valor)
    modal.get_by_role("radio", name="Quantidade").check()
    modal.get_by_label("Repetições").fill("2")
    modal.get_by_role("button", name="Salvar").click()
    expect(modal).to_be_hidden()
    (a,) = app.agendamentos()
    assert (a["repeticoes"], a.get("tempo")) == (2, None)


@pytest.mark.parametrize("h, m, s", [(0, 0, 0), (0, 60, 0), (24, 0, 0), ("", "", "")])
def test_tempo_fora_do_limite_e_recusado_no_agendamento(abrir_agenda, app, criar, h, m, s):
    criar("g")
    modal = abrir_novo(abrir_agenda())
    escolher(modal, "g")
    modal.get_by_role("radio", name="Tempo").check()
    preencher(modal, h, m, s)
    modal.get_by_role("button", name="Salvar").click()
    expect(modal.get_by_role("alert")).to_contain_text("00:00:01 a 23:59:59")
    assert app.agendamentos() == []
