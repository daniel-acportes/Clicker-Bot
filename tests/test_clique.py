"""A ação de clique: botão, simples ou duplo, no ponto marcado, e a resolução em que o fluxo foi marcado (ADR 0003)."""

import json

import pytest

from conftest import salvar
from test_acoes import enviadas
from test_executar import ate, esperar_fim  # noqa: F401 (fixture)

ATUAL, MENOR = [1920, 1080], [1600, 900]


def clique(botao="left", duplo=False, x=640, y=300):
    return {"tipo": "clique", "botao": botao, "duplo": duplo, "x": x, "y": y}


@pytest.fixture
def rodar(app, dispositivo):
    """Salva o fluxo "f" (marcado na resolução atual, ou em `resolucao`), seleciona e aperta o atalho de executar."""

    def rodar(*blocos, resolucao=ATUAL):
        assert salvar(app, "f", list(blocos), resolucao=resolucao) is None
        app.selecionar_fluxo("f")
        dispositivo.ao_atalho("executar")

    return rodar


def arquivo(tmp_path):
    return json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("botao", ["left", "right", "middle"])
def test_clique_simples_vai_ao_ponto_e_aperta_e_solta_o_botao(rodar, dispositivo, esperar_fim, botao):
    rodar(clique(botao))
    esperar_fim()
    assert [(e["tipo"], e.get("botao"), e.get("pressionar"), e["x"], e["y"]) for e in enviadas(dispositivo)] == [
        ("movimento", None, None, 640, 300), ("botao", botao, True, 640, 300), ("botao", botao, False, 640, 300),
    ]  # fmt: skip


def test_clique_duplo_clica_duas_vezes_no_mesmo_ponto(rodar, dispositivo, esperar_fim):
    rodar(clique("left", duplo=True, x=5, y=6))
    esperar_fim()
    assert [(e["tipo"], e.get("pressionar")) for e in enviadas(dispositivo)] == [
        ("movimento", None), ("botao", True), ("botao", False), ("botao", True), ("botao", False),
    ]  # fmt: skip
    assert {(e["x"], e["y"]) for e in enviadas(dispositivo)} == {(5, 6)}


def test_cliques_seguem_a_ordem_do_fluxo_com_as_outras_acoes(rodar, dispositivo, esperar_fim):
    rodar(clique(x=1, y=2), {"tipo": "texto", "texto": "a"}, clique("right", x=3, y=4))
    esperar_fim()
    pontos = [(e["x"], e["y"]) for e in enviadas(dispositivo) if e["tipo"] == "botao" and e["pressionar"]]
    assert pontos == [(1, 2), (3, 4)]


def test_o_clique_entra_no_historico_da_execucao(rodar, app, esperar_fim):
    rodar(clique())
    esperar_fim()
    assert [i["resultado"] for i in app.historico()] == ["terminou"]


def test_salvar_recusa_clique_sem_ponto_e_aponta_o_bloco(app, criar):
    criar("g")
    sem_ponto = clique(x=None, y=None)
    recusa = salvar(app, "f", [{"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": 1}, sem_ponto], resolucao=ATUAL)
    assert recusa["caminho"] == [1] and "ponto" in recusa["motivo"]


@pytest.mark.parametrize("campo,valor", [("botao", "x1"), ("duplo", "sim"), ("x", 1.5), ("y", True), ("x", "10")])
def test_salvar_recusa_clique_fora_do_formato(app, campo, valor):
    recusa = salvar(app, "f", [clique() | {campo: valor}], resolucao=ATUAL)
    assert recusa["caminho"] == [0]


def test_o_fluxo_guarda_a_resolucao_dos_pontos_marcados(app, tmp_path):
    assert salvar(app, "f", [clique()], resolucao=MENOR) is None
    assert arquivo(tmp_path)["resolucao"] == MENOR
    assert app.listar_fluxos()["fluxos"][0]["resolucao"] == MENOR


def test_fluxo_sem_pontos_nao_tem_resolucao(app, criar, tmp_path):
    criar("g")
    assert salvar(app, "f", [{"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": 1}], resolucao=MENOR) is None
    assert "resolucao" not in arquivo(tmp_path)
    assert salvar(app, "f", [clique()], "f", resolucao=MENOR) is None
    assert salvar(app, "f", [{"tipo": "texto", "texto": "a"}], "f", resolucao=MENOR) is None  # o clique saiu: a resolução vai junto
    assert "resolucao" not in arquivo(tmp_path)


@pytest.mark.parametrize("resolucao", [None, [0, 5], [1, 2, 3], "1920x1080", [1920.5, 1080]])
def test_salvar_recusa_pontos_sem_uma_resolucao_valida(app, tmp_path, resolucao):
    recusa = salvar(app, "f", [clique()], resolucao=resolucao)
    assert recusa and not (tmp_path / "fluxos" / "f.json").exists()


def test_a_resolucao_continua_quando_so_a_repeticao_muda(app, tmp_path):
    assert salvar(app, "f", [clique()], resolucao=MENOR) is None
    app.selecionar_fluxo("f")
    assert app.salvar_repeticao(3) is None
    assert arquivo(tmp_path)["resolucao"] == MENOR and arquivo(tmp_path)["repeticao"] == 3


def test_fluxo_com_clique_e_sem_resolucao_no_arquivo_esta_danificado(app, tmp_path):
    (tmp_path / "fluxos").mkdir()
    (tmp_path / "fluxos" / "f.json").write_text(json.dumps({"versao": 2, "repeticao": 1, "blocos": [clique()]}), encoding="utf-8")
    assert app.listar_fluxos()["danificados"] == ["f"]


# ---- executar noutra resolução ----


@pytest.fixture
def aceita(dispositivo):
    dispositivo.aceitos = [ATUAL, MENOR]
    return dispositivo


def test_executa_na_resolucao_do_fluxo_e_restaura_ao_terminar(rodar, aceita, esperar_fim):
    rodar(clique(), resolucao=MENOR)
    itens = esperar_fim()
    assert aceita.trocas == [(MENOR, 0), ("restaurar", 3)]  # troca antes do primeiro movimento; volta depois do último clique
    assert aceita.tela == ATUAL
    assert "1600×900" in next(i for i in itens if i[0] == "inicio")[1]["aviso"]


def test_na_mesma_resolucao_nao_troca_nem_avisa(rodar, aceita, esperar_fim):
    rodar(clique())
    assert ["inicio", None] in esperar_fim()  # sem aviso de tela
    assert aceita.trocas == []


def test_troca_uma_vez_para_varios_cliques_e_restaura_ao_parar(rodar, aceita, esperar_fim):
    aceita.travar_a_partir_de = 100 + 1
    rodar(clique(), {"tipo": "esperar", "segundos": 5}, clique(x=1, y=1), resolucao=MENOR)
    ate(lambda: len(aceita.enviadas) == 3)
    aceita.ao_atalho("executar")
    esperar_fim()
    assert [t[0] for t in aceita.trocas] == [MENOR, "restaurar"] and aceita.tela == ATUAL


def test_resolucao_que_o_monitor_nao_aceita_recusa_e_nada_e_enviado(rodar, dispositivo, notificadas):
    rodar(clique(), resolucao=MENOR)  # o monitor só aceita a atual
    avisos = [n[1] for n in notificadas() if n[0] == "aviso"]
    assert avisos and "1600×900" in avisos[0] and "não aceita" in avisos[0]
    assert dispositivo.enviadas == [] and dispositivo.trocas == []


def test_com_varios_monitores_recusa_e_nada_e_enviado(rodar, aceita, notificadas):
    aceita.monitores_ligados = 2
    rodar(clique(), resolucao=MENOR)
    avisos = [n[1] for n in notificadas() if n[0] == "aviso"]
    assert avisos and "um monitor" in avisos[0]
    assert aceita.enviadas == []

