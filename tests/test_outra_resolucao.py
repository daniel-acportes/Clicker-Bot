"""Executar em outra resolução (ADR 0003): o app troca a resolução do Windows temporariamente e restaura no fim."""

import pytest

from conftest import ETAPAS
from test_agendamentos import SEXTA, em
from test_executar import INICIO, ate, esperar_fim  # noqa: F401 (fixture)

N = len(ETAPAS)
MENOR = [1600, 900]


def avisos(notificadas):
    return [n[1] for n in notificadas() if n[0] == "aviso"]


def inicio(itens):
    return next(n for n in itens if n[0] == "inicio")


@pytest.fixture
def aceita(dispositivo):
    dispositivo.aceitos = [[1920, 1080], MENOR]
    return dispositivo


def test_troca_antes_da_primeira_etapa_e_restaura_ao_terminar(app, criar, aceita, esperar_fim):
    criar("g", resolucao=MENOR, ajustes={"velocidade": 1, "ciclos": 2})
    app.selecionar("g")
    app.executar()
    itens = esperar_fim()
    assert aceita.trocas == [(MENOR, 0), ("restaurar", 2 * N)]
    assert aceita.tela == [1920, 1080]
    assert "1600×900" in inicio(itens)[1]["aviso"]  # o aviso de início diz para qual resolução a tela vai
    assert [i["resultado"] for i in app.historico()] == ["terminou"]


def test_a_mesma_resolucao_nao_troca_nem_avisa(app, criar, aceita, esperar_fim):
    criar("g", ajustes={"velocidade": 1, "ciclos": 1})
    app.selecionar("g")
    app.executar()
    assert inicio(esperar_fim()) == ["inicio", None]
    assert aceita.trocas == []


def test_restaura_ao_parar(app, criar, aceita, esperar_fim):
    aceita.travar_a_partir_de = INICIO + 1
    criar("g", resolucao=MENOR)
    app.selecionar("g")
    app.executar()
    ate(lambda: len(aceita.enviadas) == 2)
    app.executar()  # o atalho de novo para
    esperar_fim()
    assert aceita.trocas[-1][0] == "restaurar" and aceita.tela == [1920, 1080]


def test_restaura_com_erro(app, criar, aceita, esperar_fim):
    aceita.falhar_no_envio = 1
    criar("g", resolucao=MENOR)
    app.selecionar("g")
    app.executar()
    esperar_fim()
    assert aceita.trocas[-1][0] == "restaurar" and aceita.tela == [1920, 1080]
    assert app.historico()[0]["resultado"] == "erro"


def test_restaura_ao_sair_do_app(app, criar, aceita):
    aceita.travar_a_partir_de = INICIO + 1
    criar("g", resolucao=MENOR)
    app.selecionar("g")
    app.executar()
    ate(lambda: len(aceita.enviadas) == 2)
    assert app.fechar() is True
    assert aceita.trocas[-1][0] == "restaurar" and aceita.tela == [1920, 1080]


def test_falha_ao_trocar_e_um_erro_e_restaura(app, criar, aceita, esperar_fim):
    aceita.falhar_na_troca = True
    criar("g", resolucao=MENOR)
    app.selecionar("g")
    app.executar()
    esperar_fim()
    assert aceita.enviadas == []
    assert app.historico()[0]["resultado"] == "erro"


def test_modo_nao_aceito_e_recusado_com_a_resolucao_que_a_gravacao_precisa(app, criar, dispositivo, notificadas):
    criar("g", resolucao=[1280, 1024])
    app.selecionar("g")
    notificadas()
    app.executar()
    assert avisos(notificadas) == ["A gravação precisa da tela em 1280×1024, que este monitor não aceita."]
    assert dispositivo.enviadas == [] and dispositivo.trocas == []


def test_com_varios_monitores_e_area_diferente_recusa_explicando(app, criar, aceita, notificadas):
    aceita.monitores_ligados = 2
    criar("g", resolucao=MENOR)
    app.selecionar("g")
    notificadas()
    app.executar()
    (aviso,) = avisos(notificadas)
    assert aviso.startswith("A resolução da tela mudou desde a gravação.") and "um monitor" in aviso
    assert aceita.trocas == []


def test_com_varios_monitores_e_a_mesma_area_executa_como_hoje(app, criar, dispositivo, esperar_fim):
    dispositivo.monitores_ligados, dispositivo.tela = 2, [3840, 1080]
    criar("g", resolucao=[3840, 1080], ajustes={"velocidade": 1, "ciclos": 1})
    app.selecionar("g")
    app.executar()
    esperar_fim()
    assert len(dispositivo.enviadas) == N and dispositivo.trocas == []


def test_fluxo_confere_tudo_antes_e_troca_entre_as_gravacoes(app, criar, criar_fluxo, aceita, esperar_fim):
    criar("a", resolucao=MENOR)
    criar("b")
    criar("c", resolucao=MENOR)
    criar_fluxo("f", gravacoes=("a", "b", "c"))
    app.selecionar_fluxo("f")
    app.executar()
    itens = esperar_fim()
    assert aceita.trocas == [(MENOR, 0), ([1920, 1080], N), (MENOR, 2 * N), ("restaurar", 3 * N)]
    assert "1600×900" in inicio(itens)[1]["aviso"]


def test_fluxo_com_uma_gravacao_num_modo_nao_aceito_nao_comeca(app, criar, criar_fluxo, aceita, notificadas):
    criar("a", resolucao=MENOR)
    criar("b", resolucao=[1280, 1024])
    criar_fluxo("f", gravacoes=("a", "b"))
    app.selecionar_fluxo("f")
    notificadas()
    app.executar()
    assert avisos(notificadas) == ['A gravação "b" do fluxo precisa da tela em 1280×1024, que este monitor não aceita.']
    assert aceita.trocas == [] and aceita.enviadas == []


def test_agendamento_troca_sem_perguntar(app, criar, aceita, esperar_fim):
    criar("g", resolucao=MENOR)
    dados = {"hora": "08:00", "dias": [4], "data": None, "tipo": "gravacao", "nome": "g", "repeticoes": 1, "antecedencia": 0}
    assert app.salvar_agendamento(dados) is None
    em(aceita, SEXTA, 8)
    app.conferir_agendamentos()
    esperar_fim()
    assert aceita.trocas == [(MENOR, 0), ("restaurar", N)]


# ---- escala do Windows ----


def test_gravacao_nova_guarda_a_escala(app, dispositivo, tmp_path):
    import json

    dispositivo.escala_atual = 125
    app.gravar()
    dispositivo.passar(1)
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    app.gravar()
    assert app.salvar("g") is None
    assert json.loads((tmp_path / "gravacoes" / "g.json").read_text(encoding="utf-8"))["escala"] == 125


def test_escala_diferente_avisa_no_inicio_e_executa(app, criar, dispositivo, esperar_fim):
    dispositivo.escala_atual = 125
    criar("g", escala=100, ajustes={"velocidade": 1, "ciclos": 1})
    app.selecionar("g")
    app.executar()
    itens = esperar_fim()
    assert "125%" in inicio(itens)[1]["aviso"] and "100%" in inicio(itens)[1]["aviso"]
    assert len(dispositivo.enviadas) == N


@pytest.mark.parametrize("campos", [{}, {"escala": 125}])
def test_gravacao_sem_escala_ou_com_a_mesma_nao_avisa(app, criar, dispositivo, esperar_fim, campos):
    dispositivo.escala_atual = 125
    criar("g", ajustes={"velocidade": 1, "ciclos": 1}, **campos)
    app.selecionar("g")
    app.executar()
    assert inicio(esperar_fim()) == ["inicio", None]


@pytest.mark.parametrize("escala", [0, -100, "100", 1.5, True])
def test_escala_invalida_no_arquivo_e_danificada(app, criar, notificadas, escala):
    criar("g", escala=escala)
    app.selecionar("g")
    notificadas()
    app.executar()
    assert avisos(notificadas) == ["Não foi possível ler a gravação selecionada."]
