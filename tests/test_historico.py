import json
import os
import stat
import threading
import time
from datetime import datetime
from pathlib import Path
from threading import Event

import pytest

from clicker_bot import historico
from clicker_bot.app import App, escrever_json
from conftest import ETAPAS
from test_executar import INICIO, ate, esperar_fim  # noqa: F401 (fixture)

RAIZ = Path(__file__).parent.parent


@pytest.fixture
def rodar(app, criar, dispositivo, esperar_fim):
    """Cria e seleciona a gravação "g", executa até o fim e devolve o que foi notificado."""

    def rodar(**campos):
        criar("g", **{"ajustes": {"velocidade": 1, "ciclos": 1}} | campos)
        app.selecionar("g")
        dispositivo.ao_atalho("executar")
        return esperar_fim()

    return rodar


@pytest.fixture
def sem_thread(monkeypatch):
    """Sem a thread das fotos: o teste chama `passo` quando quiser, com o relógio falso na mão."""

    class SemThread:
        def __init__(self, **_):
            pass

        def start(self):
            pass

        def join(self, *_):
            pass

    monkeypatch.setattr(historico, "Thread", SemThread)


@pytest.fixture
def pasta(tmp_path):
    return Historico(tmp_path)


def Historico(tmp_path):
    return historico.Historico(tmp_path, escrever_json)


def abrir(pasta, dispositivo, fotos=True, nome="g"):
    return pasta.comecar(dispositivo, "gravacao", nome, False, fotos)


def tempos(pasta):
    return [f["tempo"] for f in pasta.fotos(pasta.listar()[0]["id"])]


# ---- o que entra no histórico ----


def test_toda_execucao_entra_com_o_que_rodou_o_inicio_e_o_resultado(app, rodar, dispositivo):
    dispositivo.hora_local = datetime(2026, 12, 4, 7, 30)
    assert app.historico() == []
    rodar()
    (item,) = app.historico()
    assert item | {"id": None, "duracao": None, "fotos": None} == {
        "id": None, "tipo": "gravacao", "nome": "g", "inicio": "2026-12-04T07:30:00", "duracao": None,
        "agendado": False, "resultado": "terminou", "motivo": None, "fotos": None,
    }  # fmt: skip
    assert item["duracao"] >= 0


def test_fluxo_entra_com_o_nome_do_fluxo(app, rodar, criar_fluxo, dispositivo, esperar_fim):
    rodar()
    criar_fluxo("f")
    app.selecionar_fluxo("f")
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert [(i["tipo"], i["nome"]) for i in app.historico()] == [("fluxo", "f"), ("gravacao", "g")]


def test_agendada_fica_marcada(app, criar, dispositivo, esperar_fim):
    criar("g")
    dados = {"hora": "08:00", "dias": [4], "data": None, "tipo": "gravacao", "nome": "g", "repeticoes": 1, "antecedencia": 0}
    assert app.salvar_agendamento(dados) is None
    dispositivo.hora_local = datetime(2026, 12, 4, 8)
    app.conferir_agendamentos()
    esperar_fim()
    assert [(i["nome"], i["agendado"]) for i in app.historico()] == [("g", True)]


def test_parada_pelo_usuario_vira_interrompida(app, rodar, dispositivo, criar, esperar_fim):
    criar("g")
    app.selecionar("g")
    dispositivo.travar_a_partir_de = INICIO + 1
    dispositivo.ao_atalho("executar")
    ate(lambda: app.historico())
    assert [(i["resultado"], i["duracao"]) for i in app.historico()] == [("em andamento", None)]
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert [(i["resultado"], i["motivo"]) for i in app.historico()] == [("interrompida", None)]


def test_erro_guarda_o_motivo(app, rodar, dispositivo):
    dispositivo.falhar_no_envio = 0
    rodar()
    assert [(i["resultado"], i["motivo"]) for i in app.historico()] == [("erro", "falha ao enviar")]


def test_mais_recente_primeiro(app, rodar):
    rodar()
    rodar()
    rodar()
    ids = [i["id"] for i in app.historico()]
    assert ids == sorted(ids, reverse=True) and len(set(ids)) == 3


def test_fechar_o_app_no_meio_deixa_a_execucao_sem_fim_como_interrompida(app, criar, dispositivo, tmp_path):
    criar("g")
    app.selecionar("g")
    dispositivo.travar_a_partir_de = INICIO + 1
    dispositivo.ao_atalho("executar")
    ate(lambda: app.historico())
    reaberto = App(type(dispositivo)(), tmp_path, lambda *a: None)  # o processo morreu: ninguém terminou o registro
    (item,) = reaberto.historico()
    assert (item["resultado"], item["duracao"]) == ("interrompida", None)
    assert isinstance(item["motivo"], str)
    app.fechar()


def test_pasta_danificada_nao_impede_as_outras(app, rodar, tmp_path):
    rodar()
    (tmp_path / "historico" / "2000-01-01_00-00-00-000").mkdir()
    (tmp_path / "historico" / "2000-01-01_00-00-01-000").mkdir()
    (tmp_path / "historico" / "2000-01-01_00-00-01-000" / "execucao.json").write_text("{", encoding="utf-8")
    assert [i["nome"] for i in app.historico()] == ["g"]


def test_historico_fica_fora_do_git():
    assert "historico/" in (RAIZ / ".gitignore").read_text(encoding="utf-8").split()


# ---- erro no histórico nunca chega à execução ----


def test_pasta_do_historico_impossivel_nao_atrapalha_a_execucao(app, rodar, dispositivo, tmp_path):
    (tmp_path / "historico").write_text("não é uma pasta", encoding="utf-8")
    assert rodar() == [["inicio", None], ["fim", {}]]
    assert [e for _, e in dispositivo.enviadas] == ETAPAS
    assert app.historico() == []


def test_foto_que_falha_nao_interrompe_nem_apaga_o_resultado(app, rodar, dispositivo):
    dispositivo.falhar_na_foto = True
    assert rodar() == [["inicio", None], ["fim", {}]]
    assert [e for _, e in dispositivo.enviadas] == ETAPAS
    ate(lambda: dispositivo.fotos)
    assert [(i["resultado"], i["fotos"]) for i in app.historico()] == [("terminou", 0)]


def test_foto_lenta_nao_atrasa_o_fim_e_o_fechar_espera_so_um_segundo(app, rodar, dispositivo, criar):
    dispositivo.foto_lenta = Event()
    try:
        assert rodar() == [["inicio", None], ["fim", {}]]
        assert [i["resultado"] for i in app.historico()] == ["terminou"]
        antes = time.monotonic()
        app.fechar()
        assert time.monotonic() - antes < 2
    finally:
        dispositivo.foto_lenta.set()


def test_nenhuma_thread_de_fotos_sobra_depois_do_fim(rodar):
    rodar()
    ate(lambda: not [t for t in threading.enumerate() if t.name == historico.NOME_DA_THREAD])


# ---- quando fotografar ----


def test_uma_foto_por_segundo(pasta, dispositivo, sem_thread):
    registro = abrir(pasta, dispositivo)
    for _ in range(7):
        registro.passo()
        dispositivo.passar(0.5)
    assert tempos(pasta) == [0, 1, 2, 3]
    assert dispositivo.fotos[0].parent.name == pasta.listar()[0]["id"]


def test_clique_tem_a_propria_foto_com_a_posicao(pasta, dispositivo, sem_thread):
    registro = abrir(pasta, dispositivo)
    registro.passo()
    dispositivo.passar(0.5)
    registro.clique(30, 40)
    registro.passo()
    fotos = pasta.fotos(pasta.listar()[0]["id"])
    assert [(f["tempo"], f["cliques"]) for f in fotos] == [(0, []), (0.5, [[30, 40]])]
    assert fotos[1]["area"] == [0, 0, 1920, 1080]


def test_no_maximo_cinco_fotos_por_segundo_e_o_clique_rapido_vai_na_foto_mais_proxima(pasta, dispositivo, sem_thread):
    registro = abrir(pasta, dispositivo)
    registro.passo()
    for n in range(40):  # um clique a cada 0,05 s, por dois segundos
        dispositivo.passar(0.05)
        registro.clique(n, n)
        registro.passo()
    fotos = pasta.fotos(pasta.listar()[0]["id"])
    assert len(fotos) <= 5 * 2 + 1
    assert sorted(c[0] for f in fotos for c in f["cliques"]) == list(range(40))  # nenhum clique se perde
    assert all(b["tempo"] - a["tempo"] >= 0.2 - 1e-9 for a, b in zip(fotos, fotos[1:]))


def test_cliques_juntos_enquanto_a_foto_demora_vao_na_mesma_foto(pasta, dispositivo, sem_thread):
    registro = abrir(pasta, dispositivo)
    registro.passo()
    dispositivo.passar(2)
    registro.clique(1, 1)
    registro.clique(2, 2)
    registro.passo()
    assert [f["cliques"] for f in pasta.fotos(pasta.listar()[0]["id"])] == [[], [[1, 1], [2, 2]]]


def test_execucao_fotografa_e_marca_o_clique_com_a_posicao_da_etapa(app, rodar, dispositivo):
    rodar()
    ate(lambda: app.historico()[0]["fotos"])
    fotos = app.fotos_da_execucao(app.historico()[0]["id"])
    assert fotos and fotos[0]["tempo"] == 0
    # o clique (ETAPAS[0]) entra na foto mais próxima, se a execução durou o bastante para a thread vê-lo
    assert all(c in ([], [[10, 20]]) for c in (f["cliques"] for f in fotos))


def test_foto_do_dispositivo_que_falha_nao_deixa_arquivo_nem_linha(pasta, dispositivo, sem_thread):
    registro = abrir(pasta, dispositivo)
    dispositivo.falhar_na_foto = True
    registro.passo()
    dispositivo.passar(1)
    dispositivo.falhar_na_foto = False
    registro.passo()
    (item,) = pasta.listar()
    assert (item["fotos"], tempos(pasta)) == (1, [1])


# ---- o que fica na pasta ----


def test_leitura_ignora_linha_final_incompleta_e_foto_que_sumiu(pasta, dispositivo, sem_thread, tmp_path):
    registro = abrir(pasta, dispositivo)
    for _ in range(3):
        registro.passo()
        dispositivo.passar(1)
    dados = tmp_path / "historico" / pasta.listar()[0]["id"]
    (dados / "000001.jpg").unlink()
    with open(dados / "fotos.jsonl", "a", encoding="utf-8") as f:
        f.write('{"arquivo": "000009.jpg", "tem')  # a energia acabou no meio da linha
    assert tempos(pasta) == [0, 2]


def test_foto_devolve_data_url_e_nao_sai_da_pasta(app, rodar, tmp_path):
    rodar()
    ate(lambda: app.historico()[0]["fotos"])
    id = app.historico()[0]["id"]
    arquivo = app.fotos_da_execucao(id)[0]["arquivo"]
    assert app.foto(id, arquivo) == "data:image/jpeg;base64,anBlZw=="
    (tmp_path / "segredo.jpg").write_bytes(b"x")
    for id_, arq in [
        (id, "../execucao.json"), (id, "..\\execucao.json"), (id, "000000.jpg/../../x"), (id, str(tmp_path / "segredo.jpg")),
        ("..", "segredo.jpg"), ("../historico", arquivo), (id + "/..", arquivo), (str(tmp_path), "segredo.jpg"),
        (None, arquivo), (id, None), (id, "999999.jpg"), ("nao-existe", arquivo),
    ]:  # fmt: skip
        assert app.foto(id_, arq) is None
    assert app.fotos_da_execucao("../historico") == [] and app.fotos_da_execucao(None) == []


# ---- limites de espaço ----


def test_so_ficam_as_execucoes_mais_recentes(app, rodar, monkeypatch, tmp_path):
    monkeypatch.setattr(historico, "MAX_EXECUCOES", 3)
    ids = []
    for _ in range(5):
        rodar()
        ids.append(app.historico()[0]["id"])
    ate(lambda: [i["id"] for i in app.historico()] == ids[:1:-1])
    assert sorted(p.name for p in (tmp_path / "historico").iterdir()) == ids[2:]


def test_passando_do_limite_de_bytes_saem_as_execucoes_mais_antigas(pasta, dispositivo, sem_thread, monkeypatch):
    monkeypatch.setattr(historico, "LIMITE_DE_BYTES", 10)  # a foto falsa tem 4 bytes
    primeira = abrir(pasta, dispositivo)
    primeira.passo()
    dispositivo.passar(1)
    primeira.passo()
    primeira.terminar("terminou")
    segunda = abrir(pasta, dispositivo)
    segunda.passo()  # 12 bytes: a primeira sai inteira
    assert [(i["fotos"]) for i in pasta.listar()] == [1]
    assert [i["resultado"] for i in pasta.listar()] == ["em andamento"]


def test_execucao_que_passa_sozinha_do_limite_perde_as_fotos_mais_antigas_dela(pasta, dispositivo, sem_thread, monkeypatch):
    monkeypatch.setattr(historico, "LIMITE_DE_BYTES", 10)
    registro = abrir(pasta, dispositivo)
    for _ in range(4):
        registro.passo()
        dispositivo.passar(1)
    assert tempos(pasta) == [2, 3] and pasta.listar()[0]["fotos"] == 2


def test_limite_vale_no_disco_ao_reabrir_o_app(pasta, dispositivo, sem_thread, monkeypatch, tmp_path):
    for _ in range(3):
        registro = abrir(pasta, dispositivo)
        registro.passo()
        registro.terminar("terminou")
    monkeypatch.setattr(historico, "LIMITE_DE_BYTES", 8)
    novo = Historico(tmp_path)  # lê o tamanho do disco uma vez
    abrir(novo, dispositivo).passo()
    assert len(novo.listar()) == 2


def test_nao_le_o_disco_a_cada_foto(pasta, dispositivo, sem_thread, monkeypatch):
    registro = abrir(pasta, dispositivo)
    registro.passo()
    monkeypatch.setattr(os, "scandir", lambda *a: pytest.fail("leu o disco"))
    for _ in range(5):
        dispositivo.passar(1)
        registro.passo()


# ---- apagar ----


def test_apagar_recusa_durante_execucao_e_depois_limpa_mesmo_com_pasta_somente_leitura(app, rodar, criar, dispositivo, esperar_fim, tmp_path):
    rodar()
    ate(lambda: app.historico()[0]["fotos"])
    criar("g")
    dispositivo.travar_a_partir_de = INICIO + 1
    dispositivo.ao_atalho("executar")
    ate(lambda: len(app.historico()) == 2)
    assert isinstance(app.apagar_historico(), str)
    assert len(app.historico()) == 2
    dispositivo.ao_atalho("executar")
    esperar_fim()
    ate(lambda: not [t for t in threading.enumerate() if t.name == historico.NOME_DA_THREAD])
    for p in (tmp_path / "historico").rglob("*"):  # o atributo que as pastas do repositório ganham sozinhas
        os.chmod(p, stat.S_IREAD)
    assert app.apagar_historico() is None
    assert app.historico() == [] and list((tmp_path / "historico").iterdir()) == []


def test_pasta_que_nao_da_para_apagar_nao_derruba_nada(app, rodar, tmp_path):
    rodar()
    ate(lambda: app.historico()[0]["fotos"])
    id = app.historico()[0]["id"]
    with open(tmp_path / "historico" / id / "000000.jpg", "rb"):  # aberto: o Windows não deixa apagar
        assert isinstance(app.apagar_historico(), str)
    assert app.apagar_historico() is None
    assert app.historico() == []


def test_execucao_antiga_que_nao_da_para_apagar_nao_derruba_o_limite(pasta, dispositivo, sem_thread, monkeypatch, tmp_path):
    monkeypatch.setattr(historico, "MAX_EXECUCOES", 1)
    primeira = abrir(pasta, dispositivo)
    primeira.passo()
    primeira.terminar("terminou")
    id = pasta.listar()[0]["id"]
    with open(tmp_path / "historico" / id / "000000.jpg", "rb"):
        segunda = abrir(pasta, dispositivo)
        segunda.passo()
        segunda.terminar("terminou")
    assert pasta.listar()[0]["resultado"] == "terminou"


# ---- fotos ligadas ----


def test_fotos_comecam_ligadas_e_a_escolha_fica_no_config_sem_mexer_no_resto(app, dispositivo, tmp_path):
    assert app.fotos_ligadas() is True
    assert app.salvar_tema("claro", None) is None
    assert app.ligar_fotos(False) is None
    config = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert config == {"tema": {"modo": "claro", "cor": None}, "fotos": False}
    assert App(type(dispositivo)(), tmp_path, lambda *a: None).fotos_ligadas() is False
    assert isinstance(app.ligar_fotos("sim"), str) and app.fotos_ligadas() is False


def test_com_fotos_desligadas_a_execucao_entra_sem_elas(app, rodar, dispositivo):
    app.ligar_fotos(False)
    rodar()
    assert [(i["resultado"], i["fotos"]) for i in app.historico()] == [("terminou", 0)]
    assert app.fotos_da_execucao(app.historico()[0]["id"]) == []
    assert dispositivo.fotos == []
    assert not [t for t in threading.enumerate() if t.name == historico.NOME_DA_THREAD]
