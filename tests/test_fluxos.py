import json
from pathlib import Path

import pytest

from clicker_bot.app import ERROS_DE_LEITURA, App, ler_fluxo
from conftest import fila_de_gravacoes, salvar



def item(nome="g", velocidade=1, ciclos=1):
    return {"nome": nome, "velocidade": velocidade, "ciclos": ciclos}


def arquivos(tmp_path):
    pasta = tmp_path / "fluxos"
    return sorted(a.name for a in pasta.iterdir()) if pasta.exists() else []


def conteudo(tmp_path, nome):
    return fila_de_gravacoes(json.loads((tmp_path / "fluxos" / f"{nome}.json").read_text(encoding="utf-8")))


def nomes(app):
    return [f["nome"] for f in app.listar_fluxos()["fluxos"]]


def test_salvar_cria_o_arquivo_com_repeticao_1_e_aparece_na_lista(app, tmp_path):
    assert salvar(app, "  Abrir tudo ", [item("a", 2.5, 3), item("b", 1, None)]) is None
    assert arquivos(tmp_path) == ["Abrir tudo.json"]
    esperado = {"repeticao": 1, "gravacoes": [item("a", 2.5, 3), item("b", 1, None)]}
    assert conteudo(tmp_path, "Abrir tudo") == esperado
    [lido] = app.listar_fluxos()["fluxos"]
    assert {k: lido[k] for k in ("nome", "icone", "particao", "repeticao", "gravacoes")} == {"nome": "Abrir tudo", "icone": "account_tree", "particao": None} | esperado


def test_a_mesma_gravacao_pode_entrar_mais_de_uma_vez(app, tmp_path):
    assert salvar(app, "f", [item("a"), item("b"), item("a", 2, 5)]) is None
    assert [g["nome"] for g in conteudo(tmp_path, "f")["gravacoes"]] == ["a", "b", "a"]


def test_gravacao_que_nao_existe_mais_e_recusada_apontando_o_bloco_e_nenhuma_e_alterada(app, criar, tmp_path):
    criar("a")
    antes = (tmp_path / "gravacoes" / "a.json").read_text(encoding="utf-8")
    recusa = app.salvar_fluxo("f", [{"tipo": "gravacao"} | item("a", 3, 2), {"tipo": "gravacao"} | item("sumiu")])
    assert recusa["caminho"] == [1] and "sumiu" in recusa["motivo"]
    assert arquivos(tmp_path) == []
    assert (tmp_path / "gravacoes" / "a.json").read_text(encoding="utf-8") == antes


def test_fluxo_sem_gravacoes_nao_e_salvo_e_o_motivo_fala_de_gravacao(app, tmp_path):
    motivo = salvar(app, "f", [])
    assert "gravação" in motivo
    assert arquivos(tmp_path) == []
    assert nomes(app) == []


@pytest.mark.parametrize(
    "velocidade", [0.1, 0.19, 4.1, 0, -1, 0.25, 1.05, "1", None, True, float("nan"), float("inf"), [1]]
)
def test_velocidade_fora_de_0_2_a_4_em_passos_de_0_1_e_recusada(app, tmp_path, velocidade):
    assert isinstance(salvar(app, "f", [item(velocidade=velocidade)])["motivo"], str)
    assert arquivos(tmp_path) == []


@pytest.mark.parametrize("ciclos", [0, 100, -1, 2.5, "3", True, [1]])
def test_ciclos_fora_de_1_a_99_sao_recusados(app, tmp_path, ciclos):
    assert salvar(app, "f", [item("a"), item(ciclos=ciclos)])["caminho"] == [1]
    assert arquivos(tmp_path) == []


@pytest.mark.parametrize(("velocidade", "ciclos"), [(0.2, 1), (4, 99), (0.3, None), (1.0, 7)])
def test_limites_validos_sao_aceitos_incluindo_ate_avancar(app, tmp_path, velocidade, ciclos):
    assert salvar(app, "f", [item(velocidade=velocidade, ciclos=ciclos)]) is None
    assert conteudo(tmp_path, "f")["gravacoes"][0]["ciclos"] == ciclos


def test_o_motivo_de_ajuste_recusado_diz_qual_gravacao(app):
    assert "Caixa" in salvar(app, "f", [item("Caixa", 9)])["motivo"]


@pytest.mark.parametrize(
    "nome", ["", "   ", "a/b", "a\\b", "a:b", "a*b", 'a"b', "a?b", "a<b", "a|b", "fim.", "CON", "../fora", None, 5, ["f"]]
)
def test_nome_vazio_ou_invalido_e_recusado_falando_de_fluxo(app, tmp_path, nome):
    motivo = salvar(app, nome, [item()])
    assert isinstance(motivo, str)
    assert arquivos(tmp_path) == []
    if nome in ("", "   "):
        assert "fluxo" in motivo and "gravação" not in motivo


@pytest.mark.parametrize(
    "gravacoes",
    [
        None, "g", {"nome": "g"}, [None], ["g"], [[]], [{}], [{"nome": "g"}],
        [item() | {"extra": 1}], [item(nome=None)], [item(nome="")], [item(nome="a/b")], [item(nome=5)],
        [{"nome": "g", "velocidade": 1}], [{"nome": "g", "ciclos": 1}],
    ],
)  # fmt: skip
def test_dados_malformados_da_pagina_viram_motivo_e_nunca_excecao(app, tmp_path, gravacoes):
    assert isinstance(app.salvar_fluxo("f", gravacoes), str)
    assert arquivos(tmp_path) == []


def test_original_de_tipo_errado_nao_lanca(app, criar_fluxo, tmp_path):
    criar_fluxo("a")
    for original in (5, ["a"], "../a", "a/b", ""):
        assert isinstance(salvar(app, "novo", [item()], original), str)
    assert arquivos(tmp_path) == ["a.json"]


@pytest.mark.parametrize("nome", ["a", "A", " a "])
def test_nome_de_outro_fluxo_e_recusado_sem_diferenciar_maiusculas_e_nao_sobrescreve(app, criar_fluxo, tmp_path, nome):
    criar_fluxo("a", gravacoes=("x",))
    antes = conteudo(tmp_path, "a")
    assert "Já existe" in salvar(app, nome, [item("y")])
    assert arquivos(tmp_path) == ["a.json"]
    assert conteudo(tmp_path, "a") == antes


def test_fluxo_e_gravacao_podem_ter_o_mesmo_nome(app, criar, tmp_path):
    criar("Caixa")
    assert salvar(app, "Caixa", [item("Caixa")]) is None
    assert arquivos(tmp_path) == ["Caixa.json"]
    assert [g["nome"] for g in app.listar()["gravacoes"]] == ["Caixa"]
    assert nomes(app) == ["Caixa"]


def test_editar_troca_o_conteudo_e_preserva_a_repeticao(app, criar_fluxo, tmp_path):
    criar_fluxo("f", repeticao=7)
    assert salvar(app, "f", [item("b", 2, None), item("a")], original="f") is None
    assert conteudo(tmp_path, "f") == {"repeticao": 7, "gravacoes": [item("b", 2, None), item("a")]}
    assert arquivos(tmp_path) == ["f.json"]


def test_repeticao_ate_parar_tambem_e_preservada(app, criar_fluxo, tmp_path):
    criar_fluxo("f", repeticao=None)
    salvar(app, "f", [item()], original="f")
    assert conteudo(tmp_path, "f")["repeticao"] is None


def test_renomear_move_o_fluxo_inteiro_para_o_novo_nome(app, criar_fluxo, tmp_path):
    criar_fluxo("antigo", repeticao=4)
    assert salvar(app, " Novo ", [item("z", 3)], original="antigo") is None
    assert arquivos(tmp_path) == ["Novo.json"]
    assert conteudo(tmp_path, "Novo") == {"repeticao": 4, "gravacoes": [item("z", 3)]}
    assert nomes(app) == ["Novo"]


def test_renomear_para_nome_de_outro_recusa_e_nao_muda_nenhum(app, criar_fluxo, tmp_path):
    criar_fluxo("a", gravacoes=("x",))
    criar_fluxo("b", gravacoes=("y",))
    for novo in ("b", "B"):
        assert "Já existe" in salvar(app, novo, [item("novo")], original="a")
    assert arquivos(tmp_path) == ["a.json", "b.json"]
    assert conteudo(tmp_path, "a")["gravacoes"][0]["nome"] == "x"
    assert conteudo(tmp_path, "b")["gravacoes"][0]["nome"] == "y"


def test_trocar_so_as_maiusculas_funciona(app, criar_fluxo, tmp_path):
    criar_fluxo("caixa")
    assert salvar(app, "Caixa", [item("n")], original="caixa") is None
    assert arquivos(tmp_path) == ["Caixa.json"]
    assert conteudo(tmp_path, "Caixa")["gravacoes"] == [item("n")]


def test_original_que_nao_existe_mais_e_recusado_sem_criar_nada(app, tmp_path):
    assert "não existe mais" in salvar(app, "f", [item()], original="sumiu")
    assert arquivos(tmp_path) == []


def test_falha_ao_gravar_o_conteudo_depois_de_renomear_desfaz_a_troca(app, criar_fluxo, tmp_path):
    criar_fluxo("a", gravacoes=("x",))
    (tmp_path / "fluxos" / "Novo.json.tmp").mkdir()  # o temporário não pode ser criado
    assert isinstance(salvar(app, "Novo", [item("y")], original="a"), str)
    assert arquivos(tmp_path) == ["Novo.json.tmp", "a.json"]
    assert conteudo(tmp_path, "a")["gravacoes"][0]["nome"] == "x"


def test_falha_ao_criar_nao_deixa_arquivo_pela_metade(app, tmp_path):
    (tmp_path / "fluxos").mkdir()
    (tmp_path / "fluxos" / "f.json.tmp").mkdir()
    assert isinstance(salvar(app, "f", [item()]), str)
    assert arquivos(tmp_path) == ["f.json.tmp"]


def test_falha_ao_editar_no_mesmo_nome_mantem_o_fluxo_antigo(app, criar_fluxo, tmp_path):
    criar_fluxo("f", gravacoes=("x",))
    (tmp_path / "fluxos" / "f.json.tmp").mkdir()
    assert isinstance(salvar(app, "f", [item("y")], original="f"), str)
    assert conteudo(tmp_path, "f")["gravacoes"][0]["nome"] == "x"


def test_fluxos_continuam_la_ao_reabrir_o_app(app, dispositivo, tmp_path):
    salvar(app, "f", [item("a", 2, None)])
    outro = App(dispositivo, tmp_path, lambda *_: None)
    assert [{k: f[k] for k in ("nome", "icone", "particao", "repeticao", "gravacoes")} for f in outro.listar_fluxos()["fluxos"]] == [{"nome": "f", "icone": "account_tree", "particao": None, "repeticao": 1, "gravacoes": [item("a", 2, None)]}]


def test_lista_ordenada_sem_diferenciar_maiusculas(app, criar_fluxo):
    for nome in ("b", "A", "c"):
        criar_fluxo(nome)
    assert nomes(app) == ["A", "b", "c"]


def test_sem_pasta_a_lista_vem_vazia(app):
    assert app.listar_fluxos() == {"fluxos": [], "danificados": [], "selecionado": None, "particoes": []}


@pytest.mark.parametrize(
    "conteudo_ruim",
    [
        "não é json", "[]", "{}", '{"repeticao": 1}', '{"gravacoes": []}',
        {"repeticao": 0, "gravacoes": []}, {"repeticao": 100, "gravacoes": []}, {"repeticao": "1", "gravacoes": []},
        {"repeticao": 1, "gravacoes": "g"}, {"repeticao": 1, "gravacoes": [{"nome": "g"}]},
        {"repeticao": 1, "gravacoes": [item(velocidade=9)]}, {"repeticao": 1, "gravacoes": [item(nome=3)]},
        {"repeticao": 1, "gravacoes": [item(ciclos=0)]}, {"repeticao": True, "gravacoes": []},
    ],
)  # fmt: skip
def test_arquivo_danificado_vira_aviso_e_nao_impede_os_outros(app, criar_fluxo, tmp_path, conteudo_ruim):
    criar_fluxo("bom")
    texto = conteudo_ruim if isinstance(conteudo_ruim, str) else json.dumps(conteudo_ruim)
    (tmp_path / "fluxos" / "ruim.json").write_text(texto, encoding="utf-8")
    assert nomes(app) == ["bom"]
    assert app.listar_fluxos()["danificados"] == ["ruim"]


def test_fluxo_sem_gravacoes_e_repeticao_ate_parar_sao_validos_na_leitura(app, criar_fluxo, tmp_path):
    criar_fluxo("vazio", gravacoes=(), repeticao=None)
    assert app.listar_fluxos() == {
        "fluxos": [{"nome": "vazio", "icone": "account_tree", "particao": None, "versao": 2, "repeticao": None, "blocos": [], "gravacoes": [], "fluxos": [], "ajustavel": False}], "danificados": [], "selecionado": None, "particoes": []
    }
    assert ler_fluxo(tmp_path / "fluxos" / "vazio.json")["blocos"] == []


def test_ler_fluxo_lanca_um_dos_erros_de_leitura(tmp_path):
    arquivo = tmp_path / "x.json"
    arquivo.write_text("{}", encoding="utf-8")
    with pytest.raises(ERROS_DE_LEITURA):
        ler_fluxo(arquivo)


def test_excluir_apaga_so_o_fluxo_pedido_e_nao_as_gravacoes(app, criar, criar_fluxo, tmp_path):
    criar("g")
    criar_fluxo("a")
    criar_fluxo("b")
    assert app.excluir_fluxo("a") is None
    assert arquivos(tmp_path) == ["b.json"]
    assert (tmp_path / "gravacoes" / "g.json").exists()
    assert nomes(app) == ["b"]


def test_excluir_fluxo_que_sumiu_ou_com_nome_de_fora_vira_mensagem(app, criar_fluxo, tmp_path):
    criar_fluxo("g")
    (tmp_path / "fora.json").write_text("{}", encoding="utf-8")
    for nome in ("sumiu", "../fora", "..\\fora", str(tmp_path / "fora"), None, 5):
        assert "fluxo" in app.excluir_fluxo(nome)
    assert (tmp_path / "fora.json").exists()
    assert arquivos(tmp_path) == ["g.json"]


def test_excluir_fluxo_em_uso_vira_mensagem_e_nada_muda(app, criar_fluxo, tmp_path):
    criar_fluxo("g")
    with open(tmp_path / "fluxos" / "g.json", encoding="utf-8"):
        assert isinstance(app.excluir_fluxo("g"), str)
    assert arquivos(tmp_path) == ["g.json"]


def test_as_mensagens_das_gravacoes_continuam_falando_de_gravacao(app, criar):
    criar("g")
    assert "gravação" in app.renomear("g", "")


def test_a_pasta_de_fluxos_fica_fora_do_git():
    raiz = Path(__file__).parent.parent
    assert "fluxos/" in (raiz / ".gitignore").read_text(encoding="utf-8").split()
