"""O Transcrever no editor: o painel, o cartão, o salvar e o aviso de quando o transcritor não foi baixado."""

import pytest
from playwright.sync_api import expect

from test_tela_editor import fluxo_salvo, pronto
from test_tela_editor_acoes import adicionar_acao, resumos
from test_tela_editor_clicar_em import arrastar
from test_tela_editor_decisao import salvar_como, salvo
from test_tela_editor_print_temporario import print_temporario
from test_tela_editor_variaveis import abrir_variaveis, criar_variavel, painel
from test_tela_fluxos import ate

TELA = [640, 360]


def com_transcrever(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "lido", "string", Valor="x")
    criar_variavel(pagina, "n", Valor="3")
    painel(pagina).get_by_role("button", name="Fechar o painel").click()
    adicionar_acao(pagina, "Transcrever")
    return pagina


def test_o_destino_so_oferece_textos_fixos_o_cartao_mostra_e_salva(abrir_editor, transcritor, tmp_path):
    pagina = com_transcrever(abrir_editor)
    destino = pagina.get_by_label("Guardar o texto em")
    assert destino.locator("option").all_inner_texts() == ["Escolha a variável", "lido"]
    assert resumos(pagina) == ["Tela inteira → ?"]
    expect(pagina.locator("#sem-transcritor")).to_be_hidden()
    destino.select_option("lido")
    prazo = pagina.get_by_label("Prazo (min)")
    expect(prazo).to_have_value("5")
    prazo.fill("30")
    assert resumos(pagina) == ["Tela inteira → lido"]
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "transcrever", "onde": "tela", "variavel": "lido", "prazo": 1800}]


def test_o_prazo_fora_do_limite_nao_vale_e_volta_ao_sair_do_campo(abrir_editor, transcritor):
    pagina = com_transcrever(abrir_editor)
    prazo = pagina.get_by_label("Prazo (min)")
    prazo.fill("31")
    prazo.blur()
    expect(prazo).to_have_value("5")


def test_salvar_sem_a_variavel_e_recusado(abrir_editor, transcritor):
    pagina = com_transcrever(abrir_editor)
    salvar_como(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Transcrever: escolha a variável")


def test_sem_o_transcritor_avisa_e_leva_a_tela_de_download_sem_perder_o_fluxo(abrir_editor, principal, notificadas):
    pagina = com_transcrever(abrir_editor)
    aviso = pagina.locator("#sem-transcritor")
    expect(aviso).to_be_visible()
    aviso.get_by_role("button", name="Agora não").click()
    expect(aviso).to_be_hidden()
    assert principal.pedidos == []
    adicionar_acao(pagina, "Transcrever")
    aviso.get_by_role("button", name="Ir para o download").click()
    expect(aviso).to_be_hidden()
    assert resumos(pagina) == ["Tela inteira → ?"] * 2
    ate(pagina, lambda: principal.pedidos)  # o pedido sai depois de o diálogo sumir
    assert principal.pedidos == ["mostrar"] and ["abrir_ia", None] in notificadas()


def test_a_janela_principal_vai_para_a_aba(abrir_parado):
    pagina = abrir_parado()
    pagina.evaluate("() => aoNotificar('abrir_ia', null)")
    expect(pagina.locator("#aba-ia")).to_be_visible()


# ---- a área e o print temporário ----


@pytest.fixture
def tela(dispositivo, png_de_teste):
    dispositivo.imagem, dispositivo.tela = png_de_teste, TELA


def ler(pagina, nome):
    pagina.locator("#painel [data-tipo=transcrever]").get_by_role("radio", name=nome).check(force=True)


def marcar(pagina, abrir_marcar):
    pagina.get_by_role("button", name="Marcar a área", exact=True).click()
    janela = abrir_marcar(iniciar=False)
    expect(janela.locator("html[data-pronto]")).to_be_attached()
    arrastar(janela, (101, 61), (201, 141))
    expect(pagina.locator("#area-transcrever")).to_have_text("X 50 · Y 30 · 50×40")


def test_a_area_marcada_vai_no_cartao_e_salva_com_a_resolucao(abrir_editor, abrir_marcar, transcritor, tela, tmp_path):
    pagina = com_transcrever(abrir_editor)
    expect(pagina.locator("#area-de-leitura")).to_be_hidden()
    expect(pagina.locator("#print-transcrever")).to_be_hidden()
    pagina.get_by_label("Guardar o texto em").select_option("lido")
    ler(pagina, "Área marcada")
    assert resumos(pagina) == ["Marque a área"]
    marcar(pagina, abrir_marcar)
    assert resumos(pagina) == ["Área em 50, 30 → lido"]
    salvar_como(pagina)
    salvo(pagina)
    dados = fluxo_salvo(tmp_path, "f")
    assert dados["blocos"] == [{"tipo": "transcrever", "onde": "area", "variavel": "lido", "prazo": 300, "x": 50, "y": 30, "largura": 50, "altura": 40}]
    assert dados["resolucao"] == TELA


def test_o_print_temporario_inteiro_ou_so_uma_area(abrir_editor, abrir_marcar, transcritor, tela, tmp_path):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "lido", "string", Valor="x")
    painel(pagina).get_by_role("button", name="Fechar o painel").click()
    print_temporario(pagina, "antes")
    adicionar_acao(pagina, "Transcrever")
    pagina.get_by_label("Guardar o texto em").select_option("lido")
    ler(pagina, "Print temporário")
    assert resumos(pagina)[1] == "Escolha o print temporário"
    lista = pagina.locator("#temporario-transcrever")
    assert lista.locator("option").all_inner_texts() == ["Escolha o print", "antes"]
    lista.select_option("antes")
    assert resumos(pagina)[1] == "Print 'antes' → lido"
    salvar_como(pagina)
    salvo(pagina)
    dados = fluxo_salvo(tmp_path, "f")
    assert dados["blocos"][1] == {"tipo": "transcrever", "onde": "print", "temporario": "antes", "variavel": "lido", "prazo": 300}
    assert dados.get("resolucao") is None
    pagina.get_by_label("Só uma área do print").check(force=True)
    assert resumos(pagina)[1] == "Marque a área"
    marcar(pagina, abrir_marcar)
    assert resumos(pagina)[1] == "Print 'antes', área em 50, 30 → lido"
    ler(pagina, "Tela inteira")
    assert resumos(pagina)[1] == "Tela inteira → lido"
    expect(pagina.locator("#area-de-leitura")).to_be_hidden()
