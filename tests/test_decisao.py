"""A decisão com "app aberto": o formato salvo, o ramo que a execução segue, a linha no histórico e o "Testar agora"."""

import json
import time

import pytest

from conftest import salvar
from test_executar import INICIO, ate, esperar_fim  # noqa: F401 (fixture)


def texto(t):
    return {"tipo": "texto", "texto": t}


def aberto(app="notepad.exe", negar=False):
    return {"tipo": "app", "app": app, "negar": negar}


def decisao(entao=(), senao=(), condicoes=None, juncao="e"):
    return {"tipo": "decisao", "juncao": juncao, "condicoes": [aberto()] if condicoes is None else condicoes, "entao": list(entao), "senao": list(senao)}


@pytest.fixture
def rodar(app, dispositivo):
    """Salva o fluxo "f" com os blocos, seleciona e aperta o atalho de executar."""

    def rodar(*blocos):
        assert salvar(app, "f", list(blocos)) is None
        app.selecionar_fluxo("f")
        dispositivo.ao_atalho("executar")

    return rodar


def digitado(dispositivo):
    """O texto que o dispositivo recebeu; o Enter é a quebra de linha."""
    bytes_ = b"".join((10 if e["vk"] == 0x0D else e["scan"]).to_bytes(2, "little") for _, e in dispositivo.enviadas if e["pressionar"])
    return bytes_.decode("utf-16-le")


# ---- o ramo que a execução segue ----


def test_segue_pelo_entao_quando_o_app_esta_aberto(rodar, dispositivo, esperar_fim):
    dispositivo.abertos = ["notepad.exe"]
    rodar(decisao([texto("E")], [texto("S")]))
    esperar_fim()
    assert digitado(dispositivo) == "E"


def test_segue_pelo_senao_quando_o_app_nao_esta_aberto(rodar, dispositivo, esperar_fim):
    dispositivo.abertos = ["chrome.exe"]
    rodar(decisao([texto("E")], [texto("S")]))
    esperar_fim()
    assert digitado(dispositivo) == "S"


def test_o_nome_do_executavel_nao_diferencia_maiusculas(rodar, dispositivo, esperar_fim):
    dispositivo.abertos = ["NOTEPAD.EXE"]
    rodar(decisao([texto("E")], [texto("S")], [aberto("Notepad.exe")]))
    esperar_fim()
    assert digitado(dispositivo) == "E"


@pytest.mark.parametrize(
    "juncao, abertos, esperado",
    [
        ("e", ["a.exe", "b.exe"], "E"), ("e", ["a.exe"], "S"), ("e", [], "S"),
        ("ou", ["a.exe", "b.exe"], "E"), ("ou", ["b.exe"], "E"), ("ou", [], "S"),
    ],
)  # fmt: skip
def test_e_exige_todas_e_ou_basta_uma(rodar, dispositivo, esperar_fim, juncao, abertos, esperado):
    dispositivo.abertos = abertos
    rodar(decisao([texto("E")], [texto("S")], [aberto("a.exe"), aberto("b.exe")], juncao))
    esperar_fim()
    assert digitado(dispositivo) == esperado


@pytest.mark.parametrize("abertos, esperado", [(["notepad.exe"], "S"), ([], "E")])
def test_negar_inverte_a_condicao(rodar, dispositivo, esperar_fim, abertos, esperado):
    dispositivo.abertos = abertos
    rodar(decisao([texto("E")], [texto("S")], [aberto(negar=True)]))
    esperar_fim()
    assert digitado(dispositivo) == esperado


def test_cada_condicao_e_negada_sozinha_e_depois_vem_a_juncao(rodar, dispositivo, esperar_fim):
    dispositivo.abertos = ["a.exe"]  # a aberta e b fechada: "a e não b" é verdadeiro
    rodar(decisao([texto("E")], [texto("S")], [aberto("a.exe"), aberto("b.exe", negar=True)]))
    esperar_fim()
    assert digitado(dispositivo) == "E"


def test_o_fluxo_continua_depois_da_decisao_pelo_ramo_que_seguiu(rodar, dispositivo, esperar_fim):
    rodar(texto("1"), decisao([texto("E")], [texto("S")]), texto("2"))
    esperar_fim()
    assert digitado(dispositivo) == "1S2"


def test_um_ramo_vazio_so_segue_adiante(rodar, dispositivo, esperar_fim):
    dispositivo.abertos = ["notepad.exe"]
    rodar(decisao([], [texto("S")]), texto("2"))
    esperar_fim()
    assert digitado(dispositivo) == "2"


def test_decisao_dentro_de_um_ramo(rodar, dispositivo, esperar_fim):
    dispositivo.abertos = ["a.exe"]
    rodar(decisao([decisao([texto("1")], [texto("2")], [aberto("b.exe")])], [texto("3")], [aberto("a.exe")]))
    esperar_fim()
    assert digitado(dispositivo) == "2"


def test_um_bloco_de_gravacao_roda_dentro_do_ramo(app, criar, rodar, dispositivo, esperar_fim):
    criar("g", duracao=1, etapas=[{"tempo": 0.5, "tipo": "rolagem", "dx": 0, "dy": -1, "x": 1, "y": 2}])
    dispositivo.abertos = ["notepad.exe"]
    rodar(decisao([{"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": 1}]))
    esperar_fim()
    assert [e["tipo"] for _, e in dispositivo.enviadas] == ["rolagem"]


def test_parar_dentro_de_um_ramo_nao_executa_o_resto(rodar, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 1
    dispositivo.abertos = ["notepad.exe"]
    rodar(decisao([{"tipo": "esperar", "segundos": 5}, texto("E")]), texto("2"))
    time.sleep(0.05)
    dispositivo.ao_atalho("executar")
    assert esperar_fim()[-1] == ["fim", {}]
    assert dispositivo.enviadas == []


def test_o_app_que_nao_da_para_listar_para_a_execucao_com_erro(rodar, dispositivo, esperar_fim, app):
    dispositivo.falhar_ao_listar = True
    rodar(decisao([texto("E")], [texto("S")]), texto("2"))
    assert esperar_fim()[-1][1]["aviso"].startswith("A execução parou por um erro")
    assert dispositivo.enviadas == [] and app.historico()[0]["resultado"] == "erro"


# ---- o histórico ----


def linhas(app):
    execucao = app.historico()[0]
    return app.linhas_da_execucao(execucao["id"])


def test_o_historico_ganha_uma_linha_por_decisao_com_o_resultado_e_o_ramo(rodar, app, dispositivo, esperar_fim):
    dispositivo.abertos = ["notepad.exe"]
    rodar(decisao([texto("E")], [], [aberto("notepad.exe")]), decisao([], [texto("S")], [aberto("chrome.exe")]))
    esperar_fim()
    primeira, segunda = linhas(app)
    assert (primeira["resultado"], primeira["ramo"]) == (True, "entao") and "notepad.exe" in primeira["texto"] and "ENTÃO" in primeira["texto"]
    assert (segunda["resultado"], segunda["ramo"]) == (False, "senao") and "chrome.exe" in segunda["texto"] and "SENÃO" in segunda["texto"]


def test_a_linha_diz_a_juncao_e_a_negacao(rodar, app, esperar_fim):
    rodar(decisao([], [], [aberto("a.exe"), aberto("b.exe", negar=True)], "ou"))
    esperar_fim()
    [linha] = linhas(app)
    assert "a.exe aberto ou b.exe não aberto" in linha["texto"]


def test_execucao_sem_decisao_nao_tem_linhas(rodar, app, esperar_fim):
    rodar(texto("a"))
    esperar_fim()
    assert linhas(app) == []


def test_linhas_de_uma_execucao_que_nao_existe(app):
    assert app.linhas_da_execucao("nao-existe") == [] and app.linhas_da_execucao(5) == []


# ---- salvar ----


def test_salvar_guarda_a_decisao_como_veio_e_o_editor_a_recebe_de_volta(app, tmp_path):
    blocos = [decisao([texto("a"), decisao([], [texto("b")], [aberto("x.exe", True)], "ou")], [texto("c")], [aberto(), aberto("y.exe")], "e")]
    assert salvar(app, "f", blocos) is None
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["blocos"] == blocos
    app.abrir_editor("f")
    assert app.dados_do_editor()["blocos"] == blocos


def test_salvar_recusa_decisao_sem_condicao_e_aponta_o_bloco(app):
    recusa = salvar(app, "f", [texto("a"), decisao(condicoes=[])])
    assert recusa["caminho"] == [1] and "condição" in recusa["motivo"]
    assert app.listar_fluxos()["fluxos"] == []


def test_salvar_recusa_condicao_sem_app_e_aponta_a_decisao_dentro_do_ramo(app):
    recusa = salvar(app, "f", [decisao([texto("a"), decisao(condicoes=[aberto(None)])])])
    assert recusa["caminho"] == [0, "entao", 1] and "app" in recusa["motivo"]


def test_salvar_recusa_acao_incompleta_dentro_de_um_ramo(app):
    recusa = salvar(app, "f", [decisao([], [texto("a"), texto("")])])
    assert recusa["caminho"] == [0, "senao", 1]


def test_salvar_recusa_gravacao_que_nao_existe_dentro_de_um_ramo(app):
    recusa = app.salvar_fluxo("f", [decisao([{"tipo": "gravacao", "nome": "sumiu", "velocidade": 1, "ciclos": 1}])])
    assert recusa["caminho"] == [0, "entao", 0] and "sumiu" in recusa["motivo"]


@pytest.mark.parametrize(
    "bloco",
    [
        decisao(juncao="xor"), decisao(condicoes=None) | {"condicoes": "app"}, decisao(condicoes=[{"tipo": "cor"}]), decisao(condicoes=[aberto("a") | {"negar": 1}]),
        decisao() | {"entao": None}, decisao() | {"extra": 1}, {"tipo": "decisao"},
    ],
)  # fmt: skip
def test_salvar_recusa_decisao_fora_do_formato(app, bloco):
    assert salvar(app, "f", [bloco])
    assert app.listar_fluxos()["fluxos"] == []


def test_salvar_arredonda_a_velocidade_das_gravacoes_dentro_dos_ramos(app, tmp_path):
    bloco = {"tipo": "gravacao", "nome": "g", "velocidade": 1.2000000001, "ciclos": 1}
    assert salvar(app, "f", [decisao([bloco])]) is None
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["blocos"][0]["entao"][0]["velocidade"] == 1.2


def test_fluxo_salvo_com_decisao_invalida_vira_danificado(app, tmp_path):
    (tmp_path / "fluxos").mkdir()
    (tmp_path / "fluxos" / "f.json").write_text(json.dumps({"versao": 2, "repeticao": 1, "blocos": [decisao(juncao="xor")]}), encoding="utf-8")
    assert app.listar_fluxos()["danificados"] == ["f"]


# ---- renomear e excluir gravações dentro de um ramo ----


def test_renomear_e_excluir_uma_gravacao_percorrem_os_ramos(app, tmp_path):
    g = lambda nome: {"tipo": "gravacao", "nome": nome, "velocidade": 1, "ciclos": 1}  # noqa: E731
    assert salvar(app, "f", [decisao([g("a"), g("b")], [decisao([g("a")], [g("c")])])]) is None
    assert app.renomear("a", "novo") is None
    ler = lambda: json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["blocos"][0]  # noqa: E731
    assert [b["nome"] for b in ler()["entao"]] == ["novo", "b"]
    assert [b["nome"] for b in ler()["senao"][0]["entao"]] == ["novo"]
    assert app.excluir("novo") is None
    assert [b["nome"] for b in ler()["entao"]] == ["b"] and ler()["senao"][0]["entao"] == [] and [b["nome"] for b in ler()["senao"][0]["senao"]] == ["c"]
    assert [g["nome"] for g in app.listar_fluxos()["fluxos"][0]["gravacoes"]] == ["b", "c"]


# ---- ponto de parada ----


def test_fluxo_com_decisao_nao_grava_ponto_de_parada(rodar, dispositivo, tmp_path, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 1
    dispositivo.abertos = ["notepad.exe"]
    rodar(texto("1"), decisao([{"tipo": "esperar", "segundos": 5}]), texto("2"))
    ate(lambda: dispositivo.enviadas)  # o texto do primeiro bloco já saiu: a espera do ramo é a que trava
    time.sleep(0.05)
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert not (tmp_path / "pontos_de_parada").exists() or not list((tmp_path / "pontos_de_parada").iterdir())


def test_fluxo_com_decisao_ignora_um_ponto_antigo_e_comeca_do_comeco(rodar, dispositivo, tmp_path, notificadas, esperar_fim):
    (tmp_path / "pontos_de_parada").mkdir()
    (tmp_path / "pontos_de_parada" / "f.json").write_text(json.dumps({"bloco": 1, "repeticao": 0}), encoding="utf-8")
    rodar(texto("1"), decisao([texto("E")], [texto("S")]))
    eventos = [e for e, _ in esperar_fim()]
    assert "ponto" not in eventos and digitado(dispositivo) == "1S"


# ---- Testar agora ----


def test_testar_agora_esconde_o_editor_avalia_e_mostra_de_novo(app, dispositivo, editor):
    dispositivo.abertos = ["notepad.exe"]
    assert app.abrir_editor() is None
    assert app.testar_condicao(aberto()) == {"resultado": True}
    assert app.testar_condicao(aberto("outro.exe")) == {"resultado": False}
    assert editor.pedidos == ["abrir", "esconder", "mostrar", "esconder", "mostrar"]


def test_testar_agora_vale_a_condicao_como_esta_com_a_negacao(app, dispositivo):
    dispositivo.abertos = ["notepad.exe"]
    assert app.testar_condicao(aberto(negar=True)) == {"resultado": False}


def test_testar_agora_nao_envia_nada_ao_dispositivo(app, dispositivo):
    app.testar_condicao(aberto())
    assert dispositivo.enviadas == []


@pytest.mark.parametrize("condicao", [aberto(None), aberto(""), {"tipo": "cor"}, None, {"tipo": "app"}])
def test_testar_agora_recusa_condicao_incompleta_sem_esconder_o_editor(app, editor, condicao):
    app.abrir_editor()
    assert app.testar_condicao(condicao)["motivo"]
    assert editor.pedidos == ["abrir"]


def test_testar_agora_mostra_o_editor_mesmo_se_a_avaliacao_falha(app, dispositivo, editor):
    dispositivo.falhar_ao_listar = True
    app.abrir_editor()
    assert "motivo" in app.testar_condicao(aberto())
    assert editor.pedidos == ["abrir", "esconder", "mostrar"]


def test_nao_testa_durante_uma_execucao(rodar, app, dispositivo):
    dispositivo.travar_a_partir_de = INICIO + 1
    rodar({"tipo": "esperar", "segundos": 5})
    time.sleep(0.05)
    assert "durante" in app.testar_condicao(aberto())["motivo"]
    dispositivo.ao_atalho("executar")


# ---- os apps abertos ----


def test_executaveis_abertos_sem_repeticao_e_em_ordem_alfabetica(app, dispositivo):
    dispositivo.abertos = ["notepad.exe", "Chrome.exe", "notepad.exe", "calc.exe"]
    assert app.executaveis_abertos() == ["calc.exe", "Chrome.exe", "notepad.exe"]


def test_executaveis_abertos_devolve_vazio_se_o_windows_falha(app, dispositivo):
    dispositivo.falhar_ao_listar = True
    assert app.executaveis_abertos() == []
