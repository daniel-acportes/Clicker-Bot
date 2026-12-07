"""O bloco Fluxo: roda outro fluxo salvo uma vez e segue. Formato, ciclos, execução, variáveis, histórico, ponto de parada e agendamento."""

import json
import time

import pytest

from conftest import salvar
from test_decisao import aberto, decisao, digitado, texto  # noqa: F401
from test_executar import A, INICIO, TECLA_A, ate, esperar_fim, teclas_e_botoes  # noqa: F401 (fixture)
from test_lacos import repetir
from test_variaveis import progressiva, proximo

DADOS = {"hora": "08:00", "dias": [4], "data": None, "tipo": "fluxo", "nome": "A", "repeticoes": 1, "antecedencia": 0}


def fluxo(nome):
    return {"tipo": "fluxo", "nome": nome}


def arquivo(tmp_path, nome, blocos, **campos):
    """Grava um fluxo direto no disco, como se fosse editado fora do app."""
    pasta = tmp_path / "fluxos"
    pasta.mkdir(exist_ok=True)
    (pasta / f"{nome}.json").write_text(json.dumps({"versao": 2, "repeticao": 1, "blocos": blocos} | campos), encoding="utf-8")


def executar(app, dispositivo, nome="A"):
    app.selecionar_fluxo(nome)
    dispositivo.ao_atalho("executar")


# ---- o formato salvo ----


def test_o_arquivo_guarda_o_bloco_fluxo_em_qualquer_fila(app, tmp_path):
    assert salvar(app, "B", [texto("b")]) is None
    blocos = [fluxo("B"), decisao([fluxo("B")], [fluxo("B")]), repetir(fluxo("B"))]
    assert salvar(app, "A", blocos) is None
    assert json.loads((tmp_path / "fluxos" / "A.json").read_text(encoding="utf-8"))["blocos"] == blocos


def test_salvar_recusa_um_bloco_fluxo_cujo_fluxo_nao_existe(app, tmp_path):
    recusa = salvar(app, "A", [texto("a"), fluxo("Fantasma")])
    assert recusa["caminho"] == [1] and "Fantasma" in recusa["motivo"]
    assert not (tmp_path / "fluxos" / "A.json").exists()


@pytest.mark.parametrize("campos", [{"nome": "B", "velocidade": 2}, {}, {"nome": 3}])
def test_o_bloco_fluxo_so_aceita_o_nome(app, campos):
    assert salvar(app, "B", [texto("b")]) is None
    assert salvar(app, "A", [{"tipo": "fluxo"} | campos]) is not None


# ---- ciclos ----


def test_salvar_recusa_um_fluxo_que_contem_a_si_mesmo(app, tmp_path):
    assert salvar(app, "A", [texto("a")]) is None
    assert "A › A" in salvar(app, "A", [fluxo("A")], original="A")


def test_salvar_recusa_o_ciclo_indireto_com_o_caminho(app):
    assert salvar(app, "A", [texto("a")]) is None
    assert salvar(app, "B", [fluxo("A")]) is None
    assert salvar(app, "C", [fluxo("B")]) is None
    assert "A › C › B › A" in salvar(app, "A", [fluxo("C")], original="A")


def test_a_lista_do_editor_tira_o_proprio_fluxo_e_os_que_o_contem(app):
    for nome, blocos in [("A", [texto("a")]), ("B", [fluxo("A")]), ("C", [fluxo("B")]), ("D", [texto("d")])]:
        assert salvar(app, nome, blocos) is None
    assert [f["nome"] for f in app.fluxos_para_o_bloco("A")] == ["D"]
    assert [f["nome"] for f in app.fluxos_para_o_bloco("B")] == ["A", "D"]
    assert [f["nome"] for f in app.fluxos_para_o_bloco(None)] == ["A", "B", "C", "D"]


# ---- a execução ----


def test_roda_o_fluxo_de_dentro_uma_vez_e_segue(app, dispositivo, esperar_fim):
    assert salvar(app, "B", [texto("b1"), texto("b2")]) is None
    assert salvar(app, "A", [texto("a"), fluxo("B"), texto("c")]) is None
    executar(app, dispositivo)
    esperar_fim()
    assert digitado(dispositivo) == "ab1b2c"


def test_o_fluxo_de_dentro_roda_dentro_de_um_laco_e_de_um_ramo(app, dispositivo, esperar_fim):
    dispositivo.abertos = ["notepad.exe"]
    assert salvar(app, "B", [texto("b")]) is None
    assert salvar(app, "A", [repetir(fluxo("B")), decisao([fluxo("B"), texto("!")], [texto("S")])]) is None
    executar(app, dispositivo)
    esperar_fim()
    assert digitado(dispositivo) == "bbb!"


def test_o_fluxo_de_dentro_pode_ter_outro_dentro(app, dispositivo, esperar_fim):
    assert salvar(app, "C", [texto("c")]) is None
    assert salvar(app, "B", [texto("b"), fluxo("C")]) is None
    assert salvar(app, "A", [fluxo("B"), texto("a")]) is None
    executar(app, dispositivo)
    esperar_fim()
    assert digitado(dispositivo) == "bca"


# ---- as variáveis ----


def test_o_fluxo_de_dentro_comeca_do_valor_inicial_a_cada_vez_que_roda(app, dispositivo, esperar_fim):
    assert salvar(app, "B", [texto("{n}"), proximo()], variaveis=[progressiva(inicial=7)]) is None
    assert salvar(app, "A", [repetir(fluxo("B"))]) is None
    executar(app, dispositivo)
    esperar_fim()
    assert digitado(dispositivo) == "77"


def test_as_variaveis_de_fora_nao_mudam_nem_aparecem_la_dentro(app, dispositivo, esperar_fim):
    assert salvar(app, "B", [proximo(), texto("{n}")], variaveis=[progressiva(inicial=7)]) is None
    assert salvar(app, "A", [texto("{n}"), fluxo("B"), texto("{n}")], variaveis=[progressiva(inicial=1)]) is None
    executar(app, dispositivo)
    esperar_fim()
    assert digitado(dispositivo) == "181"


# ---- interromper e avançar ----


def test_interromper_para_tudo_e_solta_as_teclas_presas(app, criar, dispositivo, esperar_fim):
    criar("g", duracao=60, etapas=[{"tempo": 0.1} | TECLA_A])
    dispositivo.travar_a_partir_de = INICIO + 30
    assert salvar(app, "B", [{"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": 1}]) is None
    assert salvar(app, "A", [fluxo("B"), texto("x")]) is None
    executar(app, dispositivo)
    ate(lambda: len(dispositivo.enviadas) == 1)
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert teclas_e_botoes(dispositivo) == [(A, True), (A, False)]
    assert app.historico()[0]["resultado"] == "interrompida"


def test_avancar_encerra_a_gravacao_de_dentro_e_segue(app, criar, dispositivo, esperar_fim):
    criar("g", duracao=60, etapas=[{"tempo": 1, "tipo": "rolagem", "dx": 0, "dy": -1, "x": 1, "y": 2}])
    dispositivo.travar_a_partir_de = INICIO + 0.5
    assert salvar(app, "B", [{"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": None}]) is None
    assert salvar(app, "A", [fluxo("B"), texto("x")]) is None
    executar(app, dispositivo)
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")
    esperar_fim()
    assert digitado(dispositivo) == "x" and app.historico()[0]["resultado"] == "terminou"


# ---- erros ----


def motivo_do_erro(app):
    [execucao] = app.historico()
    assert execucao["resultado"] == "erro"
    return execucao["motivo"]


def test_o_fluxo_de_dentro_apagado_para_a_execucao_dizendo_qual(app, dispositivo, esperar_fim, tmp_path):
    assert salvar(app, "B", [texto("b")]) is None
    assert salvar(app, "A", [texto("a"), fluxo("B")]) is None
    (tmp_path / "fluxos" / "B.json").unlink()
    executar(app, dispositivo)
    esperar_fim()
    assert "B" in motivo_do_erro(app) and digitado(dispositivo) == "a"


def test_um_ciclo_vindo_de_arquivos_editados_fora_para_com_o_motivo(app, dispositivo, esperar_fim, tmp_path):
    arquivo(tmp_path, "A", [{"tipo": "texto", "texto": "a"}, fluxo("B")])
    arquivo(tmp_path, "B", [{"tipo": "texto", "texto": "b"}, fluxo("A")])
    executar(app, dispositivo)
    esperar_fim()
    assert "A › B › A" in motivo_do_erro(app) and digitado(dispositivo) == "ab"


def test_um_erro_dentro_do_fluxo_de_dentro_diz_o_fluxo(app, dispositivo, esperar_fim):
    dispositivo.falhar_ao_listar = True
    assert salvar(app, "B", [decisao([texto("E")], [texto("S")])]) is None
    assert salvar(app, "A", [fluxo("B")]) is None
    executar(app, dispositivo)
    esperar_fim()
    assert 'fluxo "B"' in motivo_do_erro(app)


# ---- o histórico ----


def test_o_historico_mostra_a_linha_do_fluxo_e_as_de_dentro_recuadas(app, dispositivo, esperar_fim):
    dispositivo.abertos = ["notepad.exe"]
    assert salvar(app, "B", [decisao([texto("E")])]) is None
    assert salvar(app, "A", [decisao([fluxo("B")]), decisao()]) is None
    executar(app, dispositivo)
    esperar_fim()
    externa, fluxo_, interna, ultima = app.linhas_da_execucao(app.historico()[0]["id"])
    assert fluxo_["texto"] == "Fluxo B" and interna["texto"].startswith("Decisão")
    assert [l.get("recuo", 0) for l in (externa, fluxo_, interna, ultima)] == [0, 0, 1, 0]


# ---- ponto de parada ----


def test_fluxo_com_bloco_fluxo_nao_tem_ponto_de_parada(app, dispositivo, esperar_fim, tmp_path, notificacoes):
    assert salvar(app, "B", [texto("b")]) is None
    assert salvar(app, "A", [texto("a"), fluxo("B")]) is None
    (tmp_path / "pontos_de_parada").mkdir()
    (tmp_path / "pontos_de_parada" / "A.json").write_text(json.dumps({"bloco": 1, "repeticao": 0}), encoding="utf-8")
    executar(app, dispositivo)
    itens = esperar_fim()
    assert all(i[0] != "ponto" for i in itens) and digitado(dispositivo) == "ab"


# ---- agendamento ----


def test_agendar_olha_os_fluxos_de_dentro_em_qualquer_profundidade(app, criar):
    ate_avancar = [{"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": None}]
    criar("g")
    assert salvar(app, "C", ate_avancar) is None
    assert salvar(app, "B", [fluxo("C")]) is None
    assert salvar(app, "A", [fluxo("B")]) is None
    assert "até avançar" in app.salvar_agendamento(DADOS)


def test_agendar_recusa_repetir_ate_sem_limite_de_um_fluxo_de_dentro(app):
    sem_limite = {"tipo": "repetir_ate", "juncao": "e", "condicoes": [aberto()], "limite": None, "blocos": []}
    assert salvar(app, "B", [sem_limite]) is None
    assert salvar(app, "A", [fluxo("B")]) is None
    assert "Repetir até" in app.salvar_agendamento(DADOS)


def test_agendar_aceita_quando_os_de_dentro_tem_limite(app):
    assert salvar(app, "B", [texto("b")]) is None
    assert salvar(app, "A", [fluxo("B")]) is None
    assert app.salvar_agendamento(DADOS) is None
