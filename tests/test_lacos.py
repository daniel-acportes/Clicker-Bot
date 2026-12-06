"""Os laços "Repetir N vezes" e "Repetir até": o formato salvo, a execução, o limite, o avançar, o histórico e o agendamento."""

import json
import time

import pytest

from conftest import salvar
from test_decisao import aberto, decisao, digitado, linhas, rodar, texto  # noqa: F401 (fixture)
from test_executar import INICIO, ate, esperar_fim  # noqa: F401 (fixture)


def repetir(*blocos, vezes=2):
    return {"tipo": "repetir", "vezes": vezes, "blocos": list(blocos)}


def ate_(*blocos, condicoes=None, limite=None, juncao="e"):
    return {"tipo": "repetir_ate", "juncao": juncao, "condicoes": [aberto()] if condicoes is None else condicoes, "limite": limite, "blocos": list(blocos)}


# ---- Repetir N vezes ----


def test_repetir_roda_os_blocos_de_dentro_n_vezes(rodar, dispositivo, esperar_fim):
    rodar(texto("a"), repetir(texto("b"), texto("c"), vezes=3), texto("d"))
    esperar_fim()
    assert digitado(dispositivo) == "abcbcbcd"


def test_laco_dentro_de_laco_e_dentro_de_decisao(rodar, dispositivo, esperar_fim):
    dispositivo.abertos = ["notepad.exe"]
    rodar(decisao([repetir(repetir(texto("x"), vezes=2), texto("y"), vezes=2)], [texto("S")]))
    esperar_fim()
    assert digitado(dispositivo) == "xxyxxy"


def test_decisao_dentro_do_laco_e_avaliada_a_cada_volta(rodar, dispositivo, esperar_fim, app):
    dispositivo.abertos = ["notepad.exe"]
    rodar(repetir(decisao([texto("E")], [texto("S")]), vezes=3))
    esperar_fim()
    assert digitado(dispositivo) == "EEE" and len(linhas(app)) == 3


def test_parar_dentro_do_laco_interrompe_tudo(rodar, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 1
    rodar(repetir({"tipo": "esperar", "segundos": 5}, texto("x"), vezes=50), texto("fim"))
    time.sleep(0.05)
    dispositivo.ao_atalho("executar")
    assert esperar_fim()[-1] == ["fim", {}]
    assert dispositivo.enviadas == []


def test_um_bloco_de_gravacao_roda_em_cada_volta(app, criar, rodar, dispositivo, esperar_fim):
    criar("g", duracao=1, etapas=[{"tempo": 0.5, "tipo": "rolagem", "dx": 0, "dy": -1, "x": 1, "y": 2}])
    rodar(repetir({"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": 1}, vezes=3))
    esperar_fim()
    assert [e["tipo"] for _, e in dispositivo.enviadas] == ["rolagem"] * 3


# ---- Repetir até ----


def test_repetir_ate_com_a_condicao_ja_verdadeira_nao_roda_o_corpo(rodar, dispositivo, esperar_fim):
    dispositivo.abertos = ["notepad.exe"]
    rodar(ate_(texto("x")), texto("depois"))
    esperar_fim()
    assert digitado(dispositivo) == "depois"


def test_repetir_ate_testa_antes_de_cada_volta_e_sai_quando_da_verdadeiro(rodar, dispositivo, esperar_fim, monkeypatch):
    testes = []

    def abertos():
        testes.append(1)
        return ["notepad.exe"] if len(testes) > 3 else []  # falso nos três primeiros testes

    monkeypatch.setattr(dispositivo, "executaveis_abertos", abertos)
    rodar(ate_(texto("x")), texto("."))
    esperar_fim()
    assert digitado(dispositivo) == "xxx." and len(testes) == 4


def test_repetir_ate_com_corpo_vazio_testa_no_maximo_duas_vezes_por_segundo(rodar, dispositivo, esperar_fim, app, monkeypatch):
    instantes = []

    def abertos():
        instantes.append(dispositivo.agora())
        return []

    monkeypatch.setattr(dispositivo, "executaveis_abertos", abertos)
    rodar(ate_(limite={"segundos": 3}))
    assert esperar_fim()[-1][1]["aviso"].startswith("A execução parou por um erro")
    assert all(b - a >= 0.5 for a, b in zip(instantes, instantes[1:])) and len(instantes) == 7
    assert dispositivo.agora() == INICIO + 3


def test_limite_de_voltas_para_com_erro_e_anota_o_motivo(rodar, dispositivo, esperar_fim, app):
    rodar(ate_(texto("x"), limite={"voltas": 2}), texto("depois"))
    assert "limite de 2 volta" in esperar_fim()[-1][1]["aviso"]
    assert digitado(dispositivo) == "xx"
    execucao = app.historico()[0]
    assert execucao["resultado"] == "erro" and "limite de 2 volta" in execucao["motivo"]
    [linha] = linhas(app)
    assert "limite" in linha["texto"] and "notepad.exe" in linha["texto"]


def test_a_saida_do_repetir_ate_vai_para_o_historico(rodar, dispositivo, esperar_fim, app, monkeypatch):
    chamadas = []
    monkeypatch.setattr(dispositivo, "executaveis_abertos", lambda: chamadas.append(1) or (["notepad.exe"] if len(chamadas) > 1 else []))
    rodar(ate_(texto("x"), limite={"voltas": 5}))
    esperar_fim()
    [linha] = linhas(app)
    assert "saiu" in linha["texto"] and "1 volta" in linha["texto"] and app.historico()[0]["resultado"] == "terminou"


def test_avancar_encerra_o_repetir_ate_vazio_e_segue(rodar, dispositivo, esperar_fim, app):
    dispositivo.travar_a_partir_de = INICIO + 0.4
    rodar(ate_(), texto("depois"))
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")
    esperar_fim()
    assert digitado(dispositivo) == "depois" and "avançar" in linhas(app)[0]["texto"]


def test_avancar_no_meio_do_corpo_encerra_o_repetir_ate(rodar, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 0.5
    rodar(ate_({"tipo": "esperar", "segundos": 5}, texto("x")), texto("depois"))
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")
    esperar_fim()
    assert digitado(dispositivo) == "depois"


def test_parar_no_repetir_ate_vazio_interrompe(rodar, dispositivo, esperar_fim, app):
    dispositivo.travar_a_partir_de = INICIO + 0.4
    rodar(ate_(), texto("depois"))
    time.sleep(0.05)
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert dispositivo.enviadas == [] and app.historico()[0]["resultado"] == "interrompida"


# ---- salvar ----


def test_salvar_guarda_os_lacos_como_vieram(app, tmp_path):
    blocos = [repetir(texto("a"), ate_(texto("b"), limite={"voltas": 3}, juncao="ou", condicoes=[aberto("x.exe", True)]), vezes=999), ate_(decisao(), limite={"segundos": 60})]
    assert salvar(app, "f", blocos) is None
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["blocos"] == blocos
    app.abrir_editor("f")
    assert app.dados_do_editor()["blocos"] == blocos


def test_salvar_aceita_repetir_ate_vazio_que_e_o_jeito_de_esperar_algo_aparecer(app):
    assert salvar(app, "f", [ate_(limite={"segundos": 5})]) is None


def test_salvar_recusa_repetir_vazio_e_aponta_o_laco(app):
    recusa = salvar(app, "f", [texto("a"), decisao([repetir()])])
    assert recusa["caminho"] == [1, "entao", 0] and "dentro" in recusa["motivo"]
    assert app.listar_fluxos()["fluxos"] == []


def test_salvar_recusa_repetir_ate_sem_condicao(app):
    recusa = salvar(app, "f", [repetir(ate_(texto("a"), condicoes=[]))])
    assert recusa["caminho"] == [0, "blocos", 0] and "condição" in recusa["motivo"]


def test_salvar_aponta_o_bloco_ruim_dentro_do_laco(app):
    assert salvar(app, "f", [repetir(texto("a"), texto(""))])["caminho"] == [0, "blocos", 1]


@pytest.mark.parametrize(
    "bloco",
    [
        repetir(texto("a"), vezes=0), repetir(texto("a"), vezes=1000), repetir(texto("a"), vezes=True), repetir(texto("a"), vezes="2"), repetir(texto("a")) | {"extra": 1},
        repetir(texto("a")) | {"blocos": None}, {"tipo": "repetir"}, ate_(texto("a"), limite={"voltas": 0}), ate_(texto("a"), limite={"segundos": 90000}),
        ate_(texto("a"), limite={"voltas": 1, "segundos": 1}), ate_(texto("a"), limite=5), ate_(texto("a"), juncao="xor"), ate_(texto("a")) | {"blocos": "a"},
        {k: v for k, v in ate_(texto("a")).items() if k != "limite"},
    ],
)  # fmt: skip
def test_salvar_recusa_laco_fora_do_formato(app, bloco):
    assert salvar(app, "f", [bloco])
    assert app.listar_fluxos()["fluxos"] == []


def test_fluxo_salvo_com_laco_invalido_vira_danificado(app, tmp_path):
    (tmp_path / "fluxos").mkdir()
    (tmp_path / "fluxos" / "f.json").write_text(json.dumps({"versao": 2, "repeticao": 1, "blocos": [repetir(texto("a"), vezes=0)]}), encoding="utf-8")
    assert app.listar_fluxos()["danificados"] == ["f"]


def test_renomear_e_excluir_uma_gravacao_percorrem_o_corpo_dos_lacos(app, tmp_path):
    g = lambda nome: {"tipo": "gravacao", "nome": nome, "velocidade": 1, "ciclos": 1}  # noqa: E731
    assert salvar(app, "f", [repetir(g("a"), ate_(g("a"), g("b"), limite={"voltas": 2}))]) is None
    assert app.renomear("a", "novo") is None
    ler = lambda: json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["blocos"][0]["blocos"]  # noqa: E731
    assert ler()[0]["nome"] == "novo" and [b["nome"] for b in ler()[1]["blocos"]] == ["novo", "b"]
    assert app.excluir("novo") is None
    assert [b["tipo"] for b in ler()] == ["repetir_ate"] and [b["nome"] for b in ler()[0]["blocos"]] == ["b"]


# ---- ponto de parada ----


def test_fluxo_com_laco_nao_grava_ponto_de_parada(rodar, dispositivo, tmp_path, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 1
    rodar(texto("1"), repetir({"tipo": "esperar", "segundos": 5}), texto("2"))
    ate(lambda: dispositivo.enviadas)
    time.sleep(0.05)
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert not (tmp_path / "pontos_de_parada").exists() or not list((tmp_path / "pontos_de_parada").iterdir())


# ---- agendamento ----


def test_agendamento_recusa_repetir_ate_sem_limite_com_o_motivo_e_aceita_com_limite(app, tmp_path):
    base = {"hora": "08:00", "dias": [4], "data": None, "tipo": "fluxo", "nome": "f", "repeticoes": 1, "antecedencia": 0}
    assert salvar(app, "f", [ate_(texto("a"), limite=None)]) is None
    assert "Repetir até" in app.salvar_agendamento(base) and "limite" in app.salvar_agendamento(base)
    assert salvar(app, "f", [repetir(ate_(texto("a"), limite={"segundos": 30}))], original="f") is None
    assert app.salvar_agendamento(base) is None


def test_avancar_encerra_so_o_repetir_ate_de_dentro_e_o_de_fora_segue(rodar, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 0.4
    rodar(ate_(ate_(), texto("x"), limite={"voltas": 1}), texto("depois"))
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")
    assert "limite de 1 volta" in esperar_fim()[-1][1]["aviso"]  # o de fora segue: roda o corpo uma vez e, sem a condição, chega ao limite
    assert digitado(dispositivo) == "x"


def test_o_historico_guarda_so_as_ultimas_linhas_de_uma_execucao_longa(rodar, app, esperar_fim):
    rodar(repetir(repetir(decisao([], [], [aberto("a.exe")]), vezes=999), vezes=3))  # 2997 decisões
    esperar_fim()
    guardadas = linhas(app)
    assert len(guardadas) == 1000 and guardadas[-1]["tempo"] >= guardadas[0]["tempo"]
