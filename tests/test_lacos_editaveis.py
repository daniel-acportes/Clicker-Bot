"""Laço editável: o nome no laço, os valores próprios de laços no bloco do fluxo, a execução e a atualização ao salvar o fluxo de dentro."""

import pytest

from conftest import salvar
from test_atualizar_valores_proprios import avisos
from test_decisao import digitado, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)
from test_fluxo_dentro import arquivo, executar, fluxo, motivo_do_erro
from test_lacos import ate_, repetir
from test_valores_proprios import lido


def ed(laco, nome="L"):
    return laco | {"editavel": nome}


def com_lacos(nome, **lacos):
    return {"tipo": "fluxo", "nome": nome, "lacos": lacos}


def dentro(app, *blocos, editaveis_renomeados=None):
    """Salva (ou edita) o fluxo B com os `blocos`."""
    existe = (app._fluxos / "B.json").exists()
    return app.salvar_fluxo("B", list(blocos), "B" if existe else None, None, None, [], None, editaveis_renomeados)


# ---- o laço editável ----


@pytest.mark.parametrize("laco", [ed(repetir(texto("x"))), ed(ate_(texto("x"), limite={"voltas": 3})), ed(ate_(limite={"segundos": 5}))])
def test_o_laco_editavel_vai_no_arquivo(app, tmp_path, laco):
    assert salvar(app, "f", [laco]) is None
    assert lido(tmp_path, "f")["blocos"] == [laco]


@pytest.mark.parametrize("nome", ["", "1a", "a b", "a" * 41, 3, True, None])
def test_o_nome_segue_a_regra_das_variaveis(app, nome):
    recusa = salvar(app, "f", [texto("a"), ed(repetir(texto("x")), nome)])
    assert recusa["caminho"] == [1] and "nome" in recusa["motivo"]


def test_o_repetir_ate_sem_limite_nao_pode_ser_editavel(app):
    recusa = salvar(app, "f", [ed(ate_(texto("x")))])
    assert recusa["caminho"] == [0] and "limite" in recusa["motivo"]


def test_o_nome_e_unico_entre_os_editaveis_em_qualquer_fila(app):
    recusa = salvar(app, "f", [ed(repetir(texto("x")), "Volta"), repetir(ed(ate_(texto("y"), limite={"voltas": 2}), "volta"))])
    assert recusa["caminho"] == [1, "blocos", 0] and "volta" in recusa["motivo"]


def test_os_lacos_editaveis_do_fluxo_com_os_numeros_atuais(app):
    assert dentro(app, ed(repetir(texto("x"), vezes=3), "V"), repetir(ed(ate_(texto("y"), limite={"voltas": 4}), "U")), repetir(texto("z"))) is None
    assert app.lacos_editaveis("B") == [{"nome": "V", "tipo": "repetir", "vezes": 3}, {"nome": "U", "tipo": "repetir_ate", "limite": {"voltas": 4}}]
    assert app.lacos_editaveis("Fantasma") == []


# ---- o bloco com valores próprios de laços ----


def test_o_bloco_guarda_os_lacos_separados_das_variaveis(app, tmp_path):
    assert dentro(app, ed(repetir(texto("x")))) is None
    assert salvar(app, "A", [com_lacos("B", L={"vezes": 5})]) is None
    assert lido(tmp_path, "A")["blocos"] == [com_lacos("B", L={"vezes": 5})]


@pytest.mark.parametrize("laco, valor", [
    (repetir(texto("x")), {"vezes": 0}),
    (repetir(texto("x")), {"vezes": 1000}),
    (repetir(texto("x")), {"vezes": 2.5}),
    (repetir(texto("x")), {"voltas": 2}),
    (repetir(texto("x")), {"vezes": 2, "voltas": 2}),
    (ate_(texto("x"), limite={"voltas": 3}), {"voltas": 100000}),
    (ate_(texto("x"), limite={"voltas": 3}), {"segundos": 5}),  # nunca muda o tipo do limite
    (ate_(texto("x"), limite={"segundos": 3}), {"segundos": 86401}),
])
def test_valor_fora_dos_limites_do_painel_e_recusado_dizendo_o_bloco_e_o_laco(app, laco, valor):
    assert dentro(app, ed(laco)) is None
    recusa = salvar(app, "A", [texto("a"), com_lacos("B", L=valor)])
    assert recusa["caminho"] == [1] and "B" in recusa["motivo"] and "L" in recusa["motivo"]


@pytest.mark.parametrize("lacos", [{}, {"L": {}}, "x", {"L": 3}])
def test_lacos_malformados_sao_recusados(app, lacos):
    assert dentro(app, ed(repetir(texto("x")))) is None
    assert salvar(app, "A", [{"tipo": "fluxo", "nome": "B", "lacos": lacos}]) is not None


def test_so_laco_editavel_do_fluxo_de_dentro_aceita_valor_proprio(app):
    assert dentro(app, ed(repetir(texto("x"))), repetir(texto("y"))) is None
    assert salvar(app, "A", [com_lacos("B", sumido={"vezes": 2})]) is not None
    assert salvar(app, "A", [com_lacos("B", l={"vezes": 2})]) is None  # o nome vale sem maiúsculas, como o das variáveis


# ---- a execução ----


def rodar_a(app, dispositivo, esperar_fim, *blocos):
    assert salvar(app, "A", list(blocos)) is None
    executar(app, dispositivo)
    esperar_fim()
    return digitado(dispositivo)


def test_roda_com_o_valor_proprio_e_dois_blocos_sao_independentes(app, dispositivo, esperar_fim):
    assert dentro(app, ed(repetir(texto("x"), vezes=2)), texto("|")) is None
    assert rodar_a(app, dispositivo, esperar_fim, com_lacos("B", L={"vezes": 3}), fluxo("B"), com_lacos("B", L={"vezes": 1})) == "xxx|xx|x|"


def test_o_limite_de_voltas_proprio_do_repetir_ate(app, dispositivo, esperar_fim):
    assert dentro(app, ed(ate_(texto("x"), limite={"voltas": 5}))) is None  # a condição nunca dá verdadeiro: para no limite
    assert rodar_a(app, dispositivo, esperar_fim, com_lacos("B", L={"voltas": 2})) == "xx"


def test_o_fluxo_de_dentro_sozinho_usa_o_dele(app, dispositivo, esperar_fim):
    assert dentro(app, ed(repetir(texto("x"), vezes=2))) is None
    assert salvar(app, "A", [com_lacos("B", L={"vezes": 4})]) is None
    executar(app, dispositivo, "B")
    esperar_fim()
    assert digitado(dispositivo) == "xx"


def test_so_o_fluxo_logo_de_fora_ajusta(app, dispositivo, esperar_fim):
    assert salvar(app, "C", [ed(repetir(texto("c"), vezes=1))]) is None
    assert salvar(app, "B", [ed(repetir(fluxo("C"), vezes=2), "M")]) is None
    assert salvar(app, "A", [com_lacos("B", L={"vezes": 3})]) is not None  # B não tem o laço L
    assert rodar_a(app, dispositivo, esperar_fim, com_lacos("B", M={"vezes": 3})) == "ccc"


@pytest.mark.parametrize("mudado", [
    [repetir(texto("x"))],  # deixou de ser editável
    [ed(ate_(texto("x"), limite={"segundos": 9}))],  # trocou o tipo do limite
])
def test_valor_proprio_invalido_na_execucao_para_com_o_motivo_dizendo_o_fluxo(app, dispositivo, esperar_fim, tmp_path, mudado):
    assert dentro(app, ed(ate_(texto("x"), limite={"voltas": 5}))) is None
    assert salvar(app, "A", [com_lacos("B", L={"voltas": 2})]) is None
    arquivo(tmp_path, "B", mudado)
    executar(app, dispositivo)
    esperar_fim()
    assert "B" in motivo_do_erro(app) and digitado(dispositivo) == ""


def test_exportar_e_importar_levam_o_editavel_e_os_lacos(app, tmp_path, escolha):
    assert dentro(app, ed(repetir(texto("x")))) is None
    assert salvar(app, "A", [com_lacos("B", L={"vezes": 4})]) is None
    pasta = tmp_path / "saida"
    pasta.mkdir()
    escolha.caminho = str(pasta / "p.clicker")
    app.exportar("P", [], ["A"])
    for n in ("A", "B"):
        (tmp_path / "fluxos" / f"{n}.json").unlink()
    assert "importado" in app.importar()
    assert lido(tmp_path, "A")["blocos"] == [com_lacos("B", L={"vezes": 4})]
    assert lido(tmp_path, "B")["blocos"] == [ed(repetir(texto("x")))]


# ---- salvar o fluxo de dentro ----


@pytest.fixture
def usa(app, notificadas):
    assert dentro(app, ed(repetir(texto("x"), vezes=2))) is None
    assert salvar(app, "A", [com_lacos("B", L={"vezes": 7}), repetir(com_lacos("B", L={"vezes": 7}))]) is None
    notificadas()


def lacos_de_A(tmp_path):
    blocos = lido(tmp_path, "A")["blocos"]
    return [blocos[0].get("lacos"), blocos[1]["blocos"][0].get("lacos")]


def test_renomear_o_laco_leva_o_valor_junto(app, usa, tmp_path, notificadas):
    assert dentro(app, ed(repetir(texto("x"), vezes=2), "Novo"), editaveis_renomeados={"L": "Novo"}) is None
    assert lacos_de_A(tmp_path) == [{"Novo": {"vezes": 7}}] * 2
    assert avisos(notificadas) == []


@pytest.mark.parametrize("novo", [
    [texto("x")],  # apagado
    [repetir(texto("x"))],  # deixou de ser editável
    [ed(ate_(texto("x"), limite={"voltas": 3}))],  # virou "Repetir até": o número não é mais de vezes
])
def test_apagar_desmarcar_ou_trocar_descarta_com_aviso(app, usa, tmp_path, notificadas, novo):
    assert dentro(app, *novo) is None
    assert lacos_de_A(tmp_path) == [None, None]
    [aviso] = avisos(notificadas)
    assert "A" in aviso


def test_trocar_o_tipo_do_limite_descarta(app, tmp_path, notificadas):
    assert dentro(app, ed(ate_(texto("x"), limite={"voltas": 3}))) is None
    assert salvar(app, "A", [com_lacos("B", L={"voltas": 9})]) is None
    notificadas()
    assert dentro(app, ed(ate_(texto("x"), limite={"segundos": 3}))) is None
    assert lido(tmp_path, "A")["blocos"] == [fluxo("B")]
    assert len(avisos(notificadas)) == 1


def test_variaveis_e_lacos_convivem_no_bloco(app, tmp_path):
    assert app.salvar_fluxo("B", [texto("{n}"), ed(repetir(texto("x")))], None, None, None, [{"nome": "n", "tipo": "int", "regra": "fixo", "valor": 1, "editavel": True}]) is None
    bloco = com_lacos("B", L={"vezes": 3}) | {"valores": {"n": {"valor": 2}}}
    assert salvar(app, "A", [bloco]) is None
    assert app.salvar_fluxo("B", [texto("{n}"), ed(repetir(texto("x")))], "B", None, None, [{"nome": "n", "tipo": "int", "regra": "fixo", "valor": 5, "editavel": True}]) is None
    assert lido(tmp_path, "A")["blocos"] == [bloco]
