"""Condição editável no editor: a opção no painel da condição de imagem, o cartão, e o valor próprio (área e imagem) no painel do bloco do fluxo de dentro."""

import re

import pytest
from playwright.sync_api import expect

from test_condicoes_editaveis import com_condicoes, proprio
from test_fluxo_dentro import arquivo
from test_imagem import decisao, imagem
from test_lacos_editaveis import ed
from test_tela_editor import cartao, fluxo_salvo, pronto
from test_tela_editor_decisao import condicoes
from test_tela_editor_imagem import TELA, tela  # noqa: F401 (fixture)
from test_tela_editor_lacos_editaveis import abrir_laco, salvar_no_editor
from test_tela_editor_valores_proprios import abrir_bloco, secao

REF, OUTRA = "0123456789abcdef.png", "fedcba9876543210.png"


@pytest.fixture
def b(tmp_path, png_de_teste):
    """O fluxo B, gravado direto no disco: decide pela condição de imagem editável C, marcada em TELA."""
    arquivo(tmp_path, "B", [decisao(ed(imagem(REF), "C"))], resolucao=TELA)
    (tmp_path / "fluxos" / "B").mkdir()
    (tmp_path / "fluxos" / "B" / REF).write_bytes(png_de_teste)


def test_editavel_por_fora_so_na_imagem_com_referencia_e_o_cartao_mostra(abrir_editor, tmp_path, b):
    arquivo(tmp_path, "B", [decisao(imagem(REF))], resolucao=TELA)
    pagina = pronto(abrir_editor("B"), "B")
    painel = abrir_laco(pagina, "Decisão")
    opcao = condicoes(pagina).first.get_by_label("Editável por fora")
    expect(opcao).not_to_be_checked()
    expect(condicoes(pagina).first.get_by_label("Nome da condição")).to_be_hidden()
    opcao.check()
    condicoes(pagina).first.get_by_label("Nome da condição").fill("Botao")
    expect(cartao(pagina, "Decisão").locator(".resumo-bloco").first).to_contain_text("editável: Botao")
    salvar_no_editor(pagina)
    assert fluxo_salvo(tmp_path, "B")["blocos"][0]["condicoes"] == [ed(imagem(REF), "Botao")]
    painel.get_by_role("radio", name="Print temporário").check()
    expect(condicoes(pagina).first.get_by_label("Editável por fora")).to_be_hidden()


def test_o_painel_do_bloco_mostra_a_miniatura_e_marca_a_area_propria(abrir_editor, abrir_marcar, app, tmp_path, b):
    arquivo(tmp_path, "A", [{"tipo": "fluxo", "nome": "B"}])
    pagina = pronto(abrir_editor("A"), "A")
    abrir_bloco(pagina)
    c = secao(pagina, "C")
    expect(c).to_contain_text("A área é igual")
    expect(c.locator(".miniatura-referencia").first).to_be_visible()
    expect(c.get_by_role("radio", name="Usar o do fluxo")).to_be_checked()
    c.get_by_role("radio", name="Valor próprio").check()
    c.get_by_role("button", name=re.compile("print")).click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    janela.mouse.move(101, 61)
    janela.mouse.down()
    janela.mouse.move(201, 141, steps=6)
    janela.mouse.up()
    expect(c.locator(".ponto-cor")).to_have_text("X 50 · Y 30 · 50×40")
    expect(cartao(pagina, "B").locator(".resumo-bloco")).to_contain_text("valores próprios")
    salvar_no_editor(pagina)
    [bloco] = fluxo_salvo(tmp_path, "A")["blocos"]
    nova = bloco["imagens"]["C"]["referencia"]
    assert bloco == com_condicoes("B", C=proprio(nova, [50, 30, 50, 40]))
    assert [a.name for a in (tmp_path / "fluxos" / "A").iterdir()] == [nova]
    c.get_by_role("radio", name="Usar o do fluxo").check()
    salvar_no_editor(pagina)
    assert fluxo_salvo(tmp_path, "A")["blocos"] == [{"tipo": "fluxo", "nome": "B"}]


def test_o_valor_proprio_salvo_aparece_marcado(abrir_editor, tmp_path, b, png_de_teste):
    arquivo(tmp_path, "A", [com_condicoes("B", C=proprio(OUTRA))])
    (tmp_path / "fluxos" / "A").mkdir()
    (tmp_path / "fluxos" / "A" / OUTRA).write_bytes(png_de_teste)
    pagina = pronto(abrir_editor("A"), "A")
    abrir_bloco(pagina)
    c = secao(pagina, "C")
    expect(c.get_by_role("radio", name="Valor próprio")).to_be_checked()
    expect(c.locator(".ponto-cor")).to_have_text("X 30 · Y 40 · 6×3")
    expect(c.get_by_role("button", name="Tirar outro print")).to_be_visible()


def test_renomear_a_condicao_no_editor_leva_o_valor_junto(abrir_editor, tmp_path, b, png_de_teste):
    arquivo(tmp_path, "A", [com_condicoes("B", C=proprio(OUTRA))])
    (tmp_path / "fluxos" / "A").mkdir()
    (tmp_path / "fluxos" / "A" / OUTRA).write_bytes(png_de_teste)
    pagina = pronto(abrir_editor("B"), "B")
    abrir_laco(pagina, "Decisão")
    condicoes(pagina).first.get_by_label("Nome da condição").fill("Botao")
    salvar_no_editor(pagina)
    assert fluxo_salvo(tmp_path, "A")["blocos"] == [com_condicoes("B", Botao=proprio(OUTRA))]
