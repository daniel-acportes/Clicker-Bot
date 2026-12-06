"""A condição de cor: o formato salvo, a tolerância, "onde o cursor estiver", a resolução do ponto marcado e o "Testar agora"."""

import json

import pytest

from conftest import salvar
from test_clique import ATUAL, MENOR, aceita  # noqa: F401 (fixture)
from test_decisao import digitado, linhas, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)


def cor(hex="#336699", x=10, y=20, tolerancia=10, negar=False):
    return {"tipo": "cor", "onde": "ponto", "x": x, "y": y, "cor": hex, "tolerancia": tolerancia, "negar": negar}


def no_cursor(hex="#336699", tolerancia=10, negar=False):
    return {"tipo": "cor", "onde": "cursor", "cor": hex, "tolerancia": tolerancia, "negar": negar}


def decisao(condicao, entao="E", senao="S"):
    return {"tipo": "decisao", "juncao": "e", "condicoes": [condicao], "entao": [texto(entao)], "senao": [texto(senao)]}


@pytest.fixture
def rodar(app, dispositivo):
    def rodar(*blocos, resolucao=ATUAL):
        assert salvar(app, "f", list(blocos), resolucao=resolucao) is None
        app.selecionar_fluxo("f")
        dispositivo.ao_atalho("executar")

    return rodar


# ---- a tolerância ----


@pytest.mark.parametrize("pixel,esperado", [((0x33, 0x66, 0x99), True), ((0x33 + 10, 0x66 - 10, 0x99 + 10), True), ((0x33 + 11, 0x66, 0x99), False), ((0x33, 0x66, 0x99 - 11), False)])
def test_cada_canal_pode_diferir_no_maximo_pela_tolerancia(app, dispositivo, pixel, esperado):
    dispositivo.cores[(10, 20)] = pixel
    assert app.testar_condicao(cor()) == {"resultado": esperado}


def test_tolerancia_zero_exige_a_cor_exata_e_50_aceita_a_diferenca_de_50(app, dispositivo):
    dispositivo.cores[(10, 20)] = (0x34, 0x66, 0x99)
    assert app.testar_condicao(cor(tolerancia=0)) == {"resultado": False}
    dispositivo.cores[(10, 20)] = (0x33 + 50, 0x66, 0x99)
    assert app.testar_condicao(cor(tolerancia=50)) == {"resultado": True}


def test_o_hexadecimal_nao_diferencia_maiusculas(app, dispositivo):
    dispositivo.cores[(10, 20)] = (0xAB, 0xCD, 0xEF)
    assert app.testar_condicao(cor("#abcdef", tolerancia=0)) == {"resultado": True}


def test_a_negacao_inverte_o_resultado(app, dispositivo):
    dispositivo.cores[(10, 20)] = (0x33, 0x66, 0x99)
    assert app.testar_condicao(cor(negar=True)) == {"resultado": False}


# ---- onde o cursor estiver ----


def test_no_cursor_olha_o_pixel_de_onde_o_cursor_esta(app, dispositivo):
    dispositivo.cores[(7, 8)] = (0x33, 0x66, 0x99)
    dispositivo.cursor = (7, 8)
    assert app.testar_condicao(no_cursor()) == {"resultado": True}
    dispositivo.cursor = (9, 9)
    assert app.testar_condicao(no_cursor()) == {"resultado": False}


# ---- testar agora ----


def test_testar_agora_espera_a_janela_do_editor_sumir_antes_de_ler_a_tela(app, dispositivo, editor):
    app.abrir_editor()
    antes = dispositivo.relogio
    app.testar_condicao(cor())
    assert dispositivo.relogio > antes and editor.pedidos == ["abrir", "esconder", "mostrar"]


def test_testar_agora_mostra_o_editor_mesmo_se_a_leitura_falha(app, dispositivo, editor):
    dispositivo.falhar_na_cor = True
    app.abrir_editor()
    assert "motivo" in app.testar_condicao(cor())
    assert editor.pedidos == ["abrir", "esconder", "mostrar"]


# ---- salvar ----


def arquivo(tmp_path):
    return json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))


def test_salva_a_condicao_no_formato_e_o_fluxo_com_ponto_ganha_a_resolucao(app, tmp_path):
    assert salvar(app, "f", [decisao(cor())], resolucao=MENOR) is None
    salvo = arquivo(tmp_path)
    assert salvo["blocos"][0]["condicoes"] == [cor()] and salvo["resolucao"] == MENOR


def test_fluxo_com_cor_so_do_cursor_nao_tem_resolucao(app, tmp_path):
    assert salvar(app, "f", [decisao(no_cursor())]) is None
    assert "resolucao" not in arquivo(tmp_path)


def test_salvar_recusa_ponto_marcado_sem_a_resolucao_do_fluxo(app):
    assert salvar(app, "f", [decisao(cor())]) is not None


@pytest.mark.parametrize(
    "condicao",
    [
        cor(None), cor(""), cor("336699"), cor("#33669"), cor("#3366999"), cor("#gggggg"),
        cor(x=None, y=None), cor(x=1.5), cor(tolerancia=-1), cor(tolerancia=51), cor(tolerancia=2.5), cor(tolerancia=True), cor(tolerancia=None),
        no_cursor(None), no_cursor("azul"), no_cursor(tolerancia=51),
        no_cursor() | {"x": 1, "y": 2}, cor() | {"onde": "tela"},
    ],
)  # fmt: skip
def test_salvar_recusa_a_condicao_incompleta_ou_fora_do_formato(app, condicao):
    recusa = salvar(app, "f", [decisao(condicao)], resolucao=ATUAL)
    assert recusa["caminho"] == [0] and recusa["motivo"]


# ---- executar ----


def test_a_execucao_segue_pelo_ramo_da_cor(rodar, app, dispositivo, esperar_fim):
    dispositivo.cores[(10, 20)] = (0x33, 0x66, 0x99)
    rodar(decisao(cor()), decisao(cor("#ff0000")))
    esperar_fim()
    assert digitado(dispositivo) == "ES"
    primeira, segunda = linhas(app)
    assert "#336699" in primeira["texto"] and (primeira["resultado"], segunda["resultado"]) == (True, False)


def test_a_execucao_no_cursor_le_a_posicao_na_hora_da_decisao(rodar, dispositivo, esperar_fim):
    dispositivo.cores[(3, 4)] = (0x33, 0x66, 0x99)
    dispositivo.cursor = (3, 4)
    rodar(decisao(no_cursor()))
    esperar_fim()
    assert digitado(dispositivo) == "E"


def test_a_execucao_troca_para_a_resolucao_do_ponto_marcado_e_restaura(rodar, aceita, esperar_fim):  # noqa: F811
    rodar(decisao(cor()), resolucao=MENOR)
    itens = esperar_fim()
    assert [t[0] for t in aceita.trocas] == [MENOR, "restaurar"] and aceita.tela == ATUAL
    assert "1600×900" in next(i for i in itens if i[0] == "inicio")[1]["aviso"]


def test_a_falha_ao_ler_a_cor_encerra_a_execucao_com_erro(rodar, app, dispositivo, esperar_fim):
    dispositivo.falhar_na_cor = True
    rodar(decisao(cor()))
    esperar_fim()
    assert app.historico()[0]["resultado"] == "erro" and digitado(dispositivo) == ""


# ---- marcar o ponto da cor ----


@pytest.fixture
def marcando(app, dispositivo):
    app.abrir_editor()
    assert app.iniciar_marcacao(None, True) is None
    return app


def test_a_janela_de_marcar_sabe_que_deve_devolver_a_cor_do_pixel(marcando, app):
    assert app.imagem_para_marcar()["cor"] is True


def test_marcar_sem_pedir_a_cor_nao_a_anuncia(app):
    app.abrir_editor()
    app.iniciar_marcacao()
    assert "cor" not in app.imagem_para_marcar()


def test_o_ponto_marcado_volta_com_a_cor_do_pixel(marcando, app):
    assert app.marcado({"ponto": [5, 6], "cor": "#1A2B3C"}) is None
    assert app.marcacao() == {"ponto": [5, 6], "cor": "#1A2B3C", "resolucao": ATUAL}


@pytest.mark.parametrize("lixo", ["1A2B3C", "#12", None, 5, "#GGGGGG"])
def test_marcar_recusa_cor_fora_do_formato_e_a_janela_segue_aberta(marcando, app, lixo):
    assert app.marcado({"ponto": [5, 6], "cor": lixo})
    assert app.marcacao() is None and app.imagem_para_marcar()
