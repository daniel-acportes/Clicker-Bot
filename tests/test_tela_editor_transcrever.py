"""O Transcrever no editor: o painel, o cartão, o salvar e o aviso de quando o transcritor não foi baixado."""

from playwright.sync_api import expect

from test_tela_editor import fluxo_salvo, pronto
from test_tela_editor_acoes import adicionar_acao, resumos
from test_tela_editor_decisao import salvar_como, salvo
from test_tela_editor_variaveis import abrir_variaveis, criar_variavel, painel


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
    assert principal.pedidos == ["mostrar"] and ["abrir_ia", None] in notificadas()


def test_a_janela_principal_vai_para_a_aba(abrir_parado):
    pagina = abrir_parado()
    pagina.evaluate("() => aoNotificar('abrir_ia', null)")
    expect(pagina.locator("#aba-ia")).to_be_visible()
