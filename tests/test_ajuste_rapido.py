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


# ---- condições editáveis (marcar na tela pela janela principal) ----

from test_clique import ATUAL  # noqa: E402
from test_condicoes_editaveis import OUTRA, OUTRA_TELA, b, dentro  # noqa: E402, F401 (fixture)
from test_imagem import decisao, imagem, tirar  # noqa: E402, F401 (fixture)


def marcar_pelo_ajuste(app, dispositivo, area=OUTRA, tela=OUTRA_TELA):
    dispositivo.recortes[tuple(area)] = tela
    assert app.iniciar_marcacao(ATUAL, referencia=True, principal=True) is None
    assert app.marcado({"area": area}) is None
    return app.marcacao()


def test_marcar_pelo_ajuste_esconde_e_mostra_a_janela_principal(app, dispositivo, editor, marcador, principal, b):
    app.fechar_editor()
    editor.pedidos.clear()
    marcado = marcar_pelo_ajuste(app, dispositivo)
    assert principal.pedidos == ["esconder", "mostrar"] and editor.pedidos == []
    assert marcado["area"] == OUTRA and (app._rascunho / marcado["referencia"]).read_bytes() == OUTRA_TELA
    assert app.imagem_da_referencia(marcado["referencia"]).startswith("data:image/png;base64,")


def test_marcar_pelo_ajuste_com_o_editor_aberto_e_recusado(app, principal, b):
    assert app.iniciar_marcacao(ATUAL, referencia=True, principal=True) == "Feche o editor para marcar na tela pelo ajuste rápido."
    assert principal.pedidos == []


def test_cancelar_a_marcacao_mostra_a_janela_principal(app, principal, b):
    app.fechar_editor()
    assert app.iniciar_marcacao(ATUAL, referencia=True, principal=True) is None
    app.cancelar_marcacao()
    assert app.marcacao() == {"cancelada": True} and principal.pedidos == ["esconder", "mostrar"]


def test_salvar_troca_a_area_e_a_imagem_e_apaga_a_antiga(app, dispositivo, tmp_path, b):
    antiga, _ = b
    app.fechar_editor()
    nova = marcar_pelo_ajuste(app, dispositivo)["referencia"]
    x, y, largura, altura = OUTRA
    assert app.salvar_ajuste("B", {}, {}, {"C": {"x": x, "y": y, "largura": largura, "altura": altura, "referencia": nova}}) is None
    condicao = lido(tmp_path, "B")["blocos"][0]["condicoes"][0]
    assert [condicao[k] for k in ("x", "y", "largura", "altura", "referencia")] == [*OUTRA, nova] and condicao["editavel"] == "C"
    assert (tmp_path / "fluxos" / "B" / nova).read_bytes() == OUTRA_TELA
    assert not (tmp_path / "fluxos" / "B" / antiga).exists()


def test_condicao_sem_imagem_e_recusada(app, b):
    app.fechar_editor()
    assert "marque a área" in app.salvar_ajuste("B", {}, {}, {"C": {"x": 1, "y": 1, "largura": 0, "altura": 1, "referencia": "x.png"}})


def test_mudar_so_a_variavel_mantem_a_imagem_que_o_fluxo_ja_tem(app, tmp_path, tirar):
    ref = tirar()
    assert app.salvar_fluxo("B", [texto("{n}"), decisao(ed(imagem(ref), "C"))], None, None, ATUAL, [editavel(fixa("n", 5))]) is None
    app.fechar_editor()
    assert app.salvar_ajuste("B", {"n": {"valor": 9}}, {}) is None
    assert lido(tmp_path, "B")["variaveis"][0]["valor"] == 9
    assert (tmp_path / "fluxos" / "B" / ref).is_file()
