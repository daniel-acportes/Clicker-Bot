import json
import zipfile

import pytest
from conftest import fila_de_gravacoes


@pytest.fixture
def destino(tmp_path, escolha):
    """A pasta onde o usuário salva (fora dos dados do app) e o caminho que ele escolhe."""
    pasta = tmp_path / "saida"
    pasta.mkdir()
    escolha.caminho = str(pasta / "levar.clicker")
    return pasta / "levar.clicker"


def conteudo(arquivo):
    with zipfile.ZipFile(arquivo) as z:
        return {n: z.read(n) for n in z.namelist()}


def test_exporta_as_gravacoes_e_os_fluxos_marcados_com_um_manifesto(app, criar, criar_fluxo, destino):
    criar("A")
    criar("B")
    criar("C")
    criar_fluxo("F", ["B"])
    assert app.exportar("Pacote", ["A"], ["F"]) == {"salvo": "levar.clicker"}
    dados = conteudo(destino)
    assert set(dados) == {"exportacao.json", "gravacoes/A.json", "gravacoes/B.json", "fluxos/F.json"}
    assert json.loads(dados["exportacao.json"]) == {"versao": 1, "nome": "Pacote"}
    assert json.loads(dados["gravacoes/A.json"])["resolucao"] == [1920, 1080]
    assert fila_de_gravacoes(json.loads(dados["fluxos/F.json"]))["gravacoes"][0]["nome"] == "B"


def test_o_arquivo_nao_leva_icone_particao_nem_historico(app, criar, destino):
    criar("A")
    app.renomear("A", "A", "home", "Trabalho")
    app.exportar("P", ["A"], [])
    assert set(conteudo(destino)) == {"exportacao.json", "gravacoes/A.json"}
    assert b"home" not in conteudo(destino)["gravacoes/A.json"] and b"Trabalho" not in conteudo(destino)["gravacoes/A.json"]


def test_uma_gravacao_marcada_e_usada_por_um_fluxo_entra_uma_vez(app, criar, criar_fluxo, destino):
    criar("A")
    criar_fluxo("F", ["A", "A"])
    app.exportar("P", ["A"], ["F"])
    assert sorted(conteudo(destino)) == ["exportacao.json", "fluxos/F.json", "gravacoes/A.json"]


def test_a_janela_de_salvar_sugere_o_nome_com_a_extensao(app, criar, escolha, destino):
    criar("A")
    app.exportar("  Meu pacote ", ["A"], [])
    assert escolha.pedidos == [("salvar", "Meu pacote.clicker")]
    assert json.loads(conteudo(destino)["exportacao.json"])["nome"] == "Meu pacote"


def test_cancelar_a_janela_de_salvar_nao_faz_nada_nem_avisa(app, criar, escolha, destino):
    criar("A")
    escolha.caminho = None
    assert app.exportar("P", ["A"], []) == {}
    assert list(destino.parent.iterdir()) == []


@pytest.mark.parametrize("nome", ["", "   ", "a/b", "a:b", "a*b", "a?b", 'a"b', "a<b", "a>b", "a|b", "a\\b", "CON", "NUL", "a."])
def test_nome_vazio_ou_invalido_para_arquivo_e_recusado(app, criar, escolha, destino, nome):
    criar("A")
    assert app.exportar(nome, ["A"], [])["erro"]
    assert escolha.pedidos == []


def test_sem_nada_marcado_e_recusado(app, escolha, destino):
    assert "Marque" in app.exportar("P", [], [])["erro"]
    assert escolha.pedidos == []


def test_item_que_nao_existe_e_recusado(app, criar, destino):
    criar("A")
    assert app.exportar("P", ["A", "Sumiu"], [])["erro"]
    assert app.exportar("P", [], ["Sumiu"])["erro"]
    assert app.exportar("P", "A", [])["erro"]
    assert not destino.exists()


def test_fluxo_com_gravacao_que_sumiu_e_recusado_e_nomeia_a_gravacao(app, criar_fluxo, destino):
    criar_fluxo("F", ["Sumiu"])
    assert "Sumiu" in app.exportar("P", [], ["F"])["erro"]
    assert not destino.exists()


def test_falha_ao_escrever_e_avisada_e_nao_deixa_arquivo(app, criar, escolha, tmp_path):
    criar("A")
    escolha.caminho = str(tmp_path / "nao existe" / "x.clicker")
    assert app.exportar("P", ["A"], [])["erro"]
    assert not (tmp_path / "nao existe").exists()


def test_falha_no_meio_da_escrita_apaga_o_temporario_e_preserva_o_arquivo_antigo(app, criar, destino, monkeypatch):
    criar("A")
    destino.write_bytes(b"antigo")

    def quebrar(*_):
        raise OSError("disco cheio")

    monkeypatch.setattr("zipfile.ZipFile.write", quebrar)
    monkeypatch.setattr("zipfile.ZipFile.writestr", quebrar)
    assert app.exportar("P", ["A"], [])["erro"]
    assert destino.read_bytes() == b"antigo"
    assert [a.name for a in destino.parent.iterdir()] == ["levar.clicker"]


def test_exportar_por_cima_de_um_arquivo_existente_troca_o_conteudo(app, criar, destino):
    criar("A")
    destino.write_bytes(b"antigo")
    app.exportar("P", ["A"], [])
    assert "gravacoes/A.json" in conteudo(destino)


def test_o_caminho_sem_a_extensao_ganha_clicker(app, criar, escolha, tmp_path):
    criar("A")
    escolha.caminho = str(tmp_path / "sem_extensao")
    assert app.exportar("P", ["A"], [])["salvo"] == "sem_extensao.clicker"
    assert (tmp_path / "sem_extensao.clicker").exists()


def test_o_filtro_da_janela_de_arquivo_e_aceito_pelo_pywebview():
    from webview.util import parse_file_type

    from clicker_bot.regras import FILTRO

    assert parse_file_type(FILTRO)[1] == "*.clicker"
