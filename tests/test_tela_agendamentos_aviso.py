"""Clicar no aviso do Windows abre a aba Agendamentos com a janela do "Não rodar desta vez"."""

import json

from playwright.sync_api import expect
from test_tela_agendamentos import abrir_agenda, agendar  # noqa: F401 (fixtures)

OCORRENCIA = "2026-12-04T08:00:00"


def clicar_no_aviso(pagina, id, ocorrencia=OCORRENCIA, nome="g"):
    """O que o __main__ manda à página quando o usuário clica no balão."""
    pagina.evaluate(f"aoNotificar('agendamento', {json.dumps({'id': id, 'ocorrencia': ocorrencia, 'nome': nome, 'hora': '08:00'})})")
    modal = pagina.get_by_role("dialog", name="Aviso de agendamento")
    expect(modal).to_be_visible()
    return modal


def test_abre_a_aba_agendamentos_e_diz_o_que_vai_rodar_e_quando(abrir_agenda, agendar):
    pagina = abrir_agenda()
    pagina.get_by_role("tab", name="Gravações").click()
    modal = clicar_no_aviso(pagina, agendar())
    expect(pagina.get_by_role("tab", name="Agendamentos")).to_have_attribute("aria-selected", "true")
    expect(modal).to_contain_text('gravação "g"')
    expect(modal).to_contain_text("sexta, 8:00")


def test_nao_rodar_desta_vez_pula_a_ocorrencia_e_fecha(abrir_agenda, agendar, app):
    pagina = abrir_agenda()
    id = agendar()
    modal = clicar_no_aviso(pagina, id)
    modal.get_by_role("button", name="Não rodar desta vez").click()
    expect(modal).to_be_hidden()
    assert app.agendamentos()[0]["pular"] == OCORRENCIA


def test_deixar_rodar_fecha_sem_mudar_nada(abrir_agenda, agendar, app):
    pagina = abrir_agenda()
    modal = clicar_no_aviso(pagina, agendar())
    modal.get_by_role("button", name="Deixar rodar").click()
    expect(modal).to_be_hidden()
    assert app.agendamentos()[0]["pular"] is None


def test_o_motivo_da_recusa_aparece_na_janela_que_continua_aberta(abrir_agenda, agendar, app):
    pagina = abrir_agenda()
    modal = clicar_no_aviso(pagina, agendar(), "2026-12-01T08:00:00")  # um aviso velho
    modal.get_by_role("button", name="Não rodar desta vez").click()
    expect(modal.get_by_role("alert")).to_have_text(app.nao_rodar(app.agendamentos()[0]["id"], "2026-12-01T08:00:00"))
    expect(modal).to_be_visible()
    assert app.agendamentos()[0]["pular"] is None
