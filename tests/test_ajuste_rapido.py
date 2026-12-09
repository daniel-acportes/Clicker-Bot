"""Ajuste rápido (ADR 0009): muda os valores das variáveis, laços e condições editáveis do próprio fluxo, sem o editor."""

from conftest import salvar
from test_decisao import texto
from test_lacos import ate_, repetir
from test_lacos_editaveis import ed
from test_valores_proprios import com_valores, editavel, lido
from test_variaveis import aleatoria, fixa


def criar(app, variaveis=(), blocos=None):
    assert salvar(app, "B", blocos or [texto("{n}" if any(v["nome"] == "n" for v in variaveis) else "x")], variaveis=list(variaveis)) is None


def test_muda_variaveis_e_lacos_no_proprio_fluxo(app, tmp_path):
    criar(app, [editavel(fixa("n", 5)), editavel(aleatoria("r", 1, 3))], [texto("{n}"), ed(repetir(texto("x"), vezes=2), "V")])
    assert app.salvar_ajuste("B", {"n": {"valor": 9}, "r": {"minimo": 2, "maximo": 8}}, {"V": {"vezes": 7}}) is None
    salvo = lido(tmp_path, "B")
    assert salvo["variaveis"] == [editavel(fixa("n", 9)), editavel(aleatoria("r", 2, 8))]
    assert salvo["blocos"][1]["vezes"] == 7 and salvo["blocos"][1]["editavel"] == "V"


def test_o_limite_do_repetir_ate(app, tmp_path):
    criar(app, blocos=[ed(ate_(texto("x"), limite={"voltas": 3}), "U")])
    assert app.salvar_ajuste("B", {}, {"U": {"voltas": 10}}) is None
    assert lido(tmp_path, "B")["blocos"][0]["limite"] == {"voltas": 10}


def test_mantem_repeticao_tempo_icone_e_particao(app, tmp_path):
    criar(app, [editavel(fixa("n", 5))])
    app.selecionar_fluxo("B")
    assert app.salvar_repeticao(None, 90) is None
    antes = next(f for f in app.listar_fluxos()["fluxos"] if f["nome"] == "B")
    assert app.salvar_ajuste("B", {"n": {"valor": 1}}, {}) is None
    depois = next(f for f in app.listar_fluxos()["fluxos"] if f["nome"] == "B")
    assert {k: depois[k] for k in ("repeticao", "tempo", "icone", "particao")} == {k: antes[k] for k in ("repeticao", "tempo", "icone", "particao")}


def test_os_fluxos_que_usam_este_acompanham(app, tmp_path):
    criar(app, [editavel(fixa("n", 5))])
    assert salvar(app, "A", [com_valores("B", n={"valor": 9})]) is None
    assert app.salvar_ajuste("B", {"n": {"valor": 1}}, {}) is None
    assert lido(tmp_path, "A")["blocos"] == [com_valores("B", n={"valor": 9})]  # o valor próprio de A continua valendo


def test_recusa_o_que_nao_e_editavel_ou_invalido(app, tmp_path):
    criar(app, [fixa("n", 5), editavel(fixa("m", 1))], [texto("{n}{m}"), ed(repetir(texto("x")), "V")])
    assert "não é editável" in app.salvar_ajuste("B", {"n": {"valor": 9}}, {})
    assert app.salvar_ajuste("B", {"m": {"valor": "x"}}, {}) is not None
    assert "999" in app.salvar_ajuste("B", {}, {"V": {"vezes": 5000}})
    assert "não tem esse laço" in app.salvar_ajuste("B", {}, {"X": {"vezes": 2}})
    assert app.salvar_ajuste("B", "x", {}) == "O ajuste não está no formato esperado."
    assert lido(tmp_path, "B")["variaveis"][1]["valor"] == 1


def test_recusa_fluxo_aberto_no_editor_ou_que_nao_existe(app):
    criar(app, [editavel(fixa("n", 5))])
    assert app.abrir_editor("B") is None
    assert app.salvar_ajuste("B", {"n": {"valor": 9}}, {}) == "Feche o editor antes de ajustar este fluxo."
    assert app.salvar_ajuste("Fantasma", {}, {}) == "Esse fluxo não existe mais."


def test_a_lista_diz_quais_fluxos_tem_ajuste(app):
    criar(app, [editavel(fixa("n", 5))])
    assert salvar(app, "C", [texto("x")]) is None
    assert salvar(app, "D", [ed(repetir(texto("x")), "V")]) is None
    assert {f["nome"]: f["ajustavel"] for f in app.listar_fluxos()["fluxos"]} == {"B": True, "C": False, "D": True}
