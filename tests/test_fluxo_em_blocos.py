"""Ticket 01: o fluxo é guardado como uma árvore de blocos (ADR 0004); o formato antigo (sem versão) continua sendo lido."""

import json
import zipfile

import pytest

from clicker_bot.app import trocar_gravacao
from conftest import ETAPAS
from test_executar import INICIO, ate, esperar_fim  # noqa: F401 (fixture)

N = len(ETAPAS)


def item(nome, velocidade=1, ciclos=1):
    return {"nome": nome, "velocidade": velocidade, "ciclos": ciclos}


def bloco(nome, velocidade=1, ciclos=1):
    return {"tipo": "gravacao"} | item(nome, velocidade, ciclos)


def antigo(*itens, **campos):
    return {"repeticao": 1, "gravacoes": list(itens)} | campos


def novo(*blocos, **campos):
    return {"versao": 2, "repeticao": 1, "blocos": list(blocos)} | campos


@pytest.fixture
def escrever(tmp_path):
    pasta = tmp_path / "fluxos"

    def escrever(nome, dados):
        pasta.mkdir(exist_ok=True)
        (pasta / f"{nome}.json").write_text(json.dumps(dados), encoding="utf-8")
        return pasta / f"{nome}.json"

    return escrever


def lido(tmp_path, nome="f"):
    return json.loads((tmp_path / "fluxos" / f"{nome}.json").read_text(encoding="utf-8"))


# ---- leitura do formato antigo ----


def test_fluxo_antigo_e_listado_como_fila_de_blocos_de_gravacao_e_o_arquivo_nao_muda(app, escrever, tmp_path):
    arquivo = escrever("f", antigo(item("a", 2.5, 3), item("b", 1, None), repeticao=4))
    antes = arquivo.read_bytes()
    [f] = app.listar_fluxos()["fluxos"]
    assert f["blocos"] == [bloco("a", 2.5, 3), bloco("b", 1, None)]
    assert f["repeticao"] == 4
    assert arquivo.read_bytes() == antes


def test_fluxo_antigo_executa_e_o_arquivo_nao_muda(app, criar, escrever, dispositivo, esperar_fim):
    criar("a", duracao=4)
    arquivo = escrever("f", antigo(item("a")))
    antes = arquivo.read_bytes()
    app.selecionar_fluxo("f")
    app.executar()
    esperar_fim()
    assert len(dispositivo.enviadas) == N
    assert arquivo.read_bytes() == antes


def test_executar_o_formato_novo_envia_o_mesmo_que_o_antigo(app, criar, escrever, dispositivo, esperar_fim):
    criar("a", duracao=4)
    criar("b", duracao=3, etapas=ETAPAS[:3])
    escrever("f", antigo(item("a", 2, 2), item("b", 0.5, 1), repeticao=2))
    app.selecionar_fluxo("f")
    app.executar()
    esperar_fim()
    do_antigo = list(dispositivo.enviadas)
    dispositivo.enviadas.clear()
    escrever("f", novo(bloco("a", 2, 2), bloco("b", 0.5, 1), repeticao=2))
    app.executar()
    esperar_fim()
    assert [e for _, e in dispositivo.enviadas] == [e for _, e in do_antigo]
    inicio_novo = dispositivo.enviadas[0][0] - do_antigo[0][0]
    assert [t - inicio_novo for t, _ in dispositivo.enviadas] == pytest.approx([t for t, _ in do_antigo])


# ---- formato novo ----


def test_salvar_grava_o_formato_novo_com_versao_e_blocos(app, tmp_path):
    assert app.salvar_fluxo("f", [item("a", 2.5, 3), item("b", 1, None)]) is None
    assert lido(tmp_path) == novo(bloco("a", 2.5, 3), bloco("b", 1, None))


def test_salvar_de_novo_um_fluxo_antigo_o_reescreve_no_formato_novo(app, escrever, tmp_path):
    escrever("f", antigo(item("a"), repeticao=None, tempo=60))
    assert app.salvar_fluxo("f", [item("a"), item("b")], "f") is None
    assert lido(tmp_path) == novo(bloco("a"), bloco("b"), repeticao=None, tempo=60)


@pytest.mark.parametrize("versao", [1, 3, "2", None, True, 2.5])
def test_versao_desconhecida_e_fluxo_danificado(app, escrever, versao):
    escrever("f", novo(bloco("a")) | {"versao": versao})
    assert app.listar_fluxos()["danificados"] == ["f"]


@pytest.mark.parametrize(
    "blocos",
    ["a", [item("a")], [{"tipo": "outro"} | item("a")], [bloco("a", velocidade=9)], [bloco("a") | {"extra": 1}], [3]],
)
def test_bloco_invalido_e_fluxo_danificado(app, escrever, blocos):
    escrever("f", novo() | {"blocos": blocos})
    assert app.listar_fluxos()["danificados"] == ["f"]


# ---- renomear e excluir gravação em qualquer profundidade ----


def test_trocar_gravacao_alcanca_ramos_e_lacos():
    arvore = [
        bloco("a"),
        {"tipo": "decisao", "entao": [bloco("a", 2)], "senao": [{"tipo": "laco", "blocos": [bloco("b"), bloco("a")]}]},
    ]
    assert trocar_gravacao(arvore, "a", "z") == [
        bloco("z"),
        {"tipo": "decisao", "entao": [bloco("z", 2)], "senao": [{"tipo": "laco", "blocos": [bloco("b"), bloco("z")]}]},
    ]
    assert trocar_gravacao(arvore, "a", None) == [
        {"tipo": "decisao", "entao": [], "senao": [{"tipo": "laco", "blocos": [bloco("b")]}]},
    ]


def test_renomear_e_excluir_gravacao_atualizam_os_blocos(app, criar, escrever, tmp_path):
    criar("a")
    criar("b")
    escrever("f", novo(bloco("a"), bloco("b"), bloco("a", 2)))
    assert app.renomear("a", "z") is None
    assert lido(tmp_path)["blocos"] == [bloco("z"), bloco("b"), bloco("z", 2)]
    assert app.excluir("z") is None
    assert lido(tmp_path) == novo(bloco("b"))


# ---- exportar e importar ----


def test_exportar_um_fluxo_antigo_leva_o_formato_novo(app, criar, escrever, escolha, tmp_path):
    criar("a")
    escrever("F", antigo(item("a"), repeticao=2))
    (tmp_path / "saida").mkdir()
    escolha.caminho = str(tmp_path / "saida" / "x.clicker")
    assert app.exportar("X", [], ["F"]) == {"salvo": "x.clicker"}
    with zipfile.ZipFile(tmp_path / "saida" / "x.clicker") as z:
        assert json.loads(z.read("fluxos/F.json")) == novo(bloco("a"), repeticao=2)


@pytest.mark.parametrize("formato", [antigo(item("a")), novo(bloco("a"))])
def test_importar_aceita_o_antigo_e_o_novo_e_grava_o_novo(app, escolha, tmp_path, formato):
    caminho = tmp_path / "vindo.clicker"
    gravacao = {"resolucao": [1920, 1080], "duracao": 72.4, "ajustes": {"velocidade": 1, "ciclos": None}, "etapas": ETAPAS}
    with zipfile.ZipFile(caminho, "w") as z:
        z.writestr("exportacao.json", json.dumps({"versao": 1, "nome": "P"}))
        z.writestr("gravacoes/a.json", json.dumps(gravacao))
        z.writestr("fluxos/F.json", json.dumps(formato))
    escolha.caminho = str(caminho)
    assert "importado" in app.importar()
    assert lido(tmp_path, "F") == novo(bloco("a"))


# ---- ponto de parada ----


def test_o_ponto_de_parada_guarda_o_bloco(app, criar, escrever, dispositivo, tmp_path, esperar_fim):
    for nome in "ab":
        criar(nome, duracao=4)
    escrever("f", novo(bloco("a"), bloco("b")))
    app.selecionar_fluxo("f")
    dispositivo.travar_a_partir_de = INICIO + 4.6
    dispositivo.ao_atalho("executar")
    ate(lambda: len(dispositivo.enviadas) == N + 1)
    assert json.loads((tmp_path / "pontos_de_parada" / "f.json").read_text(encoding="utf-8")) == {"bloco": 1, "repeticao": 0}
    dispositivo.ao_atalho("executar")
    esperar_fim()


def test_ponto_de_parada_antigo_continua_aceito(app, criar, escrever, dispositivo, tmp_path, notificadas, esperar_fim):
    for nome in "ab":
        criar(nome, duracao=4)
    escrever("f", novo(bloco("a"), bloco("b")))
    (tmp_path / "pontos_de_parada").mkdir()
    (tmp_path / "pontos_de_parada" / "f.json").write_text('{"gravacao": 1, "repeticao": 0}', encoding="utf-8")
    app.selecionar_fluxo("f")
    app.executar()
    assert ["ponto", {"nome": "f", "gravacao": 2, "total": 2}] in notificadas()
    app.executar(True)
    esperar_fim()
    assert len(dispositivo.enviadas) == N  # só a "b"
