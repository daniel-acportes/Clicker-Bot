"""O Calcular no editor: o campo da conta, os botões, o erro enquanto se escreve, o destino, o cartão e o salvar."""

from playwright.sync_api import expect

from test_tela_editor import fluxo_salvo, pronto
from test_tela_editor_acoes import adicionar_acao, resumos
from test_tela_editor_decisao import salvar_como, salvo
from test_tela_editor_variaveis import abrir_variaveis, criar_variavel, painel
from test_tela_fluxos import ate


def campo(pagina):
    return pagina.get_by_label("Conta", exact=True)


def com_calcular(abrir_editor):
    pagina = pronto(abrir_editor())
    abrir_variaveis(pagina)
    criar_variavel(pagina, "total", "double", Valor="0")
    criar_variavel(pagina, "n", Valor="3")
    criar_variavel(pagina, "sobe", "int", "Progressiva", Valor_inicial="1", Passo="1")
    criar_variavel(pagina, "nome", "string", Valor="x")
    painel(pagina).get_by_role("button", name="Fechar o painel").click()
    adicionar_acao(pagina, "Calcular")
    return pagina


def test_o_teclado_vira_a_escrita_visual(abrir_editor):
    pagina = com_calcular(abrir_editor)
    campo(pagina).focus()
    pagina.keyboard.type("2*3/4^10")
    expect(campo(pagina)).to_have_value("2×3÷4¹⁰")
    campo(pagina).fill("")
    pagina.keyboard.type("2^0,5")
    expect(campo(pagina)).to_have_value("2^0,5")
    campo(pagina).fill("")
    pagina.keyboard.type("2^3^2")
    expect(campo(pagina)).to_have_value("2³^2")
    for colada in ("2^3^2", "2**3**2"):  # de uma vez, como numa colagem
        campo(pagina).fill(colada)
        expect(campo(pagina)).to_have_value("2³^2")
    campo(pagina).fill("")
    pagina.keyboard.type("2**3")
    expect(campo(pagina)).to_have_value("2³")


def test_os_botoes_montam_a_conta(abrir_editor):
    pagina = com_calcular(abrir_editor)
    for nome in ("Abrir parêntese", "Somar", "Subtrair", "Multiplicar", "Dividir", "Potência", "Fechar parêntese"):
        pagina.get_by_role("button", name=nome, exact=True).click()
    expect(campo(pagina)).to_have_value("(+−×÷^)")
    campo(pagina).fill("2")
    pagina.get_by_role("button", name="Inserir variável").click()
    expect(pagina.get_by_role("listbox")).to_be_visible()
    assert [o.split()[0] for o in pagina.get_by_role("option").filter(has=pagina.locator(".nome-sugestao")).all_inner_texts()] == ["total", "n", "sobe"]
    pagina.keyboard.press("Enter")
    expect(campo(pagina)).to_have_value("2{total}")


def test_o_erro_aparece_enquanto_se_escreve_e_impede_salvar(abrir_editor):
    pagina = com_calcular(abrir_editor)
    erro = pagina.locator("#erro-conta")
    expect(erro).to_be_empty()
    campo(pagina).fill("2+")
    expect(erro).to_contain_text("posição 3")
    salvar_como(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Calcular")
    campo(pagina).fill("2+1")
    expect(erro).to_be_empty()


def test_o_destino_so_oferece_numericas_fixas_o_cartao_mostra_a_conta_e_salva(abrir_editor, tmp_path):
    pagina = com_calcular(abrir_editor)
    destino = pagina.get_by_label("Guardar em")
    assert destino.locator("option").all_inner_texts() == ["Escolha a variável", "total", "n"]
    campo(pagina).fill("({n}+1)×2")
    destino.select_option("total")
    assert resumos(pagina) == ["({n}+1)×2 → total"]
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "calcular", "conta": "({n}+1)×2", "variavel": "total"}]


def test_reabrir_o_painel_mostra_a_conta_e_o_desfazer_a_volta(abrir_editor):
    pagina = com_calcular(abrir_editor)
    pagina.wait_for_function("!agendado")  # o Desfazer já fotografou o bloco novo: digitar antes disso juntaria os dois passos
    campo(pagina).fill("1+1")
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text(["1+1 → ?"])
    pagina.get_by_role("button", name="Calcular. 1+1", exact=False).click()
    expect(campo(pagina)).to_have_value("1+1")
    pagina.get_by_role("button", name="Fechar o painel").click()
    pagina.keyboard.press("Control+z")
    expect(pagina.locator("#fila .resumo-bloco")).to_have_text(["Escreva a conta"])


def test_o_teclado_nao_estraga_um_numero_com_letra_depois_do_expoente(abrir_editor):
    pagina = com_calcular(abrir_editor)
    campo(pagina).focus()
    pagina.keyboard.type("2^1M")
    expect(campo(pagina)).to_have_value("2^1M")
    expect(pagina.locator("#erro-conta")).to_be_empty()


def test_usar_a_conta_da_ai_escolhe_a_variavel_de_texto_e_volta(abrir_editor, tmp_path):
    pagina = com_calcular(abrir_editor)
    origem = pagina.get_by_label("Variável com a conta")
    expect(pagina.get_by_role("radio", name="Escrever a conta")).to_be_checked()
    expect(origem).to_be_hidden()
    pagina.locator("label.chip", has_text="Usar a conta da AI").click()
    expect(campo(pagina)).to_be_hidden()
    assert origem.locator("option").all_inner_texts() == ["Escolha a variável", "nome"] and resumos(pagina) == ["Escolha a conta da AI"]
    origem.select_option("nome")
    pagina.get_by_label("Guardar em").select_option("total")
    assert resumos(pagina) == ["conta em nome → total"]
    salvar_como(pagina)
    salvo(pagina)
    assert fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "calcular", "da_ai": "nome", "variavel": "total"}]
    pagina.locator("label.chip", has_text="Escrever a conta").click()
    expect(origem).to_be_hidden()
    campo(pagina).fill("1+1")
    pagina.keyboard.press("Control+s")
    ate(pagina, lambda: fluxo_salvo(tmp_path, "f")["blocos"] == [{"tipo": "calcular", "conta": "1+1", "variavel": "total"}])
