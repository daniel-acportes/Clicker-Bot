r"""Salva em capturas/ prints das telas principais, no escuro e no claro, com dados fictícios.
Fora da suíte; rode com: .venv\Scripts\python -m pytest -q -n 4 tests/capturas.py"""

from datetime import datetime
from pathlib import Path

import pytest
from conftest import salvar

PASTA = Path(__file__).parent.parent / "capturas"
GRAVACAO, FLUXOS = "#lista .selecionar", "#botao-fluxos"
AGENDA, NOVO = "#botao-agendamentos", "#novo-agendamento"
HISTORICO = "#botao-historico"
AGORA = datetime(2026, 12, 4, 7, 0)  # a hora do dispositivo falso; a página a usa também (ver `agendar`)
# o clique no aviso do Windows: o __main__ manda isto à página
AVISO = lambda pagina: pagina.evaluate(  # noqa: E731
    """(async () => { const [a] = await api().agendamentos();
    aoNotificar("agendamento", { id: a.id, ocorrencia: a.proxima, nome: a.nome, hora: a.hora }); })()"""
)
PARTICIONADA = "#lista .particao .selecionar"


def segurar(seletor, destino, titulo=False):
    """Pega o item (ou o título da partição) e o leva até `destino` ((seletor, "antes" | "centro")) sem soltar."""

    def passo(pagina):
        origem = pagina.locator(seletor).first.bounding_box()
        x, y = origem["x"] + origem["width"] / 2, origem["y"] + origem["height"] / 2
        pagina.mouse.move(x, y)
        pagina.mouse.down()
        pagina.mouse.move(x + 14, y + 14, steps=3)
        alvo = pagina.locator(destino[0]).first.bounding_box()
        ax = alvo["x"] + (12 if destino[1] == "antes" else alvo["width"] / 2)
        pagina.mouse.move(ax, alvo["y"] + alvo["height"] / 2, steps=10)

    return passo


def card(nome):
    return lambda pagina: pagina.locator(f"#fila .bloco:has(.titulo-bloco:text-is('{nome}')) .selecionar-bloco").first.click()


def menu_do_cartao(nome):
    def passo(pagina):
        pagina.locator(f"#fila .bloco:has(.titulo-bloco:text-is('{nome}'))").first.hover()
        pagina.get_by_role("button", name=f"Ações de {nome}").first.click()

    return passo


def arrastar_cartao(nome, dx, dy):
    """Pega o cartão, o leva `dx`/`dy` px adiante e não solta (o marcador mostra onde ele entra)."""

    def passo(pagina):
        c = pagina.locator(f"#fila .bloco:has(.titulo-bloco:text-is('{nome}')) .cartao").first.bounding_box()
        x, y = c["x"] + 100, c["y"] + c["height"] / 2
        pagina.mouse.move(x, y)
        pagina.mouse.down()
        pagina.mouse.move(x + dx, y + dy, steps=6)

    return passo


def mudar_o_nome(pagina):
    pagina.get_by_label("Nome do fluxo").fill("Fechamento da semana")
    pagina.get_by_label("Nome do fluxo").press("Tab")


# Telas do editor de fluxos (a segunda janela, editor.html): `EDITOR[tela]` é o fluxo aberto (None: novo), e os passos valem na página dele.
EDITOR = {
    "editor-vazio": None,
    "editor-torre": None,
    "editor-torre-gravacoes": None,
    "editor-torre-acoes": None,
    "editor-acoes": "Fechamento do dia",
    "editor-clique": "Fechamento do dia",
    "editor-transcrever": "Fechamento do dia",
    "editor-transcrever-print": "Fechamento do dia",
    "editor-sem-transcritor": "Fechamento do dia",
    "editor-ai": "Fechamento do dia",
    "editor-ai-novo": "Fechamento do dia",
    "editor-ai-conferencia": "Fechamento do dia",
    "editor-ai-tela": "Fechamento do dia",
    "editor-ai-escolha": "Fechamento do dia",
    "editor-ai-calculo": "Fechamento do dia",
    "editor-calcular-da-ai": "Fechamento do dia",
    "editor-ai-sugerir": "Fechamento do dia",
    "editor-ai-sugestao": "Fechamento do dia",
    "editor-ai-modos": "Fechamento do dia",
    "editor-ai-usar-modo": "Fechamento do dia",
    "editor-ai-salvar-modo": "Fechamento do dia",
    "editor-ai-testando": "Fechamento do dia",
    "editor-ai-teste-respondeu": "Fechamento do dia",
    "editor-ai-teste-duvida": "Fechamento do dia",
    "editor-ai-trocar-modo": "Fechamento do dia",
    "editor-sem-modelo": "Fechamento do dia",
    "editor-calcular": "Fechamento do dia",
    "editor-clicar-em": None,
    "editor-clicar-em-texto": None,
    "editor-torre-fluxos": None,
    "editor-fluxo": None,
    "editor-decisao": "Fechamento do dia",
    "editor-decisao-ramo": "Fechamento do dia",
    "editor-apagar-decisao": "Fechamento do dia",
    "editor-torre-lacos": None,
    "editor-laco": "Fechamento do dia",
    "editor-laco-ate": "Fechamento do dia",
    "editor-variaveis": "Fechamento do dia",
    "editor-variavel-nova": "Fechamento do dia",
    "editor-variavel-array": "Fechamento do dia",
    "editor-variavel-condicao": "Fechamento do dia",
    "editor-variavel-hora": "Fechamento do dia",
    "editor-print-temporario": "Fechamento do dia",
    "editor-condicao-print-temporario": "Fechamento do dia",
    "editor-autocompletar": "Fechamento do dia",
    "editor-fluxo-valores": "Fechamento do dia",
    "editor-selecao": "Fechamento do dia",
    "editor-laco-editavel": "Fechamento do dia",
    "editor-condicao-editavel": "Fechamento do dia",
    "editor-fluxo-editaveis": "Fechamento do dia",
    "editor-icone": None,
    "editor": "Fechamento do dia",
    "editor-painel": "Fechamento do dia",
    "editor-arrastando": "Fechamento do dia",
    "editor-zoom": "Fechamento do dia",
    "editor-cartao-menu": "Fechamento do dia",
    "editor-menu": "Fechamento do dia",
    "editor-recusado": "Fechamento do dia",
    "editor-fechar": "Fechamento do dia",
    "editor-descartar": "Fechamento do dia",
}
MAIS, GRAVACOES_DA_TORRE = lambda pagina: pagina.get_by_role("button", name="Adicionar bloco").click(), lambda pagina: pagina.get_by_role("menuitem", name="Gravações").click()  # noqa: E731
ACOES_DA_TORRE = lambda pagina: pagina.get_by_role("menuitem", name="Ações", exact=True).click()  # noqa: E731
COM_ACOES = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.blocos.push(
      comId({ tipo: "teclas", atalho: { nome: "Ctrl+C", vk: 0x43, modificadores: ["ctrl"] } }), comId({ tipo: "texto", texto: "Olá, ação" }),
      comId({ tipo: "esperar", segundos: 2.5 }), comId({ tipo: "rolar", direcao: "baixo", cliques: 3 }), comId({ tipo: "print" }));
      desenhar(); centralizar({ animar: false }); }"""
)
COM_CLIQUE = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.blocos.push(comId({ tipo: "clique", botao: "right", duplo: true, x: 640, y: 300 }));
      estado.resolucao = [1920, 1080]; desenhar(); centralizar({ animar: false }); }"""
)
COM_CLICAR_EM = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.blocos.push(comId({ tipo: "clicar_em", modo: "imagem", x: 100, y: 200, largura: 400, altura: 300, referencia: null, semelhanca: 95, botao: "left", duplo: false, prazo: 10 }));
      estado.resolucao = [1920, 1080]; desenhar(); centralizar({ animar: false }); }"""
)
COM_CLICAR_EM_TEXTO = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.blocos.push(comId({ tipo: "clicar_em", modo: "texto", texto: "Salvar como", onde: "area", x: 100, y: 200, largura: 400, altura: 300, botao: "left", duplo: false, prazo: 10 }));
      estado.resolucao = [1920, 1080]; desenhar(); centralizar({ animar: false }); }"""
)
COM_TRANSCREVER = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.variaveis = [{ nome: "enunciado", tipo: "string", regra: "fixo", valor: "" }];
      estado.blocos.push(comId({ tipo: "transcrever", onde: "tela", variavel: "enunciado", prazo: 300 })); desenhar(); centralizar({ animar: false }); }"""
)
COM_TRANSCREVER_PRINT = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.variaveis = [{ nome: "enunciado", tipo: "string", regra: "fixo", valor: "" }];
      estado.blocos.push(comId({ tipo: "print", temporario: "questão" }), comId({ tipo: "transcrever", onde: "print", temporario: "questão", x: 100, y: 200, largura: 400, altura: 300, variavel: "enunciado", prazo: 300 }));
      estado.resolucao = [1920, 1080]; desenhar(); centralizar({ animar: false }); }"""
)
COM_AI = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.variaveis = ["lido", "loja", "total"].map((nome) => ({ nome, tipo: "string", regra: "fixo", valor: "" }));
      estado.blocos = [comId({ tipo: "ai", modo: "livre", ler: "lido", contexto: "O texto é um recibo de compra. Ache o nome da loja e o valor total pago.",
        resposta: [{ variavel: "loja", descricao: "o nome da loja" }, { variavel: "total", descricao: "o valor pago, só o número" }], prazo: 300, raciocinio: false, conferir: true, na_duvida: "duvida", abreviacoes: false,
        respondeu: [comId({ tipo: "texto", texto: "{loja}: {total}" })], duvida: [] })]; desenhar(); centralizar({ animar: false }); }"""
)
def modo(nome):
    return lambda pagina: (pagina.locator("#modo-ai").click(), pagina.locator("#lista-de-modos .escolher-modo", has_text=nome).click())


TROCAR_MODO = modo("Que tela é esta?")
MODOS_SALVOS = """() => { modosSalvos = [{ nome: "Prova de história", modo: "escolha" }, { nome: "Recibo de compra", modo: "livre" }]; }"""
AI_NOVO = lambda pagina: (MAIS(pagina), pagina.get_by_role("menuitem", name="AI", exact=True).click())  # noqa: E731


def com_teste_da_ai(resultado):
    """O teste do bloco AI com este `resultado` (JS), ou ainda rodando (None)."""
    return lambda pagina: pagina.evaluate(
        """(r) => { const b = bloco(selecionado); teste = { id: b.id, enviado: comoVaiNoTeste(b), busca: r ? null : 1, resultado: r };
          textoDoTeste.value = "PADARIA SOL\\nTOTAL 9,00\\nDINHEIRO 10,00"; if (r) desenharResultado(r); else andamentoDoTeste.querySelector("span").textContent = "7 s";
          mostrarTeste(); secaoDoTeste.scrollIntoView({ block: "end", behavior: "instant" }); }""", resultado)


def resposta(total, motivo="A loja está no topo, e o total na linha TOTAL.", problema=""):
    return {"valores": [["loja", "PADARIA SOL"], ["total", total]], "motivo": motivo, "problema": problema}


def com_sugestao(resultado):
    """A janela da sugestão com este `resultado` ou ainda sem nenhum (None)."""
    return lambda pagina: pagina.evaluate(
        """(r) => { abrir(modalSugestao); objetivoAi.value = r ? "saber a loja, a data e quanto paguei neste recibo" : ""; if (r) desenharSugestao(sugerido = r); mostrarSugestao(); }""", resultado)


COM_CALCULAR = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.variaveis = [{ nome: "preço", tipo: "double", regra: "fixo", valor: 2.5 }, { nome: "total", tipo: "double", regra: "fixo", valor: 0 }];
      estado.blocos.push(comId({ tipo: "calcular", conta: "({preço}+1)×2²", variavel: "total" })); desenhar(); centralizar({ animar: false }); }"""
)
FLUXOS_DA_TORRE = lambda pagina: pagina.get_by_role("menuitem", name="Fluxos", exact=True).click()  # noqa: E731
COM_FLUXO = lambda pagina: (MAIS(pagina), FLUXOS_DA_TORRE(pagina), pagina.get_by_role("button", name="Adicionar Fechamento do dia", exact=True).click())  # noqa: E731
COM_DECISAO = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { const g = (nome, velocidade = 1, ciclos = 1) => comId({ tipo: "gravacao", nome, velocidade, ciclos });
      estado.blocos.splice(1, 0, comId({ tipo: "decisao", juncao: "ou", condicoes: [{ tipo: "app", app: "excel.exe", negar: false }, { tipo: "app", app: "outlook.exe", negar: true }],
        entao: [g("Relatório", 1, 2), comId({ tipo: "esperar", segundos: 1.5 })], senao: [] }));
      desenhar(); centralizar({ animar: false }); }"""
)
COM_LACO = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { const g = (nome, velocidade = 1, ciclos = 1) => comId({ tipo: "gravacao", nome, velocidade, ciclos });
      estado.blocos.splice(1, 0, comId({ tipo: "repetir_ate", juncao: "e", condicoes: [{ tipo: "app", app: "excel.exe", negar: true }], limite: { voltas: 20 },
        blocos: [g("Relatório", 1, 2), comId({ tipo: "repetir", vezes: 3, blocos: [comId({ tipo: "esperar", segundos: 1.5 })] })] }),
        comId({ tipo: "repetir", vezes: 5, blocos: [] }));
      desenhar(); centralizar({ animar: false }); }"""
)
COM_VARIAVEIS = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.variaveis = [
        { nome: "contador", tipo: "int", regra: "progressivo", inicial: 1, passo: 1, limite: 9 },
        { nome: "preco", tipo: "double", regra: "aleatorio", minimo: 1.5, maximo: 9.99 },
        { nome: "limite", tipo: "int", regra: "fixo", valor: 5 },
        { nome: "prazo", tipo: "date", regra: "progressivo", inicial: "hoje", passo: 7, limite: "31/12/26" },
        { nome: "saida", tipo: "time", regra: "regressivo", inicial: "18:00:00", passo: 15, unidade: "minutos", limite: null },
        { nome: "cliente", tipo: "string", regra: "fixo", valor: "Maria" },
        { nome: "turnos", tipo: "int", regra: "lista", itens: [2, 3, 6, 4, 8, 1] },
        { nome: "roda", tipo: "int", regra: "percorrer", array: "turnos", ordem: "aleatorio" }];
      estado.blocos.splice(1, 0, comId({ tipo: "texto", texto: "Item {contador}" }), comId({ tipo: "proximo", variavel: "contador" }),
        comId({ tipo: "decisao", juncao: "e", condicoes: [{ tipo: "variavel", variavel: "contador", operador: "≥", outra: "limite", negar: false }], entao: [], senao: [] }));
      desenhar(); centralizar({ animar: false }); }"""
)
PAINEL_DE_VARIAVEIS = lambda pagina: (MAIS(pagina), pagina.get_by_role("menuitem", name="Variáveis").click())  # noqa: E731
NOVA_VARIAVEL = lambda pagina: (PAINEL_DE_VARIAVEIS(pagina), pagina.get_by_role("button", name="Nova variável").click(), pagina.get_by_role("radio", name="Progressiva").check())  # noqa: E731
COM_PRINT_TEMPORARIO = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.blocos.splice(1, 0, comId({ tipo: "print", temporario: "antes do envio" }), comId({ tipo: "decisao", juncao: "e",
        condicoes: [{ tipo: "imagem", x: 100, y: 200, largura: 400, altura: 300, temporario: "antes do envio", semelhanca: 95, negar: true }], entao: [], senao: [] }));
      estado.resolucao = [1920, 1080]; desenhar(); centralizar({ animar: false }); }"""
)
AUTOCOMPLETAR = lambda pagina: (pagina.get_by_label("Texto", exact=True).click(), pagina.keyboard.press("End"), pagina.keyboard.type(" de {"))  # noqa: E731
# o fluxo de dentro (ver `VALORES`) com valores próprios no bloco
COM_VALORES = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.blocos.splice(1, 0, comId({ tipo: "fluxo", nome: "Conferir estoque", valores: { cliente: { valor: "Loja Centro" }, quantidade: { minimo: 5, maximo: 20 } } }));
      desenhar(); centralizar({ animar: false }); }"""
)
VALORES = [  # as variáveis do fluxo de dentro de "editor-fluxo-valores": duas editáveis e uma não
    {"nome": "cliente", "tipo": "string", "regra": "fixo", "valor": "Maria", "editavel": True},
    {"nome": "quantidade", "tipo": "int", "regra": "aleatorio", "minimo": 1, "maximo": 10, "editavel": True},
    {"nome": "tentativas", "tipo": "int", "regra": "fixo", "valor": 3},
]
# o fluxo de dentro de "editor-fluxo-editaveis": um laço e uma condição de imagem editáveis (a imagem é a REFERENCIA, posta por `test_captura`)
REFERENCIA = "0123456789abcdef.png"
EDITAVEIS = [
    {"tipo": "repetir", "vezes": 3, "editavel": "tentativas", "blocos": [{"tipo": "texto", "texto": "ok"}]},
    {"tipo": "decisao", "juncao": "e", "entao": [], "senao": [],
     "condicoes": [{"tipo": "imagem", "x": 60, "y": 50, "largura": 200, "altura": 120, "referencia": REFERENCIA, "semelhanca": 95, "negar": False, "editavel": "botao_salvar"}]},
]
AJUSTE = lambda pagina: (  # noqa: E731
    pagina.locator('#lista-fluxos .gravacao[data-nome="Conferir estoque"] .selecionar').click(button="right"),
    pagina.get_by_role("menuitem", name="Ajuste rápido").click(),
)
COM_EDITAVEIS = lambda pagina: pagina.evaluate(  # noqa: E731
    f"""() => {{ estado.blocos.splice(1, 0, comId({{ tipo: "fluxo", nome: "Conferir estoque", lacos: {{ tentativas: {{ vezes: 5 }} }},
        imagens: {{ botao_salvar: {{ x: 300, y: 220, largura: 200, altura: 120, referencia: "{REFERENCIA}" }} }} }}));
      desenhar(); centralizar({{ animar: false }}); }}"""
)
COM_LACO_EDITAVEL = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.blocos.splice(1, 0, comId({ tipo: "repetir_ate", juncao: "e", condicoes: [{ tipo: "app", app: "excel.exe", negar: true }], limite: { voltas: 20 },
        editavel: "tentativas", blocos: [comId({ tipo: "esperar", segundos: 1.5 })] }));
      desenhar(); centralizar({ animar: false }); }"""
)
COM_CONDICAO_EDITAVEL = lambda pagina: pagina.evaluate(  # noqa: E731
    """() => { estado.blocos.splice(1, 0, comId({ tipo: "decisao", juncao: "e", entao: [], senao: [],
        condicoes: [{ tipo: "imagem", x: 100, y: 200, largura: 400, altura: 300, referencia: "0123456789abcdef.png", modo: "existe", semelhanca: 95, negar: false, editavel: "botao_salvar" }] }));
      estado.resolucao = [1920, 1080]; desenhar(); centralizar({ animar: false }); }"""
)


def caixa(lista, soltar=False):
    """Arrasta com o botão direito do canto de cima à esquerda do primeiro item (`lista`: o seletor dos itens) até o meio do segundo; sem soltar,
    a caixa aparece; soltando, fica a Seleção."""

    def passo(pagina):
        pagina.wait_for_timeout(400)  # a aba ou o editor terminam de entrar
        um, dois = (pagina.locator(lista).nth(i).bounding_box() for i in (0, 1))
        pagina.mouse.move(um["x"] - 30, um["y"] - 24)
        pagina.mouse.down(button="right")
        pagina.mouse.move(dois["x"] + dois["width"] / 2, dois["y"] + dois["height"] / 2, steps=8)
        if soltar:
            pagina.mouse.up(button="right")
            pagina.mouse.move(5, 5)

    return passo


LACOS_DA_TORRE = lambda pagina: pagina.get_by_role("menuitem", name="Laços").click()  # noqa: E731
RAMO_SENAO = lambda pagina: pagina.evaluate("() => { selecionarRamo(estado.blocos[1].id, 'senao'); }")  # noqa: E731
SALVAR = lambda pagina: (pagina.get_by_role("button", name="Mais ações").click(), pagina.get_by_role("menuitem", name="Salvar").click())  # noqa: E731
EDITOR_TELAS = {
    "editor-vazio": [],
    "editor-torre": [MAIS],
    "editor-torre-gravacoes": [MAIS, GRAVACOES_DA_TORRE],
    "editor-torre-acoes": [MAIS, ACOES_DA_TORRE],
    "editor-acoes": [COM_ACOES, card("Teclas")],
    "editor-clique": [COM_CLIQUE, card("Clique")],
    "editor-clicar-em": [COM_CLICAR_EM, card("Clicar em")],
    "editor-clicar-em-texto": [COM_CLICAR_EM_TEXTO, card("Clicar em")],
    "editor-transcrever": [COM_TRANSCREVER, card("Transcrever")],
    "editor-transcrever-print": [COM_TRANSCREVER_PRINT, card("Transcrever")],
    "editor-sem-transcritor": [MAIS, ACOES_DA_TORRE, lambda pagina: pagina.get_by_role("button", name="Adicionar Transcrever").click(), lambda pagina: pagina.locator("#sem-transcritor").wait_for()],
    "editor-ai": [COM_AI, card("AI")],
    "editor-ai-tela": [COM_AI, card("AI"), TROCAR_MODO, lambda pagina: pagina.locator("#trocar-modo .principal").click(), lambda pagina: pagina.locator("#respostas-ai .condicao:only-child .variavel-da-resposta select").select_option("loja"),
                       lambda pagina: pagina.locator("#nova-resposta").scroll_into_view_if_needed()],
    "editor-ai-trocar-modo": [COM_AI, card("AI"), TROCAR_MODO],
    "editor-ai-conferencia": [COM_AI, card("AI"), lambda pagina: pagina.locator("#painel [data-tipo=ai] > .dica:not([id])").scroll_into_view_if_needed()],
    "editor-ai-escolha": [COM_AI, card("AI"), modo("Múltipla escolha"), lambda pagina: pagina.locator("#trocar-modo .principal").click(),
                          lambda pagina: pagina.locator("#respostas-ai .condicao:only-child .variavel-da-resposta select").select_option("loja"), lambda pagina: pagina.locator("#nova-resposta").scroll_into_view_if_needed()],
    "editor-ai-calculo": [COM_AI, card("AI"), modo("Texto em cálculo"), lambda pagina: pagina.locator("#trocar-modo .principal").click(),
                          lambda pagina: pagina.locator("#respostas-ai .condicao:only-child .variavel-da-resposta select").select_option("total"), lambda pagina: pagina.locator("#abreviacoes-ai").scroll_into_view_if_needed()],
    "editor-calcular-da-ai": [COM_CALCULAR, card("Calcular"), lambda pagina: pagina.locator("label.chip", has_text="Usar a conta da AI").click()],
    "editor-ai-sugerir": [COM_AI, card("AI"), com_sugestao(None)],
    "editor-ai-sugestao": [COM_AI, card("AI"), com_sugestao({"contexto": "O texto é um recibo de compra. Ache a loja, a data e o valor pago, já com o desconto. Se não for um recibo, avise que faltam dados.",
                           "pergunta": "o recibo pode trazer mais de uma compra?", "trocadas": {"total_2": "total"},
                           "novas": [{"nome": "data", "tipo": "date", "regra": "fixo", "valor": "hoje"}, {"nome": "total_2", "tipo": "double", "regra": "fixo", "valor": 0}],
                           "resposta": [{"variavel": "loja", "descricao": "o nome da loja"}, {"variavel": "data", "descricao": "a data da compra"}, {"variavel": "total_2", "descricao": "o valor pago"}]})],
    "editor-ai-modos": [COM_AI, card("AI"), lambda pagina: (pagina.evaluate(MODOS_SALVOS), pagina.locator("#modo-ai").click())],
    "editor-ai-usar-modo": [COM_AI, card("AI"), lambda pagina: pagina.evaluate("""() => { trocarDeModo("Recibo de compra", doModo("livre"),
        [{ nome: "data", tipo: "date", regra: "fixo", valor: "hoje" }, { nome: "total_2", tipo: "double", regra: "fixo", valor: 0 }], { total_2: "total" }); }""")],
    "editor-ai-salvar-modo": [COM_AI, card("AI"), lambda pagina: pagina.locator("#salvar-modo").click()],
    "editor-ai-testando": [COM_AI, card("AI"), com_teste_da_ai(None)],
    "editor-ai-teste-respondeu": [COM_AI, card("AI"), com_teste_da_ai({"ramo": "respondeu", "porque": "", "segundos": 12.4, "respostas": [resposta("9,00")] * 3})],
    "editor-ai-teste-duvida": [COM_AI, card("AI"), com_teste_da_ai({"ramo": "duvida", "porque": "as respostas não bateram, total = “9,00” / “10,00” / “9,00”", "segundos": 31.2,
                               "lido": "PADARIA SOL\nTOTAL 9,00\nDINHEIRO 10,00", "respostas": [resposta("9,00"), resposta("10,00", "O valor pago foi em dinheiro."), resposta("9,00")]})],
    "editor-ai-novo": [AI_NOVO, lambda pagina: pagina.locator("#sem-transcritor .cancelar").click()],
    "editor-sem-modelo": [AI_NOVO, lambda pagina: pagina.locator("#sem-transcritor").wait_for()],
    "editor-calcular": [COM_CALCULAR, card("Calcular")],
    "editor-torre-fluxos": [MAIS, FLUXOS_DA_TORRE],
    "editor-fluxo": [COM_FLUXO, card("Fechamento do dia")],
    "editor-decisao": [COM_DECISAO, card("Decisão")],
    "editor-decisao-ramo": [COM_DECISAO, RAMO_SENAO],
    "editor-apagar-decisao": [COM_DECISAO, menu_do_cartao("Decisão"), ".acao.destrutiva"],
    "editor-torre-lacos": [MAIS, LACOS_DA_TORRE],
    "editor-laco": [COM_LACO],
    "editor-laco-ate": [COM_LACO, card("Repetir até")],
    "editor-variaveis": [COM_VARIAVEIS, PAINEL_DE_VARIAVEIS],
    "editor-variavel-nova": [COM_VARIAVEIS, NOVA_VARIAVEL, ("#variavel-nome", "contador"), lambda pagina: pagina.get_by_role("button", name="Salvar variável").click()],
    "editor-variavel-array": [COM_VARIAVEIS, PAINEL_DE_VARIAVEIS, lambda pagina: (pagina.get_by_role("button", name="Nova variável").click(), pagina.get_by_role("radio", name="Lista").check()), ("#variavel-nome", "pares"), ("#v-itens", "2\n4\n6")],
    "editor-variavel-condicao": [COM_VARIAVEIS, card("Decisão")],
    "editor-variavel-hora": [COM_VARIAVEIS, NOVA_VARIAVEL, lambda pagina: pagina.get_by_label("Tipo", exact=True).select_option("time"), ("#variavel-nome", "abertura")],
    "editor-print-temporario": [COM_PRINT_TEMPORARIO, card("Print")],
    "editor-condicao-print-temporario": [COM_PRINT_TEMPORARIO, card("Decisão")],
    "editor-autocompletar": [COM_VARIAVEIS, card("Digitar"), AUTOCOMPLETAR],
    "editor-fluxo-valores": [COM_VALORES, card("Conferir estoque")],
    "editor-selecao": [caixa("#fila > .bloco > .cartao")],
    "editor-laco-editavel": [COM_LACO_EDITAVEL, card("Repetir até"), lambda pagina: pagina.locator("#nome-laco-editavel").scroll_into_view_if_needed()],
    "editor-condicao-editavel": [COM_CONDICAO_EDITAVEL, card("Decisão"), lambda pagina: pagina.locator(".parte-editavel .dica").scroll_into_view_if_needed()],
    "editor-fluxo-editaveis": [COM_EDITAVEIS, card("Conferir estoque"),
                               lambda pagina: pagina.locator("#valores-proprios .valor-proprio .escolher-teclas").last.scroll_into_view_if_needed()],
    "editor-icone": ["#trocar-icone"],
    "editor": [],
    "editor-painel": [card("Relatório")],
    "editor-arrastando": [arrastar_cartao("Abrir planilha", 90, 150)],
    "editor-zoom": [lambda pagina: (pagina.mouse.move(80, 400), pagina.keyboard.down("Control"), pagina.mouse.wheel(0, 250), pagina.keyboard.up("Control"), pagina.mouse.move(80, 700))],
    "editor-cartao-menu": [menu_do_cartao("Abrir planilha")],
    "editor-menu": ["#abrir-menu"],
    "editor-recusado": [lambda pagina: pagina.evaluate("() => { estado.blocos.push(comId({ tipo: 'gravacao', nome: 'Sumiu', velocidade: 1, ciclos: 1 })); desenhar(); }"), SALVAR],
    "editor-fechar": [mudar_o_nome, lambda pagina: pagina.evaluate("() => { pedirFechar(); }")],
    "editor-descartar": [mudar_o_nome, "#abrir-menu", ".acao.destrutiva"],
}
TELAS_DO_EDITOR = set(EDITOR)

# A janela de marcar na tela (marcar.html), sobre um print de mentira de 1280×540: com a lupa junto do cursor e, depois, no meio de um arrasto.
MARCAR = {
    "marcar": [lambda pagina: pagina.mouse.move(121, 92)],
    "marcar-area": [lambda pagina: (pagina.mouse.move(300, 130), pagina.mouse.down(), pagina.mouse.move(760, 340, steps=8))],
}

IA = lambda pagina: (pagina.get_by_role("tab", name="Inteligência artificial").click(), pagina.locator("[data-item=transcritor] .estado").get_by_text("Não baixado").wait_for())


NOS_MODELOS = lambda pagina: pagina.locator("[data-item=gpt-oss-20b]").scroll_into_view_if_needed()  # noqa: E731


def modelos_ia(**itens):
    """O evento com o estado de cada item: `transcritor`, `q9`, `q4` ou `oss`; os outros ficam como o App os diz."""
    ids = {"q9": "qwen3.5-9b", "q4": "qwen3.5-4b", "oss": "gpt-oss-20b"}
    trocas = {ids.get(k, k): v for k, v in itens.items()}
    return lambda pagina: pagina.evaluate("""async (t) => { const d = await api().inteligencia_artificial();
      Object.assign(d.transcritor, t.transcritor); for (const m of d.modelos) Object.assign(m, t[m.id]); aoNotificar("modelos", d); }""", trocas)


# Nome do print e os passos que levam até a tela: clique (seletor) ou digitação ((seletor, texto)).
TELAS = {
    "gravacoes": [GRAVACAO],
    "menu": [GRAVACAO, "#lista .engrenagem"],
    "editar": [GRAVACAO, "#lista .engrenagem", "[data-acao=editar]"],
    "editar-busca": [GRAVACAO, "#lista .engrenagem", "[data-acao=editar]", ("#editar input[type=search]", "casa"), "#editar .ic"],
    "excluir": [GRAVACAO, "#lista .engrenagem", "[data-acao=excluir]"],
    "executar": [GRAVACAO, "#executar"],
    "fluxo-parada": [lambda pagina: pagina.evaluate("aoNotificar('ponto', { nome: 'Fechamento do dia', gravacao: 2, total: 5 })")],
    "executar-tempo": [GRAVACAO, "#executar", "#ajustes label:has-text('Tempo')"],
    "nomear": [lambda pagina: pagina.evaluate("() => { nomear(); }")],
    "descartar": [lambda pagina: pagina.evaluate("() => { nomear(); }"), lambda pagina: pagina.keyboard.press("Escape")],
    "substituir": [lambda pagina: pagina.evaluate("() => { substituir('Relatório'); }")],
    "ia-vazia": [IA],
    "ia-baixando": [IA, modelos_ia(transcritor=dict(estado="baixando", progresso=37, ocupa=684_000_000))],
    "ia-pronta": [IA, modelos_ia(transcritor=dict(estado="pronto", ocupa=1_848_731_113))],
    "ia-modelo-baixando": [IA, modelos_ia(q9=dict(estado="baixando", progresso=62, ocupa=3_840_000_000)), NOS_MODELOS],
    "ia-modelos-prontos": [IA, modelos_ia(transcritor=dict(estado="pronto", ocupa=1_817_539_296), q9=dict(estado="pronto", ocupa=6_169_341_984, em_uso=False), oss=dict(estado="pronto", ocupa=12_109_566_624, em_uso=True, nivel="medio")), NOS_MODELOS],
    "ia-memoria": [IA, modelos_ia(q9=dict(grande=True), oss=dict(grande=True)), NOS_MODELOS],
    "ia-erro": [IA, modelos_ia(transcritor=dict(estado="erro", erro="A internet caiu ou o servidor não respondeu. Baixe de novo para continuar de onde parou.", ocupa=684_000_000))],
    "ia-apagar": [IA, modelos_ia(transcritor=dict(estado="pronto", ocupa=1_848_731_113)), "[data-item=transcritor] .apagar-modelo"],
    "temas": ["#abrir-temas"],
    "atalhos": ["#abrir-atalhos"],
    "atalhos-gravar-em": ["#abrir-atalhos"],  # com dois modos aceitos e o menor escolhido (ver test_captura)
    "atualizar": [lambda pagina: pagina.evaluate("aoNotificar('atualizacao', { versao: '9.9.0' })"), "#abrir-atualizacao"],
    "fluxos": [FLUXOS, "#lista-fluxos .selecionar"],
    # com mais fluxos (ver `test_captura`): a caixa do botão direito no meio do arrasto e, solta, a barra da Seleção
    "fluxos-selecao": [FLUXOS, caixa("#lista-fluxos .gravacao .tile")],
    "fluxos-barra-selecao": [FLUXOS, caixa("#lista-fluxos .gravacao .tile", soltar=True)],
    # com partições (ver `particionar`): uma gravação sem partição, Trabalho, Casa e Estudos vazia
    "particoes": [GRAVACAO],
    "particoes-trilha": ["#aba-gravacoes .trilha button:has-text('Casa')"],
    "particoes-fluxos": [FLUXOS],
    "editar-particao": [PARTICIONADA, "#lista .particao .engrenagem", "[data-acao=editar]"],
    "editar-particao-nova": [PARTICIONADA, "#lista .particao .engrenagem", "[data-acao=editar]", ("#editar select", "select", " nova"), ("#editar .nova-particao", "Estudos 2")],
    # arrastando (ver `particionar`): o item levantado, o marcador e a partição de destino tracejada; depois, o título de uma partição
    "particoes-arrastar": [segurar("#lista .gravacao[data-nome='Baixar notas']", ("#lista .gravacao[data-nome='Relatório']", "antes"))],
    "particoes-arrastar-vazia": [segurar("#lista .gravacao[data-nome='Baixar notas']", ("#lista .particao.vazia", "centro"))],
    "particoes-arrastar-titulo": [segurar("#lista .particao[data-particao='Casa'] .renomear-particao", ("#lista .particao[data-particao='Trabalho'] .renomear-particao", "centro"))],
    "renomear-particao": ["#lista .particao:not(.vazia) .renomear-particao"],
    "excluir-particao": ["#lista .particao.vazia .excluir-particao"],
    # o "+" das abas: a partição nova com o nome em edição e, depois, recusada por nome repetido
    "particao-nova": ["#aba-gravacoes .mais-particao", ("#lista .nome-particao", "Clientes")],
    "particao-nova-repetida": ["#aba-gravacoes .mais-particao", ("#lista .nome-particao", "Casa"), lambda pagina: pagina.keyboard.press("Enter")],
    # com agendamentos (ver `agendar`): um ligado, um de data, um pausado só desta vez e um desligado
    "agendamentos": [AGENDA],
    "agendamento-novo": [AGENDA, NOVO, "#agendamento .dias-semana label:has-text('Seg')", "#agendamento .alvos .opcao"],
    "agendamento-tempo": [AGENDA, NOVO, "#agendamento label:has-text('Tempo')", "#agendamento .alvos .opcao"],
    "agendamento-data": [AGENDA, NOVO, "#agendamento label:has-text('Data única')", "#agendamento .dia[data-data='2026-12-12']"],
    "agendamento-desligar": [AGENDA, ".agendamento:has(.hora:text('07:30')) .chave"],
    "agendamento-aviso": [AVISO],
    "agendamento-excluir": [AGENDA, ".agendamento:has(.hora:text('09:00')) .abrir", "#agendamento .excluir-agendamento"],
    # com execuções (ver `historiar`): duas boas, uma com erro, uma interrompida e uma sem fotos; "historico-vazio" não tem nenhuma
    "historico": [HISTORICO],
    "historico-vazio": [HISTORICO],
    "historico-execucao": [HISTORICO, ".execucao:has-text('Fechamento do dia')"],
    "historico-sem-fotos": [HISTORICO, ".execucao:has-text('Relatório')"],
    "exportar": ["#abrir-exportar", "#exportar .opcao", "#exportar .opcao >> nth=4", ("#exportar input[name=nome]", "Rotinas da loja")],
    "exportar-todos": ["#abrir-exportar", "#exportar .marcar-todos"],
    "exportar-erro": ["#abrir-exportar", ("#exportar input[name=nome]", "Rotinas"), "#exportar .principal"],
    "importar-aviso": [lambda pagina: pagina.evaluate("() => { perguntarImportacao([{ tipo: 'gravacao', nome: 'Relatório' }, { tipo: 'fluxo', nome: 'Fechamento do dia' }]); }")],
    "historico-apagar": [HISTORICO, "#apagar-historico"],
    # com "Conferir estoque" de variáveis, laços e condição editáveis (ver `test_captura`): o popup e, rolado, o fim dele
    "ajuste-rapido": [FLUXOS, AJUSTE],
    "ajuste-rapido-fim": [FLUXOS, AJUSTE, "#ajuste .trilha-rolagem button >> nth=-1"],
    "ajuste-rapido-condicao": [FLUXOS, AJUSTE, "#ajuste .trilha-rolagem button:has-text('botao_salvar')"],
}
TELAS |= EDITOR_TELAS | MARCAR
# Cada janela (<dialog>) do index.html e do editor.html e a tela acima que a mostra.
JANELAS = {
    "ajuste": "ajuste-rapido",
    "atualizacao": "atualizar",
    "nomear": "nomear",
    "ajustes": "executar",
    "descartar": "descartar",
    "substituir": "substituir",
    "editar": "editar",
    "renomear-particao": "renomear-particao",
    "excluir": "excluir",
    "icone": "editor-icone",
    "apagar-decisao": "editor-apagar-decisao",
    "fechar-editor": "editor-fechar",
    "descartar-editor": "editor-descartar",
    "marcar": "marcar",
    "agendamento": "agendamento-novo",
    "parada": "fluxo-parada",
    "desligar": "agendamento-desligar",
    "aviso-agendamento": "agendamento-aviso",
    "ver-execucao": "historico-execucao",
    "apagar": "historico-apagar",
    "atalhos": "atalhos",
    "temas": "temas",
    "exportar": "exportar",
    "substituir-importacao": "importar-aviso",
    "apagar-modelo": "ia-apagar",
    "sem-transcritor": "editor-sem-transcritor",
    "trocar-modo": "editor-ai-trocar-modo",
    "sugestao-ai": "editor-ai-sugestao",
    "nomear-modo": "editor-ai-salvar-modo",
}
COM_PARTICOES = {t for t in TELAS if "particao" in t or "particoes" in t or t == "exportar"}
COM_AGENDAMENTOS = {t for t in TELAS if t.startswith("agendamento")}
COM_HISTORICO = {t for t in TELAS if t.startswith("historico") and t != "historico-vazio"}
ESTREITAS = {  # a trilha estoura e ganha as setas; arrastando, a janela é alta para caber tudo sem rolar
    "particoes-trilha": {"width": 560, "height": 720},
    **{t: {"width": 1000, "height": 1300} for t in TELAS if t.startswith("particoes-arrastar")},
}


def particionar(app, tela):
    """Gravações: Backup sem partição, duas em Trabalho, uma em Casa e Estudos vazia. Fluxos: um em Rotinas e Mensais vazia."""
    app.renomear("Abrir planilha", "Abrir planilha", None, "Trabalho")
    app.renomear("Relatório", "Relatório", None, "Trabalho")
    app.renomear("Baixar notas", "Baixar notas", None, "Casa")
    app.renomear("Backup", "Backup", None, "Estudos")
    app.renomear("Backup", "Backup", None, None)
    extras = ["Planejamento trimestral", "Contas a pagar", "Revisão semanal"] if tela == "particoes-trilha" else []
    for i, nome in enumerate(extras):
        app.renomear("Backup", "Backup", None, nome)
        app.renomear("Backup", "Backup", None, None)
    salvar(app, "Fechamento do dia", [{"nome": "Abrir planilha", "velocidade": 1, "ciclos": 1}, {"nome": "Relatório", "velocidade": 1, "ciclos": 1}], "Fechamento do dia", None, "Rotinas")
    salvar(app, "Abertura", [{"nome": "Abrir planilha", "velocidade": 1, "ciclos": 1}], None, None, None)
    salvar(app, "Temporário", [{"nome": "Abrir planilha", "velocidade": 1, "ciclos": 1}], None, None, "Mensais")
    app.excluir_fluxo("Temporário")


def agendar(app):
    """07:30 nos dias úteis (ligado), 09:00 de uma data (ligado), 18:30 pausado só hoje e 22:00 nos fins de semana (desligado)."""
    base = {"data": None, "repeticoes": 1, "antecedencia": 5}
    for dados in (
        {"hora": "07:30", "dias": [0, 1, 2, 3, 4], "tipo": "gravacao", "nome": "Abrir planilha"},
        {"hora": "09:00", "dias": None, "data": "2026-12-11", "tipo": "gravacao", "nome": "Relatório", "repeticoes": 3},
        {"hora": "18:30", "dias": [0, 2, 4], "tipo": "fluxo", "nome": "Fechamento do dia"},
        {"hora": "22:00", "dias": [5, 6], "tipo": "gravacao", "nome": "Baixar notas", "repeticoes": None, "tempo": 5400},
    ):
        assert app.salvar_agendamento(base | dados) is None
    ids = [a["id"] for a in app.agendamentos()]
    app.pular_agendamento(ids[2])
    app.ligar_agendamento(ids[3], False)


TELA_FALSA = """<body style="margin:0;width:1280px;height:540px;background:linear-gradient(135deg,#1f2a44,#3b4f7a);font:14px sans-serif">
<div style="position:absolute;left:60px;top:50px;width:640px;height:380px;background:#f4f4f4;border-radius:8px;box-shadow:0 8px 30px #0008">
<div style="height:30px;background:#dcdcdc;border-radius:8px 8px 0 0"></div>
<div style="padding:24px;color:#333"><b style="font-size:20px">Planilha de fechamento</b>
<div style="margin-top:18px;height:14px;width:80%;background:#ddd"></div><div style="margin-top:12px;height:14px;width:60%;background:#ddd"></div>
<div style="margin-top:12px;height:14px;width:70%;background:#ddd"></div><div style="margin-top:12px;height:14px;width:40%;background:#ddd"></div></div></div>
<div style="position:absolute;left:0;right:0;bottom:0;height:36px;background:#101828"></div></body>"""


def historiar(criar_execucao, jpegs, navegador):
    """Uma foto de tela falsa (1280×540) e as execuções: a aberta tem cliques nas duas primeiras fotos."""
    pagina = navegador.new_page(viewport={"width": 1280, "height": 540})
    pagina.set_content(TELA_FALSA)
    (jpegs / "tela.jpg").write_bytes(pagina.screenshot(type="jpeg", quality=90))
    pagina.close()
    fotos = [(float(i), c, "tela") for i, c in enumerate([[(1000, 300), (300, 700)], [(1400, 160)], [], [], []])]
    criar_execucao("2026-12-04_07-30-00-000", nome="Fechamento do dia", tipo="fluxo", inicio="2026-12-04T07:30:00", duracao=4.0, fotos=fotos,
                   linhas=[{"tempo": 0.4, "texto": "Decisão: chrome.exe aberto → verdadeiro, seguiu pelo ENTÃO", "resultado": True, "ramo": "entao"},
                           {"tempo": 2.1, "texto": "Decisão: texto \"Salvo\" na tela → falso, seguiu pelo SENÃO", "resultado": False, "ramo": "senao"},
                           {"tempo": 3.6, "texto": "Repetir até: saiu depois de 3 voltas", "resultado": None, "ramo": None},
                           {"tempo": 3.8, "texto": "AI: loja = “Padaria Sol” → RESPONDEU. Motivo: o nome está no topo do recibo.", "resultado": None, "ramo": "respondeu"},
                           {"tempo": 3.9, "texto": "AI: faltam dados no texto → EM DÚVIDA. Motivo: a data não aparece.", "resultado": None, "ramo": "duvida"}])
    criar_execucao("2026-12-04_06-00-00-000", nome="Abrir planilha", inicio="2026-12-04T06:00:00", duracao=72.0, agendado=True, fotos=fotos[:2])
    criar_execucao("2026-12-03_18-00-00-000", nome="Relatório", inicio="2026-12-03T18:00:00", duracao=3.0, resultado="erro", motivo="Não foi possível mover o mouse.")
    criar_execucao("2026-12-03_09-00-00-000", nome="Baixar notas", inicio="2026-12-03T09:00:00", duracao=None, resultado="interrompida", motivo="O app foi fechado durante a execução.")


@pytest.mark.parametrize("modo", ["dark", "light"])
@pytest.mark.parametrize("tela", TELAS)
def test_captura(abrir_parado, abrir_editor, abrir_marcar, criar, criar_fluxo, criar_execucao, jpegs, navegador, app, dispositivo, tela, modo):
    for nome in ("Abrir planilha", "Baixar notas", "Relatório", *(["Backup"] if tela in COM_PARTICOES else [])):
        criar(nome)
    criar_fluxo("Fechamento do dia", ["Abrir planilha", "Relatório"])
    if tela.startswith("ajuste-rapido"):
        laco = {"tipo": "repetir_ate", "condicoes": [{"tipo": "app", "app": "notepad.exe", "negar": False}], "juncao": "e", "limite": {"segundos": 30}, "editavel": "espera_maxima", "blocos": []}
        quadro = navegador.new_page(viewport={"width": 1280, "height": 540})
        quadro.set_content(TELA_FALSA)
        app._rascunho.mkdir(exist_ok=True)
        (app._rascunho / REFERENCIA).write_bytes(quadro.screenshot(type="png", clip={"x": 60, "y": 50, "width": 200, "height": 120}))
        quadro.close()
        blocos = [{"tipo": "texto", "texto": "{cliente} {quantidade}"}, *EDITAVEIS, laco]
        assert salvar(app, "Conferir estoque", blocos, resolucao=[1920, 1080], variaveis=VALORES) is None
    if tela.startswith("fluxos-"):
        criar_fluxo("Abertura", ["Abrir planilha"])
        criar_fluxo("Conferir estoque", ["Relatório"])
    if tela in COM_PARTICOES:
        particionar(app, tela)
    if tela == "atalhos-gravar-em":
        dispositivo.aceitos = [[1920, 1080], [1600, 900]]
        app.salvar_gravar_em([1600, 900])
    if tela in COM_AGENDAMENTOS:
        agendar(app)
    if tela in COM_HISTORICO:
        historiar(criar_execucao, jpegs, navegador)
    if tela in MARCAR:  # a janela de marcar: o print de mentira como a tela de agora
        quadro = navegador.new_page(viewport={"width": 1280, "height": 540})
        quadro.set_content(TELA_FALSA)
        dispositivo.imagem, dispositivo.tela = quadro.screenshot(type="png"), [1280, 540]
        quadro.close()
        pagina = abrir_marcar(color_scheme=modo, viewport={"width": 1280, "height": 540})
        pagina.wait_for_selector("html[data-theme][data-pronto]")
    elif tela in TELAS_DO_EDITOR:  # a segunda janela: a página do editor, com o fluxo (ou vazia)
        item = lambda nome, velocidade, ciclos: {"nome": nome, "velocidade": velocidade, "ciclos": ciclos}  # noqa: E731
        if tela == "editor-fluxo-editaveis":  # a imagem do fluxo de dentro e a do valor próprio, um recorte da tela falsa
            quadro = navegador.new_page(viewport={"width": 1280, "height": 540})
            quadro.set_content(TELA_FALSA)
            recorte = quadro.screenshot(type="png", clip={"x": 60, "y": 50, "width": 200, "height": 120})
            quadro.close()
            app._rascunho.mkdir(exist_ok=True)
            (app._rascunho / REFERENCIA).write_bytes(recorte)
            assert salvar(app, "Conferir estoque", EDITAVEIS, resolucao=[1920, 1080]) is None
            (app._rascunho / REFERENCIA).write_bytes(recorte)  # o salvar a levou para a pasta do de dentro
        if tela == "editor-fluxo-valores":
            assert salvar(app, "Conferir estoque", [{"tipo": "texto", "texto": "{cliente}"}], variaveis=VALORES) is None
        salvar(app, "Fechamento do dia", [item("Abrir planilha", 1, 1), item("Relatório", 2.5, 3), item("Baixar notas", 1, None), item("Abrir planilha", 0.5, 2)], "Fechamento do dia", "bolt")
        pagina = abrir_editor(EDITOR[tela], color_scheme=modo)
        pagina.wait_for_selector("html[data-theme]")
        pagina.wait_for_timeout(200)
    else:
        pagina = abrir_parado(color_scheme=modo, viewport=ESTREITAS.get(tela, {"width": 1000, "height": 720}))
    if tela in COM_AGENDAMENTOS:
        pagina.clock.set_fixed_time(AGORA)  # a página mostra "falta quanto" e o calendário a partir da hora dela
    for passo in TELAS[tela]:
        if callable(passo):
            passo(pagina)
        elif isinstance(passo, tuple) and len(passo) == 3:  # (seletor, "select", valor): escolhe a opção
            pagina.locator(passo[0]).select_option(passo[2])
        elif isinstance(passo, tuple):  # (seletor, texto): digita no campo
            pagina.locator(passo[0]).fill(passo[1])
        else:
            pagina.locator(passo).first.click()
    if tela == "agendamentos":
        pagina.mouse.move(960, 300)  # sem o rótulo da aba sobre o primeiro cartão
    pagina.wait_for_timeout(200)  # a grade de ícones chega do App um instante depois
    for janela in (j for j, t in JANELAS.items() if t == tela):
        assert pagina.locator(f"dialog#{janela}[open]").count() == 1, f"o print {tela} não mostra a janela {janela}"
    pagina.screenshot(path=PASTA / f"{tela}-{'escuro' if modo == 'dark' else 'claro'}.png", animations="disabled")
