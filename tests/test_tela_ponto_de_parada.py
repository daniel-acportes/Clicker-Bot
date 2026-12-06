"""O popup do ponto de parada: aparece ao executar à mão (botão ou atalho) um fluxo que parou no meio."""

import json

import pytest
from playwright.sync_api import expect

from test_tela_fluxos import abrir_fluxos, esperar_envios, popup, tile

N = 5  # etapas de cada gravação


@pytest.fixture
def com_ponto(criar, criar_fluxo, tmp_path):
    """Fluxo "F" com a, b e c, que parou no começo da b."""
    for nome in "abc":
        criar(nome, duracao=4)
    criar_fluxo("F", gravacoes=("a", "b", "c"))
    (tmp_path / "pontos_de_parada").mkdir()
    (tmp_path / "pontos_de_parada" / "F.json").write_text(json.dumps({"gravacao": 1, "repeticao": 0}), encoding="utf-8")


def perguntar(abrir_parado):
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").locator(".selecionar").click()
    popup(pagina).get_by_role("button", name="Começar").click()
    return pagina, pagina.get_by_role("dialog", name="Fluxo interrompido")


def test_executar_pelo_botao_oferece_continuar_ou_do_comeco(abrir_parado, com_ponto, dispositivo):
    _, modal = perguntar(abrir_parado)
    expect(modal).to_be_visible()
    expect(modal.get_by_role("button", name="Continuar da gravação 2 de 3")).to_be_visible()
    expect(modal.get_by_role("button", name="Do começo")).to_be_visible()
    assert dispositivo.enviadas == []


def test_continuar_executa_a_partir_da_gravacao_parada(abrir_parado, com_ponto, dispositivo):
    pagina, modal = perguntar(abrir_parado)
    modal.get_by_role("button", name="Continuar da gravação 2 de 3").click()
    expect(modal).to_be_hidden()
    esperar_envios(pagina, dispositivo, 2 * N)
    assert len(dispositivo.enviadas) == 2 * N


def test_do_comeco_executa_todas(abrir_parado, com_ponto, dispositivo):
    pagina, modal = perguntar(abrir_parado)
    modal.get_by_role("button", name="Do começo").click()
    expect(modal).to_be_hidden()
    esperar_envios(pagina, dispositivo, 3 * N)


@pytest.mark.parametrize("fechar", ["Esc", "x", "fora"])
def test_esc_x_e_clique_fora_fecham_sem_executar(abrir_parado, com_ponto, dispositivo, tmp_path, fechar):
    pagina, modal = perguntar(abrir_parado)
    if fechar == "Esc":
        pagina.keyboard.press("Escape")
    elif fechar == "x":
        modal.get_by_role("button", name="Fechar").click()
    else:
        pagina.mouse.click(5, 5)
    expect(modal).to_be_hidden()
    pagina.wait_for_timeout(100)
    assert dispositivo.enviadas == []
    assert (tmp_path / "pontos_de_parada" / "F.json").exists()


def test_o_atalho_leva_ao_popup_na_janela(abrir_parado, com_ponto, app, dispositivo):
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").locator(".selecionar").click()
    dispositivo.ao_atalho("executar")
    expect(pagina.get_by_role("dialog", name="Fluxo interrompido")).to_be_visible()
    assert dispositivo.enviadas == []


def test_fluxo_sem_ponto_nao_mostra_o_popup(abrir_parado, criar, criar_fluxo, dispositivo):
    criar("a", duracao=4)
    criar_fluxo("F", gravacoes=("a",))
    pagina = abrir_fluxos(abrir_parado)
    tile(pagina, "F").locator(".selecionar").click()
    popup(pagina).get_by_role("button", name="Começar").click()
    esperar_envios(pagina, dispositivo, N)
    expect(pagina.get_by_role("dialog", name="Fluxo interrompido")).to_have_count(0)


def test_fluxo_com_acoes_diz_bloco_em_vez_de_gravacao(abrir_parado):
    pagina = abrir_parado()
    pagina.evaluate("aoNotificar('ponto', { nome: 'F', gravacao: 2, total: 3, blocos: true })")
    modal = pagina.get_by_role("dialog", name="Fluxo interrompido")
    expect(modal.get_by_role("button", name="Continuar do bloco 2 de 3")).to_be_visible()
    expect(modal).to_contain_text('parou no bloco 2 de 3')
