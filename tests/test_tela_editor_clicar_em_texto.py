"""A ação "Clicar em" no modo texto, no editor: trocar o modo, o texto, tela inteira ou área marcada, o cartão e o que é salvo."""

from playwright.sync_api import expect

from conftest import salvar
from test_clicar_em_texto import clicar
from test_tela_editor import fluxo_salvo, pronto
from test_tela_editor_acoes import resumos
from test_tela_editor_autocompletar import com_variaveis
from test_tela_editor_clicar_em import TELA, marcar_area, novo, tela  # noqa: F401 (fixture)
from test_tela_editor_clique import salvar_como


def painel(pagina):
    return pagina.locator('[data-tipo="clicar_em"]')


def modo_texto(abrir_editor):
    pagina = novo(abrir_editor)
    pagina.get_by_label("Procurar texto").check(force=True)
    return pagina


def test_o_modo_texto_mostra_o_texto_e_onde_ler_e_esconde_o_print(abrir_editor):
    pagina = modo_texto(abrir_editor)
    expect(pagina.get_by_label("Texto a procurar")).to_be_visible()
    expect(painel(pagina).get_by_label("Tela inteira")).to_be_checked()
    expect(pagina.locator("#area-clicar")).to_be_hidden()
    expect(pagina.get_by_label("Semelhança mínima (%)")).to_be_hidden()
    expect(pagina.get_by_role("button", name="Tirar o print do elemento")).to_be_hidden()
    expect(pagina.get_by_label("Prazo para achar (s)")).to_have_value("10")
    expect(pagina.get_by_label("Esquerdo")).to_be_checked()
    assert resumos(pagina) == ["Escreva o texto"]
    pagina.get_by_label("Procurar imagem").check(force=True)
    expect(pagina.get_by_label("Semelhança mínima (%)")).to_have_value("95")
    expect(pagina.get_by_label("Texto a procurar")).to_be_hidden()
    assert resumos(pagina) == ["Marque a área e tire o print"]


def test_na_tela_inteira_salva_sem_resolucao(abrir_editor, tmp_path):
    pagina = modo_texto(abrir_editor)
    pagina.get_by_label("Texto a procurar").fill("Salvar")
    assert resumos(pagina) == ['Clicar em "Salvar" na tela']
    pagina.get_by_label("Direito").check(force=True)
    pagina.get_by_label("Clique duplo").check(force=True)
    pagina.get_by_label("Prazo para achar (s)").fill("3")
    salvar_como(pagina)
    salvo = fluxo_salvo(tmp_path, "f")
    assert salvo["blocos"] == [clicar("Salvar", botao="right", duplo=True, prazo=3)] and salvo.get("resolucao") is None


def test_na_area_marcada_mostra_a_area_no_cartao_e_salva_com_a_resolucao(abrir_editor, abrir_marcar, tmp_path):
    pagina = modo_texto(abrir_editor)
    pagina.get_by_label("Texto a procurar").fill("Enviar")
    painel(pagina).get_by_label("Área marcada").check(force=True)
    assert resumos(pagina) == ["Marque a área de procura"]
    marcar_area(pagina, abrir_marcar)
    expect(pagina.locator("#area-clicar")).to_have_text("X 50 · Y 30 · 50×40")
    assert resumos(pagina) == ['Clicar em "Enviar" na área em 50, 30']
    salvar_como(pagina)
    salvo = fluxo_salvo(tmp_path, "f")
    assert salvo["blocos"] == [clicar("Enviar", area=[50, 30, 50, 40])] and salvo["resolucao"] == TELA


def test_salvar_recusa_sem_o_texto_com_o_motivo(abrir_editor, tmp_path):
    pagina = modo_texto(abrir_editor)
    pagina.get_by_label("Nome do fluxo").fill("f")
    pagina.keyboard.press("Control+s")
    expect(pagina.locator("#aviso")).to_contain_text("Clicar em")
    expect(pagina.locator("#fila .cartao.recusado")).to_have_count(1)
    assert not (tmp_path / "fluxos" / "f.json").exists()


def test_o_fluxo_salvo_reabre_no_modo_texto(app, abrir_editor):
    app.abrir_editor()
    assert salvar(app, "f", [clicar("Salvar como", area=[100, 100, 400, 300], botao="middle", prazo=7)], resolucao=TELA) is None
    app.fechar_editor()
    pagina = pronto(abrir_editor("f"), "f")
    assert resumos(pagina) == ['Clicar em "Salvar como" na área em 100, 100']
    pagina.locator("#fila .selecionar-bloco").click()
    expect(pagina.get_by_label("Procurar texto")).to_be_checked()
    expect(pagina.get_by_label("Texto a procurar")).to_have_value("Salvar como")
    expect(painel(pagina).get_by_label("Área marcada")).to_be_checked()
    expect(pagina.locator("#area-clicar")).to_have_text("X 100 · Y 100 · 400×300")
    expect(pagina.get_by_label("Do meio")).to_be_checked()
    expect(pagina.get_by_label("Prazo para achar (s)")).to_have_value("7")


def test_chave_no_texto_a_procurar_abre_a_lista_de_variaveis(abrir_editor):
    pagina = com_variaveis(abrir_editor, "Clicar em")
    pagina.get_by_label("Procurar texto").check(force=True)
    campo = pagina.get_by_label("Texto a procurar")
    campo.press_sequentially("ir {no")
    expect(pagina.get_by_role("listbox")).to_be_visible()
    pagina.keyboard.press("Enter")
    expect(campo).to_have_value("ir {nome}")
    assert "ir {nome}" in resumos(pagina)[0]
