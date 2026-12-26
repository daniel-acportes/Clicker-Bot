"""As variáveis numéricas: o formato salvo, o "Próximo valor", o uso em texto, no nome do print e em condições, e apagar e renomear."""

import json
import re

import pytest

from conftest import salvar
from test_decisao import aberto, decisao, digitado, linhas, texto  # noqa: F401 (fixture)
from test_executar import INICIO, ate, esperar_fim  # noqa: F401 (fixture)
from test_lacos import ate_, repetir


def fixa(nome="n", valor=5, tipo="int"):
    return {"nome": nome, "tipo": tipo, "regra": "fixo", "valor": valor}


def progressiva(nome="n", inicial=1, passo=1, limite=None, tipo="int", regra="progressivo"):
    return {"nome": nome, "tipo": tipo, "regra": regra, "inicial": inicial, "passo": passo, "limite": limite}


def aleatoria(nome="n", minimo=1, maximo=3, tipo="int"):
    return {"nome": nome, "tipo": tipo, "regra": "aleatorio", "minimo": minimo, "maximo": maximo}


def proximo(nome="n"):
    return {"tipo": "proximo", "variavel": nome}


def compara(nome, operador, valor=None, outra=None, negar=False):
    return {"tipo": "variavel", "negar": negar, "variavel": nome, "operador": operador} | ({"valor": valor} if outra is None else {"outra": outra})


PRINT = {"tipo": "print"}


@pytest.fixture
def rodar(app, dispositivo):
    """Salva o fluxo "f" com as variáveis e os blocos, seleciona e aperta o atalho de executar."""

    def rodar(variaveis, *blocos):
        assert salvar(app, "f", list(blocos), variaveis=variaveis) is None
        app.selecionar_fluxo("f")
        dispositivo.ao_atalho("executar")

    return rodar


def digitar(variaveis, app, dispositivo, esperar_fim, rodar, *blocos):
    rodar(variaveis, *blocos)
    esperar_fim()
    return digitado(dispositivo)


# ---- o formato salvo ----


def test_as_variaveis_vao_no_arquivo_e_o_editor_as_recebe_de_volta(app, tmp_path):
    variaveis = [fixa("a", 3), progressiva("b", 1, 2, 9, tipo="double"), aleatoria("c", 1, 6)]
    assert salvar(app, "f", [texto("{a}")], variaveis=variaveis) is None
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["variaveis"] == variaveis
    app.abrir_editor("f")
    assert app.dados_do_editor()["variaveis"] == variaveis
    assert app.listar_fluxos()["fluxos"][0]["variaveis"] == variaveis


def test_fluxo_sem_variaveis_nao_ganha_o_campo_e_o_editor_recebe_lista_vazia(app, tmp_path):
    assert salvar(app, "f", [texto("a")]) is None
    assert "variaveis" not in json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))
    app.abrir_editor("f")
    assert app.dados_do_editor()["variaveis"] == []


def test_mudar_a_repeticao_do_fluxo_mantem_as_variaveis(app):
    assert salvar(app, "f", [texto("a")], variaveis=[fixa()]) is None
    app.selecionar_fluxo("f")
    assert app.salvar_repeticao(3) is None
    app.abrir_editor("f")
    assert app.dados_do_editor()["variaveis"] == [fixa()]


@pytest.mark.parametrize("nome", ["", "1a", "_a", "a b", "a-b", "a.b", "a" * 41, "{a}"])
def test_o_nome_comeca_com_letra_e_so_tem_letras_numeros_e_sublinhado(app, nome):
    assert "nome" in salvar(app, "f", [texto("a")], variaveis=[fixa(nome)]).lower()
    assert app.listar_fluxos()["fluxos"] == []


@pytest.mark.parametrize("nome", ["a", "contador_2", "Ação", "x" * 40])
def test_nomes_aceitos(app, nome):
    assert salvar(app, "f", [texto("a")], variaveis=[fixa(nome)]) is None


def test_o_nome_e_unico_sem_diferenciar_maiusculas(app):
    assert "já existe" in salvar(app, "f", [texto("a")], variaveis=[fixa("Ab"), fixa("aB")]).lower()
    assert app.listar_fluxos()["fluxos"] == []


@pytest.mark.parametrize(
    "variavel",
    [
        fixa(valor=2.5), fixa(valor="1"), fixa(valor=True), fixa(valor=2_000_000_000), fixa(valor=0.123, tipo="double"), fixa(tipo="texto"),
        {k: v for k, v in fixa().items() if k != "valor"}, fixa() | {"extra": 1}, fixa() | {"regra": "lenta"},
        progressiva(passo=0), progressiva(passo=-1), progressiva(passo=0.5), progressiva(passo=0.001, tipo="double"),
        progressiva(inicial=5, limite=4), progressiva(inicial=5, limite=4.5, tipo="double"),
        progressiva(inicial=1, limite=5, regra="regressivo"), progressiva(inicial=1, limite="9"),
        {k: v for k, v in progressiva().items() if k != "limite"},
        aleatoria(minimo=4, maximo=3), aleatoria(minimo=1.5), aleatoria(minimo=1, maximo=None), "n", None,
    ],
)  # fmt: skip
def test_variavel_fora_do_formato_ou_das_regras_e_recusada(app, variavel):
    assert salvar(app, "f", [texto("a")], variaveis=[variavel])
    assert app.listar_fluxos()["fluxos"] == []


def test_variaveis_que_nao_sao_uma_lista_sao_recusadas(app):
    assert salvar(app, "f", [texto("a")], variaveis={"a": 1})


@pytest.mark.parametrize(
    "variavel",
    [
        fixa(valor=-3), fixa(valor=2.5, tipo="double"), fixa(valor=2, tipo="double"), progressiva(), progressiva(limite=1), progressiva(limite=10, passo=3),
        progressiva(inicial=10, limite=1, regra="regressivo"), progressiva(inicial=0.5, passo=0.25, limite=2, tipo="double"), aleatoria(minimo=-2, maximo=-2),
        aleatoria(minimo=0.5, maximo=1.25, tipo="double"),
    ],
)  # fmt: skip
def test_variaveis_aceitas(app, variavel):
    assert salvar(app, "f", [texto("a")], variaveis=[variavel]) is None


def test_o_painel_pergunta_ao_app_se_a_variavel_serve(app):
    assert app.motivo_da_variavel(progressiva(), ["outra"]) is None
    assert "já existe" in app.motivo_da_variavel(fixa("A"), ["a"]).lower()
    assert app.motivo_da_variavel(progressiva(passo=0), [])
    assert app.motivo_da_variavel("n", None)


# ---- a execução ----


def test_o_primeiro_valor_e_o_inicial_e_o_proximo_valor_avanca_pelo_passo(app, dispositivo, esperar_fim, rodar):
    assert digitar([progressiva(inicial=1, passo=2)], app, dispositivo, esperar_fim, rodar, texto("{n} "), proximo(), texto("{n} "), proximo(), texto("{n}")) == "1 3 5"


def test_so_o_proximo_valor_muda_a_variavel(app, dispositivo, esperar_fim, rodar):
    assert digitar([progressiva()], app, dispositivo, esperar_fim, rodar, texto("{n}{n}"), texto("{n}"), proximo(), texto("{n}")) == "1112"


def test_variavel_fixa_nao_muda(app, dispositivo, esperar_fim, rodar):
    assert digitar([fixa(valor=7)], app, dispositivo, esperar_fim, rodar, texto("{n}"), texto("{n}")) == "77"


def test_progressiva_com_limite_volta_ao_inicial_ao_passar_dele(app, dispositivo, esperar_fim, rodar):
    saida = digitar([progressiva(inicial=1, passo=1, limite=3)], app, dispositivo, esperar_fim, rodar, repetir(texto("{n}"), proximo(), vezes=7))
    assert saida == "1231231"


def test_progressiva_que_passa_do_limite_sem_cair_nele_volta_ao_inicial(app, dispositivo, esperar_fim, rodar):
    saida = digitar([progressiva(inicial=0, passo=4, limite=10)], app, dispositivo, esperar_fim, rodar, repetir(texto("{n} "), proximo(), vezes=5))
    assert saida == "0 4 8 0 4 "


def test_regressiva_com_limite(app, dispositivo, esperar_fim, rodar):
    saida = digitar([progressiva(inicial=5, passo=2, limite=1, regra="regressivo")], app, dispositivo, esperar_fim, rodar, repetir(texto("{n} "), proximo(), vezes=5))
    assert saida == "5 3 1 5 3 "


def test_regressiva_sem_limite_pode_ficar_negativa(app, dispositivo, esperar_fim, rodar):
    saida = digitar([progressiva(inicial=1, passo=1, regra="regressivo")], app, dispositivo, esperar_fim, rodar, repetir(texto("{n} "), proximo(), vezes=3))
    assert saida == "1 0 -1 "


def test_double_sai_com_virgula_e_duas_casas_sem_erro_de_ponto_flutuante(app, dispositivo, esperar_fim, rodar):
    saida = digitar([progressiva(inicial=0.1, passo=0.1, tipo="double")], app, dispositivo, esperar_fim, rodar, repetir(texto("{n} "), proximo(), vezes=4))
    assert saida == "0,10 0,20 0,30 0,40 "


def test_double_inteiro_sai_com_duas_casas_e_o_fixo_tambem(app, dispositivo, esperar_fim, rodar):
    saida = digitar([fixa("f", 2, "double"), fixa("g", 1.5, "double")], app, dispositivo, esperar_fim, rodar, texto("{f} {g}"))
    assert saida == "2,00 1,50"


def test_aleatoria_inteira_fica_entre_o_minimo_e_o_maximo_incluidos(app, dispositivo, esperar_fim, rodar):
    saida = digitar([aleatoria(minimo=3, maximo=5)], app, dispositivo, esperar_fim, rodar, repetir(proximo(), texto("{n}"), vezes=80))
    assert set(saida) == {"3", "4", "5"}


def test_aleatoria_double_tem_duas_casas_e_fica_no_intervalo(app, dispositivo, esperar_fim, rodar):
    saida = digitar([aleatoria(minimo=1, maximo=2, tipo="double")], app, dispositivo, esperar_fim, rodar, repetir(proximo(), texto("{n};"), vezes=40))
    valores = saida.split(";")[:-1]
    assert len(valores) == 40 and all(re.fullmatch(r"1,\d\d|2,00", v) for v in valores)


def test_aleatoria_com_minimo_igual_ao_maximo(app, dispositivo, esperar_fim, rodar):
    assert digitar([aleatoria(minimo=4, maximo=4)], app, dispositivo, esperar_fim, rodar, proximo(), texto("{n}")) == "4"


def test_a_variavel_continua_entre_as_repeticoes_do_fluxo_e_recomeca_a_cada_execucao(app, dispositivo, esperar_fim, rodar):
    rodar([progressiva(inicial=1, passo=2)], texto("{n} "), proximo())
    esperar_fim()
    assert digitado(dispositivo) == "1 "
    assert app.salvar_repeticao(3) is None
    dispositivo.enviadas.clear()
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert digitado(dispositivo) == "1 3 5 "
    dispositivo.enviadas.clear()
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert digitado(dispositivo) == "1 3 5 "  # nova execução, outra vez do inicial


def test_o_nome_no_texto_nao_diferencia_maiusculas_e_so_vale_entre_chaves(app, dispositivo, esperar_fim, rodar):
    assert digitar([fixa("Total", 9)], app, dispositivo, esperar_fim, rodar, texto("{total} {TOTAL} Total {1} { total } {}")) == "9 9 Total {1} { total } {}"


def test_o_nome_do_print_troca_as_variaveis_pelo_valor(app, rodar, dispositivo, tmp_path, esperar_fim):
    rodar([progressiva(inicial=1, passo=1), progressiva("p", 1.5, 0.25, tipo="double")], {"tipo": "print", "nome": "foto {n} - {p}"}, proximo(), {"tipo": "print", "nome": "foto {n}"})
    esperar_fim()
    assert [a.name for a in dispositivo.prints] == ["foto 1 - 1,50.png", "foto 2.png"]


def test_print_sem_nome_continua_com_a_hora(app, rodar, dispositivo, esperar_fim):
    rodar([fixa()], PRINT)
    esperar_fim()
    assert [a.name for a in dispositivo.prints] == ["2026-12-04 07-00-00.png"]


def test_dois_prints_com_o_mesmo_nome_nao_se_sobrescrevem(app, rodar, dispositivo, esperar_fim):
    rodar([fixa()], {"tipo": "print", "nome": "a{n}"}, {"tipo": "print", "nome": "a{n}"})
    esperar_fim()
    assert len({a.name for a in dispositivo.prints}) == 2


# ---- condição de variável ----


@pytest.mark.parametrize(
    "operador, valor, esperado",
    [
        ("=", 5, "E"), ("=", 4, "S"), ("≠", 4, "E"), ("≠", 5, "S"), ("<", 6, "E"), ("<", 5, "S"), (">", 4, "E"), (">", 5, "S"),
        ("≤", 5, "E"), ("≤", 4, "S"), ("≥", 5, "E"), ("≥", 6, "S"),
    ],
)  # fmt: skip
def test_cada_operador_compara_a_variavel_com_o_valor_fixo(app, dispositivo, esperar_fim, rodar, operador, valor, esperado):
    assert digitar([fixa(valor=5)], app, dispositivo, esperar_fim, rodar, decisao([texto("E")], [texto("S")], [compara("n", operador, valor)])) == esperado


def test_compara_com_outra_variavel_inclusive_de_outro_tipo(app, dispositivo, esperar_fim, rodar):
    variaveis = [fixa("a", 2), fixa("b", 2.5, "double")]
    saida = digitar(variaveis, app, dispositivo, esperar_fim, rodar, decisao([texto("E")], [texto("S")], [compara("a", "<", outra="b")]), decisao([texto("E")], [texto("S")], [compara("b", "≤", outra="a")]))
    assert saida == "ES"


def test_a_condicao_olha_o_valor_de_agora_e_pode_ser_negada(app, dispositivo, esperar_fim, rodar):
    saida = digitar([progressiva()], app, dispositivo, esperar_fim, rodar, decisao([texto("E")], [texto("S")], [compara("n", ">", 1)]), proximo(), decisao([texto("E")], [texto("S")], [compara("n", ">", 1, negar=True)]))
    assert saida == "SS"


def test_a_condicao_de_variavel_combina_com_as_outras_pela_juncao(app, dispositivo, esperar_fim, rodar):
    dispositivo.abertos = []
    assert digitar([fixa()], app, dispositivo, esperar_fim, rodar, decisao([texto("E")], [texto("S")], [aberto(), compara("n", "=", 5)], juncao="ou")) == "E"


def test_repetir_ate_com_condicao_de_variavel_sai_quando_ela_da_verdadeiro(app, dispositivo, esperar_fim, rodar):
    saida = digitar([progressiva()], app, dispositivo, esperar_fim, rodar, ate_(texto("{n}"), proximo(), condicoes=[compara("n", "≥", 4)], limite={"voltas": 20}), texto("."))
    assert saida == "123."


def test_a_decisao_e_o_laco_vao_para_o_historico_com_a_condicao_de_variavel(app, dispositivo, esperar_fim, rodar):
    rodar([fixa()], decisao([texto("E")], [texto("S")], [compara("n", "≥", 5)]))
    esperar_fim()
    [linha] = linhas(app)
    assert "n ≥ 5" in linha["texto"] and linha["resultado"] is True


def test_testar_agora_nao_avalia_condicao_de_variavel(app):
    assert "motivo" in app.testar_condicao(compara("n", "=", 1))


# ---- salvar ----


@pytest.mark.parametrize(
    "bloco, caminho",
    [
        (texto("oi {x}"), [1]),
        ({"tipo": "print", "nome": "{x}"}, [1]),
        (proximo("x"), [1]),
        (decisao([], [], [compara("x", "=", 1)]), [1]),
        (decisao([], [], [compara("n", "=", outra="x")]), [1]),
        (decisao([repetir(texto("{x}"))]), [1, "entao", 0, "blocos", 0]),
        (repetir(ate_(proximo("x"), condicoes=[compara("n", "=", 1)])), [1, "blocos", 0, "blocos", 0]),
    ],
)  # fmt: skip
def test_nome_de_variavel_que_nao_existe_impede_salvar_e_aponta_o_bloco(app, bloco, caminho):
    recusa = salvar(app, "f", [texto("a"), bloco], variaveis=[fixa("n")])
    assert recusa["caminho"] == caminho and "x" in recusa["motivo"]
    assert app.listar_fluxos()["fluxos"] == []


def test_usar_variavel_sem_declarar_nenhuma_tambem_impede_salvar(app):
    assert salvar(app, "f", [texto("{n}")])["caminho"] == [0]


def test_proximo_valor_de_variavel_fixa_e_recusado(app):
    recusa = salvar(app, "f", [proximo("n")], variaveis=[fixa("n")])
    assert recusa["caminho"] == [0] and "fixa" in recusa["motivo"]


def test_proximo_valor_aceita_o_nome_sem_diferenciar_maiusculas(app):
    assert salvar(app, "f", [proximo("N")], variaveis=[progressiva("n")]) is None


@pytest.mark.parametrize(
    "bloco",
    [proximo(None), proximo(3), {"tipo": "proximo"}, proximo() | {"x": 1}, compara("n", "~", 1), compara("n", "=", True), compara("n", "=", "1"), compara("n", "=", 1) | {"outra": "p"}, compara("n", "=", outra=3)],
)  # fmt: skip
def test_bloco_ou_condicao_de_variavel_fora_do_formato_e_recusado(app, bloco):
    bloco = decisao([], [], [bloco]) if bloco.get("tipo") == "variavel" else bloco
    assert salvar(app, "f", [bloco], variaveis=[fixa(), progressiva("p")])


def test_print_com_nome_invalido_e_recusado(app):
    for nome in ("", "a/b", "a:b", "a*", "a.", "a ", "x" * 101, 3):
        assert salvar(app, "f", [{"tipo": "print", "nome": nome}], variaveis=[fixa()]), nome


def test_fluxo_no_disco_que_usa_variavel_inexistente_vira_danificado(app, tmp_path):
    (tmp_path / "fluxos").mkdir()
    (tmp_path / "fluxos" / "f.json").write_text(json.dumps({"versao": 2, "repeticao": 1, "blocos": [texto("{x}")], "variaveis": [fixa()]}), encoding="utf-8")
    assert app.listar_fluxos()["danificados"] == ["f"]


def test_exportar_e_importar_levam_as_variaveis(app, tmp_path, escolha):
    assert salvar(app, "f", [texto("{n}")], variaveis=[fixa()]) is None
    escolha.caminho = str(tmp_path / "p.clicker")
    assert app.exportar("p", [], ["f"]) == {"salvo": "p.clicker"}
    assert app.excluir_fluxo("f") is None
    assert "importado" in app.importar()
    assert app.listar_fluxos()["fluxos"][0]["variaveis"] == [fixa()]


# ---- usar, apagar e renomear ----


def arvore():
    return [
        texto("a {n} b"),
        decisao(
            [repetir({"tipo": "print", "nome": "foto {N}"}, proximo("N"))],
            [texto("sem uso {m}")],
            [compara("n", "<", outra="m"), compara("m", ">", 3)],
        ),
        ate_(condicoes=[compara("m", "=", outra="N")], limite={"voltas": 3}),
    ]


def test_usos_da_variavel_lista_onde_ela_esta_com_o_bloco(app):
    usos = app.usos_da_variavel(arvore(), "n")
    assert len(usos) == 5 and all(isinstance(u, str) for u in usos)
    assert any("bloco 1" in u for u in usos) and any("bloco 3" in u for u in usos)
    assert any("bloco 2" in u and "ENTÃO" in u for u in usos)
    assert app.usos_da_variavel(arvore(), "nada") == []
    assert app.usos_da_variavel([texto("a")], "n") == []


def test_renomear_troca_o_nome_nos_blocos_nos_textos_e_nas_condicoes_mantendo_o_resto(app):
    antes = arvore()
    for i, b in enumerate(antes):
        b["id"] = i + 100  # a página guarda um id em cada bloco: ele tem de sobreviver
    depois = app.renomear_variavel(antes, "n", "Contador")
    esperado = arvore()
    esperado[0]["texto"] = "a {Contador} b"
    esperado[1]["entao"][0]["blocos"] = [{"tipo": "print", "nome": "foto {Contador}"}, proximo("Contador")]
    esperado[1]["condicoes"][0]["variavel"] = "Contador"
    esperado[2]["condicoes"][0]["outra"] = "Contador"
    for i, b in enumerate(esperado):
        b["id"] = i + 100
    assert depois == esperado
    assert antes[0]["texto"] == "a {n} b"  # não mexe no que recebeu


def test_o_fluxo_renomeado_salva_e_roda(app, dispositivo, esperar_fim, rodar):
    blocos = app.renomear_variavel([texto("{n}"), proximo(), texto("{n}")], "n", "total")
    assert digitar([progressiva("total")], app, dispositivo, esperar_fim, rodar, *blocos) == "12"


# ---- ponto de parada ----


def test_fluxo_com_variavel_nao_pergunta_pelo_ponto_de_parada(app, dispositivo, tmp_path, esperar_fim, rodar):
    (tmp_path / "pontos_de_parada").mkdir()
    (tmp_path / "pontos_de_parada" / "f.json").write_text(json.dumps({"bloco": 1, "repeticao": 0}), encoding="utf-8")
    rodar([fixa()], texto("a"), texto("b"))
    eventos = esperar_fim()
    assert digitado(dispositivo) == "ab"
    assert not any(evento == "ponto" for evento, _ in eventos)


# ---- casas decimais ----


def com_casas(v, casas):
    return v | {"casas": casas}


@pytest.mark.parametrize("v", [
    com_casas(fixa("n", 0.12345, "double"), 5),
    com_casas(fixa("n", 3, "double"), 0),
    com_casas(progressiva("n", 0, 0.00001, 1, "double"), 5),
    com_casas(aleatoria("n", 0.001, 0.002, "double"), 3),
    fixa("n", 0.12, "double"),  # sem o campo, vale 2
])
def test_a_double_aceita_as_casas_dela(app, v):
    assert app.motivo_da_variavel(v, []) is None


@pytest.mark.parametrize("v, casas", [
    (fixa("n", 0.123, "double"), "2"),
    (com_casas(fixa("n", 0.12, "double"), 1), "1"),
    (com_casas(progressiva("n", 0, 0.001, None, "double"), 2), "2"),
    (com_casas(progressiva("n", 0, 1, 2.5, "double"), 0), "0"),
    (com_casas({"nome": "n", "tipo": "double", "regra": "lista", "itens": [0.5]}, 0), "0"),
])
def test_salvar_recusa_mais_casas_que_as_da_variavel(app, v, casas):
    assert f"{casas} casas" in app.motivo_da_variavel(v, [])


@pytest.mark.parametrize("v", [
    com_casas(fixa("n", 1), 2),
    com_casas(fixa("n", 1.0, "double"), 6),
    com_casas(fixa("n", 1.0, "double"), -1),
    com_casas(fixa("n", 1.0, "double"), 2.0),
])
def test_casas_so_na_double_e_de_0_a_5(app, v):
    assert app.motivo_da_variavel(v, []) is not None


def test_quem_percorre_um_array_precisa_de_pelo_menos_as_casas_dele(app):
    l = com_casas({"nome": "l", "tipo": "double", "regra": "lista", "itens": [0.001]}, 3)
    p = {"nome": "p", "tipo": "double", "regra": "percorrer", "array": "l", "ordem": "progressivo"}
    assert "casas" in app.motivo_da_variavel(p, [l])
    assert app.motivo_da_variavel(com_casas(p, 3), [l]) is None


def test_dez_passos_de_um_centesimo_de_milesimo_dao_exatamente_um_decimo_de_milesimo(app, dispositivo, esperar_fim, rodar):
    v = com_casas(progressiva("n", 0, 0.00001, None, "double"), 5)
    assert digitar([v], app, dispositivo, esperar_fim, rodar, repetir(proximo(), vezes=10), texto("{n}")) == "0,00010"


def test_o_sorteio_respeita_as_casas(app, dispositivo, esperar_fim, rodar):
    v = com_casas(aleatoria("n", 0.00007, 0.00007, "double"), 5)
    assert digitar([v], app, dispositivo, esperar_fim, rodar, texto("{n}")) == "0,00007"
