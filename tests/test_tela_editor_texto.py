"""A condição de texto no editor: o texto procurado, tela inteira ou área marcada, a resolução e o "Testar agora"."""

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


def novo_texto(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Condição de texto").click()
    return pagina


def painel(pagina):
    return condicoes(pagina).first


def marcar_area(pagina, abrir_marcar, ate=(201, 141)):
    painel(pagina).get_by_label("Área marcada").check()
    painel(pagina).get_by_role("button", name="Marcar a área").click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    janela.mouse.move(101, 61)
    janela.mouse.down()
    janela.mouse.move(*ate, steps=6)
    janela.mouse.up()
    return janela


def test_condicao_nova_le_a_tela_inteira_e_salva_o_texto_sem_resolucao(abrir_editor, tmp_path):
    pagina = novo_texto(abrir_editor)
    expect(painel(pagina).get_by_label("Tela inteira")).to_be_checked()
    expect(painel(pagina).get_by_role("button", name="Marcar a área")).to_be_hidden()
    painel(pagina).get_by_label("Texto procurado").fill("Pedido enviado")
    assert resumos(pagina)[0] == 'texto "Pedido enviado" na tela'
    salvar_como(pagina)
    salvo = fluxo_salvo(tmp_path, "f")
    assert salvo["blocos"][0]["condicoes"] == [{"tipo": "texto", "texto": "Pedido enviado", "onde": "tela", "negar": False}]
    assert "resolucao" not in salvo


def test_marcar_a_area_a_salva_com_a_resolucao(abrir_editor, abrir_marcar, tmp_path):
    pagina = novo_texto(abrir_editor)
    painel(pagina).get_by_label("Texto procurado").fill("OK")
    marcar_area(pagina, abrir_marcar)
    expect(painel(pagina).locator(".ponto-cor")).to_have_text("X 50 · Y 30 · 50×40")
    assert resumos(pagina)[0] == 'texto "OK" na área em 50, 30'
    salvar_como(pagina)
    salvo = fluxo_salvo(tmp_path, "f")
    assert salvo["blocos"][0]["condicoes"] == [{"tipo": "texto", "texto": "OK", "onde": "area", "x": 50, "y": 30, "largura": 50, "altura": 40, "negar": False}]
    assert salvo["resolucao"] == TELA


def test_um_clique_sem_arrastar_nao_marca_a_area(abrir_editor, abrir_marcar):
    pagina = novo_texto(abrir_editor)
    painel(pagina).get_by_label("Área marcada").check()
    painel(pagina).get_by_role("button", name="Marcar a área").click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    janela.mouse.click(101, 61)
    expect(pagina.locator("#aviso")).to_be_visible()
    expect(painel(pagina).locator(".ponto-cor")).to_have_text("Nenhuma área marcada")


@pytest.mark.parametrize("area", [False, True])
def test_salvar_recusa_sem_texto_ou_sem_area(abrir_editor, tmp_path, area):
    pagina = novo_texto(abrir_editor)
    if area:
        painel(pagina).get_by_label("Texto procurado").fill("OK")
        painel(pagina).get_by_label("Área marcada").check()
    pagina.get_by_label("Nome do fluxo").fill("f")
    pagina.keyboard.press("Control+s")
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)
    assert not (tmp_path / "fluxos" / "f.json").exists()


@pytest.mark.parametrize("lido,texto", [("Arquivo SALVAR como", "Verdadeiro"), ("Abrir", "Falso")])
def test_testar_agora_mostra_verdadeiro_ou_falso(abrir_editor, dispositivo, editor, lido, texto):
    dispositivo.textos[None] = lido
    pagina = novo_texto(abrir_editor)
    painel(pagina).get_by_label("Texto procurado").fill("salvar")
    painel(pagina).get_by_role("button", name="Testar agora").click()
    expect(painel(pagina).locator(".resultado-teste")).to_have_text(texto)
    assert editor.pedidos == ["abrir", "esconder", "mostrar"]


def test_testar_agora_sem_o_idioma_do_ocr_mostra_o_motivo(abrir_editor, dispositivo):
    dispositivo.sem_ocr = True
    pagina = novo_texto(abrir_editor)
    painel(pagina).get_by_label("Texto procurado").fill("salvar")
    painel(pagina).get_by_role("button", name="Testar agora").click()
    expect(pagina.locator("#aviso")).to_contain_text("OCR")
