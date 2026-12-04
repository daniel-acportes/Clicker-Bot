import json

import pytest

import clicker_bot.app as clicker_bot_app
from clicker_bot.app import App


def organizacao(tmp_path):
    arquivo = tmp_path / "organizacao.json"
    return json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else None


def item(nome="g"):
    return {"nome": nome, "velocidade": 1, "ciclos": 1}


def particao_da_gravacao(app, nome):
    return next(g["particao"] for g in app.listar()["gravacoes"] if g["nome"] == nome)


def particao_do_fluxo(app, nome):
    return next(f["particao"] for f in app.listar_fluxos()["fluxos"] if f["nome"] == nome)


def escrever(tmp_path, dados):
    (tmp_path / "organizacao.json").write_text(json.dumps(dados), encoding="utf-8")


def gravar_e_salvar(app, dispositivo, nome):
    app.gravar()
    dispositivo.passar(1)
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    app.gravar()
    assert app.salvar(nome) is None


# --- o que a lista devolve ---


def test_sem_particoes_as_listas_vem_sem_partição(app, criar, criar_fluxo):
    criar("g")
    criar_fluxo("f")
    assert app.listar()["particoes"] == [] and particao_da_gravacao(app, "g") is None
    assert app.listar_fluxos()["particoes"] == [] and particao_do_fluxo(app, "f") is None


def test_gravacao_vai_para_uma_particao_nova_e_ela_entra_na_lista(app, criar, tmp_path):
    criar("g")
    assert app.renomear("g", "g", None, "Trabalho") is None
    assert particao_da_gravacao(app, "g") == "Trabalho"
    assert app.listar()["particoes"] == ["Trabalho"]
    assert organizacao(tmp_path) == {"gravacao": {"itens": {"g": {"particao": "Trabalho"}}, "particoes": ["Trabalho"]}}


def test_fluxo_novo_e_editado_com_particao(app, criar_fluxo, tmp_path):
    assert app.salvar_fluxo("f", [item()], None, None, "Casa") is None
    assert particao_do_fluxo(app, "f") == "Casa"
    assert organizacao(tmp_path) == {"fluxo": {"itens": {"f": {"particao": "Casa"}}, "particoes": ["Casa"]}}
    assert app.salvar_fluxo("f", [item()], "f", None, "Outra") is None
    assert particao_do_fluxo(app, "f") == "Outra"
    assert app.listar_fluxos()["particoes"] == ["Casa", "Outra"]  # a antiga continua, agora vazia


def test_particoes_das_gravacoes_nao_aparecem_nos_fluxos_nem_o_contrario(app, criar, tmp_path):
    criar("g")
    app.renomear("g", "g", None, "Trabalho")
    app.salvar_fluxo("f", [item()], None, None, "Casa")
    assert app.listar()["particoes"] == ["Trabalho"]
    assert app.listar_fluxos()["particoes"] == ["Casa"]


def test_mesmo_nome_de_particao_nas_duas_abas_e_independente(app, criar):
    criar("g")
    app.renomear("g", "g", None, "Trabalho")
    app.salvar_fluxo("f", [item()], None, None, "Trabalho")
    assert app.renomear_particao("gravacao", "Trabalho", "Escritório") is None
    assert particao_da_gravacao(app, "g") == "Escritório"
    assert particao_do_fluxo(app, "f") == "Trabalho"


def test_escolher_a_particao_sem_diferenciar_maiusculas_usa_a_que_ja_existe(app, criar, tmp_path):
    criar("a")
    criar("b")
    app.renomear("a", "a", None, "Trabalho")
    assert app.renomear("b", "b", None, " trabalho ") is None
    assert particao_da_gravacao(app, "b") == "Trabalho"
    assert organizacao(tmp_path)["gravacao"]["particoes"] == ["Trabalho"]


def test_a_ordem_das_particoes_e_a_da_criacao(app, criar):
    criar("g")
    for nome in ("Zeta", "Alfa", "Meio"):
        app.renomear("g", "g", None, nome)
    assert app.listar()["particoes"] == ["Zeta", "Alfa", "Meio"]


def test_nome_com_40_caracteres_serve_e_espacos_nas_pontas_saem(app, criar):
    criar("g")
    assert app.renomear("g", "g", None, "  " + "x" * 40 + "  ") is None
    assert particao_da_gravacao(app, "g") == "x" * 40


# --- mexer, não mexer, nenhuma ---


def test_sem_particao_no_pedido_ela_continua_inclusive_ao_renomear_e_trocar_o_icone(app, criar):
    criar("a")
    app.renomear("a", "a", None, "Casa")
    assert app.renomear("a", "b") is None
    assert particao_da_gravacao(app, "b") == "Casa"
    assert app.renomear("b", "c", "home") is None
    assert particao_da_gravacao(app, "c") == "Casa"


def test_none_tira_o_item_da_particao_mas_ela_continua_existindo(app, criar, tmp_path):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    assert app.renomear("g", "g", None, None) is None
    assert particao_da_gravacao(app, "g") is None
    assert app.listar()["particoes"] == ["Casa"]
    assert organizacao(tmp_path) == {"gravacao": {"itens": {}, "particoes": ["Casa"]}}


def test_editar_fluxo_sem_particao_no_pedido_mantem_a_dele(app, criar_fluxo):
    criar_fluxo("f")
    app.salvar_fluxo("f", [item()], "f", None, "Casa")
    assert app.salvar_fluxo("F", [item("h")], "f") is None
    assert particao_do_fluxo(app, "F") == "Casa"
    assert app.salvar_fluxo("F", [item()], "F", None, None) is None
    assert particao_do_fluxo(app, "F") is None


def test_regravar_nao_mexe_na_particao(app, criar, dispositivo):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    app.regravar("g")
    dispositivo.passar(1)
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    app.gravar()
    assert app.substituir() is None
    assert particao_da_gravacao(app, "g") == "Casa"


def test_excluir_o_item_nao_exclui_a_particao(app, criar, tmp_path):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    assert app.excluir("g") is None
    assert app.listar()["particoes"] == ["Casa"]
    app.salvar_fluxo("f", [item()], None, None, "Casa")
    assert app.excluir_fluxo("f") is None
    assert app.listar_fluxos()["particoes"] == ["Casa"]


def test_gravacao_nova_entra_sem_particao_mesmo_com_sobra_de_outra_de_igual_nome(app, dispositivo, tmp_path):
    escrever(tmp_path, {"gravacao": {"itens": {"g": {"particao": "Casa"}}, "particoes": ["Casa"]}})
    gravar_e_salvar(app, dispositivo, "g")
    assert particao_da_gravacao(app, "g") is None


def test_particoes_continuam_ao_reabrir_o_app(app, criar, dispositivo, tmp_path):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    app.salvar_fluxo("f", [item()], None, None, "Lazer")
    outro = App(dispositivo, tmp_path, lambda *_: None)
    assert particao_da_gravacao(outro, "g") == "Casa" and outro.listar()["particoes"] == ["Casa"]
    assert particao_do_fluxo(outro, "f") == "Lazer" and outro.listar_fluxos()["particoes"] == ["Lazer"]


# --- recusas: tudo ou nada ---


@pytest.mark.parametrize("particao", ["", "   ", "x" * 41, 5, ["Casa"], {"a": 1}, True])
def test_particao_invalida_e_recusada_e_nada_muda(app, criar, criar_fluxo, tmp_path, particao):
    criar("g")
    criar_fluxo("f")
    assert isinstance(app.renomear("g", "novo", "home", particao), str)
    assert isinstance(app.salvar_fluxo("f", [item("h")], "f", "mail", particao), str)
    assert isinstance(app.salvar_fluxo("outro", [item()], None, None, particao), str)
    assert organizacao(tmp_path) is None
    assert [g["nome"] for g in app.listar()["gravacoes"]] == ["g"]
    assert [f["nome"] for f in app.listar_fluxos()["fluxos"]] == ["f"]
    assert app.listar_fluxos()["fluxos"][0]["gravacoes"] == [item("g")]


def test_se_a_particao_nao_puder_ser_salva_o_nome_tambem_nao_muda(app, criar, tmp_path):
    criar("g")
    (tmp_path / "organizacao.json").mkdir()
    assert isinstance(app.renomear("g", "novo", None, "Casa"), str)
    assert (tmp_path / "gravacoes" / "g.json").exists() and not (tmp_path / "gravacoes" / "novo.json").exists()
    assert isinstance(app.salvar_fluxo("f", [item()], None, None, "Casa"), str)
    assert not (tmp_path / "fluxos" / "f.json").exists()


# --- renomear a partição ---


def test_renomear_a_particao_vale_para_todos_os_itens_dela_numa_unica_escrita(app, criar, tmp_path, monkeypatch):
    for nome in "abc":
        criar(nome)
    app.renomear("a", "a", None, "Casa")
    app.renomear("b", "b", None, "Casa")
    app.renomear("c", "c", None, "Outra")
    chamadas = []
    escrever_json = clicker_bot_app.escrever_json
    monkeypatch.setattr(clicker_bot_app, "escrever_json", lambda *args, **kw: (chamadas.append(args[0].name), escrever_json(*args, **kw)))
    assert app.renomear_particao("gravacao", "Casa", "Lar") is None
    assert chamadas == ["organizacao.json"]
    assert [particao_da_gravacao(app, n) for n in "abc"] == ["Lar", "Lar", "Outra"]
    assert app.listar()["particoes"] == ["Lar", "Outra"]  # no mesmo lugar da ordem


def test_renomear_so_as_maiusculas_serve_e_o_mesmo_nome_nao_faz_nada(app, criar, tmp_path):
    criar("g")
    app.renomear("g", "g", None, "casa")
    assert app.renomear_particao("gravacao", "casa", "Casa") is None
    assert app.listar()["particoes"] == ["Casa"] and particao_da_gravacao(app, "g") == "Casa"
    assert app.renomear_particao("gravacao", "Casa", "Casa") is None


@pytest.mark.parametrize(("novo", "trecho"), [("", "Informe um nome"), ("   ", "Informe um nome"), ("x" * 41, "40"), ("LAZER", "Já existe")])
def test_renomear_a_particao_recusa_vazio_longo_e_repetido_na_mesma_aba(app, criar, tmp_path, novo, trecho):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    app.renomear("g", "g", None, "Lazer")
    assert trecho in app.renomear_particao("gravacao", "Casa", novo)
    assert app.listar()["particoes"] == ["Casa", "Lazer"]


def test_renomear_particao_que_nao_existe_ou_aba_desconhecida(app, criar):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    assert "não existe" in app.renomear_particao("gravacao", "Sumiu", "Outra")
    assert "não existe" in app.renomear_particao("fluxo", "Casa", "Outra")  # Casa é só das gravações
    assert "não existe" in app.renomear_particao("outra", "Casa", "Outra")
    assert isinstance(app.renomear_particao("gravacao", 5, "Outra"), str)
    assert isinstance(app.renomear_particao("gravacao", "Casa", None), str)


def test_renomear_a_particao_leva_tambem_os_itens_com_o_nome_em_outras_maiusculas(app, criar, tmp_path):
    criar("g")
    escrever(tmp_path, {"gravacao": {"itens": {"g": {"particao": "CASA", "icone": "home"}}, "particoes": ["Casa"]}})
    assert particao_da_gravacao(app, "g") == "Casa"
    assert app.renomear_particao("gravacao", "casa", "Lar") is None
    assert organizacao(tmp_path) == {"gravacao": {"itens": {"g": {"particao": "Lar", "icone": "home"}}, "particoes": ["Lar"]}}


# --- excluir a partição ---


def test_excluir_particao_vazia_tira_so_ela(app, criar, tmp_path):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    app.renomear("g", "g", None, "Lazer")
    assert app.excluir_particao("gravacao", "Casa") is None
    assert app.listar()["particoes"] == ["Lazer"] and particao_da_gravacao(app, "g") == "Lazer"


def test_excluir_particao_com_itens_e_recusado(app, criar, criar_fluxo):
    criar("g")
    app.renomear("g", "g", None, "Casa")
    assert "vazia" in app.excluir_particao("gravacao", "Casa")
    app.salvar_fluxo("f", [item()], None, None, "Lazer")
    assert "vazia" in app.excluir_particao("fluxo", "Lazer")
    assert app.listar()["particoes"] == ["Casa"] and app.listar_fluxos()["particoes"] == ["Lazer"]


def test_excluir_particao_que_nao_existe(app):
    assert "não existe" in app.excluir_particao("gravacao", "Sumiu")
    assert "não existe" in app.excluir_particao("outra", "Sumiu")


def test_particao_excluida_nao_traz_de_volta_itens_antigos_com_o_mesmo_nome(app, criar, tmp_path):
    criar("g")
    escrever(tmp_path, {"gravacao": {"itens": {"fantasma": {"particao": "Casa"}}, "particoes": ["Casa"]}})
    assert app.excluir_particao("gravacao", "Casa") is None
    assert app.renomear("g", "g", None, "Casa") is None
    assert organizacao(tmp_path)["gravacao"]["itens"] == {"fantasma": {}, "g": {"particao": "Casa"}}


# --- leitura tolerante ---


def test_particao_de_item_que_nao_esta_na_lista_vale_como_nenhuma_e_o_item_continua_na_tela(app, criar, tmp_path):
    criar("g")
    escrever(tmp_path, {"gravacao": {"itens": {"g": {"particao": "Fantasma"}}, "particoes": ["Outra"]}})
    assert [(g["nome"], g["particao"]) for g in app.listar()["gravacoes"]] == [("g", None)]


@pytest.mark.parametrize("lista", [None, "Casa", 5, {"a": 1}, [5, None, ["x"], "", " Casa", "Casa "], "x" * 41])
def test_lista_invalida_vale_como_vazia(app, criar, tmp_path, lista):
    criar("g")
    escrever(tmp_path, {"gravacao": {"itens": {"g": {"particao": "Casa"}}, "particoes": lista}})
    assert app.listar()["particoes"] == [] and particao_da_gravacao(app, "g") is None


def test_lista_com_entradas_ruins_e_repetidas_fica_so_com_as_boas(app, criar, tmp_path):
    criar("g")
    escrever(tmp_path, {"gravacao": {"itens": {"g": {"particao": "casa"}}, "particoes": ["Casa", 5, "CASA", "Lazer"]}})
    assert app.listar()["particoes"] == ["Casa", "Lazer"] and particao_da_gravacao(app, "g") == "Casa"


@pytest.mark.parametrize("campo", [5, None, ["Casa"], {"a": 1}])
def test_campo_de_particao_invalido_vale_como_ausente(app, criar, tmp_path, campo):
    criar("g")
    escrever(tmp_path, {"gravacao": {"itens": {"g": {"particao": campo}}, "particoes": ["Casa"]}})
    assert particao_da_gravacao(app, "g") is None


def test_nao_cria_organizacao_json_sem_necessidade(app, criar, tmp_path):
    criar("g")
    app.renomear("g", "g", None, None)
    app.salvar_fluxo("f", [item()], None, None, None)
    assert organizacao(tmp_path) is None
