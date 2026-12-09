import json
from datetime import datetime

import pytest

from clicker_bot.app import App
from conftest import ETAPAS, salvar
from test_executar import INICIO, ate, esperar_fim  # noqa: F401 (fixture)

SEXTA, SABADO, DOMINGO, SEGUNDA = 4, 5, 6, 7  # dias de dezembro de 2026
UMA_ETAPA = {"tempo": 0.1, "tipo": "rolagem", "dx": 0, "dy": -1, "x": 1, "y": 2}


def em(dispositivo, dia, hora, minuto=0, segundo=0):
    dispositivo.hora_local = datetime(2026, 12, dia, hora, minuto, segundo)


@pytest.fixture
def agendar(app, criar, tmp_path):
    """Cria a gravação "g" (se não existe) e agenda; devolve o id do agendamento novo."""

    def agendar(**campos):
        if not (tmp_path / "gravacoes" / "g.json").exists():
            criar("g")
        dados = {"hora": "08:00", "dias": [4], "data": None, "tipo": "gravacao", "nome": "g", "repeticoes": 1, "antecedencia": 0}
        assert app.salvar_agendamento(dados | campos) is None
        return app.agendamentos()[-1]["id"]

    return agendar


def avisos(notificadas, evento="notificacao"):
    return [d["texto"] if e == "notificacao" else d for e, d in notificadas() if e == evento]


# ---- quando roda ----


def test_dias_da_semana_rodam_em_cada_um_deles_com_as_repeticoes_e_a_velocidade_salvas(
    app, agendar, criar, dispositivo, esperar_fim
):
    criar("g", ajustes={"velocidade": 2, "ciclos": 9})
    agendar(dias=[SEXTA, 0], repeticoes=2)
    em(dispositivo, SEXTA, 7, 59, 59)
    app.conferir_agendamentos()
    assert dispositivo.enviadas == []
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    assert esperar_fim() == [["inicio", None], ["fim", {"agendado": True}]]
    assert [e for _, e in dispositivo.enviadas] == ETAPAS * 2
    assert dispositivo.enviadas[0][0] == pytest.approx(INICIO + 0.25)
    for hora in ((SEXTA, 8, 0, 30), (SABADO, 8), (DOMINGO, 8)):  # já rodou; não é dia
        em(dispositivo, *hora)
        app.conferir_agendamentos()
    assert len(dispositivo.enviadas) == 2 * len(ETAPAS)
    em(dispositivo, SEGUNDA, 8)
    app.conferir_agendamentos()
    esperar_fim()
    assert len(dispositivo.enviadas) == 4 * len(ETAPAS)


def test_data_unica_roda_uma_vez_e_fica_desligada(app, agendar, dispositivo, esperar_fim, tmp_path):
    id = agendar(dias=None, data="2026-12-10")
    assert app.agendamentos()[0]["proxima"] == "2026-12-10T08:00:00"
    em(dispositivo, 10, 8)
    app.conferir_agendamentos()
    esperar_fim()
    assert [a["ligado"] for a in app.agendamentos()] == [False]
    assert app.agendamentos()[0]["proxima"] is None
    assert json.loads((tmp_path / "agendamentos.json").read_text(encoding="utf-8"))[0]["ligado"] is False
    em(dispositivo, 11, 8)
    app.conferir_agendamentos()
    assert len(dispositivo.enviadas) == len(ETAPAS)
    assert isinstance(app.ligar_agendamento(id, True), str)  # a data já passou
    assert app.agendamentos()[0]["ligado"] is False


def test_ligar_e_editar_valem_a_partir_de_agora(app, agendar, dispositivo):
    id = agendar(dias=list(range(7)))
    assert app.ligar_agendamento(id, False) is None
    em(dispositivo, SEXTA, 8, 30)
    assert app.ligar_agendamento(id, True) is None
    app.conferir_agendamentos()
    assert dispositivo.enviadas == []  # o das 8:00 passou com ele desligado
    em(dispositivo, SABADO, 7)
    assert app.salvar_agendamento({**app.agendamentos()[0], "hora": "06:00"}, id) is None
    app.conferir_agendamentos()  # o das 6:00 de hoje passou antes da edição
    assert dispositivo.enviadas == []
    assert [a["id"] for a in app.agendamentos()] == [id]


def test_a_lista_traz_proxima_e_seguinte(app, agendar):
    agendar(dias=[SEXTA, SABADO])
    a = app.agendamentos()[0]
    assert (a["proxima"], a["seguinte"], a["pular"], a["ligado"]) == ("2026-12-04T08:00:00", "2026-12-04T08:00:00", None, True)


# ---- validação ----

VALIDOS = {"hora": "08:00", "dias": [4], "data": None, "tipo": "gravacao", "nome": "g", "repeticoes": 1, "antecedencia": 0}


@pytest.mark.parametrize(
    "campos",
    [
        {"dias": None, "data": "2026-12-03"},  # passada
        {"dias": None, "data": "2026-12-04", "hora": "06:59"},  # hoje, mas a hora passou
        {"dias": None, "data": "2027-12-06"},  # mais de um ano
        {"dias": None, "data": "amanhã"},
        {"dias": None, "data": None},
        {"data": "2026-12-10"},  # dias e data
        {"hora": "8:00"}, {"hora": "24:00"}, {"hora": "08:60"}, {"hora": None},
        {"dias": []}, {"dias": [7]}, {"dias": [-1]}, {"dias": "4"}, {"dias": [True]},
        {"repeticoes": 0}, {"repeticoes": 100}, {"repeticoes": True}, {"repeticoes": "1"}, {"repeticoes": 1.5},
        {"antecedencia": -1}, {"antecedencia": 61}, {"antecedencia": None},
        {"tipo": "outro"}, {"nome": "inexistente"}, {"nome": 3},
    ],
)  # fmt: skip
def test_recusa_o_que_nao_serve(app, criar, tmp_path, campos):
    criar("g")
    assert isinstance(app.salvar_agendamento(VALIDOS | campos), str)
    assert app.agendamentos() == []
    assert not (tmp_path / "agendamentos.json").exists()


@pytest.mark.parametrize(
    "campos",
    [
        {"repeticoes": 99, "antecedencia": 60},
        {"dias": None, "data": "2026-12-04", "hora": "07:01"},  # hoje, ainda por vir
        {"dias": None, "data": "2027-12-04", "hora": "07:00"},  # exatamente um ano
        {"dias": list(range(7)), "hora": "00:00"},
    ],
)
def test_aceita_os_limites(app, criar, campos):
    criar("g")
    assert app.salvar_agendamento(VALIDOS | campos) is None
    assert len(app.agendamentos()) == 1


def test_editar_um_que_nao_existe_e_recusado(app, criar):
    criar("g")
    assert isinstance(app.salvar_agendamento(VALIDOS, "nada"), str)
    assert isinstance(app.ligar_agendamento("nada", True), str)
    assert isinstance(app.pular_agendamento("nada"), str)
    assert isinstance(app.excluir_agendamento("nada"), str)


# ---- repetições e fluxos ----


def test_fluxo_roda_as_repeticoes_do_agendamento(app, agendar, criar, criar_fluxo, dispositivo, esperar_fim):
    criar("a")
    criar("b")
    criar_fluxo("f", repeticao=7)
    (app._fluxos / "f.json").write_text(
        json.dumps({"repeticao": 7, "gravacoes": [
            {"nome": "a", "velocidade": 1, "ciclos": 1}, {"nome": "b", "velocidade": 1, "ciclos": 3}]}),
        encoding="utf-8",
    )  # fmt: skip
    agendar(tipo="fluxo", nome="f", repeticoes=2)
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    assert esperar_fim() == [["inicio", None], ["fim", {"agendado": True}]]
    assert len(dispositivo.enviadas) == 2 * (1 + 3) * len(ETAPAS)


def test_fluxo_com_ate_avancar_e_recusado_ao_agendar_e_ao_rodar(app, agendar, criar, criar_fluxo, dispositivo, notificadas):
    criar("g")
    criar_fluxo("f", gravacoes=["g"])
    criar_fluxo("sem_fim", gravacoes=["g"])
    (app._fluxos / "sem_fim.json").write_text(
        json.dumps({"repeticao": 1, "gravacoes": [{"nome": "g", "velocidade": 1, "ciclos": None}]}), encoding="utf-8"
    )
    assert isinstance(app.salvar_agendamento(VALIDOS | {"tipo": "fluxo", "nome": "sem_fim"}), str)
    agendar(tipo="fluxo", nome="f")
    (app._fluxos / "f.json").write_text(
        json.dumps({"repeticao": 1, "gravacoes": [{"nome": "g", "velocidade": 1, "ciclos": None}]}), encoding="utf-8"
    )
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    assert dispositivo.enviadas == []
    (texto,) = avisos(notificadas)
    assert texto.startswith('O agendamento das 8:00 de "f" não rodou: ')
    assert app.agendamentos()[0]["ligado"] is True  # o de dias continua para a próxima semana


# ---- atrasos ----


def bloquear_tela(app, dispositivo, criar):
    dispositivo.bloqueada = True


def liberar_tela(app, dispositivo, esperar_fim):
    dispositivo.bloqueada = False


def bloquear_gravando(app, dispositivo, criar):
    app.gravar()


def liberar_gravando(app, dispositivo, esperar_fim):
    app.gravar()  # termina: sem etapas, nada fica pendente


def bloquear_executando(app, dispositivo, criar):
    criar("x")
    app.selecionar("x")
    dispositivo.travar_a_partir_de = INICIO
    app.executar()


def liberar_executando(app, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = None
    app.executar()
    esperar_fim()


def bloquear_sem_nome(app, dispositivo, criar):
    app.gravar()
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    app.gravar()


def liberar_sem_nome(app, dispositivo, esperar_fim):
    app.descartar()


def bloquear_marcando(app, dispositivo, criar):
    app.abrir_editor()
    assert app.iniciar_marcacao() is None


def liberar_marcando(app, dispositivo, esperar_fim):
    app.cancelar_marcacao()
    app.fechar_editor()


IMPEDIMENTOS = [
    (bloquear_tela, liberar_tela, "a tela estava bloqueada"),
    (bloquear_gravando, liberar_gravando, "uma gravação estava em andamento"),
    (bloquear_executando, liberar_executando, "outra execução estava em andamento"),
    (bloquear_sem_nome, liberar_sem_nome, "uma gravação sem nome estava esperando"),
    (bloquear_marcando, liberar_marcando, "estava marcando na tela"),
]


@pytest.mark.parametrize("bloquear, liberar, motivo", IMPEDIMENTOS)
def test_impedido_roda_assim_que_der_dentro_de_dez_minutos(
    app, agendar, criar, dispositivo, notificadas, esperar_fim, bloquear, liberar, motivo
):
    agendar()
    bloquear(app, dispositivo, criar)
    notificadas()
    for hora in ((8, 0), (8, 5, 30), (8, 9, 59)):
        em(dispositivo, SEXTA, *hora)
        app.conferir_agendamentos()
    assert dispositivo.enviadas == [] and avisos(notificadas) == []
    liberar(app, dispositivo, esperar_fim)
    notificadas()
    em(dispositivo, SEXTA, 8, 10)
    app.conferir_agendamentos()
    assert esperar_fim() == [["inicio", None], ["fim", {"agendado": True}]]
    assert [e for _, e in dispositivo.enviadas] == ETAPAS


@pytest.mark.parametrize("bloquear, liberar, motivo", IMPEDIMENTOS)
def test_impedido_por_mais_de_dez_minutos_e_cancelado_com_o_motivo_e_nunca_roda(
    app, agendar, criar, dispositivo, notificadas, esperar_fim, bloquear, liberar, motivo
):
    agendar()
    bloquear(app, dispositivo, criar)
    notificadas()
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    em(dispositivo, SEXTA, 8, 10, 1)
    app.conferir_agendamentos()
    assert avisos(notificadas) == [f'O agendamento das 8:00 de "g" não rodou: {motivo}.']
    liberar(app, dispositivo, esperar_fim)
    em(dispositivo, SEXTA, 8, 12)
    app.conferir_agendamentos()
    assert dispositivo.enviadas == [] and avisos(notificadas) == []
    assert app.agendamentos()[0]["proxima"] == "2026-12-11T08:00:00"


def test_com_o_app_fechado_roda_ao_reabrir_dentro_de_dez_minutos_sem_rodar_em_dobro(
    app, agendar, dispositivo, tmp_path, notificacoes, esperar_fim
):
    agendar()
    em(dispositivo, SEXTA, 8, 5)  # o app estava fechado às 8:00
    reaberto = App(dispositivo, tmp_path, lambda evento, dados=None: notificacoes.put([evento, dados]))
    reaberto.conferir_agendamentos()
    esperar_fim()
    assert len(dispositivo.enviadas) == len(ETAPAS)
    outro = App(dispositivo, tmp_path, lambda evento, dados=None: notificacoes.put([evento, dados]))
    outro.conferir_agendamentos()
    assert len(dispositivo.enviadas) == len(ETAPAS)


def test_com_o_app_fechado_por_mais_de_dez_minutos_cancela_dizendo_que_estava_desligado(
    app, agendar, dispositivo, tmp_path, notificacoes, notificadas
):
    agendar()
    em(dispositivo, SEXTA, 8, 11)
    reaberto = App(dispositivo, tmp_path, lambda evento, dados=None: notificacoes.put([evento, dados]))
    reaberto.conferir_agendamentos()
    reaberto.conferir_agendamentos()
    assert avisos(notificadas) == ['O agendamento das 8:00 de "g" não rodou: o PC ou o app estava desligado.']
    assert dispositivo.enviadas == []


def test_varias_ocorrencias_perdidas_geram_uma_so_notificacao(app, agendar, dispositivo, notificadas):
    agendar(dias=list(range(7)))
    em(dispositivo, SEGUNDA, 7)  # três dias depois
    app.conferir_agendamentos()
    app.conferir_agendamentos()
    assert len(avisos(notificadas)) == 1
    assert dispositivo.enviadas == []


def test_dois_no_mesmo_horario_rodam_em_sequencia(app, agendar, criar, dispositivo, esperar_fim):
    criar("h", etapas=[UMA_ETAPA], duracao=1)
    agendar()
    agendar(nome="h")
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    app.conferir_agendamentos()  # o segundo espera o primeiro
    esperar_fim()
    app.conferir_agendamentos()
    esperar_fim()
    assert [e for _, e in dispositivo.enviadas] == ETAPAS + [UMA_ETAPA]


def test_o_segundo_do_mesmo_horario_cancela_se_o_primeiro_passa_de_dez_minutos(
    app, agendar, criar, dispositivo, notificadas, esperar_fim
):
    criar("h", etapas=[UMA_ETAPA], duracao=1)
    agendar()
    agendar(nome="h")
    dispositivo.travar_a_partir_de = INICIO
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    em(dispositivo, SEXTA, 8, 10, 1)
    app.conferir_agendamentos()
    assert avisos(notificadas) == ['O agendamento das 8:00 de "h" não rodou: outra execução estava em andamento.']
    dispositivo.travar_a_partir_de = None
    app.executar()
    esperar_fim()


# ---- pular ----


def test_pular_nao_roda_so_a_proxima_ocorrencia(app, agendar, dispositivo, esperar_fim, notificadas):
    id = agendar(dias=list(range(7)))
    assert app.pular_agendamento(id) is None
    a = app.agendamentos()[0]
    assert (a["proxima"], a["seguinte"]) == ("2026-12-05T08:00:00", "2026-12-04T08:00:00")
    app.pular_agendamento(id, False)
    assert app.agendamentos()[0]["proxima"] == "2026-12-04T08:00:00"
    app.pular_agendamento(id)
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    assert dispositivo.enviadas == [] and notificadas() == []
    assert app.agendamentos()[0]["pular"] is None  # o que passou é limpo
    em(dispositivo, SABADO, 8)
    app.conferir_agendamentos()
    esperar_fim()
    assert len(dispositivo.enviadas) == len(ETAPAS)


def test_pular_o_de_data_unica_o_deixa_desligado(app, agendar, dispositivo):
    id = agendar(dias=None, data="2026-12-10")
    assert app.pular_agendamento(id) is None
    em(dispositivo, 10, 8)
    app.conferir_agendamentos()
    assert dispositivo.enviadas == [] and app.agendamentos()[0]["ligado"] is False


# ---- renomear e excluir ----


def test_renomear_e_excluir_a_gravacao_atualizam_os_agendamentos(app, agendar, criar_fluxo):
    agendar()
    criar_fluxo("g")
    assert app.salvar_agendamento(VALIDOS | {"tipo": "fluxo", "nome": "g"}) is None
    assert app.renomear("g", "novo") is None
    assert [(a["tipo"], a["nome"]) for a in app.agendamentos()] == [("gravacao", "novo"), ("fluxo", "g")]
    assert app.excluir("novo") is None
    assert [(a["tipo"], a["nome"]) for a in app.agendamentos()] == [("fluxo", "g")]


def test_renomear_e_excluir_o_fluxo_atualizam_os_agendamentos(app, agendar, criar_fluxo, criar):
    criar("g")
    criar_fluxo("f")
    agendar(tipo="fluxo", nome="f")
    agendar()
    assert salvar(app, "f2", [{"nome": "g", "velocidade": 1, "ciclos": 1}], original="f") is None
    assert [(a["tipo"], a["nome"]) for a in app.agendamentos()] == [("fluxo", "f2"), ("gravacao", "g")]
    assert app.excluir_fluxo("f2") is None
    assert [(a["tipo"], a["nome"]) for a in app.agendamentos()] == [("gravacao", "g")]


def test_excluir_agendamento(app, agendar, tmp_path):
    id = agendar()
    assert app.excluir_agendamento(id) is None
    assert app.agendamentos() == []
    assert json.loads((tmp_path / "agendamentos.json").read_text(encoding="utf-8")) == []


# ---- durante a execução ----


def test_a_selecao_nao_muda_e_o_atalho_de_executar_interrompe(app, agendar, criar, dispositivo, esperar_fim):
    criar("z")
    app.selecionar("z")
    agendar()
    dispositivo.travar_a_partir_de = INICIO
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    ate(lambda: app._execucao)
    assert app.listar()["selecionada"] == "z"
    dispositivo.ao_atalho("executar")
    assert esperar_fim() == [["inicio", None], ["fim", {"agendado": True}]]
    assert app.listar()["selecionada"] == "z"


def test_erro_na_execucao_agendada_avisa_qual_e(app, agendar, dispositivo, esperar_fim):
    agendar()
    dispositivo.falhar_no_envio = 0
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    _, (fim, dados) = esperar_fim()
    assert fim == "fim" and dados["agendado"] is True
    assert dados["aviso"].startswith('O agendamento das 8:00 de "g"') and "falha ao enviar" in dados["aviso"]


@pytest.mark.parametrize(
    "estrago, resolucao",
    [("apagar", None), ("danificar", None), ("resolucao", [800, 600])],
)
def test_o_que_nao_pode_nem_comecar_cancela_na_hora(app, agendar, dispositivo, notificadas, tmp_path, estrago, resolucao):
    agendar()
    if estrago == "apagar":
        (tmp_path / "gravacoes" / "g.json").unlink()
    elif estrago == "danificar":
        (tmp_path / "gravacoes" / "g.json").write_text("{", encoding="utf-8")
    else:
        dispositivo.tela = resolucao
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    (texto,) = avisos(notificadas)
    assert texto.startswith('O agendamento das 8:00 de "g" não rodou: ') and len(texto) > 45
    assert dispositivo.enviadas == []
    app.conferir_agendamentos()
    assert avisos(notificadas) == []


def test_falha_ao_gravar_o_arquivo_na_hora_de_rodar_nao_roda_e_avisa(app, agendar, dispositivo, notificadas, monkeypatch):
    agendar()
    notificadas()

    def falhar(*_, **__):
        raise OSError("disco cheio")

    monkeypatch.setattr("clicker_bot.regras.os.replace", falhar)  # a Agenda grava pelo escrever_json das regras
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    app.conferir_agendamentos()
    assert dispositivo.enviadas == []
    (texto,) = avisos(notificadas)
    assert texto.startswith('O agendamento das 8:00 de "g" não rodou: ')


# ---- arquivo danificado ----


@pytest.mark.parametrize(
    "conteudo",
    ["{ não é json", '{"a": 1}', json.dumps([{**VALIDOS, "id": "a", "repeticoes": 0, "ligado": True, "pular": None, "feito_ate": "2026-12-04T07:00:00"}])],
)
def test_arquivo_danificado_avisa_nao_impede_o_uso_e_fica_guardado(app, tmp_path, criar, notificacoes, dispositivo, notificadas, conteudo):
    criar("g")
    (tmp_path / "agendamentos.json").write_text(conteudo, encoding="utf-8")
    app = App(dispositivo, tmp_path, lambda evento, dados=None: notificacoes.put([evento, dados]))
    assert app.agendamentos() == []
    app.conferir_agendamentos()
    app.conferir_agendamentos()
    assert len(avisos(notificadas, "aviso")) == 1
    assert app.salvar_agendamento(VALIDOS) is None
    assert len(app.agendamentos()) == 1
    guardados = [a for a in tmp_path.iterdir() if "agendamentos" in a.name and a.name != "agendamentos.json"]
    assert [a.read_text(encoding="utf-8") for a in guardados] == [conteudo]


def test_fluxo_aberto_no_editor_nao_roda_agendado_e_roda_ao_fechar(app, agendar, criar, dispositivo, esperar_fim):
    criar("g")
    assert app.salvar_fluxo("f", [{"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": 1}]) is None
    agendar(tipo="fluxo", nome="f")
    app.abrir_editor("f")
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    assert dispositivo.enviadas == []
    app.fechar_editor()
    em(dispositivo, SEXTA, 8, 1)
    app.conferir_agendamentos()
    assert esperar_fim()[-2:] == [["inicio", None], ["fim", {"agendado": True}]]
