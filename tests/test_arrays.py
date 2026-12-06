"""Arrays: lista digitada, junção de arrays, variável que percorre um array, e o que é recusado ao salvar, apagar e renomear."""

import pytest

from conftest import salvar
from test_decisao import decisao, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)
from test_variaveis import compara, digitar, fixa, proximo, rodar  # noqa: F401 (fixture)


def lista(nome="a", itens=(2, 3, 6), tipo="int"):
    return {"nome": nome, "tipo": tipo, "regra": "lista", "itens": list(itens)}


def juncao(nome="j", arrays=("a", "b"), tipo="int"):
    return {"nome": nome, "tipo": tipo, "regra": "juncao", "arrays": list(arrays)}


def percorre(nome="n", array="a", ordem="progressivo", tipo="int"):
    return {"nome": nome, "tipo": tipo, "regra": "percorrer", "array": array, "ordem": ordem}


def recusado(app, *variaveis, blocos=None):
    return salvar(app, "f", blocos or [texto("a")], variaveis=list(variaveis))


# ---- a lista digitada ----


def test_lista_de_cada_tipo_e_aceita_e_vai_ao_arquivo_e_volta(app):
    todas = [lista("i", [2, 3, 6, 4, 8, 1]), lista("d", [1, 2.5], "double"), lista("s", ["a", ""], "string"), lista("dt", ["05/03/26"], "date"), lista("h", ["23:59:59", "00:00:00"], "time")]
    assert recusado(app, *todas) is None
    assert app.listar_fluxos()["fluxos"][0]["variaveis"] == todas


@pytest.mark.parametrize(
    "variavel",
    [
        lista(itens=[1, "2"]), lista(itens=[1.5]), lista(itens=[True]), lista(itens=[10**10]), lista("d", [1.234], "double"), lista("s", [1], "string"),
        lista("dt", ["31/02/26"], "date"), lista("dt", ["hoje"], "date"), lista("h", ["25:00:00"], "time"), lista("h", ["agora"], "time"),
        lista(itens=[]), lista(itens=list(range(1001))), lista(itens="123"),
    ],
)  # fmt: skip
def test_item_que_nao_serve_para_o_tipo_e_recusado_com_o_motivo(app, variavel):
    assert recusado(app, variavel)
    assert app.listar_fluxos()["fluxos"] == []


def test_o_motivo_do_item_ruim_diz_o_que_o_tipo_aceita(app):
    assert "dd/mm/aa" in app.motivo_da_variavel(lista("d", ["31/02/26"], "date"), [])
    assert "inteiros" in app.motivo_da_variavel(lista(itens=[1, "x"]), [])


@pytest.mark.parametrize("variavel", [lista() | {"valor": 1}, {"nome": "a", "tipo": "int", "regra": "lista"}, juncao() | {"itens": [1]}])
def test_array_fora_do_formato_e_recusado(app, variavel):
    assert recusado(app, variavel)


# ---- a junção ----


def test_juncao_de_dois_ou_mais_arrays_do_mesmo_tipo_e_aceita(app):
    assert recusado(app, lista("a"), lista("b", [7]), lista("c", [9]), juncao("j", ["a", "b", "c"])) is None
    assert app.excluir_fluxo("f") is None
    assert recusado(app, juncao("j", ["A", "b"]), lista("a"), lista("b")) is None  # a ordem das variáveis e as maiúsculas não importam


@pytest.mark.parametrize(
    "variaveis",
    [[lista("a"), juncao("j", ["a"])], [lista("a"), fixa("b"), juncao()], [lista("a"), lista("b", ["x"], "string"), juncao()], [lista("a"), lista("b", [1.5], "double"), juncao()]],
    ids=["um só", "uma não é array", "tipo diferente (string)", "tipo diferente (double)"],
)
def test_juncao_recusa_menos_de_dois_arrays_o_que_nao_e_array_e_tipos_diferentes(app, variaveis):
    assert recusado(app, *variaveis)


def test_juncao_de_array_que_nao_existe_e_recusada(app):
    assert "x" in recusado(app, lista("a"), juncao("j", ["a", "x"]))


@pytest.mark.parametrize(
    "variaveis",
    [
        [lista("a"), juncao("j", ["a", "j"])],
        [lista("a"), juncao("j", ["k", "a"]), juncao("k", ["a", "j"])],
        [lista("a"), juncao("j", ["a", "k"]), juncao("k", ["m", "a"]), juncao("m", ["a", "j"])],
    ],
    ids=["direta", "indireta", "em três"],
)
def test_juntar_um_array_a_si_mesmo_e_recusado(app, variaveis):
    assert "junta" in recusado(app, *variaveis)
    assert app.listar_fluxos()["fluxos"] == []


def test_o_painel_pergunta_se_a_juncao_serve_com_as_outras_variaveis(app):
    assert app.motivo_da_variavel(juncao("j", ["a", "b"]), [lista("a"), lista("b")]) is None
    assert app.motivo_da_variavel(juncao("j", ["a", "k"]), [lista("a"), juncao("k", ["a", "j"])])  # k já inclui j


def test_juncao_sai_na_ordem_e_mudar_um_original_muda_a_juncao(app, dispositivo, esperar_fim, rodar):
    blocos = [texto("{n}"), proximo(), texto("{n}"), proximo(), texto("{n}"), proximo(), texto("{n}"), proximo(), texto("{n}")]
    variaveis = [juncao("j", ["b", "a"]), lista("a", [1, 2]), lista("b", [7, 8, 9]), percorre("n", "j")]
    assert digitar(variaveis, app, dispositivo, esperar_fim, rodar, *blocos) == "78912"
    variaveis[1]["itens"] = [5, 6]
    assert app.excluir_fluxo("f") is None
    dispositivo.enviadas.clear()
    assert digitar(variaveis, app, dispositivo, esperar_fim, rodar, *blocos) == "78956"


def test_juncao_de_juncao_percorre_tudo_em_ordem(app, dispositivo, esperar_fim, rodar):
    variaveis = [lista("a", [1]), lista("b", [2]), juncao("ab", ["a", "b"]), juncao("aba", ["ab", "a"]), percorre("n", "aba")]
    assert digitar(variaveis, app, dispositivo, esperar_fim, rodar, texto("{n}"), proximo(), texto("{n}"), proximo(), texto("{n}")) == "121"


# ---- arrays não mudam e não têm "Próximo valor" ----


@pytest.mark.parametrize(
    "bloco",
    [proximo("a"), texto("{a}"), {"tipo": "print", "nome": "{a}"}, decisao([texto("x")], [], [compara("a", "=", 1)]), decisao([texto("x")], [], [compara("n", "=", outra="a")])],
    ids=["próximo", "texto", "nome do print", "condição", "outra variável da condição"],
)
def test_array_nao_serve_em_proximo_texto_nem_condicao(app, bloco):
    recusa = recusado(app, lista("a"), percorre("n"), blocos=[bloco])
    assert recusa and "array" in recusa["motivo"] and recusa["caminho"] == [0]
    assert app.listar_fluxos()["fluxos"] == []


# ---- percorrer ----


def passos(app, dispositivo, esperar_fim, rodar, variaveis, quantos):
    blocos = [texto("{n};")] + [b for _ in range(quantos - 1) for b in (proximo(), texto("{n};"))]
    return digitar(variaveis, app, dispositivo, esperar_fim, rodar, *blocos).split(";")[:-1]


def test_progressiva_vai_do_primeiro_ao_ultimo_e_volta_ao_primeiro(app, dispositivo, esperar_fim, rodar):
    assert passos(app, dispositivo, esperar_fim, rodar, [lista("a", [2, 3, 6]), percorre()], 7) == ["2", "3", "6", "2", "3", "6", "2"]


def test_regressiva_vai_do_ultimo_ao_primeiro_e_volta_ao_ultimo(app, dispositivo, esperar_fim, rodar):
    assert passos(app, dispositivo, esperar_fim, rodar, [lista("a", [2, 3, 6]), percorre(ordem="regressivo")], 5) == ["6", "3", "2", "6", "3"]


def test_item_repetido_na_lista_nao_confunde_a_posicao(app, dispositivo, esperar_fim, rodar):
    assert passos(app, dispositivo, esperar_fim, rodar, [lista("a", [1, 1, 2]), percorre()], 4) == ["1", "1", "2", "1"]


def test_aleatoria_so_dá_itens_do_array_pode_repetir_e_passa_por_todos(app, dispositivo, esperar_fim, rodar):
    saida = passos(app, dispositivo, esperar_fim, rodar, [lista("a", [1, 2]), percorre(ordem="aleatorio")], 60)
    assert set(saida) == {"1", "2"} and any(x == y for x, y in zip(saida, saida[1:]))


def test_array_de_um_item_aleatorio_sempre_o_mesmo(app, dispositivo, esperar_fim, rodar):
    assert set(passos(app, dispositivo, esperar_fim, rodar, [lista("a", [4]), percorre(ordem="aleatorio")], 4)) == {"4"}


def test_so_o_proximo_valor_avanca_e_cada_execucao_recomeca(app, dispositivo, esperar_fim, rodar):
    variaveis = [lista("a", [2, 3]), percorre()]
    assert digitar(variaveis, app, dispositivo, esperar_fim, rodar, texto("{n}{n}"), proximo(), texto("{n}")) == "223"
    assert app.excluir_fluxo("f") is None
    dispositivo.enviadas.clear()
    assert digitar(variaveis, app, dispositivo, esperar_fim, rodar, texto("{n}")) == "2"


@pytest.mark.parametrize(
    "tipo, itens, esperado",
    [("double", [1.5, 2], ["1,50", "2,00"]), ("string", ["um", "dois"], ["um", "dois"]), ("date", ["05/03/26", "06/03/26"], ["05/03/26", "06/03/26"]), ("time", ["10:00:00", "00:00:01"], ["10:00:00", "00:00:01"])],
)  # fmt: skip
def test_percorrer_array_de_cada_tipo_sai_formatado(app, dispositivo, esperar_fim, rodar, tipo, itens, esperado):
    assert passos(app, dispositivo, esperar_fim, rodar, [lista("a", itens, tipo), percorre(tipo=tipo)], 2) == esperado


def test_condicao_olha_o_item_de_agora_de_quem_percorre(app, dispositivo, esperar_fim, rodar):
    blocos = [decisao([texto("E")], [texto("S")], [compara("n", ">", 2)]), proximo(), decisao([texto("E")], [texto("S")], [compara("n", ">", 2)])]
    assert digitar([lista("a", [1, 5]), percorre()], app, dispositivo, esperar_fim, rodar, *blocos) == "SE"


def test_data_percorrida_compara_como_data(app, dispositivo, esperar_fim, rodar):
    blocos = [decisao([texto("E")], [texto("S")], [compara("d", "<", "06/03/26")]), proximo("d"), decisao([texto("E")], [texto("S")], [compara("d", "<", "06/03/26")])]
    assert digitar([lista("a", ["05/03/26", "10/03/26"], "date"), percorre("d", tipo="date")], app, dispositivo, esperar_fim, rodar, *blocos) == "ES"


@pytest.mark.parametrize(
    "variaveis",
    [
        [percorre()],
        [fixa("a"), percorre()],
        [lista("a", ["x"], "string"), percorre()],
        [lista("a"), percorre(ordem="meio")],
        [lista("a"), percorre(array=7)],
        [lista("a"), percorre() | {"inicial": 1}],
        [lista("a"), percorre("a2"), percorre("n", "a2")],
    ],
    ids=["array que não existe", "não é array", "tipo diferente", "ordem inválida", "nome inválido", "campo a mais", "percorre quem não é array"],
)
def test_percorrer_array_ruim_e_recusado(app, variaveis):
    assert recusado(app, *variaveis)


def test_string_aceita_percorrer_array_mas_nao_as_outras_regras(app):
    assert recusado(app, lista("a", ["x"], "string"), percorre(tipo="string")) is None
    assert recusado(app, {"nome": "s", "tipo": "string", "regra": "progressivo", "inicial": "a", "passo": 1, "limite": None})


def test_o_nome_do_array_e_unico_entre_todas_as_variaveis(app):
    assert recusado(app, lista("a"), fixa("A"))


# ---- apagar e renomear ----


def test_usos_do_array_listam_juncoes_e_variaveis_que_o_percorrem(app):
    todas = [lista("a"), lista("b"), juncao("j", ["a", "b"]), percorre("n", "A")]
    usos = app.usos_da_variavel([], "a", todas)
    assert len(usos) == 2 and any("j" in u for u in usos) and any("n" in u for u in usos)
    assert app.usos_da_variavel([], "j", todas) == []
    assert app.usos_da_variavel([texto("{n}")], "n", todas) != []
    assert app.usos_da_variavel([texto("{n}")], "n") != []  # sem as variáveis, como antes
