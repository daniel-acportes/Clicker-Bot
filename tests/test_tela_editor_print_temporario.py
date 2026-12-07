"""O print temporário no editor: o painel da ação, o cartão e a condição de imagem que compara com ele."""

import re

import pytest
from playwright.sync_api import expect

from test_tela_editor import fluxo_salvo, pronto
from test_tela_editor_acoes import adicionar_acao, resumos
from test_tela_editor_clique import salvar_como
from test_tela_editor_decisao import adicionar_decisao, condicoes

TELA = [640, 360]


@pytest.fixture(autouse=True)
def tela(dispositivo, png_de_teste):
    dispositivo.imagem, dispositivo.tela = png_de_teste, TELA


def print_temporario(pagina, nome="a"):
    adicionar_acao(pagina, "Print guardado")
    pagina.locator("#fila .resumo-bloco").last.click()
    pagina.get_by_role("radio", name="Temporário").check()
    pagina.get_by_label("Nome do print temporário").fill(nome)


# ---- a ação ----


def test_a_acao_escolhe_entre_guardar_na_pasta_e_temporario_e_o_cartao_diz_o_nome(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Print guardado")
    pagina.locator("#fila .resumo-bloco").click()
    expect(pagina.get_by_role("radio", name="Guardar na pasta")).to_be_checked()
    expect(pagina.get_by_label("Nome do print temporário")).to_be_hidden()
    pagina.get_by_role("radio", name="Temporário").check()
    expect(pagina.get_by_label("Nome do arquivo (opcional)")).to_be_hidden()
    pagina.get_by_label("Nome do print temporário").fill("antes")
    assert resumos(pagina) == ["Print temporário 'antes'"]
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "print", "temporario": "antes"}]


def test_voltar_para_guardar_na_pasta_tira_o_nome_temporario(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    print_temporario(pagina)
    pagina.get_by_role("radio", name="Guardar na pasta").check()
    assert resumos(pagina) == ["Print guardado"]
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "print"}]


def test_salvar_recusa_o_print_temporario_sem_nome(abrir_editor, tmp_path):
    pagina = pronto(abrir_editor())
    print_temporario(pagina, "")
    assert resumos(pagina) == ["Print temporário"]
    pagina.get_by_label("Nome do fluxo").fill("f")
    pagina.keyboard.press("Control+s")
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)
    assert not (tmp_path / "fluxos" / "f.json").exists()


# ---- a condição ----


def condicao_temporaria(pagina, abrir_marcar=None, nome="a"):
    print_temporario(pagina, nome)
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Condição de imagem").click()
    painel = condicoes(pagina).first
    painel.get_by_role("radio", name="Print temporário").check()
    return painel


def test_a_condicao_lista_os_prints_temporarios_do_fluxo_e_esconde_o_modo(abrir_editor):
    pagina = pronto(abrir_editor())
    painel = condicao_temporaria(pagina)
    expect(painel.get_by_role("radio", name="Imagem de referência")).to_be_visible()
    expect(painel.get_by_role("radio", name="A área é igual")).to_be_hidden()
    expect(painel.get_by_role("radio", name="Existe na área")).to_be_hidden()
    assert painel.get_by_label("Print temporário", exact=True).locator("option").all_inner_texts() == ["Escolha o print temporário", "a"]


def marcar_area(painel, abrir_marcar):
    painel.get_by_role("button", name="Marcar a área").click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    janela.mouse.move(101, 61)
    janela.mouse.down()
    janela.mouse.move(201, 141, steps=6)
    janela.mouse.up()


def test_marca_a_area_sem_tirar_print_escolhe_o_nome_e_salva(abrir_editor, abrir_marcar, tmp_path):
    pagina = pronto(abrir_editor())
    painel = condicao_temporaria(pagina)
    painel.get_by_label("Print temporário", exact=True).select_option("a")
    marcar_area(painel, abrir_marcar)
    expect(painel.locator(".ponto-cor")).to_have_text("X 50 · Y 30 · 50×40")
    expect(painel.locator(".miniatura-referencia")).to_be_hidden()
    assert "print temporário 'a'" in resumos(pagina)[1]
    salvar_como(pagina)
    salvo = fluxo_salvo(tmp_path, "f")
    assert salvo["blocos"][1]["condicoes"] == [
        {"tipo": "imagem", "x": 50, "y": 30, "largura": 50, "altura": 40, "temporario": "a", "semelhanca": 95, "negar": False},
    ]  # fmt: skip
    assert salvo["resolucao"] == TELA and not (tmp_path / "fluxos" / "f").exists()


def test_testar_agora_avisa_que_o_print_so_existe_durante_a_execucao(abrir_editor, abrir_marcar):
    pagina = pronto(abrir_editor())
    painel = condicao_temporaria(pagina)
    painel.get_by_label("Print temporário", exact=True).select_option("a")
    marcar_area(painel, abrir_marcar)
    expect(painel.locator(".ponto-cor")).to_have_text("X 50 · Y 30 · 50×40")
    painel.get_by_role("button", name="Testar agora").click()
    expect(pagina.locator("#aviso")).to_contain_text("só existe durante a execução")


def test_voltar_para_a_referencia_tira_o_print_temporario(abrir_editor):
    pagina = pronto(abrir_editor())
    painel = condicao_temporaria(pagina)
    painel.get_by_role("radio", name="Imagem de referência").check()
    expect(painel.get_by_role("radio", name="A área é igual")).to_be_visible()
    expect(painel.get_by_role("button", name=re.compile("print"))).to_be_visible()
    assert "temporário" not in resumos(pagina)[1]


def test_voltar_para_guardar_na_pasta_limpa_o_campo_do_nome(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Print guardado")
    pagina.locator("#fila .resumo-bloco").click()
    pagina.get_by_label("Nome do arquivo (opcional)").fill("antigo")
    pagina.get_by_role("radio", name="Temporário").check()
    pagina.get_by_role("radio", name="Guardar na pasta").check()
    expect(pagina.get_by_label("Nome do arquivo (opcional)")).to_have_value("")
