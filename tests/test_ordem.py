import json

import clicker_bot.app as clicker_bot_app
from conftest import salvar


def organizacao(tmp_path):
    arquivo = tmp_path / "organizacao.json"
    return json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else None


def escrever(tmp_path, dados):
    (tmp_path / "organizacao.json").write_text(json.dumps(dados), encoding="utf-8")


def nomes(app, particao=None):
    return [g["nome"] for g in app.listar()["gravacoes"] if g["particao"] == particao]


def nomes_de_fluxos(app, particao=None):
    return [f["nome"] for f in app.listar_fluxos()["fluxos"] if f["particao"] == particao]


def item(nome="g"):
    return {"nome": nome, "velocidade": 1, "ciclos": 1}


def montar(app, criar):
    """Sem partição: a, b. Casa: c, d, e (em ordem alfabética, sem posição guardada). Estudos vazia."""
    for n in "abcde":
        criar(n)
    for n in "cde":
        app.renomear(n, n, None, "Casa")
    app.renomear("a", "a", None, "Estudos")
    app.renomear("a", "a", None, None)


# --- a ordem guardada ---


def test_sem_posicao_a_ordem_e_alfabetica(app, criar):
    for n in "cab":
        criar(n)
    assert nomes(app) == ["a", "b", "c"]


def test_a_ordem_guardada_vem_antes_e_o_resto_em_ordem_alfabetica_depois(app, criar, tmp_path):
    for n in "abcd":
        criar(n)
    escrever(tmp_path, {"gravacao": {"itens": {"d": {"posicao": 0}, "b": {"posicao": 1}}}})
    assert nomes(app) == ["d", "b", "a", "c"]


def test_posicao_fora_do_formato_vale_como_ausente(app, criar, tmp_path):
    for n in "abc":
        criar(n)
    escrever(tmp_path, {"gravacao": {"itens": {"c": {"posicao": "x"}, "b": {"posicao": -1}, "a": {"posicao": True}}}})
    assert nomes(app) == ["a", "b", "c"]


def test_item_novo_entra_no_fim_do_grupo(app, criar, tmp_path):
    for n in "abc":
        criar(n)
    assert app.mover_item("gravacao", "c", None, 0) is None
    assert nomes(app) == ["c", "a", "b"]
    criar("0nova")  # alfabeticamente viria antes de todas
    assert nomes(app) == ["c", "a", "b", "0nova"]


def test_a_listagem_nao_expoe_a_posicao(app, criar):
    criar("a")
    app.mover_item("gravacao", "a", None, 0)
    assert "posicao" not in app.listar()["gravacoes"][0]


# --- mover um item ---


def test_reordenar_dentro_da_particao(app, criar, tmp_path):
    montar(app, criar)
    assert app.mover_item("gravacao", "e", "Casa", 0) is None
    assert nomes(app, "Casa") == ["e", "c", "d"]
    assert app.mover_item("gravacao", "e", "Casa", 2) is None  # o índice conta sem o próprio item
    assert nomes(app, "Casa") == ["c", "d", "e"]
    guardado = organizacao(tmp_path)["gravacao"]["itens"]
    assert [n for n in sorted("cde", key=lambda n: guardado[n]["posicao"])] == ["c", "d", "e"]
    assert {guardado[n]["particao"] for n in "cde"} == {"Casa"}


def test_a_ordem_volta_ao_reabrir(app, criar, dispositivo, tmp_path):
    montar(app, criar)
    app.mover_item("gravacao", "d", "Casa", 0)
    outro = clicker_bot_app.App(dispositivo, tmp_path, lambda *a, **k: None)
    assert nomes(outro, "Casa") == ["d", "c", "e"]


def test_mover_para_outra_particao_muda_particao_e_posicao(app, criar):
    montar(app, criar)
    assert app.mover_item("gravacao", "b", "Casa", 1) is None
    assert nomes(app, "Casa") == ["c", "b", "d", "e"]
    assert nomes(app) == ["a"]


def test_mover_para_sem_particao(app, criar):
    montar(app, criar)
    assert app.mover_item("gravacao", "d", None, 1) is None
    assert nomes(app) == ["a", "d", "b"]
    assert nomes(app, "Casa") == ["c", "e"]


def test_mover_para_uma_particao_vazia_a_enche(app, criar):
    montar(app, criar)
    assert app.mover_item("gravacao", "c", "Estudos", 0) is None
    assert nomes(app, "Estudos") == ["c"]
    assert app.excluir_particao("gravacao", "Estudos") == "Só dá para excluir uma partição vazia."


def test_mover_mantem_o_icone_e_a_particao_nao_escolhida_nao_some(app, criar, tmp_path):
    criar("a")
    criar("b")
    app.renomear("a", "a", "star", "Casa")
    app.mover_item("gravacao", "a", "Casa", 1)
    assert next(g for g in app.listar()["gravacoes"] if g["nome"] == "a")["icone"] == "star"


def test_mover_fluxo_e_independente_das_gravacoes(app, criar, criar_fluxo):
    criar("g")
    for n in ("f1", "f2", "f3"):
        criar_fluxo(n, ["g"])
    assert app.mover_item("fluxo", "f3", None, 0) is None
    assert nomes_de_fluxos(app) == ["f3", "f1", "f2"]
    assert nomes(app) == ["g"]


def test_mover_varios_leva_todos_na_ordem_dada(app, criar):
    montar(app, criar)
    # d já está em Casa, antes do ponto de soltar: o índice conta sem nenhum dos movidos
    assert app.mover_item("gravacao", ["b", "d"], "Casa", 1) is None
    assert nomes(app, "Casa") == ["c", "b", "d", "e"]
    assert nomes(app) == ["a"]


def test_mover_varios_recusa_lista_quebrada_sem_mudar_nada(app, criar, tmp_path):
    montar(app, criar)
    assert app.mover_item("gravacao", ["b", "fantasma"], "Casa", 0) == "Esse item não existe mais."
    assert app.mover_item("gravacao", [], "Casa", 0)
    assert app.mover_item("gravacao", ["b", 3], "Casa", 0)
    assert app.mover_item("gravacao", ["b", "b"], "Casa", 0)
    assert nomes(app, "Casa") == ["c", "d", "e"]


def test_mover_recusa_o_que_nao_existe(app, criar, tmp_path):
    criar("a")
    assert app.mover_item("gravacao", "fantasma", None, 0)
    assert app.mover_item("gravacao", "a", "Nenhuma", 0) == "Essa partição não existe mais."
    assert app.mover_item("outro", "a", None, 0)
    assert app.mover_item("gravacao", "a", None, "x")
    assert organizacao(tmp_path) is None


def test_falha_ao_gravar_nao_perde_nada_e_avisa(app, criar, tmp_path, monkeypatch):
    montar(app, criar)
    antes = (tmp_path / "organizacao.json").read_bytes()

    def falha(*args, **kw):
        raise OSError("sem espaço")

    monkeypatch.setattr(clicker_bot_app, "escrever_json", falha)
    assert app.mover_item("gravacao", "b", "Casa", 0) == "Não foi possível mover. Nada foi alterado."
    assert app.ordenar_particoes("gravacao", ["Estudos", "Casa"]) == "Não foi possível mudar a ordem. Nada foi alterado."
    assert (tmp_path / "organizacao.json").read_bytes() == antes
    assert nomes(app, "Casa") == ["c", "d", "e"]


# --- ordem das partições ---


def test_ordenar_particoes_guarda_a_nova_ordem(app, criar, tmp_path):
    montar(app, criar)
    app.renomear("b", "b", None, "Lazer")
    assert app.listar()["particoes"] == ["Casa", "Estudos", "Lazer"]
    assert app.ordenar_particoes("gravacao", ["Lazer", "Casa", "Estudos"]) is None
    assert app.listar()["particoes"] == ["Lazer", "Casa", "Estudos"]
    assert organizacao(tmp_path)["gravacao"]["particoes"] == ["Lazer", "Casa", "Estudos"]
    assert app.listar_fluxos()["particoes"] == []  # a outra aba não muda


def test_ordenar_particoes_recusa_lista_que_nao_e_a_das_particoes(app, criar):
    montar(app, criar)
    assert app.ordenar_particoes("gravacao", ["Casa"])
    assert app.ordenar_particoes("gravacao", ["Casa", "Estudos", "Outra"])
    assert app.ordenar_particoes("gravacao", ["Casa", "Casa"])
    assert app.ordenar_particoes("gravacao", "Casa")
    assert app.listar()["particoes"] == ["Casa", "Estudos"]


# --- o resto continua respeitando a ordem ---


def test_renomear_excluir_e_editar_respeitam_a_ordem(app, criar, tmp_path):
    montar(app, criar)
    app.mover_item("gravacao", "e", "Casa", 0)  # e, c, d
    app.renomear("c", "z", None)  # o nome muda, o lugar não
    assert nomes(app, "Casa") == ["e", "z", "d"]
    assert app.excluir("e") is None
    assert nomes(app, "Casa") == ["z", "d"]
    app.mover_item("gravacao", "d", "Casa", 0)
    app.renomear("d", "d", None, None)  # sai da partição e entra no fim dos sem partição
    assert nomes(app) == ["a", "b", "d"]
    assert nomes(app, "Casa") == ["z"]
    assert "e" not in organizacao(tmp_path)["gravacao"]["itens"]


def test_renomear_particao_mantem_a_ordem_dos_itens(app, criar):
    montar(app, criar)
    app.mover_item("gravacao", "e", "Casa", 0)
    assert app.renomear_particao("gravacao", "Casa", "Lar") is None
    assert nomes(app, "Lar") == ["e", "c", "d"]


def test_salvar_fluxo_novo_entra_no_fim_e_o_editado_guarda_o_lugar(app, criar, criar_fluxo):
    criar("g")
    for n in ("f1", "f2"):
        criar_fluxo(n, ["g"])
    app.mover_item("fluxo", "f2", None, 0)
    assert salvar(app, "f0", [item()], None) is None
    assert nomes_de_fluxos(app) == ["f2", "f1", "f0"]
    assert salvar(app, "f2b", [item()], "f2") is None
    assert nomes_de_fluxos(app) == ["f2b", "f1", "f0"]
