"""Avisos do Windows antes de um agendamento rodar, e o "Não rodar desta vez"."""

import pytest

from clicker_bot.app import App
from conftest import ETAPAS
from test_agendamentos import SABADO, SEXTA, UMA_ETAPA, agendar, em  # noqa: F401 (fixture)
from test_executar import esperar_fim  # noqa: F401 (fixture)

OCORRENCIA = "2026-12-04T08:00:00"
EM_30 = 'O AGENDAMENTO DAS 8:00 DE "G" VAI RODAR EM 30 SEGUNDOS.'


def baloes(notificadas):
    """Tudo que o Windows mostraria: [{"texto", "agendamento", "ocorrencia"}, ...]."""
    return [d for e, d in notificadas() if e == "notificacao"]


def conferir(app, dispositivo, notificadas, *horas):
    """Confere em cada hora (hora, minuto, segundo) e devolve só os textos dos baloes."""
    textos = []
    for hora in horas:
        em(dispositivo, SEXTA, *hora)
        app.conferir_agendamentos()
        textos += [b["texto"] for b in baloes(notificadas)]
    return textos


# ---- antes do horário ----


def test_avisa_na_antecedencia_e_de_novo_a_30_segundos_uma_vez_cada(app, agendar, dispositivo, notificadas):
    id = agendar(antecedencia=5)
    assert conferir(app, dispositivo, notificadas, (7, 54, 59)) == []
    em(dispositivo, SEXTA, 7, 55)
    app.conferir_agendamentos()
    assert baloes(notificadas) == [
        {"texto": 'O agendamento das 8:00 de "g" vai rodar em 5 minutos.', "agendamento": id, "ocorrencia": OCORRENCIA}
    ]
    assert conferir(app, dispositivo, notificadas, (7, 55, 1), (7, 58), (7, 59, 29)) == []
    em(dispositivo, SEXTA, 7, 59, 30)
    app.conferir_agendamentos()
    assert baloes(notificadas) == [{"texto": EM_30, "agendamento": id, "ocorrencia": OCORRENCIA}]
    assert conferir(app, dispositivo, notificadas, (7, 59, 31), (7, 59, 59)) == []


def test_sem_antecedencia_nao_avisa_nem_a_30_segundos(app, agendar, dispositivo, notificadas, esperar_fim):
    agendar(antecedencia=0)
    assert conferir(app, dispositivo, notificadas, (7, 55), (7, 59, 30), (7, 59, 59)) == []
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    assert esperar_fim() == [["inicio", None], ["fim", {"agendado": True}]]


def test_dentro_da_antecedencia_ao_criar_ou_abrir_avisa_na_hora_com_o_tempo_que_falta(
    app, agendar, dispositivo, notificadas, tmp_path, notificacoes
):
    em(dispositivo, SEXTA, 7, 57, 10)
    agendar(antecedencia=5)
    assert conferir(app, dispositivo, notificadas, (7, 57, 10)) == ['O agendamento das 8:00 de "g" vai rodar em 3 minutos.']
    reaberto = App(dispositivo, tmp_path, lambda evento, dados=None: notificacoes.put([evento, dados]))
    reaberto.conferir_agendamentos()
    assert [b["texto"] for b in baloes(notificadas)] == ['O agendamento das 8:00 de "g" vai rodar em 3 minutos.']
    em(dispositivo, SEXTA, 7, 59, 40)
    app.conferir_agendamentos()
    assert [b["texto"] for b in baloes(notificadas)] == ['O AGENDAMENTO DAS 8:00 DE "G" VAI RODAR EM 20 SEGUNDOS.']


def test_desligado_ou_pulado_so_desta_vez_nao_avisa(app, agendar, dispositivo, notificadas):
    id = agendar(antecedencia=5)
    em(dispositivo, SEXTA, 7, 50)
    assert app.ligar_agendamento(id, False) is None
    assert conferir(app, dispositivo, notificadas, (7, 56), (7, 59, 40)) == []
    assert app.ligar_agendamento(id, True) is None
    assert app.pular_agendamento(id) is None
    assert conferir(app, dispositivo, notificadas, (7, 56), (7, 59, 40)) == []


# ---- atrasado ----


def liberar_depois_de_bloqueado(app, dispositivo, notificadas):
    """A tela bloqueia no horário e é liberada às 8:02. Devolve os baloes da liberação."""
    dispositivo.bloqueada = True
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    em(dispositivo, SEXTA, 8, 2)
    dispositivo.bloqueada = False
    notificadas()
    app.conferir_agendamentos()
    return baloes(notificadas)


def test_atrasado_avisa_em_maiusculas_espera_30_segundos_e_so_entao_comeca(app, agendar, dispositivo, notificadas, esperar_fim):
    id = agendar(antecedencia=5)
    assert liberar_depois_de_bloqueado(app, dispositivo, notificadas) == [
        {"texto": EM_30, "agendamento": id, "ocorrencia": OCORRENCIA}
    ]
    assert conferir(app, dispositivo, notificadas, (8, 2, 29)) == [] and dispositivo.enviadas == []
    em(dispositivo, SEXTA, 8, 2, 30)
    app.conferir_agendamentos()
    assert esperar_fim() == [["inicio", None], ["fim", {"agendado": True}]]
    assert [e for _, e in dispositivo.enviadas] == ETAPAS
    assert conferir(app, dispositivo, notificadas, (8, 3)) == []


@pytest.mark.parametrize("segundo, comeca", [(5, True), (6, False)])
def test_atraso_do_proprio_relogio_de_ate_5_segundos_nao_e_atraso(app, agendar, dispositivo, notificadas, segundo, comeca):
    agendar(antecedencia=5)
    em(dispositivo, SEXTA, 8, 0, segundo)
    app.conferir_agendamentos()
    assert bool(dispositivo.enviadas or app._execucao) is comeca
    assert [e for e, _ in notificadas() if e == "notificacao"] == ([] if comeca else ["notificacao"])


def test_se_algo_volta_a_impedir_durante_a_espera_ela_recomeca_quando_liberar(app, agendar, dispositivo, notificadas, esperar_fim):
    agendar(antecedencia=5)
    assert len(liberar_depois_de_bloqueado(app, dispositivo, notificadas)) == 1
    dispositivo.bloqueada = True
    assert conferir(app, dispositivo, notificadas, (8, 2, 10)) == []
    dispositivo.bloqueada = False
    em(dispositivo, SEXTA, 8, 3)
    app.conferir_agendamentos()
    assert [b["texto"] for b in baloes(notificadas)] == [EM_30]
    assert conferir(app, dispositivo, notificadas, (8, 3, 29)) == [] and dispositivo.enviadas == []
    em(dispositivo, SEXTA, 8, 3, 30)
    app.conferir_agendamentos()
    assert esperar_fim() == [["inicio", None], ["fim", {"agendado": True}]]


def test_o_limite_de_dez_minutos_vale_para_quando_ficou_livre_e_nao_cancela_quem_ja_espera(
    app, agendar, dispositivo, notificadas, esperar_fim
):
    agendar(antecedencia=5)
    dispositivo.bloqueada = True
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    dispositivo.bloqueada = False
    em(dispositivo, SEXTA, 8, 9, 59)
    app.conferir_agendamentos()
    assert [b["texto"] for b in baloes(notificadas)] == [EM_30]
    em(dispositivo, SEXTA, 8, 10, 28)  # a espera passa dos dez minutos
    app.conferir_agendamentos()
    assert dispositivo.enviadas == [] and not app._execucao
    em(dispositivo, SEXTA, 8, 10, 29)
    app.conferir_agendamentos()
    assert esperar_fim() == [["inicio", None], ["fim", {"agendado": True}]]


def test_livre_so_depois_de_dez_minutos_cancela_mesmo_com_aviso_ligado(app, agendar, dispositivo, notificadas):
    agendar(antecedencia=5)
    dispositivo.bloqueada = True
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    em(dispositivo, SEXTA, 8, 10, 1)
    dispositivo.bloqueada = False
    app.conferir_agendamentos()
    assert [b["texto"] for b in baloes(notificadas)] == ['O agendamento das 8:00 de "g" não rodou: a tela estava bloqueada.']
    assert dispositivo.enviadas == []


def test_o_segundo_do_mesmo_horario_e_atrasado_e_espera_30_segundos(app, agendar, criar, dispositivo, notificadas, esperar_fim):
    criar("h", etapas=[UMA_ETAPA], duracao=1)
    agendar(antecedencia=1)
    agendar(nome="h", antecedencia=1)
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    esperar_fim()
    app.conferir_agendamentos()  # o primeiro terminou: o segundo avisa e espera
    assert [b["texto"] for b in baloes(notificadas)] == ['O AGENDAMENTO DAS 8:00 DE "H" VAI RODAR EM 30 SEGUNDOS.']
    assert [e for _, e in dispositivo.enviadas] == ETAPAS
    em(dispositivo, SEXTA, 8, 0, 30)
    app.conferir_agendamentos()
    esperar_fim()
    assert [e for _, e in dispositivo.enviadas] == ETAPAS + [UMA_ETAPA]


# ---- Não rodar desta vez ----


def test_nao_rodar_antes_do_horario_so_pula_aquela_ocorrencia(app, agendar, dispositivo, notificadas, esperar_fim):
    id = agendar(dias=list(range(7)), antecedencia=5)
    em(dispositivo, SEXTA, 7, 55)
    app.conferir_agendamentos()
    (balao,) = baloes(notificadas)
    assert app.nao_rodar(balao["agendamento"], balao["ocorrencia"]) is None
    assert conferir(app, dispositivo, notificadas, (7, 59, 30), (8, 0)) == []
    assert dispositivo.enviadas == [] and app.agendamentos()[0]["pular"] is None
    em(dispositivo, SABADO, 8)
    app.conferir_agendamentos()
    esperar_fim()
    assert len(dispositivo.enviadas) == len(ETAPAS) and id


def test_nao_rodar_o_atrasado_que_espera_vale_para_ele_e_nao_para_a_proxima(app, agendar, dispositivo, notificadas, esperar_fim):
    agendar(dias=list(range(7)), antecedencia=5)
    (balao,) = liberar_depois_de_bloqueado(app, dispositivo, notificadas)
    assert app.nao_rodar(balao["agendamento"], balao["ocorrencia"]) is None
    assert conferir(app, dispositivo, notificadas, (8, 2, 30), (8, 5)) == []
    assert dispositivo.enviadas == [] and app.agendamentos()[0]["pular"] is None
    assert app.agendamentos()[0]["proxima"] == "2026-12-05T08:00:00"
    em(dispositivo, SABADO, 8)
    app.conferir_agendamentos()
    esperar_fim()
    assert len(dispositivo.enviadas) == len(ETAPAS)


def test_nao_rodar_o_que_ja_comecou_ou_passou_devolve_o_motivo_e_nao_cancela_outra_ocorrencia(
    app, agendar, dispositivo, esperar_fim
):
    id = agendar(dias=list(range(7)))
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    esperar_fim()
    assert isinstance(app.nao_rodar(id, OCORRENCIA), str)  # já começou
    em(dispositivo, SEXTA, 9)
    assert isinstance(app.nao_rodar(id, OCORRENCIA), str)  # já passou
    assert isinstance(app.nao_rodar(id, "2026-12-09T08:00:00"), str)  # não é a que vem
    assert app.agendamentos()[0]["pular"] is None
    em(dispositivo, SABADO, 8)
    app.conferir_agendamentos()
    esperar_fim()
    assert len(dispositivo.enviadas) == 2 * len(ETAPAS)


@pytest.mark.parametrize("id, ocorrencia", [("nada", OCORRENCIA), (None, "ontem"), (None, None), (None, 3)])
def test_nao_rodar_recusa_o_que_nao_existe(app, agendar, id, ocorrencia):
    assert isinstance(app.nao_rodar(id or agendar(), ocorrencia), str)


def test_pc_suspenso_durante_a_espera_nao_roda_horas_depois(app, agendar, dispositivo, notificadas):
    agendar(antecedencia=5)
    dispositivo.bloqueada = True
    conferir(app, dispositivo, notificadas, (8, 0, 0))
    dispositivo.bloqueada = False
    assert conferir(app, dispositivo, notificadas, (8, 5, 0)) == [EM_30]
    textos = conferir(app, dispositivo, notificadas, (14, 0, 0), (14, 0, 1))  # suspenso às 8:05:10
    assert len(textos) == 1 and "não rodou" in textos[0]
    assert dispositivo.enviadas == []


def test_desligar_e_ligar_esquece_o_atraso_antigo(app, agendar, dispositivo, notificadas, esperar_fim):
    id = agendar(antecedencia=5)
    dispositivo.bloqueada = True
    conferir(app, dispositivo, notificadas, (8, 0, 0))
    dispositivo.bloqueada = False
    app.ligar_agendamento(id, False)
    app.ligar_agendamento(id, True)
    for hora in ((7, 59, 30), (8, 0, 0)):  # na semana seguinte, nada o impede: começa na hora
        em(dispositivo, SEXTA + 7, *hora)
        app.conferir_agendamentos()
    esperar_fim()
    assert dispositivo.enviadas


def test_saindo_do_app_nenhum_agendamento_comeca(app, agendar, dispositivo, notificadas):
    agendar(antecedencia=0)
    assert app.fechar() is True
    conferir(app, dispositivo, notificadas, (8, 0, 0))
    assert dispositivo.enviadas == [] and app.agendamentos()[0]["ligado"]
