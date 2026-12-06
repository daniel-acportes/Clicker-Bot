"""A condição de cor no editor: ponto marcado ou cursor, o hexadecimal editável e validado, a tolerância, a resolução e o "Testar agora"."""

import pytest
from playwright.sync_api import expect

from test_tela_editor import fluxo_salvo, pronto
from test_tela_editor_acoes import resumos
from test_tela_editor_clique import marcar, salvar_como
from test_tela_editor_decisao import adicionar_decisao, condicoes

TELA = [640, 360]


@pytest.fixture(autouse=True)
def tela(dispositivo, png_de_teste):
    dispositivo.imagem, dispositivo.tela = png_de_teste, TELA


def nova_cor(abrir_editor):
    pagina = pronto(abrir_editor())
    adicionar_decisao(pagina)
    pagina.get_by_role("button", name="Condição de cor").click()
    return pagina


def painel_da_cor(pagina):
    return condicoes(pagina).first


def hexa(pagina):
    return painel_da_cor(pagina).get_by_label("Cor", exact=True)


def recusado(pagina):
    expect(pagina.locator("#aviso")).to_be_visible()
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)


def test_condicao_nova_comeca_no_ponto_marcado_com_tolerancia_10_e_pede_o_ponto(abrir_editor):
    pagina = nova_cor(abrir_editor)
    expect(painel_da_cor(pagina).get_by_label("Ponto marcado")).to_be_checked()
    expect(painel_da_cor(pagina).get_by_label("Tolerância")).to_have_value("10")
    expect(painel_da_cor(pagina).locator(".ponto-cor")).to_have_text("Nenhum ponto marcado")
    assert "ponto" in resumos(pagina)[0].lower()


def test_marcar_o_ponto_preenche_o_hexadecimal_com_a_cor_do_pixel_e_o_arquivo(abrir_editor, abrir_marcar, tmp_path):
    pagina = nova_cor(abrir_editor)
    marcar_ponto(pagina, abrir_marcar)
    expect(painel_da_cor(pagina).locator(".ponto-cor")).to_have_text("X 50 · Y 30")
    expect(hexa(pagina)).to_have_value("#E00000")
    assert resumos(pagina)[0] == "cor #E00000 ±10 em 50, 30"
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f") == {
        "versao": 2, "repeticao": 1, "resolucao": TELA,
        "blocos": [{
            "tipo": "decisao", "juncao": "e", "entao": [], "senao": [],
            "condicoes": [{"tipo": "cor", "onde": "ponto", "x": 50, "y": 30, "cor": "#E00000", "tolerancia": 10, "negar": False}],
        }],
    }  # fmt: skip


def marcar_ponto(pagina, abrir_marcar):
    pagina.get_by_role("button", name="Marcar na tela").click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    janela.mouse.click(101, 61)
    expect(painel_da_cor(pagina).locator(".ponto-cor")).to_have_text("X 50 · Y 30")  # o painel se refaz com o ponto
    return janela


def test_o_hexadecimal_continua_editavel_depois_de_marcar(abrir_editor, abrir_marcar, tmp_path):
    pagina = nova_cor(abrir_editor)
    marcar_ponto(pagina, abrir_marcar)
    hexa(pagina).fill("#00ff7f")
    assert resumos(pagina)[0] == "cor #00FF7F ±10 em 50, 30"
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["condicoes"][0]["cor"] == "#00FF7F"


@pytest.mark.parametrize("digitado", ["", "#12", "336699", "#GGGGGG", "#12345"])
def test_hexadecimal_invalido_e_marcado_e_salvar_recusa(abrir_editor, abrir_marcar, tmp_path, digitado):
    pagina = nova_cor(abrir_editor)
    marcar_ponto(pagina, abrir_marcar)
    hexa(pagina).fill(digitado)
    expect(hexa(pagina)).to_have_attribute("aria-invalid", "true")
    pagina.get_by_label("Nome do fluxo").fill("f")
    pagina.keyboard.press("Control+s")
    recusado(pagina)
    assert not (tmp_path / "fluxos" / "f.json").exists()


def test_hexadecimal_valido_nao_e_marcado_como_invalido(abrir_editor, abrir_marcar):
    pagina = nova_cor(abrir_editor)
    marcar_ponto(pagina, abrir_marcar)
    expect(hexa(pagina)).not_to_have_attribute("aria-invalid", "true")


def test_salvar_recusa_ponto_marcado_sem_ponto_mesmo_com_hexadecimal(abrir_editor, tmp_path):
    pagina = nova_cor(abrir_editor)
    hexa(pagina).fill("#336699")
    pagina.get_by_label("Nome do fluxo").fill("f")
    pagina.keyboard.press("Control+s")
    recusado(pagina)
    assert not (tmp_path / "fluxos" / "f.json").exists()


def test_cursor_esconde_o_marcar_na_tela_e_salva_sem_ponto_e_sem_resolucao(abrir_editor, tmp_path):
    pagina = nova_cor(abrir_editor)
    painel_da_cor(pagina).get_by_text("Onde o cursor estiver").click()
    expect(painel_da_cor(pagina).get_by_role("button", name="Marcar na tela")).to_have_count(0)
    hexa(pagina).fill("#336699")
    assert resumos(pagina)[0] == "cor #336699 ±10 sob o cursor"
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f") == {
        "versao": 2, "repeticao": 1,
        "blocos": [{
            "tipo": "decisao", "juncao": "e", "entao": [], "senao": [],
            "condicoes": [{"tipo": "cor", "onde": "cursor", "cor": "#336699", "tolerancia": 10, "negar": False}],
        }],
    }  # fmt: skip


def test_cursor_sem_hexadecimal_nao_salva(abrir_editor, tmp_path):
    pagina = nova_cor(abrir_editor)
    painel_da_cor(pagina).get_by_text("Onde o cursor estiver").click()
    pagina.get_by_label("Nome do fluxo").fill("f")
    pagina.keyboard.press("Control+s")
    recusado(pagina)


@pytest.mark.parametrize("digitado,esperado", [("0", 0), ("50", 50), ("7", 7)])
def test_tolerancia_vai_ao_arquivo(abrir_editor, tmp_path, digitado, esperado):
    pagina = nova_cor(abrir_editor)
    painel_da_cor(pagina).get_by_text("Onde o cursor estiver").click()
    hexa(pagina).fill("#336699")
    painel_da_cor(pagina).get_by_label("Tolerância").fill(digitado)
    salvar_como(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"][0]["condicoes"][0]["tolerancia"] == esperado


@pytest.mark.parametrize("digitado", ["51", "-1", "", "2.5"])
def test_tolerancia_fora_de_0_a_50_recusa_ao_salvar(abrir_editor, tmp_path, digitado):
    pagina = nova_cor(abrir_editor)
    painel_da_cor(pagina).get_by_text("Onde o cursor estiver").click()
    hexa(pagina).fill("#336699")
    painel_da_cor(pagina).get_by_label("Tolerância").fill(digitado)
    pagina.get_by_label("Nome do fluxo").fill("f")
    pagina.keyboard.press("Control+s")
    recusado(pagina)
    assert not (tmp_path / "fluxos" / "f.json").exists()


def test_o_fluxo_salvo_reabre_com_a_condicao_preenchida(abrir_editor, abrir_marcar):
    pagina = nova_cor(abrir_editor)
    marcar_ponto(pagina, abrir_marcar)
    painel_da_cor(pagina).get_by_label("Tolerância").fill("25")
    salvar_como(pagina)
    outra = pronto(abrir_editor("f"), "f")
    outra.locator("#fila .cartao").first.click()
    expect(painel_da_cor(outra).locator(".ponto-cor")).to_have_text("X 50 · Y 30")
    expect(hexa(outra)).to_have_value("#E00000")
    expect(painel_da_cor(outra).get_by_label("Tolerância")).to_have_value("25")


# ---- Testar agora ----


@pytest.mark.parametrize("pixel,texto", [((0x33, 0x66, 0x99), "Verdadeiro"), ((0x33, 0x66, 0xAA), "Falso")])
def test_testar_agora_com_o_cursor_mostra_verdadeiro_ou_falso(abrir_editor, dispositivo, editor, pixel, texto):
    dispositivo.cursor, dispositivo.cores[(4, 5)] = (4, 5), pixel
    pagina = nova_cor(abrir_editor)
    painel_da_cor(pagina).get_by_text("Onde o cursor estiver").click()
    hexa(pagina).fill("#336699")
    pagina.get_by_role("button", name="Testar agora").click()
    expect(painel_da_cor(pagina).locator(".resultado-teste")).to_have_text(texto)
    assert editor.pedidos == ["abrir", "esconder", "mostrar"]


def test_testar_agora_no_ponto_marcado_le_o_pixel_do_ponto(abrir_editor, abrir_marcar, dispositivo):
    dispositivo.cores[(50, 30)] = (0xE0, 0, 0)
    pagina = nova_cor(abrir_editor)
    marcar_ponto(pagina, abrir_marcar)
    pagina.get_by_role("button", name="Testar agora").click()
    expect(painel_da_cor(pagina).locator(".resultado-teste")).to_have_text("Verdadeiro")


def test_testar_agora_sem_hexadecimal_avisa_e_nao_esconde_o_editor(abrir_editor, editor):
    pagina = nova_cor(abrir_editor)
    painel_da_cor(pagina).get_by_text("Onde o cursor estiver").click()
    pagina.get_by_role("button", name="Testar agora").click()
    expect(pagina.locator("#aviso")).to_be_visible()
    assert editor.pedidos == ["abrir"]
