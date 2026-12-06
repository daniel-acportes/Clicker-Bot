import json

from pathlib import Path

import pytest

import clicker_bot.app as clicker_bot_app
from clicker_bot.app import App
from conftest import fila_de_gravacoes

PADRAO_GRAVACAO, PADRAO_FLUXO = "ads_click", "account_tree"


def organizacao(tmp_path):
    arquivo = tmp_path / "organizacao.json"
    return json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else None


def icone_da_gravacao(app, nome):
    return next(g["icone"] for g in app.listar()["gravacoes"] if g["nome"] == nome)


def icone_do_fluxo(app, nome):
    return next(f["icone"] for f in app.listar_fluxos()["fluxos"] if f["nome"] == nome)


def item(nome="g"):
    return {"nome": nome, "velocidade": 1, "ciclos": 1}


def gravar_e_salvar(app, dispositivo, nome):
    app.gravar()
    dispositivo.passar(1)
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    app.gravar()
    assert app.salvar(nome) is None


# --- o que a lista devolve ---


def test_sem_escolha_valem_os_icones_de_hoje(app, criar, criar_fluxo):
    criar("g")
    criar_fluxo("f")
    assert icone_da_gravacao(app, "g") == PADRAO_GRAVACAO
    assert icone_do_fluxo(app, "f") == PADRAO_FLUXO


def test_gravacao_escolhida_guarda_o_icone_so_em_organizacao_json(app, criar, tmp_path):
    criar("g")
    antes = (tmp_path / "gravacoes" / "g.json").read_text(encoding="utf-8")
    assert app.renomear("g", "g", "home") is None
    assert icone_da_gravacao(app, "g") == "home"
    assert organizacao(tmp_path) == {"gravacao": {"itens": {"g": {"icone": "home"}}}}
    assert (tmp_path / "gravacoes" / "g.json").read_text(encoding="utf-8") == antes


def test_fluxo_novo_com_icone_guarda_em_organizacao_json_e_nao_no_fluxo(app, tmp_path):
    assert app.salvar_fluxo("f", [item()], None, "mail") is None
    assert icone_do_fluxo(app, "f") == "mail"
    assert organizacao(tmp_path) == {"fluxo": {"itens": {"f": {"icone": "mail"}}}}
    assert "icone" not in (tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8")


def test_icones_continuam_ao_reabrir_o_app(app, criar, dispositivo, tmp_path):
    criar("g")
    app.renomear("g", "g", "home")
    outro = App(dispositivo, tmp_path, lambda *_: None)
    assert icone_da_gravacao(outro, "g") == "home"


def test_gravacao_e_fluxo_com_o_mesmo_nome_tem_icones_separados(app, criar, tmp_path):
    criar("x")
    app.salvar_fluxo("x", [item("x")], None, "mail")
    app.renomear("x", "x", "home")
    assert icone_da_gravacao(app, "x") == "home"
    assert icone_do_fluxo(app, "x") == "mail"


def test_escolher_o_icone_padrao_volta_ao_de_hoje_sem_deixar_rastro(app, criar, tmp_path):
    criar("g")
    app.renomear("g", "g", "home")
    assert app.renomear("g", "g", PADRAO_GRAVACAO) is None
    assert icone_da_gravacao(app, "g") == PADRAO_GRAVACAO
    assert organizacao(tmp_path)["gravacao"]["itens"] == {}


# --- o icone acompanha o nome ---


def test_renomear_sem_icone_leva_o_icone_junto(app, criar):
    criar("a")
    app.renomear("a", "a", "home")
    assert app.renomear("a", "b") is None
    assert icone_da_gravacao(app, "b") == "home"


def test_renomear_so_as_maiusculas_leva_o_icone_junto(app, criar, tmp_path):
    criar("caixa")
    app.renomear("caixa", "caixa", "home")
    assert app.renomear("caixa", "Caixa") is None
    assert icone_da_gravacao(app, "Caixa") == "home"
    assert organizacao(tmp_path) == {"gravacao": {"itens": {"Caixa": {"icone": "home"}}}}


def test_renomear_e_trocar_o_icone_de_uma_vez(app, criar):
    criar("a")
    assert app.renomear("a", "b", "mail") is None
    assert icone_da_gravacao(app, "b") == "mail"


def test_editar_fluxo_sem_icone_mantem_o_dele_inclusive_ao_renomear(app, criar_fluxo):
    criar_fluxo("f")
    app.salvar_fluxo("f", [item()], "f", "mail")
    assert app.salvar_fluxo("f", [item("h")], "f") is None
    assert icone_do_fluxo(app, "f") == "mail"
    assert app.salvar_fluxo("F", [item()], "f") is None  # só as maiúsculas
    assert icone_do_fluxo(app, "F") == "mail"
    assert app.salvar_fluxo("outro", [item()], "F") is None
    assert icone_do_fluxo(app, "outro") == "mail"


def test_editar_fluxo_troca_o_icone(app, criar_fluxo):
    criar_fluxo("f")
    assert app.salvar_fluxo("f", [item()], "f", "mail") is None
    assert app.salvar_fluxo("f", [item()], "f", PADRAO_FLUXO) is None
    assert icone_do_fluxo(app, "f") == PADRAO_FLUXO


# --- o icone some ao excluir ---


@pytest.mark.parametrize("novo", ["g", "G"])
def test_icone_de_gravacao_excluida_nao_volta_em_outra_com_o_mesmo_nome(app, criar, dispositivo, tmp_path, novo):
    criar("g")
    app.renomear("g", "g", "home")
    assert app.excluir("g") is None
    assert organizacao(tmp_path) in (None, {"gravacao": {"itens": {}}})
    gravar_e_salvar(app, dispositivo, novo)
    assert icone_da_gravacao(app, novo) == PADRAO_GRAVACAO


def test_icone_de_fluxo_excluido_nao_volta_em_outro_com_o_mesmo_nome(app, tmp_path):
    app.salvar_fluxo("f", [item()], None, "mail")
    assert app.excluir_fluxo("f") is None
    assert "mail" not in json.dumps(organizacao(tmp_path))
    app.salvar_fluxo("F", [item()])
    assert icone_do_fluxo(app, "F") == PADRAO_FLUXO


def test_sobra_de_icone_de_um_nome_que_sumiu_nao_vale_para_o_item_novo(app, dispositivo, tmp_path):
    (tmp_path / "organizacao.json").write_text(
        json.dumps({
            "gravacao": {"itens": {"g": {"icone": "home"}}},
            "fluxo": {"itens": {"f": {"icone": "mail"}}},
        }),
        encoding="utf-8",
    )  # fmt: skip
    gravar_e_salvar(app, dispositivo, "g")
    app.salvar_fluxo("f", [item()])
    assert icone_da_gravacao(app, "g") == PADRAO_GRAVACAO
    assert icone_do_fluxo(app, "f") == PADRAO_FLUXO


def test_excluir_so_tira_o_icone_do_item_excluido(app, criar):
    criar("a")
    criar("b")
    app.renomear("a", "a", "home")
    app.renomear("b", "b", "mail")
    app.excluir("a")
    assert icone_da_gravacao(app, "b") == "mail"


# --- recusas ---


@pytest.mark.parametrize("icone", ["nao_existe", "", "HOME", "home ", 5, ["home"], {"a": 1}, True])
def test_icone_inexistente_e_recusado_e_nada_muda(app, criar, criar_fluxo, tmp_path, icone):
    criar("g")
    criar_fluxo("f")
    assert isinstance(app.renomear("g", "novo", icone), str)
    assert isinstance(app.salvar_fluxo("f", [item("h")], "f", icone), str)
    assert isinstance(app.salvar_fluxo("outro", [item()], None, icone), str)
    assert organizacao(tmp_path) is None
    assert [g["nome"] for g in app.listar()["gravacoes"]] == ["g"]
    assert [f["nome"] for f in app.listar_fluxos()["fluxos"]] == ["f"]
    assert app.listar_fluxos()["fluxos"][0]["gravacoes"] == [item("g")]


def test_nome_recusado_nao_aplica_o_icone(app, criar, tmp_path):
    criar("g")
    criar("outra")
    for novo in ("", "a:b", "OUTRA"):
        assert isinstance(app.renomear("g", novo, "home"), str)
    assert organizacao(tmp_path) is None
    assert icone_da_gravacao(app, "g") == PADRAO_GRAVACAO


def test_fluxo_recusado_nao_aplica_o_icone(app, criar_fluxo, tmp_path):
    criar_fluxo("f")
    criar_fluxo("outro")
    assert isinstance(app.salvar_fluxo("outro", [item()], "f", "mail"), str)  # nome repetido
    assert isinstance(app.salvar_fluxo("f", [], "f", "mail"), str)  # sem gravações
    assert isinstance(app.salvar_fluxo("f", [item()], "sumiu", "mail"), str)  # original inexistente
    assert organizacao(tmp_path) is None


def test_gravacao_que_sumiu_nao_ganha_icone(app, tmp_path):
    assert isinstance(app.renomear("sumiu", "sumiu", "home"), str)
    assert organizacao(tmp_path) is None


def test_se_o_icone_nao_puder_ser_salvo_o_nome_tambem_nao_muda(app, criar, criar_fluxo, tmp_path):
    criar("g")
    (tmp_path / "organizacao.json").mkdir()  # nada grava por cima de uma pasta
    assert isinstance(app.renomear("g", "novo", "home"), str)
    assert (tmp_path / "gravacoes" / "g.json").exists() and not (tmp_path / "gravacoes" / "novo.json").exists()
    assert isinstance(app.salvar_fluxo("f", [item()], None, "mail"), str)
    assert not (tmp_path / "fluxos" / "f.json").exists()


def test_se_o_icone_nao_puder_ser_salvo_a_edicao_do_fluxo_tambem_nao_vale(app, criar_fluxo, tmp_path):
    criar_fluxo("f", gravacoes=("a",))
    (tmp_path / "organizacao.json").mkdir()
    assert isinstance(app.salvar_fluxo("novo", [item("b")], "f", "mail"), str)
    antigo = fila_de_gravacoes(json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8")))
    assert antigo["gravacoes"] == [item("a")] and not (tmp_path / "fluxos" / "novo.json").exists()


# --- arquivo ausente, danificado ou com campos estranhos ---


@pytest.mark.parametrize("conteudo", ["não é json", "[]", "5", "null", '{"gravacao": 3}', '{"gravacao": {"itens": []}}', '{"gravacao": {"itens": {"g": 7}}}'])
def test_organizacao_danificada_vale_como_vazia_e_o_uso_continua(app, criar, tmp_path, conteudo):
    criar("g")
    (tmp_path / "organizacao.json").write_text(conteudo, encoding="utf-8")
    assert icone_da_gravacao(app, "g") == PADRAO_GRAVACAO
    assert app.renomear("g", "h", "home") is None
    assert icone_da_gravacao(app, "h") == "home"
    assert organizacao(tmp_path) == {"gravacao": {"itens": {"h": {"icone": "home"}}}}


def test_organizacao_binaria_nao_impede_a_lista(app, criar, tmp_path):
    criar("g")
    (tmp_path / "organizacao.json").write_bytes(b"\xff\xfe{")
    assert icone_da_gravacao(app, "g") == PADRAO_GRAVACAO


@pytest.mark.parametrize("icone", [5, None, "nao_existe", ["home"], ""])
def test_campo_de_icone_invalido_vale_como_ausente(app, criar, tmp_path, icone):
    criar("g")
    (tmp_path / "organizacao.json").write_text(json.dumps({"gravacao": {"itens": {"g": {"icone": icone}}}}), encoding="utf-8")
    assert icone_da_gravacao(app, "g") == PADRAO_GRAVACAO


def test_chaves_desconhecidas_sao_preservadas_ao_gravar(app, criar, criar_fluxo, tmp_path):
    criar("g")
    criar_fluxo("f")
    original = {
        "versao": 3,
        "gravacao": {"particoes": ["Casa"], "itens": {"g": {"particao": "Casa", "extra": [1]}, "outra": {"icone": "mail"}}},
        "fluxo": {"itens": {"f": {"particao": "X"}}, "futuro": True},
    }
    (tmp_path / "organizacao.json").write_text(json.dumps(original), encoding="utf-8")
    assert app.renomear("g", "h", "home") is None
    assert app.salvar_fluxo("f", [item()], "f", "mail") is None
    esperado = {
        "versao": 3,
        "gravacao": {"particoes": ["Casa"], "itens": {"h": {"particao": "Casa", "extra": [1], "icone": "home"}, "outra": {"icone": "mail"}}},
        "fluxo": {"itens": {"f": {"particao": "X", "icone": "mail"}}, "futuro": True},
    }
    assert organizacao(tmp_path) == esperado


def test_excluir_preserva_o_resto_do_item_de_outro_nome(app, criar, tmp_path):
    criar("g")
    (tmp_path / "organizacao.json").write_text(
        json.dumps({"gravacao": {"particoes": ["A"], "itens": {"g": {"icone": "home"}, "z": {"particao": "A"}}}}), encoding="utf-8"
    )
    app.excluir("g")
    assert organizacao(tmp_path) == {"gravacao": {"particoes": ["A"], "itens": {"z": {"particao": "A"}}}}


def test_nao_cria_organizacao_json_sem_necessidade(app, criar, tmp_path):
    criar("g")
    app.renomear("g", "h")
    app.excluir("h")
    app.salvar_fluxo("f", [item()])
    app.salvar_fluxo("f", [item()], "f")
    app.excluir_fluxo("f")
    assert organizacao(tmp_path) is None


# --- a lista de icones que a pagina usa ---


def test_icones_devolve_todos_os_da_fonte_e_os_termos_em_portugues(app):
    dados = app.icones()
    nomes = dados["nomes"]
    assert len(nomes) > 4000 and {"home", "mail", PADRAO_GRAVACAO, PADRAO_FLUXO} <= set(nomes)
    assert "casa" in dados["termos"]["home"] and "planilha" in dados["termos"]["table_chart"]
    assert set(dados["termos"]) <= set(nomes)
    assert len(dados["termos"]) >= 100


def test_arquivo_de_icones_danificado_nao_impede_o_app(dispositivo, criar, tmp_path, monkeypatch):
    ruim = tmp_path / "ruim.json"
    ruim.write_text("{", encoding="utf-8")
    monkeypatch.setattr(clicker_bot_app, "ARQUIVO_ICONES", ruim)
    monkeypatch.setattr(clicker_bot_app, "ARQUIVO_TERMOS", ruim)
    criar("g")
    app = App(dispositivo, tmp_path, lambda *_: None)
    assert app.icones() == {"nomes": [], "termos": {}}
    assert icone_da_gravacao(app, "g") == PADRAO_GRAVACAO
    assert app.renomear("g", "h") is None
    assert app.salvar_fluxo("f", [item("h")]) is None


def test_organizacao_em_uso_por_outro_programa_nao_e_apagada(app, criar, tmp_path, monkeypatch):
    criar("g")
    app.renomear("g", "g", "home", "Trabalho")
    antes = (tmp_path / "organizacao.json").read_bytes()
    ler = Path.read_bytes

    def em_uso(arquivo):
        if arquivo.name == "organizacao.json":
            raise PermissionError("em uso")
        return ler(arquivo)

    monkeypatch.setattr(Path, "read_bytes", em_uso)
    assert app.renomear("g", "g", "mail") is not None
    monkeypatch.undo()
    assert (tmp_path / "organizacao.json").read_bytes() == antes


def test_organizacao_danificada_fica_guardada_antes_de_ser_trocada(app, criar, tmp_path):
    criar("g")
    (tmp_path / "organizacao.json").write_text("{estragado", encoding="utf-8")
    assert app.renomear("g", "g", "mail") is None
    assert (tmp_path / "organizacao.json.danificado").read_text(encoding="utf-8") == "{estragado"
