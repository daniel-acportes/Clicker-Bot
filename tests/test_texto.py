"""A condição de texto (OCR do Windows): tela inteira ou área marcada, "contém" sem diferenciar maiúsculas nem espaços, e o motivo sem o idioma do OCR."""

import json

import pytest

from clicker_bot.dispositivo import SemOcr
from conftest import salvar
from test_clique import ATUAL, MENOR, aceita  # noqa: F401 (fixture)
from test_cor import decisao, rodar  # noqa: F401 (fixture)
from test_decisao import digitado, linhas
from test_executar import esperar_fim  # noqa: F401 (fixture)


def na_tela(procurado="Salvar", negar=False):
    return {"tipo": "texto", "texto": procurado, "onde": "tela", "negar": negar}


def na_area(procurado="Salvar", area=(10, 20, 300, 40), negar=False):
    x, y, largura, altura = area
    return {"tipo": "texto", "texto": procurado, "onde": "area", "x": x, "y": y, "largura": largura, "altura": altura, "negar": negar}


# ---- contém ----


@pytest.mark.parametrize(
    "lido,procurado,esperado",
    [
        ("Arquivo  Salvar como", "salvar COMO", True),
        ("Arquivo Salvar\ncomo", "Salvar como", True),
        ("Arquivo Salvar como", "  Salvar   como ", True),
        ("Arquivo Salvar como", "Abrir", False),
        ("Ação concluída", "AÇÃO", True),
        ("", "Salvar", False),
    ],
)
def test_e_verdadeira_quando_o_texto_lido_contem_o_procurado(app, dispositivo, lido, procurado, esperado):
    dispositivo.textos[None] = lido
    assert app.testar_condicao(na_tela(procurado)) == {"resultado": esperado}


def test_sem_area_le_a_tela_inteira_e_com_area_le_so_a_area(app, dispositivo):
    dispositivo.textos[None] = "Salvar"
    dispositivo.textos[(10, 20, 300, 40)] = "Cancelar"
    assert app.testar_condicao(na_tela()) == {"resultado": True}
    assert app.testar_condicao(na_area()) == {"resultado": False}
    assert app.testar_condicao(na_area("cancelar")) == {"resultado": True}


def test_a_negacao_inverte_o_resultado(app, dispositivo):
    dispositivo.textos[None] = "Salvar"
    assert app.testar_condicao(na_tela(negar=True)) == {"resultado": False}


# ---- testar agora ----


def test_testar_agora_espera_a_janela_do_editor_sumir_antes_de_ler_a_tela(app, dispositivo, editor):
    app.abrir_editor()
    antes = dispositivo.relogio
    app.testar_condicao(na_tela())
    assert dispositivo.relogio > antes and editor.pedidos == ["abrir", "esconder", "mostrar"]


def test_testar_agora_sem_o_idioma_do_ocr_mostra_o_motivo(app, dispositivo, editor):
    dispositivo.sem_ocr = True
    app.abrir_editor()
    assert app.testar_condicao(na_tela()) == {"motivo": SemOcr.MOTIVO}
    assert editor.pedidos == ["abrir", "esconder", "mostrar"]


# ---- salvar ----


def arquivo(tmp_path):
    return json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))


def test_salva_a_condicao_e_so_a_area_marcada_da_resolucao_ao_fluxo(app, tmp_path):
    assert salvar(app, "f", [decisao(na_tela())]) is None
    assert arquivo(tmp_path)["blocos"][0]["condicoes"] == [na_tela()] and "resolucao" not in arquivo(tmp_path)
    assert salvar(app, "f", [decisao(na_area())], original="f", resolucao=MENOR) is None
    assert arquivo(tmp_path)["blocos"][0]["condicoes"] == [na_area()] and arquivo(tmp_path)["resolucao"] == MENOR


@pytest.mark.parametrize(
    "condicao",
    [
        na_tela(None), na_tela(""), na_tela("   "), na_tela(5), na_tela("x" * 201),
        na_area(area=(None, None, None, None)), na_area(area=(1, 2, 0, 5)), na_area(area=(1.5, 2, 3, 4)),
        na_tela() | {"x": 1}, na_area() | {"onde": "tela"}, na_tela() | {"onde": "cursor"},
    ],
)  # fmt: skip
def test_salvar_recusa_a_condicao_incompleta_ou_fora_do_formato(app, condicao):
    recusa = salvar(app, "f", [decisao(condicao)], resolucao=ATUAL)
    assert recusa["caminho"] == [0] and recusa["motivo"]


# ---- executar ----


def test_a_execucao_segue_pelo_ramo_do_texto_e_o_historico_o_descreve(rodar, app, dispositivo, esperar_fim):  # noqa: F811
    dispositivo.textos[None] = "Pedido enviado"
    rodar(decisao(na_tela("enviado")), decisao(na_tela("erro")))
    esperar_fim()
    assert digitado(dispositivo) == "ES"
    primeira, segunda = linhas(app)
    assert "enviado" in primeira["texto"] and (primeira["resultado"], segunda["resultado"]) == (True, False)


def test_sem_o_idioma_do_ocr_a_execucao_para_com_o_motivo_no_historico_e_na_notificacao(rodar, app, dispositivo, esperar_fim):  # noqa: F811
    dispositivo.sem_ocr = True
    rodar(decisao(na_tela()))
    itens = esperar_fim()
    execucao = app.historico()[0]
    assert execucao["resultado"] == "erro" and SemOcr.MOTIVO in execucao["motivo"] and digitado(dispositivo) == ""
    assert SemOcr.MOTIVO in itens[-1][1]["aviso"]


def test_a_execucao_troca_para_a_resolucao_da_area_marcada_e_restaura(rodar, aceita, esperar_fim):  # noqa: F811
    rodar(decisao(na_area()), resolucao=MENOR)
    esperar_fim()
    assert [t[0] for t in aceita.trocas] == [MENOR, "restaurar"] and aceita.tela == ATUAL
