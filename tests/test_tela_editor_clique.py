"""A ação de clique no editor: o painel, o "Marcar na tela" (a janela de marcar fica em test_tela_marcar) e a resolução do fluxo."""

import pytest
from playwright.sync_api import expect

from conftest import salvar
from test_clique import ATUAL, MENOR, clique
from test_tela_editor import fluxo_salvo, pedidos, pronto
from test_tela_editor_acoes import adicionar_acao, resumos
from test_tela_marcar import arrastar

TELA = [640, 360]


@pytest.fixture(autouse=True)
def tela(dispositivo, png_de_teste):
    dispositivo.imagem, dispositivo.tela = png_de_teste, TELA


def novo_clique(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_acao(pagina, "Clique")
    return pagina


def marcar(pagina, abrir_marcar, como):
    """Aperta "Marcar na tela" e faz `como(janela_de_marcar)` sobre a página de marcar."""
    pagina.get_by_role("button", name="Marcar na tela").click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    como(janela)
    return janela


def salvar_como(pagina, nome="f"):
    pagina.get_by_label("Nome do fluxo").fill(nome)
    pagina.keyboard.press("Control+s")
    expect(pagina.locator("#aviso")).to_contain_text("Fluxo salvo")


def test_o_clique_e_o_primeiro_da_categoria_acoes(abrir_editor):
    pagina = pronto(abrir_editor())
    pagina.get_by_role("button", name="Adicionar bloco").click()
    pagina.get_by_role("menuitem", name="Ações", exact=True).click()
    assert pagina.locator("#lista-acoes .opcao").first.inner_text().strip() == "mouse\nClique"


def test_clique_novo_pede_o_ponto_e_salvar_recusa_destacando_o_cartao(abrir_editor, tmp_path):
    pagina = novo_clique(abrir_editor)
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text(["Marque o ponto"])
    expect(pagina.locator("#ponto-clique")).to_have_text("Nenhum ponto marcado")
    pagina.get_by_label("Nome do fluxo").fill("f")
    pagina.keyboard.press("Control+s")
    expect(pagina.locator("#aviso")).to_contain_text("ponto")
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)
    assert not (tmp_path / "fluxos" / "f.json").exists()


def test_marcar_na_tela_esconde_o_editor_e_volta_com_as_coordenadas_preenchidas(abrir_editor, abrir_marcar, editor, tmp_path):
    pagina = novo_clique(abrir_editor)
    marcar(pagina, abrir_marcar, lambda janela: janela.mouse.click(101, 61))
    expect(pagina.locator("#ponto-clique")).to_have_text("X 50 · Y 30")
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text(["Clique esquerdo em 50, 30"])
    pedidos(pagina, editor, ["abrir", "esconder", "mostrar"])
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f") == {
        "versao": 2, "repeticao": 1, "resolucao": TELA,
        "blocos": [{"tipo": "clique", "botao": "left", "duplo": False, "x": 50, "y": 30}],
    }  # fmt: skip


def test_arrastar_uma_area_clica_no_centro_dela(abrir_editor, abrir_marcar):
    pagina = novo_clique(abrir_editor)
    marcar(pagina, abrir_marcar, lambda janela: arrastar(janela, (100, 100), (300, 200)))
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text(["Clique esquerdo em 100, 75"])  # a área [50, 50, 100, 50]


def test_esc_cancela_e_o_ponto_de_antes_continua(abrir_editor, abrir_marcar, editor):
    pagina = novo_clique(abrir_editor)
    marcar(pagina, abrir_marcar, lambda janela: janela.mouse.click(101, 61))
    expect(pagina.locator("#ponto-clique")).to_have_text("X 50 · Y 30")
    marcar(pagina, abrir_marcar, lambda janela: janela.keyboard.press("Escape"))
    pedidos(pagina, editor, ["abrir", "esconder", "mostrar", "esconder", "mostrar"])
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text(["Clique esquerdo em 50, 30"])


def test_esc_num_clique_novo_nao_marca_nada_nem_muda_o_fluxo(abrir_editor, abrir_marcar):
    pagina = novo_clique(abrir_editor)
    marcar(pagina, abrir_marcar, lambda janela: janela.keyboard.press("Escape"))
    expect(pagina.locator("#ponto-clique")).to_have_text("Nenhum ponto marcado")
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text(["Marque o ponto"])


def test_botao_e_clique_duplo_entram_no_resumo_e_no_arquivo(abrir_editor, abrir_marcar, tmp_path):
    pagina = novo_clique(abrir_editor)
    marcar(pagina, abrir_marcar, lambda janela: janela.mouse.click(101, 61))
    pagina.get_by_label("Do meio").check(force=True)
    pagina.get_by_label("Clique duplo").check(force=True)
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text(["Clique duplo do meio em 50, 30"])
    pagina.get_by_label("Direito").check(force=True)
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text(["Clique duplo direito em 50, 30"])
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "clique", "botao": "right", "duplo": True, "x": 50, "y": 30}]


def test_o_painel_abre_com_os_ajustes_do_clique_e_o_botao_de_marcar(abrir_editor):
    pagina = novo_clique(abrir_editor)
    expect(pagina.get_by_label("Esquerdo")).to_be_checked()
    expect(pagina.get_by_label("Clique duplo")).not_to_be_checked()
    expect(pagina.get_by_role("button", name="Marcar na tela")).to_be_visible()


def test_o_fluxo_salvo_reabre_com_o_ponto(app, abrir_editor):
    assert salvar(app, "f", [clique(x=640, y=300)], resolucao=ATUAL) is None
    pagina = pronto(abrir_editor("f"), "f")
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text(["Clique esquerdo em 640, 300"])
    pagina.locator("#fila .selecionar-bloco").click()
    expect(pagina.locator("#ponto-clique")).to_have_text("X 640 · Y 300")


def test_marcar_de_novo_troca_para_a_resolucao_do_fluxo_e_a_volta_ao_fim(app, dispositivo, abrir_editor, abrir_marcar):
    dispositivo.aceitos = [TELA, MENOR]
    assert salvar(app, "f", [clique()], resolucao=MENOR) is None
    pagina = pronto(abrir_editor("f"), "f")
    pagina.locator("#fila .selecionar-bloco").click()
    marcar(pagina, abrir_marcar, lambda janela: janela.keyboard.press("Escape"))
    expect(pagina.locator("#fila .cartao")).to_be_visible()
    assert dispositivo.trocas == [(MENOR, 0), ("restaurar", 0)] and dispositivo.tela == TELA


def test_o_primeiro_ponto_define_a_resolucao_pela_escolha_de_gravar_em(app, dispositivo, abrir_editor, abrir_marcar, tmp_path):
    dispositivo.aceitos = [TELA, MENOR]
    assert app.salvar_gravar_em(MENOR) is None
    pagina = novo_clique(abrir_editor)
    marcar(pagina, abrir_marcar, lambda janela: janela.mouse.click(10, 10))
    expect(pagina.locator("#ponto-clique")).to_contain_text("X ")
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f")["resolucao"] == MENOR


def test_resolucao_que_o_monitor_nao_aceita_vira_um_aviso_e_o_editor_nao_some(app, abrir_editor, editor, dispositivo):
    assert salvar(app, "f", [clique()], resolucao=MENOR) is None  # o monitor só aceita a atual
    pagina = pronto(abrir_editor("f"), "f")
    pagina.locator("#fila .selecionar-bloco").click()
    pagina.get_by_role("button", name="Marcar na tela").click()
    expect(pagina.locator("#aviso")).to_contain_text("1600×900")
    assert editor.pedidos == ["abrir"]


def test_tirar_o_clique_e_salvar_tira_a_resolucao(app, abrir_editor, abrir_marcar, tmp_path):
    pagina = novo_clique(abrir_editor)
    marcar(pagina, abrir_marcar, lambda janela: janela.mouse.click(101, 61))
    pagina.get_by_role("button", name="Ações de Clique").click()
    pagina.get_by_role("menuitem", name="Apagar").click()
    adicionar_acao(pagina, "Print guardado")
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f") == {"versao": 2, "repeticao": 1, "blocos": [{"tipo": "print"}]}
