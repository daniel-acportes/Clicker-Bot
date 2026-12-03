import json

import pytest

AJUSTES = {"velocidade": 2.5, "ciclos": 3}


def arquivos(tmp_path):
    return sorted(a.name for a in (tmp_path / "gravacoes").iterdir())


def nomes(app):
    return [g["nome"] for g in app.listar()["gravacoes"]]


def test_renomear_muda_a_lista_e_o_arquivo_mantendo_etapas_e_ajustes(app, criar, tmp_path):
    criar("antigo", ajustes=AJUSTES)
    original = (tmp_path / "gravacoes" / "antigo.json").read_text(encoding="utf-8")
    assert app.renomear("antigo", "  Novo nome ") is None
    assert nomes(app) == ["Novo nome"]
    assert arquivos(tmp_path) == ["Novo nome.json"]
    assert (tmp_path / "gravacoes" / "Novo nome.json").read_text(encoding="utf-8") == original
    assert json.loads(original)["ajustes"] == AJUSTES


@pytest.mark.parametrize(
    "novo", ["", "   ", "a/b", "a\\b", "a:b", "a*b", 'a"b', "a?b", "a<b", "a|b", "fim.", "CON", "../fora"]
)
def test_renomear_recusa_nome_vazio_ou_invalido(app, criar, tmp_path, novo):
    criar("g")
    assert isinstance(app.renomear("g", novo), str)
    assert arquivos(tmp_path) == ["g.json"]


@pytest.mark.parametrize("novo", ["outra", "OUTRA", "Outra "])
def test_renomear_recusa_nome_repetido_sem_diferenciar_maiusculas_e_nao_sobrescreve(app, criar, tmp_path, novo):
    criar("g", duracao=1)
    criar("outra", duracao=2)
    assert "Já existe" in app.renomear("g", novo)
    assert arquivos(tmp_path) == ["g.json", "outra.json"]
    assert json.loads((tmp_path / "gravacoes" / "outra.json").read_text(encoding="utf-8"))["duracao"] == 2
    assert json.loads((tmp_path / "gravacoes" / "g.json").read_text(encoding="utf-8"))["duracao"] == 1


def test_renomear_so_as_maiusculas_da_propria_gravacao_funciona(app, criar, tmp_path):
    criar("caixa")
    assert app.renomear("caixa", "Caixa") is None
    assert arquivos(tmp_path) == ["Caixa.json"]
    assert nomes(app) == ["Caixa"]


def test_renomear_para_o_mesmo_nome_nao_e_erro(app, criar, tmp_path):
    criar("g")
    assert app.renomear("g", "g") is None
    assert arquivos(tmp_path) == ["g.json"]


def test_renomear_a_selecionada_mantem_a_selecao_nela(app, criar):
    criar("a")
    criar("b")
    app.selecionar("a")
    app.renomear("a", "z")
    assert app.listar()["selecionada"] == "z"


def test_renomear_outra_nao_muda_a_selecao(app, criar):
    criar("a")
    criar("b")
    app.selecionar("a")
    app.renomear("b", "z")
    assert app.listar()["selecionada"] == "a"


def test_renomear_recusado_nao_muda_a_selecao(app, criar):
    criar("a")
    criar("b")
    app.selecionar("a")
    app.renomear("a", "b")
    assert app.listar()["selecionada"] == "a"


def test_nome_atual_nao_pode_apontar_para_fora_da_pasta(app, criar, tmp_path):
    criar("g")
    (tmp_path / "fora.json").write_text("{}", encoding="utf-8")
    for atual in ("../fora", "..\\fora", str(tmp_path / "fora")):
        assert isinstance(app.renomear(atual, "dentro"), str)
        assert isinstance(app.excluir(atual), str)
    assert (tmp_path / "fora.json").exists()
    assert not (tmp_path / "gravacoes" / "dentro.json").exists()


def test_renomear_e_excluir_gravacao_que_sumiu_viram_mensagem(app, criar, tmp_path):
    criar("g")
    (tmp_path / "gravacoes" / "g.json").unlink()
    assert isinstance(app.renomear("g", "h"), str)
    assert isinstance(app.excluir("g"), str)


def test_arquivo_em_uso_vira_mensagem_e_nada_muda(app, criar, tmp_path):
    criar("g")
    app.selecionar("g")
    with open(tmp_path / "gravacoes" / "g.json", encoding="utf-8"):
        assert isinstance(app.renomear("g", "h"), str)
        assert isinstance(app.excluir("g"), str)
    assert arquivos(tmp_path) == ["g.json"]
    assert app.listar()["selecionada"] == "g"


def test_excluir_apaga_so_a_gravacao_pedida(app, criar, tmp_path):
    criar("a")
    criar("b")
    assert app.excluir("a") is None
    assert arquivos(tmp_path) == ["b.json"]
    assert nomes(app) == ["b"]


def test_excluir_a_selecionada_limpa_a_selecao(app, criar):
    criar("a")
    criar("b")
    app.selecionar("a")
    app.excluir("a")
    assert app.listar()["selecionada"] is None


def test_excluir_outra_mantem_a_selecao(app, criar):
    criar("a")
    criar("b")
    app.selecionar("a")
    app.excluir("b")
    assert app.listar()["selecionada"] == "a"
