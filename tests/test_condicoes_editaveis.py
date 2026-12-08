"""Condição editável: o nome na condição de imagem, os valores próprios de condições no bloco do fluxo, a execução, a atualização ao salvar o fluxo
de dentro, e as imagens dos valores próprios (limpeza, exportação e importação)."""

import pytest

from conftest import salvar
from test_atualizar_valores_proprios import avisos
from test_clique import ATUAL
from test_decisao import digitado
from test_executar import esperar_fim  # noqa: F401 (fixture)
from test_fluxo_dentro import arquivo, executar, fluxo, motivo_do_erro
from test_imagem import AREA, TELA, decisao, imagem, imagens_de, tirar  # noqa: F401 (fixture)
from test_lacos import ate_
from test_lacos_editaveis import ed
from test_valores_proprios import lido

OUTRA = [30, 40, 6, 3]
OUTRA_TELA = bytes(range(100, 118))


def proprio(referencia, area=OUTRA):
    return dict(zip(("x", "y", "largura", "altura"), area)) | {"referencia": referencia}


def com_condicoes(nome, **condicoes):
    return {"tipo": "fluxo", "nome": nome, "imagens": condicoes}


def dentro(app, *blocos, editaveis_renomeados=None):
    """Salva (ou edita) o fluxo B com os `blocos`."""
    existe = (app._fluxos / "B.json").exists()
    return app.salvar_fluxo("B", list(blocos), "B" if existe else None, None, ATUAL, [], None, editaveis_renomeados)


@pytest.fixture
def b(app, tirar):
    """B: decide pela condição de imagem editável C (com a tela de agora igual à referência dela, dá ENTÃO). Devolve a referência de B e uma
    tirada para o valor próprio, de outra área."""
    ref = tirar()
    assert dentro(app, decisao(ed(imagem(ref), "C"))) is None
    return ref, tirar(OUTRA_TELA, OUTRA)


# ---- a condição editável ----


@pytest.mark.parametrize("modo", [{}, {"modo": "igual"}, {"modo": "existe"}])
def test_a_condicao_de_imagem_com_referencia_editavel_vai_no_arquivo(app, tmp_path, tirar, modo):
    condicao = ed(imagem(tirar(), **modo), "C")
    assert salvar(app, "f", [decisao(condicao)], resolucao=ATUAL) is None
    assert lido(tmp_path, "f")["blocos"][0]["condicoes"] == [condicao]


def test_vale_tambem_no_repetir_ate(app, tmp_path, tirar):
    laco = ate_(condicoes=[ed(imagem(tirar()), "C")])
    assert salvar(app, "f", [laco], resolucao=ATUAL) is None
    assert lido(tmp_path, "f")["blocos"] == [laco]


@pytest.mark.parametrize("nome", ["", "1a", "a b", "a" * 41, 3, None])
def test_o_nome_segue_a_regra_das_variaveis(app, tirar, nome):
    recusa = salvar(app, "f", [decisao(imagem(tirar()) | {"editavel": nome})], resolucao=ATUAL)
    assert recusa["caminho"] == [0] and "nome" in recusa["motivo"]


def test_a_condicao_com_print_temporario_nao_pode_ser_editavel(app):
    temporaria = {"tipo": "imagem", "x": 1, "y": 1, "largura": 2, "altura": 2, "temporario": "t", "semelhanca": 95, "negar": False, "editavel": "C"}
    recusa = salvar(app, "f", [{"tipo": "print", "temporario": "t"}, decisao(temporaria)], resolucao=ATUAL)
    assert recusa["caminho"] == [1] and "temporário" in recusa["motivo"]


def test_outras_condicoes_nao_podem_ser_editaveis(app):
    app_aberto = {"tipo": "app", "app": "x.exe", "negar": False, "editavel": "C"}
    assert salvar(app, "f", [decisao(app_aberto)])["caminho"] == [0]


def test_o_nome_e_unico_entre_condicoes_e_lacos(app, tirar):
    recusa = salvar(app, "f", [ed(ate_(limite={"voltas": 2}), "volta"), decisao(ed(imagem(tirar()), "Volta"))], resolucao=ATUAL)
    assert recusa["caminho"] == [1] and "Volta" in recusa["motivo"]


def test_as_condicoes_editaveis_do_fluxo_com_a_miniatura_e_a_resolucao(app, b):
    [c] = app.condicoes_editaveis("B")
    assert c["nome"] == "C" and c["modo"] == "igual" and [c[k] for k in ("x", "y", "largura", "altura")] == AREA
    assert c["miniatura"].startswith("data:image/png;base64,") and c["resolucao"] == ATUAL
    assert app.condicoes_editaveis("Fantasma") == []


# ---- o bloco com valores próprios de condições ----


def test_o_bloco_guarda_as_condicoes_e_a_imagem_fica_na_pasta_do_fluxo_de_fora(app, tmp_path, b):
    _, nova = b
    assert salvar(app, "A", [com_condicoes("B", C=proprio(nova))]) is None
    assert lido(tmp_path, "A")["blocos"] == [com_condicoes("B", C=proprio(nova))]
    assert imagens_de(tmp_path, "A") == [nova]


@pytest.mark.parametrize("valor", [
    {"x": "a"},
    {"largura": 0},
    {"referencia": "../x.png"},
    {"semelhanca": 50},  # só a área e a referência mudam
    {"modo": "existe"},
])
def test_valor_invalido_e_recusado_dizendo_o_bloco_e_a_condicao(app, b, valor):
    recusa = salvar(app, "A", [{"tipo": "print"}, com_condicoes("B", C=valor)])
    assert recusa["caminho"] == [1] and "B" in recusa["motivo"] and "C" in recusa["motivo"]


@pytest.mark.parametrize("condicoes", [{}, {"C": {}}, "x", {"C": 3}])
def test_condicoes_malformadas_sao_recusadas(app, b, condicoes):
    assert salvar(app, "A", [{"tipo": "fluxo", "nome": "B", "imagens": condicoes}]) is not None


def test_a_referencia_do_valor_proprio_precisa_existir(app, b):
    recusa = salvar(app, "A", [com_condicoes("B", C=proprio("0123456789abcdef.png"))])
    assert recusa["caminho"] == [0]


def test_so_condicao_editavel_aceita_valor_proprio(app, b):
    _, nova = b
    assert salvar(app, "A", [com_condicoes("B", sumida=proprio(nova))]) is not None
    assert salvar(app, "A", [com_condicoes("B", c=proprio(nova))]) is None  # sem olhar maiúsculas


# ---- a execução ----


def rodar_a(app, dispositivo, esperar_fim, *blocos):
    assert salvar(app, "A", list(blocos)) is None
    executar(app, dispositivo)
    esperar_fim()
    return digitado(dispositivo)


def test_roda_com_a_area_e_a_imagem_proprias_e_o_outro_bloco_com_as_dele(app, dispositivo, esperar_fim, b):
    _, nova = b
    dispositivo.recortes[tuple(AREA)] = bytes(reversed(TELA))  # a área de B não é mais igual à referência dele
    assert rodar_a(app, dispositivo, esperar_fim, com_condicoes("B", C=proprio(nova)), fluxo("B")) == "ES"


def test_o_fluxo_de_dentro_sozinho_usa_as_dele(app, dispositivo, esperar_fim, b):
    _, nova = b
    assert salvar(app, "A", [com_condicoes("B", C=proprio(nova))]) is None
    dispositivo.recortes[tuple(AREA)] = bytes(reversed(TELA))
    app.fechar_editor()  # o fluxo aberto no editor não roda
    executar(app, dispositivo, "B")
    esperar_fim()
    assert digitado(dispositivo) == "S"


def test_a_area_propria_troca_a_resolucao_como_a_do_fluxo_de_dentro(app, dispositivo, esperar_fim, b):
    _, nova = b
    assert salvar(app, "A", [com_condicoes("B", C=proprio(nova))]) is None
    dispositivo.aceitos, dispositivo.tela = [ATUAL, [1600, 900]], [1600, 900]
    executar(app, dispositivo)
    esperar_fim()
    assert dispositivo.trocas[0][0] == ATUAL and digitado(dispositivo) == "E"


def test_valor_proprio_invalido_na_execucao_para_com_o_motivo_dizendo_o_fluxo(app, dispositivo, esperar_fim, tmp_path, b):
    ref, nova = b
    assert salvar(app, "A", [com_condicoes("B", C=proprio(nova))]) is None
    arquivo(tmp_path, "B", [decisao(imagem(ref))], resolucao=ATUAL)  # deixou de ser editável, fora do app
    executar(app, dispositivo)
    esperar_fim()
    assert "B" in motivo_do_erro(app) and digitado(dispositivo) == ""


# ---- as imagens dos valores próprios ----


def test_a_imagem_do_valor_proprio_nao_e_sobra_e_sai_quando_ninguem_usa(app, tmp_path, b):
    _, nova = b
    assert salvar(app, "A", [com_condicoes("B", C=proprio(nova))]) is None
    app.fechar_editor()
    assert app.abrir_editor("A") is None
    assert salvar(app, "A", [com_condicoes("B", C=proprio(nova)), fluxo("B")], original="A") is None
    assert imagens_de(tmp_path, "A") == [nova]
    assert salvar(app, "A", [fluxo("B")], original="A") is None
    assert imagens_de(tmp_path, "A") == []


def test_exportar_e_importar_levam_a_imagem_do_valor_proprio(app, tmp_path, escolha, b):
    ref, nova = b
    assert salvar(app, "A", [com_condicoes("B", C=proprio(nova))]) is None
    pasta = tmp_path / "saida"
    pasta.mkdir()
    escolha.caminho = str(pasta / "p.clicker")
    app.exportar("P", [], ["A"])
    for n in ("A", "B"):
        (tmp_path / "fluxos" / f"{n}.json").unlink()
    for n, r in (("A", nova), ("B", ref)):
        (tmp_path / "fluxos" / n / r).unlink()
    assert "importado" in app.importar()
    assert lido(tmp_path, "A")["blocos"] == [com_condicoes("B", C=proprio(nova))]
    assert imagens_de(tmp_path, "A") == [nova] and imagens_de(tmp_path, "B") == [ref]


# ---- salvar o fluxo de dentro ----


@pytest.fixture
def usa(app, b, notificadas):
    ref, nova = b
    assert salvar(app, "A", [com_condicoes("B", C=proprio(nova))]) is None
    notificadas()
    return ref, nova


def test_renomear_a_condicao_leva_o_valor_junto(app, usa, tmp_path, notificadas):
    ref, nova = usa
    assert dentro(app, decisao(ed(imagem(ref), "Botao")), editaveis_renomeados={"C": "Botao"}) is None
    assert lido(tmp_path, "A")["blocos"] == [com_condicoes("B", Botao=proprio(nova))]
    assert avisos(notificadas) == [] and imagens_de(tmp_path, "A") == [nova]


@pytest.mark.parametrize("novo", [
    lambda ref: decisao(imagem(ref)),  # deixou de ser editável
    lambda ref: decisao({"tipo": "app", "app": "x.exe", "negar": False}),  # apagada
    lambda ref: decisao(ed(imagem(ref, modo="existe"), "C")),  # trocou "igual" por "contém"
])
def test_apagar_desmarcar_ou_trocar_o_modo_descarta_com_aviso(app, usa, tmp_path, notificadas, novo):
    ref, _ = usa
    assert dentro(app, novo(ref)) is None
    assert lido(tmp_path, "A")["blocos"] == [fluxo("B")] and imagens_de(tmp_path, "A") == []
    [aviso] = avisos(notificadas)
    assert "A" in aviso
