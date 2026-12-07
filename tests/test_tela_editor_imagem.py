"""A condição de imagem no editor: marcar a área tira o print, a miniatura, tirar outro, a semelhança, a resolução e o "Testar agora"."""

import re

import pytest
from playwright.sync_api import expect

from test_tela_editor import fluxo_salvo, pronto
from test_tela_editor_acoes import resumos
from test_tela_editor_clique import salvar_como
from test_tela_editor_decisao import adicionar_decisao, condicoes

TELA = [640, 360]


@pytest.fixture(autouse=True)
def tela(dispositivo, png_de_teste):
    dispositivo.imagem, dispositivo.tela = png_de_teste, TELA


def nova_imagem(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Condição de imagem").click()
    return pagina


def painel(pagina):
    return condicoes(pagina).first


def marcar_area(pagina, abrir_marcar, de=(101, 61), ate=(201, 141)):
    painel(pagina).get_by_role("button", name=re.compile("print")).click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    janela.mouse.move(*de)
    janela.mouse.down()
    janela.mouse.move(*ate, steps=6)
    janela.mouse.up()
    return janela


def test_condicao_nova_pede_a_area_com_semelhanca_95(abrir_editor):
    pagina = nova_imagem(abrir_editor)
    expect(painel(pagina).get_by_label("Semelhança mínima (%)")).to_have_value("95")
    expect(painel(pagina).locator(".ponto-cor")).to_have_text("Nenhuma área marcada")
    expect(painel(pagina).locator(".miniatura-referencia")).to_be_hidden()


def test_marcar_a_area_tira_o_print_mostra_a_miniatura_e_salva_com_a_imagem(abrir_editor, abrir_marcar, tmp_path):
    pagina = nova_imagem(abrir_editor)
    marcar_area(pagina, abrir_marcar)
    expect(painel(pagina).locator(".ponto-cor")).to_have_text("X 50 · Y 30 · 50×40")
    expect(painel(pagina).locator(".miniatura-referencia")).to_be_visible()
    expect(painel(pagina).get_by_role("button", name="Tirar outro print")).to_be_visible()
    salvar_como(pagina)
    salvo = fluxo_salvo(tmp_path, "f")
    condicao = salvo["blocos"][0]["condicoes"][0]
    assert salvo["resolucao"] == TELA and condicao | {"referencia": None} == {
        "tipo": "imagem", "x": 50, "y": 30, "largura": 50, "altura": 40, "referencia": None, "semelhanca": 95, "negar": False,
    }  # fmt: skip
    assert [a.name for a in (tmp_path / "fluxos" / "f").iterdir()] == [condicao["referencia"]]


def test_tirar_outro_print_troca_a_referencia_e_o_arquivo_velho_nao_fica(abrir_editor, abrir_marcar, tmp_path):
    pagina = nova_imagem(abrir_editor)
    marcar_area(pagina, abrir_marcar)
    expect(painel(pagina).locator(".miniatura-referencia")).to_be_visible()
    salvar_como(pagina)
    primeira = fluxo_salvo(tmp_path, "f")["blocos"][0]["condicoes"][0]["referencia"]
    marcar_area(pagina, abrir_marcar, de=(21, 21), ate=(81, 81))
    expect(painel(pagina).locator(".ponto-cor")).to_have_text("X 10 · Y 10 · 30×30")
    pagina.keyboard.press("Control+s")
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")
    segunda = fluxo_salvo(tmp_path, "f")["blocos"][0]["condicoes"][0]["referencia"]
    assert segunda != primeira and [a.name for a in (tmp_path / "fluxos" / "f").iterdir()] == [segunda]


def test_um_clique_sem_arrastar_nao_marca_a_area(abrir_editor, abrir_marcar):
    pagina = nova_imagem(abrir_editor)
    painel(pagina).get_by_role("button", name=re.compile("print")).click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    janela.mouse.click(101, 61)
    janela.wait_for_timeout(200)
    expect(painel(pagina).locator(".ponto-cor")).to_have_text("Nenhuma área marcada")


def test_salvar_recusa_a_imagem_sem_area(abrir_editor, tmp_path):
    pagina = nova_imagem(abrir_editor)
    pagina.get_by_label("Nome do fluxo").fill("f")
    pagina.keyboard.press("Control+s")
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)
    assert not (tmp_path / "fluxos" / "f.json").exists()


def test_a_semelhanca_e_editavel_e_o_testar_agora_mostra_o_resultado(abrir_editor, abrir_marcar, tmp_path):
    pagina = nova_imagem(abrir_editor)
    marcar_area(pagina, abrir_marcar)
    expect(painel(pagina).locator(".ponto-cor")).to_have_text("X 50 · Y 30 · 50×40")
    painel(pagina).get_by_label("Semelhança mínima (%)").fill("80")
    assert "80%" in resumos(pagina)[0]
    painel(pagina).get_by_role("button", name="Testar agora").click()
    expect(painel(pagina).locator(".resultado-teste")).to_have_attribute("data-valor", "true")
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["condicoes"][0]["semelhanca"] == 80


def test_o_modo_existe_na_area_aparece_no_cartao_testa_e_salva(abrir_editor, abrir_marcar, dispositivo, tmp_path):
    pagina = nova_imagem(abrir_editor)
    expect(painel(pagina).get_by_role("radio", name="A área é igual")).to_be_checked()
    marcar_area(pagina, abrir_marcar)
    expect(painel(pagina).locator(".ponto-cor")).to_have_text("X 50 · Y 30 · 50×40")
    assert "igual à referência" in resumos(pagina)[0]
    painel(pagina).get_by_role("radio", name="Existe na área").check()
    assert "existe na área" in resumos(pagina)[0]
    dispositivo.recortes[(50, 30, 50, 40)] = b"outra coisa"  # a área inteira não é igual
    dispositivo.achados[(50, 30, 50, 40)] = (60, 35, 1.0)
    painel(pagina).get_by_role("button", name="Testar agora").click()
    expect(painel(pagina).locator(".resultado-teste")).to_have_attribute("data-valor", "true")
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["condicoes"][0]["modo"] == "existe"
