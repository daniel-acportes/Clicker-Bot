import pytest


def test_pasta_vazia(app):
    assert app.listar() == {"gravacoes": [], "danificadas": [], "selecionada": None, "particoes": []}


def test_lista_em_ordem_com_duracao_e_etapas(app, criar):
    criar("relatório")
    criar("Abrir caixa", duracao=3)
    assert app.listar()["gravacoes"] == [
        {"nome": "Abrir caixa", "duracao": 3, "etapas": 5, "icone": "ads_click", "particao": None},
        {"nome": "relatório", "duracao": 72.4, "etapas": 5, "icone": "ads_click", "particao": None},
    ]


@pytest.mark.parametrize(
    "campos",
    [
        {"etapas": None},
        {"duracao": "longa"},
        {"duracao": -1},
        {"resolucao": [1920]},
        {"ajustes": {}},
        {"ajustes": {"velocidade": 0, "ciclos": None}},
        {"ajustes": {"velocidade": 1, "ciclos": 100}},
        {"etapas": [{"tempo": 1, "tipo": "desconhecido"}]},
        {"etapas": [{"tempo": 1, "tipo": "tecla"}]},
        {"etapas": [{"tempo": 1, "tipo": "rolagem", "dx": "0", "dy": 0, "x": 1, "y": 1}]},
    ],
)
def test_conteudo_invalido_nao_impede_os_outros(app, criar, campos):
    criar("boa")
    criar("ruim", **campos)
    resposta = app.listar()
    assert [g["nome"] for g in resposta["gravacoes"]] == ["boa"]
    assert resposta["danificadas"] == ["ruim"]


def test_arquivo_que_nao_e_json(app, criar, tmp_path):
    criar("boa")
    (tmp_path / "gravacoes" / "lixo.json").write_bytes(b"\xff{")
    (tmp_path / "gravacoes" / "numero.json").write_text("5")
    resposta = app.listar()
    assert [g["nome"] for g in resposta["gravacoes"]] == ["boa"]
    assert resposta["danificadas"] == ["lixo", "numero"]


def test_seleciona_uma_por_vez(app, criar):
    criar("a")
    criar("b")
    app.selecionar("a")
    app.selecionar("b")
    assert app.listar()["selecionada"] == "b"
