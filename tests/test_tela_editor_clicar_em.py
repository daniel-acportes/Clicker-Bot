"""A ação "Clicar em" (modo imagem) no editor: o painel, marcar a área de procura, tirar o print do elemento, o cartão e o que é salvo."""

import pytest
from playwright.sync_api import expect

from conftest import salvar
from test_clicar_em import AREA, clicar
from test_clique import ATUAL
from test_tela_editor import fluxo_salvo, pronto
from test_tela_editor_clique import marcar, salvar_como
from test_tela_editor_acoes import adicionar_acao, resumos
from test_tela_marcar import arrastar

TELA = [640, 360]


@pytest.fixture(autouse=True)
def tela(dispositivo, png_de_teste):
    dispositivo.imagem, dispositivo.tela = png_de_teste, TELA


def novo(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Clicar em")
    return pagina


def botao(pagina, nome):
    return pagina.get_by_role("button", name=nome)


def marcar_area(pagina, abrir_marcar, de=(101, 61), ate=(201, 141)):
    botao(pagina, "Marcar a área de procura").click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    arrastar(janela, de, ate)


def tirar_print(pagina, abrir_marcar, de=(121, 81), ate=(161, 111)):
    botao(pagina, "Tirar o print do elemento").click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    arrastar(janela, de, ate)


def test_a_torre_oferece_clicar_em_logo_depois_do_clique(abrir_editor):
    pagina = pronto(abrir_editor())
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Ações", exact=True).click()
    assert [o.strip() for o in pagina.locator("#lista-acoes .opcao").all_inner_texts()][:2] == ["mouse\nClique", "touch_app\nClicar em"]


def test_acao_nova_pede_o_texto_ou_a_imagem_e_traz_os_padroes(abrir_editor):
    pagina = novo(abrir_editor)
    assert resumos(pagina) == ["Marque a área e tire o print"]
    expect(pagina.get_by_label("Procurar imagem")).to_be_checked()
    expect(pagina.get_by_label("Procurar texto")).to_be_disabled()  # o modo texto chega no ticket 05
    expect(pagina.get_by_label("Semelhança mínima (%)")).to_have_value("95")
    expect(pagina.get_by_label("Prazo para achar (s)")).to_have_value("10")
    expect(pagina.get_by_label("Esquerdo")).to_be_checked()
    expect(pagina.get_by_label("Clique duplo")).not_to_be_checked()
    expect(pagina.locator("#area-clicar")).to_have_text("Nenhuma área marcada")
    expect(pagina.locator("#miniatura-clicar")).to_be_hidden()


def test_marcar_a_area_e_tirar_o_print_preenchem_o_cartao_e_o_arquivo(abrir_editor, abrir_marcar, tmp_path):
    pagina = novo(abrir_editor)
    marcar_area(pagina, abrir_marcar)
    expect(pagina.locator("#area-clicar")).to_have_text("X 50 · Y 30 · 50×40")
    assert resumos(pagina) == ["Marque a área e tire o print"]  # falta o print
    tirar_print(pagina, abrir_marcar)
    expect(pagina.locator("#miniatura-clicar")).to_be_visible()
    expect(botao(pagina, "Tirar outro print")).to_be_visible()
    assert resumos(pagina) == ["Clicar na imagem na área em 50, 30"]
    pagina.get_by_label("Direito").check(force=True)
    pagina.get_by_label("Clique duplo").check(force=True)
    pagina.get_by_label("Semelhança mínima (%)").fill("80")
    pagina.get_by_label("Prazo para achar (s)").fill("2.5")
    salvar_como(pagina)
    salvo = fluxo_salvo(tmp_path, "f")
    bloco = salvo["blocos"][0]
    assert salvo["resolucao"] == TELA
    assert bloco | {"referencia": None} == {
        "tipo": "clicar_em", "modo": "imagem", "x": 50, "y": 30, "largura": 50, "altura": 40, "referencia": None,
        "semelhanca": 80, "botao": "right", "duplo": True, "prazo": 2.5,
    }  # fmt: skip
    assert [a.name for a in (tmp_path / "fluxos" / "f").iterdir()] == [bloco["referencia"]]


def test_salvar_recusa_a_acao_sem_area_nem_print_com_o_motivo(abrir_editor, tmp_path):
    pagina = novo(abrir_editor)
    pagina.get_by_label("Nome do fluxo").fill("f")
    pagina.keyboard.press("Control+s")
    expect(pagina.locator("#aviso")).to_contain_text("Clicar em")
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)
    assert not (tmp_path / "fluxos" / "f.json").exists()


def test_um_valor_fora_do_limite_nao_vale_e_fica_o_ultimo_bom(abrir_editor):
    pagina = novo(abrir_editor)
    prazo = pagina.get_by_label("Prazo para achar (s)")
    prazo.fill("5000")
    prazo.blur()
    expect(prazo).to_have_value("10")
    prazo.fill("0")
    prazo.blur()
    expect(prazo).to_have_value("0")


def test_o_fluxo_salvo_reabre_com_tudo_e_o_print(app, abrir_editor):
    app.abrir_editor()
    app.iniciar_marcacao(None, referencia=True)
    app.marcado({"area": [0, 0, 20, 10]})
    nome = app.marcacao()["referencia"]
    assert salvar(app, "f", [clicar(nome, "middle", True, 7, 60, AREA)], resolucao=ATUAL) is None
    app.fechar_editor()
    pagina = pronto(abrir_editor("f"), "f")
    assert resumos(pagina) == ["Clicar na imagem na área em 100, 100"]
    pagina.locator("#fila .selecionar-bloco").click()
    expect(pagina.locator("#area-clicar")).to_have_text("X 100 · Y 100 · 400×300")
    expect(pagina.locator("#miniatura-clicar")).to_be_visible()
    expect(pagina.get_by_label("Do meio")).to_be_checked()
    expect(pagina.get_by_label("Clique duplo")).to_be_checked()
    expect(pagina.get_by_label("Semelhança mínima (%)")).to_have_value("60")
    expect(pagina.get_by_label("Prazo para achar (s)")).to_have_value("7")
