"""Fluxos de dentro ao renomear, apagar, exportar e importar."""

import json
import zipfile

import pytest

from conftest import ETAPAS, salvar
from test_decisao import decisao, texto
from test_fluxo_dentro import arquivo, fluxo
from test_lacos import repetir


def blocos_de(tmp_path, nome):
    return json.loads((tmp_path / "fluxos" / f"{nome}.json").read_text(encoding="utf-8"))["blocos"]


def monta(app):
    """B dentro de A, em laço e em ramo; C dentro de B."""
    assert salvar(app, "C", [texto("c")]) is None
    assert salvar(app, "B", [texto("b"), fluxo("C")]) is None
    assert salvar(app, "A", [fluxo("B"), repetir(fluxo("B")), decisao([fluxo("B")], [texto("x")])]) is None


# ---- renomear ----


def test_renomear_troca_o_nome_nos_blocos_fluxo_em_qualquer_profundidade(app, tmp_path):
    monta(app)
    assert salvar(app, "B2", [texto("b"), fluxo("C")], original="B") is None
    assert blocos_de(tmp_path, "A") == [fluxo("B2"), repetir(fluxo("B2")), decisao([fluxo("B2")], [texto("x")])]


def test_renomear_so_as_maiusculas_tambem_troca(app, tmp_path):
    monta(app)
    assert salvar(app, "b", [texto("b"), fluxo("C")], original="B") is None
    assert blocos_de(tmp_path, "A")[0] == fluxo("b")


def test_renomear_recusado_nao_mexe_nos_outros(app, tmp_path):
    monta(app)
    antes = (tmp_path / "fluxos" / "A.json").read_bytes()
    assert salvar(app, "C", [texto("b")], original="B")  # C já existe
    assert (tmp_path / "fluxos" / "A.json").read_bytes() == antes


# ---- apagar ----


def test_apagar_tira_os_blocos_fluxo_dos_outros_em_qualquer_profundidade(app, tmp_path):
    monta(app)
    assert app.excluir_fluxo("B") is None
    assert '"fluxo"' not in json.dumps(blocos_de(tmp_path, "A"))
    assert '"x"' in json.dumps(blocos_de(tmp_path, "A"))
    assert (tmp_path / "fluxos" / "A.json").exists()


def test_a_lista_diz_quais_fluxos_cada_fluxo_usa(app):
    monta(app)
    usos = {f["nome"]: f["fluxos"] for f in app.listar_fluxos()["fluxos"]}
    assert usos == {"A": ["B", "B", "B"], "B": ["C"], "C": []}


# ---- exportar ----


@pytest.fixture
def destino(tmp_path, escolha):
    pasta = tmp_path / "saida"
    pasta.mkdir()
    escolha.caminho = str(pasta / "levar.clicker")
    return pasta / "levar.clicker"


def test_exportar_leva_os_fluxos_de_dentro_em_qualquer_profundidade_e_as_gravacoes(app, criar, destino):
    monta(app)
    criar("g")
    assert salvar(app, "D", [{"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": 1}]) is None
    assert salvar(app, "A2", [fluxo("A"), fluxo("D")]) is None
    assert app.exportar("P", [], ["A2"]) == {"salvo": "levar.clicker"}
    with zipfile.ZipFile(destino) as z:
        assert set(z.namelist()) == {"exportacao.json", "gravacoes/g.json", "fluxos/A2.json", "fluxos/A.json", "fluxos/B.json", "fluxos/C.json", "fluxos/D.json"}


def test_exportar_leva_as_imagens_de_referencia_dos_fluxos_de_dentro(app, tmp_path, destino):
    (tmp_path / "fluxos" / "B").mkdir(parents=True)
    (tmp_path / "fluxos" / "B" / "0123456789abcdef.png").write_bytes(b"png")
    imagem = {"tipo": "imagem", "x": 10, "y": 20, "largura": 5, "altura": 4, "referencia": "0123456789abcdef.png", "semelhanca": 95, "negar": False, "modo": "igual"}
    arquivo(tmp_path, "B", [decisao([texto("1")], [texto("2")], condicoes=[imagem])], resolucao=[1920, 1080])
    arquivo(tmp_path, "A", [fluxo("B")])
    assert app.exportar("P", [], ["A"]) == {"salvo": "levar.clicker"}
    with zipfile.ZipFile(destino) as z:
        assert z.read("imagens/B/0123456789abcdef.png") == b"png"


def test_exportar_acha_o_fluxo_de_dentro_com_outras_maiusculas(app, tmp_path, destino):
    arquivo(tmp_path, "Bb", [texto("b")])
    arquivo(tmp_path, "A", [fluxo("bb")])
    assert app.exportar("P", [], ["A"]) == {"salvo": "levar.clicker"}
    with zipfile.ZipFile(destino) as z:
        assert set(z.namelist()) == {"exportacao.json", "fluxos/A.json", "fluxos/Bb.json"}


# ---- importar ----


def doc(blocos):
    return {"versao": 2, "repeticao": 1, "blocos": blocos}


@pytest.fixture
def pacote(tmp_path, escolha):
    caminho = tmp_path / "saida" / "vindo.clicker"
    caminho.parent.mkdir()
    escolha.caminho = str(caminho)

    def pacote(fluxos):
        with zipfile.ZipFile(caminho, "w") as z:
            z.writestr("exportacao.json", json.dumps({"versao": 1, "nome": "P"}))
            for n, d in fluxos.items():
                z.writestr(f"fluxos/{n}.json", json.dumps(d))

    return pacote


def test_importar_traz_os_fluxos_de_dentro(app, pacote, tmp_path):
    pacote({"A": doc([fluxo("B")]), "B": doc([texto("b")])})
    assert app.importar() == {"importado": {"particao": "P", "gravacoes": 0, "fluxos": 2}}
    assert blocos_de(tmp_path, "A") == [fluxo("B")]


def test_importar_recusa_um_fluxo_de_dentro_que_nao_veio_nem_existe(app, pacote, tmp_path):
    pacote({"A": doc([fluxo("Fantasma")])})
    assert "erro" in app.importar()
    assert not (tmp_path / "fluxos" / "A.json").exists()


def test_importar_aceita_um_fluxo_de_dentro_que_ja_existe(app, pacote, tmp_path):
    assert salvar(app, "B", [texto("b")]) is None
    pacote({"A": doc([fluxo("B")])})
    assert "importado" in app.importar()


def test_importar_repetido_pergunta_e_o_sim_substitui(app, pacote, tmp_path):
    assert salvar(app, "B", [texto("velho")]) is None
    pacote({"A": doc([fluxo("B")]), "B": doc([texto("novo")])})
    assert app.importar() == {"conflitos": [{"tipo": "fluxo", "nome": "B"}]}
    assert "importado" in app.confirmar_importacao()
    assert blocos_de(tmp_path, "B") == [texto("novo")]


def test_o_sim_com_outras_maiusculas_atualiza_os_blocos_fluxo_dos_que_ficaram(app, pacote, tmp_path):
    assert salvar(app, "b", [texto("velho")]) is None
    assert salvar(app, "Z", [fluxo("b")]) is None
    pacote({"B": doc([texto("novo")])})
    assert "conflitos" in app.importar()
    assert "importado" in app.confirmar_importacao()
    assert blocos_de(tmp_path, "Z") == [fluxo("B")]


def test_importar_recusa_um_fluxo_que_contem_a_si_mesmo(app, pacote, tmp_path):
    pacote({"A": doc([fluxo("A")])})
    assert "A › A" in app.importar()["erro"]
    assert not (tmp_path / "fluxos" / "A.json").exists()


def test_importar_recusa_o_ciclo_entre_o_pacote_e_os_locais(app, pacote, tmp_path):
    assert salvar(app, "A", [texto("a")]) is None
    assert salvar(app, "B", [fluxo("A")]) is None
    pacote({"A": doc([fluxo("B")])})
    assert "A › B › A" in app.importar()["erro"]
    assert blocos_de(tmp_path, "A") == [texto("a")]


def test_confirmar_reconfere_os_fluxos_de_dentro(app, pacote, tmp_path):
    assert salvar(app, "B", [texto("b")]) is None
    assert salvar(app, "C", [texto("velho")]) is None
    pacote({"A": doc([fluxo("B")]), "C": doc([texto("novo")])})
    assert "conflitos" in app.importar()
    assert app.excluir_fluxo("B") is None
    assert "B" in app.confirmar_importacao()["erro"]
    assert not (tmp_path / "fluxos" / "A.json").exists() and blocos_de(tmp_path, "C") == [texto("velho")]
