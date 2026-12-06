"""Ponto de parada: um fluxo interrompido lembra a gravação e a repetição em que parou e oferece continuar dali."""

import json

import pytest

from conftest import ETAPAS, salvar
from test_agendamentos import SEXTA, em
from test_executar import INICIO, ate, esperar_fim  # noqa: F401 (fixture)

N = len(ETAPAS)
DADOS = {"hora": "08:00", "dias": [4], "data": None, "tipo": "fluxo", "nome": "f", "repeticoes": 1, "antecedencia": 0}


def item(nome):
    return {"nome": nome, "velocidade": 1, "ciclos": 1}


@pytest.fixture
def ponto(tmp_path):
    arquivo = tmp_path / "pontos_de_parada" / "f.json"

    class Ponto:
        def existe(self):
            return arquivo.exists()

        def lido(self):
            return json.loads(arquivo.read_text(encoding="utf-8"))

        def escrever(self, texto):
            arquivo.parent.mkdir(exist_ok=True)
            arquivo.write_text(texto if isinstance(texto, str) else json.dumps(texto), encoding="utf-8")

    return Ponto()


@pytest.fixture
def fluxo(app, criar, criar_fluxo):
    """Fluxo "f" selecionado com as gravações a, b e c (4 s cada, um ciclo)."""

    def fluxo(**campos):
        for nome in "abc":
            criar(nome, duracao=4)
        criar_fluxo("f", gravacoes=("a", "b", "c"), **campos)
        app.selecionar_fluxo("f")

    return fluxo


def parar_em(dispositivo, instante, envios):
    """Trava a execução em `instante` e espera os envios. Cada teste trava logo depois do primeiro envio de uma gravação, que
    só vem depois de o ponto dela ser escrito: ler o arquivo não corre com a escrita (no Windows, ler durante a troca a recusa)."""
    dispositivo.travar_a_partir_de = INICIO + instante
    dispositivo.ao_atalho("executar")
    ate(lambda: len(dispositivo.enviadas) == envios)


def interromper(dispositivo, esperar_fim):
    dispositivo.ao_atalho("executar")
    esperar_fim()


def resultados(app):
    return [i["resultado"] for i in app.historico()]


# ---- escrever e manter ----


def test_ao_comecar_cada_gravacao_o_ponto_e_escrito_e_interromper_pelo_atalho_o_mantem(app, fluxo, dispositivo, ponto, esperar_fim):
    fluxo()
    parar_em(dispositivo, 8.6, 2 * N + 1)  # a e b inteiras e o primeiro envio da c: o ponto já está escrito
    assert ponto.lido() == {"bloco": 2, "repeticao": 0}
    interromper(dispositivo, esperar_fim)
    assert ponto.lido() == {"bloco": 2, "repeticao": 0}
    assert resultados(app) == ["interrompida"]


def test_guarda_a_repeticao_em_que_parou(app, fluxo, dispositivo, ponto, esperar_fim):
    fluxo(repeticao=3)
    parar_em(dispositivo, 16.6, 4 * N + 1)  # a, b, c, a de novo e o primeiro envio da b da 2ª repetição
    interromper(dispositivo, esperar_fim)
    assert ponto.lido() == {"bloco": 1, "repeticao": 1}


def test_erro_na_execucao_mantem_o_ponto(app, fluxo, dispositivo, ponto, esperar_fim):
    fluxo()
    dispositivo.falhar_no_envio = 2 * N  # o primeiro envio da c
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert resultados(app) == ["erro"]
    assert ponto.lido() == {"bloco": 2, "repeticao": 0}


def test_fechar_o_app_no_meio_mantem_o_ponto(app, fluxo, dispositivo, ponto):
    fluxo()
    parar_em(dispositivo, 4.6, N + 1)
    assert app.fechar() is True
    assert ponto.lido() == {"bloco": 1, "repeticao": 0}


def test_fim_normal_apaga_o_ponto(app, fluxo, dispositivo, ponto, esperar_fim):
    fluxo()
    ponto.escrever({"bloco": 1, "repeticao": 0})
    app.executar(False)
    esperar_fim()
    assert resultados(app) == ["terminou"]
    assert not ponto.existe()


def test_fim_pelo_tempo_de_execucao_apaga_o_ponto(app, fluxo, dispositivo, ponto, esperar_fim):
    fluxo(repeticao=None, tempo=10)
    app.executar()
    esperar_fim()
    assert resultados(app) == ["terminou"]
    assert not ponto.existe()


def test_gravacao_avulsa_nao_tem_ponto_de_parada(app, criar, dispositivo, tmp_path, esperar_fim):
    criar("g", duracao=4)
    app.selecionar("g")
    dispositivo.travar_a_partir_de = INICIO + 4.5
    dispositivo.ao_atalho("executar")
    ate(lambda: len(dispositivo.enviadas) == N)
    interromper(dispositivo, esperar_fim)
    assert not (tmp_path / "pontos_de_parada").exists() or not list((tmp_path / "pontos_de_parada").iterdir())
    dispositivo.travar_a_partir_de = None
    criar("h", duracao=4, ajustes={"velocidade": 1, "ciclos": 1})
    app.selecionar("h")
    app.executar()
    esperar_fim()
    assert not (tmp_path / "pontos_de_parada").exists() or not list((tmp_path / "pontos_de_parada").iterdir())


# ---- escolher ao executar à mão ----


def test_executar_com_ponto_pergunta_e_nao_comeca(app, fluxo, dispositivo, ponto, notificadas):
    fluxo()
    ponto.escrever({"bloco": 1, "repeticao": 0})
    notificadas()
    dispositivo.ao_atalho("executar")  # o atalho leva ao mesmo popup que o botão
    assert notificadas() == [["ponto", {"nome": "f", "gravacao": 2, "total": 3}]]
    assert dispositivo.enviadas == []
    assert app.historico() == []
    assert ponto.lido() == {"bloco": 1, "repeticao": 0}


def test_continuar_recomeca_no_inicio_da_gravacao_interrompida(app, fluxo, dispositivo, ponto, esperar_fim):
    fluxo()
    ponto.escrever({"bloco": 1, "repeticao": 0})
    app.executar(True)
    esperar_fim()
    assert len(dispositivo.enviadas) == 2 * N  # b e c; a não repete
    assert [i for i, _ in dispositivo.enviadas[:N]] == pytest.approx([INICIO + e["tempo"] for e in ETAPAS])
    assert not ponto.existe()  # terminou


def test_continuar_volta_a_repeticao_guardada(app, fluxo, dispositivo, ponto, esperar_fim):
    fluxo(repeticao=3)
    ponto.escrever({"bloco": 2, "repeticao": 1})
    app.executar(True)
    esperar_fim()
    assert len(dispositivo.enviadas) == (1 + 3) * N  # c da repetição 2, depois a, b e c da 3


def test_do_comeco_descarta_o_ponto_antigo(app, fluxo, dispositivo, ponto, esperar_fim):
    fluxo()
    ponto.escrever({"bloco": 2, "repeticao": 0})
    dispositivo.travar_a_partir_de = INICIO + 0.55  # trava depois do primeiro envio
    app.executar(False)
    ate(lambda: len(dispositivo.enviadas) == 1)
    assert ponto.lido() == {"bloco": 0, "repeticao": 0}  # a nova execução recomeçou da a
    interromper(dispositivo, esperar_fim)


def test_do_comeco_executa_todas_as_gravacoes(app, fluxo, dispositivo, ponto, esperar_fim):
    fluxo()
    ponto.escrever({"bloco": 2, "repeticao": 0})
    app.executar(False)
    esperar_fim()
    assert len(dispositivo.enviadas) == 3 * N


def test_sem_ponto_executa_direto(app, fluxo, dispositivo, notificadas, esperar_fim):
    fluxo()
    app.executar()
    assert esperar_fim() == [["inicio", None], ["fim", {}]]


def test_continuar_sem_ponto_executa_do_comeco(app, fluxo, dispositivo, esperar_fim):
    fluxo()
    app.executar(True)
    esperar_fim()
    assert len(dispositivo.enviadas) == 3 * N


@pytest.mark.parametrize(
    "conteudo",
    ["isto não é json", "[]", '{"bloco": 9, "repeticao": 0}', '{"bloco": 1, "repeticao": 5}',
     '{"bloco": -1, "repeticao": 0}', '{"bloco": "1", "repeticao": 0}', '{"bloco": true, "repeticao": 0}', "{}"],
)
def test_ponto_danificado_ou_fora_do_fluxo_vale_como_ausente(app, fluxo, dispositivo, ponto, esperar_fim, conteudo):
    fluxo()
    ponto.escrever(conteudo)
    app.executar()
    esperar_fim()
    assert resultados(app) == ["terminou"]
    assert len(dispositivo.enviadas) == 3 * N
    assert not ponto.existe()


def test_falha_ao_escrever_o_ponto_nao_derruba_a_execucao(app, fluxo, dispositivo, tmp_path, esperar_fim):
    fluxo()
    (tmp_path / "pontos_de_parada").write_text("um arquivo no lugar da pasta")
    app.executar()
    esperar_fim()
    assert resultados(app) == ["terminou"]
    assert len(dispositivo.enviadas) == 3 * N


# ---- some ----


def test_salvar_o_fluxo_de_novo_apaga_o_ponto(app, fluxo, ponto):
    fluxo()
    ponto.escrever({"bloco": 1, "repeticao": 0})
    assert salvar(app, "f", [item("a"), item("b")], original="f") is None
    assert not ponto.existe()


def test_renomear_o_fluxo_apaga_o_ponto_e_nao_deixa_o_do_nome_novo(app, fluxo, ponto, tmp_path):
    fluxo()
    ponto.escrever({"bloco": 1, "repeticao": 0})
    assert salvar(app, "g", [item("a"), item("b"), item("c")], original="f") is None
    assert list((tmp_path / "pontos_de_parada").iterdir()) == []


def test_excluir_o_fluxo_apaga_o_ponto(app, fluxo, ponto):
    fluxo()
    ponto.escrever({"bloco": 1, "repeticao": 0})
    assert app.excluir_fluxo("f") is None
    assert not ponto.existe()


def test_um_fluxo_novo_com_o_nome_de_um_excluido_nao_herda_o_ponto(app, fluxo, ponto, dispositivo, esperar_fim, notificadas):
    fluxo()
    ponto.escrever({"bloco": 1, "repeticao": 0})
    app.excluir_fluxo("f")
    assert salvar(app, "f", [item("a")]) is None
    notificadas()  # o aviso de que a lista de fluxos mudou não é o que o teste confere
    app.selecionar_fluxo("f")
    app.executar()
    assert esperar_fim() == [["inicio", None], ["fim", {}]]


def test_tirar_uma_gravacao_do_fluxo_pela_exclusao_apaga_o_ponto_e_renomear_a_gravacao_nao(app, fluxo, ponto):
    fluxo()
    ponto.escrever({"bloco": 1, "repeticao": 0})
    assert app.renomear("b", "bb") is None
    assert ponto.existe()
    assert app.excluir("bb") is None
    assert not ponto.existe()


def test_mudar_a_repeticao_no_popup_nao_apaga_o_ponto(app, fluxo, ponto):
    fluxo(repeticao=3)
    ponto.escrever({"bloco": 1, "repeticao": 0})
    assert app.salvar_repeticao(5) is None
    assert ponto.existe()


# ---- agendamento ----


def test_agendamento_executa_do_comeco_sem_popup_e_mantem_o_ponto(app, fluxo, dispositivo, ponto, esperar_fim):
    fluxo()
    ponto.escrever({"bloco": 2, "repeticao": 0})
    assert app.salvar_agendamento(DADOS) is None
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    assert esperar_fim() == [["inicio", None], ["fim", {"agendado": True}]]
    assert len(dispositivo.enviadas) == 3 * N
    assert ponto.lido() == {"bloco": 2, "repeticao": 0}


def test_agendamento_interrompido_nao_cria_ponto(app, fluxo, dispositivo, ponto, esperar_fim):
    fluxo()
    dispositivo.travar_a_partir_de = INICIO + 4.5
    assert app.salvar_agendamento(DADOS) is None
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    ate(lambda: len(dispositivo.enviadas) == N)
    interromper(dispositivo, esperar_fim)
    assert not ponto.existe()
