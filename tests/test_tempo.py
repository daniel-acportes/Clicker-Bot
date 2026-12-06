"""Tempo de execução: a execução continua começando ciclos até acabar o tempo, contado pelo relógio do dispositivo."""

import json
from datetime import datetime

import pytest

from conftest import ETAPAS
from test_agendamentos import SEXTA, em
from test_executar import INICIO, ate, esperar_fim  # noqa: F401 (fixture)
from conftest import fila_de_gravacoes

DADOS = {"hora": "08:00", "dias": [4], "data": None, "tipo": "gravacao", "nome": "g", "repeticoes": None, "antecedencia": 0}


def item(nome, ciclos=1):
    return {"nome": nome, "velocidade": 1, "ciclos": ciclos}


def lido(tmp_path, pasta, nome):
    dados = json.loads((tmp_path / pasta / f"{nome}.json").read_text(encoding="utf-8"))
    return fila_de_gravacoes(dados) if pasta == "fluxos" else dados


def resultados(app):
    return [i["resultado"] for i in app.historico()]


# ---- gravação ----


def test_gravacao_para_de_comecar_ciclos_quando_o_tempo_acaba_e_termina_o_ciclo_em_andamento(
    app, criar, dispositivo, esperar_fim
):
    criar("g", duracao=4, ajustes={"velocidade": 1, "ciclos": None, "tempo": 10})
    app.selecionar("g")
    dispositivo.ao_atalho("executar")
    esperar_fim()
    # ciclos começam em +0, +4 e +8; o de +12 já não começa. O de +8 termina inteiro.
    assert len(dispositivo.enviadas) == 3 * len(ETAPAS)
    assert dispositivo.agora() == INICIO + 12
    assert resultados(app) == ["terminou"]


def test_o_tempo_conta_do_inicio_da_execucao_e_nao_de_quando_o_arquivo_foi_salvo(app, criar, dispositivo, esperar_fim):
    criar("g", duracao=4, ajustes={"velocidade": 2, "ciclos": None, "tempo": 5})
    dispositivo.passar(1000)  # o relógio já andou antes de executar
    app.selecionar("g")
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert len(dispositivo.enviadas) == 3 * len(ETAPAS)  # ciclos de 2 s: +0, +2, +4


def test_parar_pelo_atalho_antes_do_tempo_interrompe(app, criar, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 4.5
    criar("g", duracao=4, ajustes={"velocidade": 1, "ciclos": None, "tempo": 86399})
    app.selecionar("g")
    dispositivo.ao_atalho("executar")
    ate(lambda: len(dispositivo.enviadas) == len(ETAPAS))
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert resultados(app) == ["interrompida"]


def test_popup_salva_o_tempo_na_gravacao_e_ele_volta_ao_ler(app, criar, tmp_path):
    criar("g")
    app.selecionar("g")
    assert app.salvar_ajustes(1.5, None, 3661) is None
    assert lido(tmp_path, "gravacoes", "g")["ajustes"] == {"velocidade": 1.5, "ciclos": None, "tempo": 3661}
    assert app.ajustes() == {"nome": "g", "velocidade": 1.5, "ciclos": None, "tempo": 3661}
    assert app.salvar_ajustes(1.5, 3) is None  # voltar a um número de ciclos tira o tempo
    assert "tempo" not in lido(tmp_path, "gravacoes", "g")["ajustes"]


@pytest.mark.parametrize("tempo", [1, 86399])
def test_limites_aceitos(app, criar, tempo):
    criar("g")
    app.selecionar("g")
    assert app.salvar_ajustes(1, None, tempo) is None


@pytest.mark.parametrize("tempo", [0, -1, 86400, True, 1.5, "10", [10]])
def test_tempo_fora_de_1s_a_23h59m59s_e_recusado_com_explicacao(app, criar, tmp_path, tempo):
    criar("g")
    app.selecionar("g")
    assert "00:00:01 a 23:59:59" in app.salvar_ajustes(1, None, tempo)
    assert "tempo" not in lido(tmp_path, "gravacoes", "g")["ajustes"]


def test_tempo_junto_com_numero_de_ciclos_e_recusado(app, criar):
    criar("g")
    app.selecionar("g")
    assert isinstance(app.salvar_ajustes(1, 5, 60), str)


def test_arquivo_de_gravacao_com_tempo_invalido_e_danificado(app, criar):
    criar("g", ajustes={"velocidade": 1, "ciclos": None, "tempo": 0})
    app.selecionar("g")
    assert app.ajustes() is None


# ---- fluxo ----


def test_fluxo_o_tempo_vale_para_o_fluxo_inteiro_e_corta_no_meio_da_volta(app, criar, criar_fluxo, tmp_path, dispositivo, esperar_fim):
    criar("a", duracao=4)
    criar("b", duracao=4)
    criar_fluxo("f", gravacoes=("a", "b"), repeticao=None, tempo=20)
    app.selecionar_fluxo("f")
    dispositivo.ao_atalho("executar")
    esperar_fim()
    # ciclos começam em +0 (a), +4 (b), +8, +12, +16 (a); o de +20 (b) já não começa
    assert len(dispositivo.enviadas) == 5 * len(ETAPAS)
    assert resultados(app) == ["terminou"]


def test_popup_salva_o_tempo_no_fluxo(app, criar, criar_fluxo, tmp_path):
    criar("a")
    criar_fluxo("f", gravacoes=("a",))
    app.selecionar_fluxo("f")
    assert app.salvar_repeticao(None, 90) is None
    assert lido(tmp_path, "fluxos", "f") == {"repeticao": None, "tempo": 90, "gravacoes": [item("a")]}
    assert app.ajustes() == {"nome": "f", "repeticao": None, "tempo": 90}
    assert app.listar_fluxos()["fluxos"][0]["tempo"] == 90
    assert app.salvar_repeticao(2) is None
    assert "tempo" not in lido(tmp_path, "fluxos", "f")


@pytest.mark.parametrize("tempo", [0, 86400, True, 1.5, "1"])
def test_fluxo_recusa_tempo_fora_do_limite(app, criar, criar_fluxo, tmp_path, tempo):
    criar("a")
    criar_fluxo("f", gravacoes=("a",))
    app.selecionar_fluxo("f")
    assert "00:00:01 a 23:59:59" in app.salvar_repeticao(None, tempo)
    assert lido(tmp_path, "fluxos", "f")["repeticao"] == 1


def test_fluxo_com_tempo_e_repeticao_juntos_e_danificado(app, criar, criar_fluxo):
    criar("a")
    criar_fluxo("f", gravacoes=("a",), repeticao=3, tempo=10)
    assert app.listar_fluxos()["danificados"] == ["f"]


def test_editar_o_fluxo_mantem_o_tempo(app, criar, criar_fluxo, tmp_path):
    criar("a")
    criar_fluxo("f", gravacoes=("a",), repeticao=None, tempo=45)
    assert app.salvar_fluxo("g", [item("a", 2)], original="f") is None
    assert lido(tmp_path, "fluxos", "g") == {"repeticao": None, "tempo": 45, "gravacoes": [item("a", 2)]}


def test_a_gravacao_dentro_do_fluxo_nao_ganha_a_opcao_de_tempo(app, criar):
    criar("a")
    assert isinstance(app.salvar_fluxo("f", [item("a") | {"tempo": 5}]), str)


# ---- agendamento ----


def test_agendamento_com_tempo_roda_pelo_tempo(app, criar, dispositivo, esperar_fim):
    criar("g", duracao=4, ajustes={"velocidade": 1, "ciclos": 9})
    assert app.salvar_agendamento(DADOS | {"tempo": 10}) is None
    assert app.agendamentos()[0]["tempo"] == 10
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    assert esperar_fim() == [["inicio", None], ["fim", {"agendado": True}]]
    assert len(dispositivo.enviadas) == 3 * len(ETAPAS)
    assert resultados(app) == ["terminou"]


def test_agendamento_de_fluxo_com_tempo(app, criar, criar_fluxo, dispositivo, esperar_fim):
    criar("a", duracao=4)
    criar_fluxo("f", gravacoes=("a",), repeticao=7)
    assert app.salvar_agendamento(DADOS | {"tipo": "fluxo", "nome": "f", "tempo": 9}) is None
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    esperar_fim()
    assert len(dispositivo.enviadas) == 3 * len(ETAPAS)  # +0, +4, +8


def test_agendamento_de_fluxo_com_ate_avancar_continua_recusado_com_tempo(app, criar, criar_fluxo):
    criar("a")
    criar_fluxo("f", gravacoes=("a",))
    (app._fluxos / "f.json").write_text(json.dumps({"repeticao": 1, "gravacoes": [item("a", None)]}), encoding="utf-8")
    assert isinstance(app.salvar_agendamento(DADOS | {"tipo": "fluxo", "nome": "f", "tempo": 9}), str)


@pytest.mark.parametrize("tempo", [0, 86400, True, 1.5, "10"])
def test_agendamento_recusa_tempo_fora_do_limite(app, criar, tempo):
    criar("g")
    assert "00:00:01 a 23:59:59" in app.salvar_agendamento(DADOS | {"tempo": tempo})
    assert app.agendamentos() == []


def test_agendamento_sem_tempo_nem_repeticoes_e_recusado(app, criar):
    criar("g")
    assert app.salvar_agendamento(DADOS | {"tempo": None}) == "As repetições vão de 1 a 99."


def test_agendamento_com_tempo_e_repeticoes_juntos_e_recusado(app, criar):
    criar("g")
    assert isinstance(app.salvar_agendamento(DADOS | {"repeticoes": 2, "tempo": 10}), str)


def test_agendamento_com_tempo_volta_ao_reabrir_o_app_e_o_antigo_sem_o_campo_abre(app, criar, tmp_path, dispositivo):
    from clicker_bot.app import App

    criar("g")
    assert app.salvar_agendamento(DADOS | {"tempo": 3600}) is None
    assert app.salvar_agendamento(DADOS | {"hora": "09:00", "repeticoes": 2}) is None
    salvos = json.loads((tmp_path / "agendamentos.json").read_text(encoding="utf-8"))
    assert [a.get("tempo") for a in salvos] == [3600, None]
    for a in salvos:  # arquivo da versão anterior: sem o campo
        a.pop("tempo", None)
    (tmp_path / "agendamentos.json").write_text(json.dumps(salvos[1:]), encoding="utf-8")
    outro = App(dispositivo, tmp_path, lambda evento, dados=None: None)
    assert [(a["hora"], a["repeticoes"], a.get("tempo")) for a in outro.agendamentos()] == [("09:00", 2, None)]
