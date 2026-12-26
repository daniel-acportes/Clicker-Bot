"""O modo Múltipla escolha do bloco AI: achar as opções no texto lido, a posição, o rótulo e o texto da escolhida, e a dúvida.
O questoes.json tem o texto transcrito das imagens de TESTE-PARA-AI-OCR e o que o 9B e o 4B responderam a cada uma, três vezes, sem raciocínio."""

import json
from pathlib import Path

import pytest

from clicker_bot import ai
from clicker_bot.ai import Duvida
from clicker_bot.multipla_escolha import escolher
from conftest import salvar
from test_ai import bloco_ai
from test_decisao import digitado, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)
from test_lacos import linhas
from test_variaveis import fixa, rodar  # noqa: F401 (fixture)

QUESTOES = json.loads(Path(__file__).with_name("questoes.json").read_text(encoding="utf-8"))
CERTAS = {  # a posição, o rótulo e o texto da opção certa, lidos nas imagens; a 7 e a 8 estão sem uma opção, que o transcritor pulou
    "6": (1, "", "A jump rope"), "7": (1, "", "Plain sneakers"), "9": (1, "A", "10"), "11": (2, "b", "12"), "12": (4, "", "Pedro Álvares Cabral"),
    "13": (2, "B", "Pedro Álvares Cabral"), "16": (4, "d", "II e III"),
}  # fmt: skip


def uma(lido, opcoes, escolhida, **campos):
    """O que se entende de três respostas iguais."""
    r, *outras = escolher(lido, [opcoes] * 3, [escolhida] * 3, **campos)
    return str(r) if isinstance(r, Duvida) else (r["posicao"], r["rotulo"], r["texto"])


@pytest.mark.parametrize("imagem, modelo", [(i, m) for i in CERTAS for m in (0, 1)])
def test_as_respostas_reais_dos_modelos(imagem, modelo):
    q = QUESTOES[imagem]
    listas, escolhidas, _ = zip(*q["respostas"][modelo])
    vieram = escolher(q["texto"], listas, escolhidas, com_posicao=True)
    certa = dict(zip(("posicao", "rotulo", "texto"), CERTAS[imagem]))
    if modelo == 0:  # o 9B acertou as sete, copiando de jeitos diferentes
        assert vieram == [certa] * 3
    else:  # o 4B errou ou não quis responder parte delas
        assert certa in vieram


@pytest.mark.parametrize("imagem, opcoes, certa, esperado", [
    ("1", ["A climbing rope", "A new door", "A step stool"], "A climbing rope", (1, "", "A climbing rope")),
    ("2", ["A mop and bucket", "A real volcano", "A volcano science kit"], "a volcano science kit", (3, "", "A volcano science kit")),
    ("3", ["High heels", "Stilts", "A ladder"], "Stilts", (2, "2", "Stilts")),
    ("3", ["High heels\n1", "Stilts\n2", "A ladder\n3"], "Stilts 2", (2, "2", "Stilts")),
    ("3", ["High heels", "Stilts", "A ladder"], "2", (2, "2", "Stilts")),
    ("4", ["A fish finger", "An umbrella", "A snorkel set"], "A snorkel set", (3, "", "A snorkel set")),
    ("5", ["A smaller garden", "A compass", "A weather vane hat"], "A compass", (2, "", "A compass")),
    ("8", ["Osso de Brinquedo", "Racão cara"], "Osso de brinquedo.", (1, "", "Osso de Brinquedo")),
    ("10", ["LEGAL", "AMÁVEL", "GENIAL", "MEIGA"], "d) meiga", (4, "d", "MEIGA")),
    ("14", ["que", "a que", "com que", "por que", "em que"], "e", (5, "e", "em que")),
    ("14", ["que", "a que", "com que", "por que", "em que"], "a", (1, "a", "que")),
    ("14", ["que", "b) a que", "com que", "por que", "em que"], "a que", (2, "b", "a que")),
    ("13", ["Cristóvão Colombo", "Pedro Álvares Cabral", "Vasco da Gama"], "b", (2, "B", "Pedro Álvares Cabral")),
])  # fmt: skip
def test_as_outras_imagens(imagem, opcoes, certa, esperado):
    assert uma(QUESTOES[imagem]["texto"], opcoes, certa, com_posicao=True) == esperado


def test_a_lista_fora_de_ordem_nao_muda_a_posicao_e_o_que_so_uma_listou_nao_conta():
    lido = QUESTOES["6"]["texto"]
    a, b, c = "A jump rope", "A song book", "A teddy bear"
    assert escolher(lido, [[c, a, b], [a, b, c, "1 more waiting at the desk"], [b, c, a]], [a] * 3)[0]["posicao"] == 1
    assert escolher(lido, [[a, b, "1 more waiting at the desk"]] * 2 + [[a, b]], [a] * 3)[0]["posicao"] == 2  # o limite conhecido: duas erraram


@pytest.mark.parametrize("lido, opcoes, escolhida, trecho", [
    ("Qual?\na) Sol\nb) Lua", ["Sol", "Lua"], "Marte", "não está no texto"),
    ("Qual é o astro?\na) Sol\nb) Lua", ["Sol", "Lua"], "Qual é o astro?", "não está entre as opções"),
    ("Qual?\na) Sol\nb) Lua\nc) Sol", ["Sol", "Lua"], "Sol", "mais de um lugar"),
    ("Qual?\na) Sol\nb) Lua", ["Terra", "Vênus"], "Sol", "não foram achadas"),
    ("Qual?\na) Sol\nb) Lua", ["Sol"], "Sol", "não foram achadas"),
    ("Qual?\na) Sol\nb) Lua", ["Sol", "Lua"], "c", "não está no texto"),
])  # fmt: skip
def test_segue_por_em_duvida(lido, opcoes, escolhida, trecho):
    assert trecho in uma(lido, opcoes, escolhida)


def test_o_rotulo_decide_entre_duas_opcoes_iguais_e_a_posicao_so_importa_se_pedida():
    lido = "Qual?\na) Sol\nb) Lua\nc) Sol"
    assert uma(lido, ["a) Sol", "b) Lua", "c) Sol"], "c) Sol", com_posicao=True) == (3, "c", "Sol")
    assert uma(lido, ["Sol", "Lua"], "Lua") [1:] == ("b", "Lua")
    assert "mais de um lugar" in uma(lido, ["Sol", "Lua"], "Lua", com_posicao=True)


def test_a_quantidade_informada_confere_a_achada():
    lido = QUESTOES["7"]["texto"]
    assert "3 opções, e foram achadas 2" in uma(lido, ["Plain sneakers", "A bell"], "Plain sneakers", quantas=3)
    assert uma(lido, ["Plain sneakers", "A bell"], "Plain sneakers", quantas=2)[0] == 1


@pytest.mark.parametrize("lido, opcoes, escolhida, esperado", [
    ("Quanto? a) 10 b) 12 c) 15", ["10", "12", "15"], "12", (2, "b", "12")),
    ("Quanto?\n(A) 10\n(B) 12", ["10", "12"], "(b)", (2, "B", "12")),
    ("Quanto?\n1. Dez\n2. Doze", ["Dez", "Doze"], "2", (2, "2", "Doze")),
    ("Quanto tempo?\n1 dia\n2 dias\n3 dias", ["1 dia", "2 dias", "3 dias"], "2 dias", (2, "2", "2 dias")),
    ("Quanto tempo?\n10 dias\n20 dias", ["10 dias", "20 dias"], "20 dias", (2, "", "20 dias")),
    ("Qual?\nUma frase que\ncontinua aqui\nOutra", ["Uma frase que continua aqui", "Outra"], "Uma frase que", (1, "", "Uma frase que continua aqui")),
    ("Cor?\n• Azul\n• Verde", ["Azul", "Verde"], "• Verde", (2, "", "Verde")),
    ("Paris, Roma ou Madri?", ["Paris", "Roma", "Madri"], "Roma", (2, "", "Roma")),
    ("A capital?\nA\nParis\nB\nRoma", ["Paris", "Roma"], "B", (2, "B", "Roma")),
    ("Qual vale -5?\na) -5\nb) 5", ["-5", "5"], "-5", (1, "a", "-5")),
])  # fmt: skip
def test_os_jeitos_de_escrever_as_opcoes(lido, opcoes, escolhida, esperado):
    assert uma(lido, opcoes, escolhida, com_posicao=True) == esperado


# ---- o bloco ----


def bloco(*resposta, opcoes=None, **campos):
    b = bloco_ai(modo="escolha", contexto="Escolha a certa.", opcoes=opcoes, **campos)
    return b | {"resposta": [{"variavel": v, "recebe": r} for v, r in resposta or [("certa", "texto")]]}


def disse(escolhida, *opcoes, faltam=False):
    return {"motivo": "Porque sim.", "opcoes": list(opcoes), "resposta": escolhida, "faltam_dados": faltam}


LIDO = fixa("lido", QUESTOES["11"]["texto"], "string")
VARIAVEIS = [LIDO, fixa("certa", "antes", "string"), fixa("letra", "x", "string"), fixa("n", 0)]
RAMOS = {"respondeu": [texto("{n} {letra} {certa}")], "duvida": [texto("dúvida {certa}")]}


def test_a_instrucao_e_o_esquema():
    instrucao, esquema = ai.pedido(bloco(opcoes=4), {})
    assert instrucao.startswith("Escolha a certa.") and "4 opções" in instrucao and "Ele é dado" in instrucao
    assert list(esquema["properties"]) == ["motivo", "opcoes", "resposta", "faltam_dados"]
    assert "None" not in ai.pedido(bloco(), {})[0]


def test_a_posicao_o_rotulo_e_o_texto_vao_para_as_variaveis(app, esperar_fim, rodar, motor, modelo, dispositivo):  # noqa: F811
    motor.respostas = [[disse("b) 12", "a) 16", "b) 12", "c) 15"), disse("12", "15", "16", "12"), disse("b", "16", "12", "15")]]
    b = bloco(("n", "posicao"), ("letra", "rotulo"), ("certa", "texto"), **RAMOS)
    rodar(VARIAVEIS, b)
    esperar_fim()
    assert digitado(dispositivo) == "2 b 12"
    assert "n = 2; letra = “b”; certa = “12”" in linhas(app)[0]["texto"]


def test_escolhas_diferentes_e_dados_faltando_seguem_por_em_duvida(app, esperar_fim, rodar, motor, modelo, dispositivo):  # noqa: F811
    opcoes = ["16", "12", "15"]
    motor.respostas = [[disse("12", *opcoes), disse("16", *opcoes), disse("12", *opcoes)]]
    rodar(VARIAVEIS, bloco(**RAMOS))
    esperar_fim()
    assert digitado(dispositivo) == "dúvida antes" and "não bateram" in linhas(app)[0]["texto"]


def test_sem_o_rotulo_no_texto_segue_por_em_duvida_so_se_ele_foi_pedido():
    from clicker_bot.conferencia import decidir

    lido, r = QUESTOES["6"]["texto"], json.dumps(disse("A jump rope", "A jump rope", "A song book", "A teddy bear"))
    por_nome = {v["nome"]: v for v in VARIAVEIS}
    assert decidir(bloco(), [r] * 3, por_nome, lido)[0] == {"certa": ("A jump rope", "A jump rope")}
    with pytest.raises(Duvida, match="letra nem número"):
        decidir(bloco(("letra", "rotulo")), [r] * 3, por_nome, lido)
    with pytest.raises(Duvida, match="faltam dados"):
        decidir(bloco(), [r, r, json.dumps(disse("nenhuma", "A jump rope", faltam=True))], por_nome, lido)
    votada = bloco(na_duvida="mais_votada")
    assert decidir(votada, [r, r, "nada disso"], por_nome, lido)[2] == 2
    assert decidir(bloco(conferir=False), [r], por_nome, lido)[2] == 1  # uma resposta só: a lista dela basta


@pytest.mark.parametrize("b, trecho", [
    (bloco(opcoes=1), "2 a 10"), (bloco(opcoes=11), "2 a 10"), (bloco(opcoes=True), "2 a 10"),
    (bloco(("n", "texto")), "variável de texto"), (bloco(("n", "rotulo")), "variável de texto"), (bloco(("certa", "posicao")), "numérica"),
    (bloco(("certa", "outra")), "o que cada variável recebe"), (bloco((None, "texto")), "variável de cada resposta"),
])  # fmt: skip
def test_salvar_recusa(app, b, trecho):
    recusa = salvar(app, "f", [b], variaveis=VARIAVEIS)
    assert recusa["caminho"] == [0] and trecho in recusa["motivo"]


def test_a_quantidade_de_opcoes_e_so_deste_modo(app):
    assert "formato" in salvar(app, "f", [bloco_ai(opcoes=3)], variaveis=[LIDO, fixa("loja", "", "string")])
    b = bloco()
    del b["opcoes"]
    assert "formato" in salvar(app, "f", [b], variaveis=VARIAVEIS)


def test_testar_mostra_o_que_cada_resposta_escolheu(app, modelo, motor):
    from test_testar_ai import resultado

    app.abrir_editor()
    motor.respostas = [[disse("12", "16", "12", "15"), disse("b", "16", "12", "15"), disse("nada", "16", "12", "15")]]
    assert app.testar_ai(bloco(("n", "posicao")), VARIAVEIS, {"texto": LIDO["valor"]}) is None
    r = resultado(app)
    assert r["ramo"] == "duvida" and [x["valores"] for x in r["respostas"]] == [[["n", "2"]], [["n", "2"]], []]
    assert r["respostas"][2]["motivo"] == "Porque sim." and "não está no texto" in r["respostas"][2]["problema"]
