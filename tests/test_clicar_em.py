"""A ação "Clicar em", no modo imagem: procura o print de referência numa área e clica no centro do que achou, até o prazo."""

import json
import struct
import time
import zipfile
import zlib

import pytest

from conftest import salvar
from test_acoes import enviadas
from test_clique import ATUAL, MENOR
from test_decisao import digitado, texto
from test_executar import INICIO, esperar_fim  # noqa: F401 (fixture)

AREA = [100, 100, 400, 300]  # onde procurar
ELEMENTO = [0, 0, 20, 10]  # o que o print de referência mostra: 20×10
VISTO = (150, 200, 1.0)  # canto de cima à esquerda do que foi achado


def png(largura, altura):
    def parte(tipo, dados):
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados))

    linhas = b"".join(b"\x00" + b"\x00\x00\x00" * largura for _ in range(altura))
    return b"\x89PNG\r\n\x1a\n" + parte(b"IHDR", struct.pack(">IIBBBBB", largura, altura, 8, 2, 0, 0, 0)) + parte(b"IDAT", zlib.compress(linhas)) + parte(b"IEND", b"")


def clicar(referencia, botao="left", duplo=False, prazo=10, semelhanca=95, area=AREA):
    return {"tipo": "clicar_em", "modo": "imagem", "x": area[0], "y": area[1], "largura": area[2], "altura": area[3], "referencia": referencia,
            "semelhanca": semelhanca, "botao": botao, "duplo": duplo, "prazo": prazo}  # fmt: skip


@pytest.fixture
def tirar(app, dispositivo):
    """O que o editor faz ao tirar o print do elemento: devolve o nome da referência (editor aberto)."""

    def tirar(tela=None, elemento=ELEMENTO):
        dispositivo.recortes[tuple(elemento)] = tela or png(*elemento[2:])
        if not app.editor_aberto():
            assert app.abrir_editor() is None
        assert app.iniciar_marcacao(None, referencia=True) is None
        assert app.marcado({"area": elemento}) is None
        return app.marcacao()["referencia"]

    return tirar


@pytest.fixture
def rodar(app, dispositivo):
    def rodar(*blocos, resolucao=ATUAL):
        assert salvar(app, "f", list(blocos), resolucao=resolucao) is None
        app.fechar_editor()
        app.selecionar_fluxo("f")
        dispositivo.ao_atalho("executar")

    return rodar


def cliques(dispositivo):
    return [(e.get("botao"), e["pressionar"], e["x"], e["y"]) for e in enviadas(dispositivo) if e["tipo"] == "botao"]


# ---- executar ----


@pytest.mark.parametrize("botao", ["left", "right", "middle"])
def test_clica_no_centro_do_que_achou_com_o_botao_escolhido(app, dispositivo, tirar, rodar, esperar_fim, botao):
    dispositivo.achados[tuple(AREA)] = VISTO
    rodar(clicar(tirar(), botao))
    esperar_fim()
    assert cliques(dispositivo) == [(botao, True, 160, 205), (botao, False, 160, 205)]  # 150 + 20/2, 200 + 10/2
    assert [e["tipo"] for e in enviadas(dispositivo)][0] == "movimento"
    assert [i["resultado"] for i in app.historico()] == ["terminou"]


def test_clique_duplo_clica_duas_vezes_no_centro(app, dispositivo, tirar, rodar, esperar_fim):
    dispositivo.achados[tuple(AREA)] = VISTO
    rodar(clicar(tirar(), duplo=True))
    esperar_fim()
    assert [c[1] for c in cliques(dispositivo)] == [True, False, True, False] and {c[2:] for c in cliques(dispositivo)} == {(160, 205)}


def test_o_clique_vai_para_o_historico_como_o_do_clique(app, dispositivo, tirar, rodar, esperar_fim, monkeypatch):
    dispositivo.achados[tuple(AREA)] = VISTO
    registrados = []
    nome = tirar()
    monkeypatch.setattr("clicker_bot.historico.Registro.clique", lambda self, x, y: registrados.append((x, y)))
    rodar(clicar(nome))
    esperar_fim()
    assert registrados == [(160, 205)]


def test_procura_de_novo_duas_vezes_por_segundo_ate_achar(app, dispositivo, tirar, rodar, esperar_fim, monkeypatch):
    chamadas = []

    def procurar(arquivo, area, tolerancia, minimo):
        chamadas.append(dispositivo.relogio)
        return VISTO if len(chamadas) == 4 else None

    monkeypatch.setattr(dispositivo, "procurar_imagem", procurar)
    rodar(clicar(tirar()))
    esperar_fim()
    assert [round(c - chamadas[0], 1) for c in chamadas] == [0, 0.5, 1, 1.5]
    assert cliques(dispositivo)[0][2:] == (160, 205)


def test_sem_achar_no_prazo_a_execucao_para_com_o_motivo(app, dispositivo, tirar, rodar, esperar_fim, monkeypatch):
    chamadas = []
    monkeypatch.setattr(dispositivo, "procurar_imagem", lambda *a: chamadas.append(dispositivo.relogio))
    rodar(clicar(tirar(), prazo=2), texto("depois"))
    aviso = esperar_fim()[-1][1]["aviso"]
    assert "não achou" in aviso and "100, 100" in aviso
    execucao = app.historico()[0]
    assert execucao["resultado"] == "erro" and "não achou" in execucao["motivo"]
    assert digitado(dispositivo) == "" and cliques(dispositivo) == []
    assert round(chamadas[-1] - chamadas[0], 1) == 2 and len(chamadas) == 5  # a última tentativa já é a do prazo


def test_prazo_zero_procura_uma_vez(app, dispositivo, tirar, rodar, esperar_fim, monkeypatch):
    chamadas = []
    monkeypatch.setattr(dispositivo, "procurar_imagem", lambda *a: chamadas.append(1))
    rodar(clicar(tirar(), prazo=0))
    assert "não achou" in esperar_fim()[-1][1]["aviso"] and len(chamadas) == 1


def test_avancar_corta_a_espera_e_a_execucao_segue(app, dispositivo, tirar, rodar, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 0.4
    rodar(clicar(tirar(), prazo=3600), texto("depois"))
    time.sleep(0.05)
    dispositivo.ao_atalho("avancar")
    assert esperar_fim()[-1][1] == {}
    assert digitado(dispositivo) == "depois" and cliques(dispositivo) == []


def test_interromper_corta_a_espera(app, dispositivo, tirar, rodar, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 0.4
    rodar(clicar(tirar(), prazo=3600), texto("depois"))
    time.sleep(0.05)
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert app.historico()[0]["resultado"] == "interrompida" and digitado(dispositivo) == ""


@pytest.fixture
def aceita(dispositivo):
    dispositivo.aceitos = [ATUAL, MENOR]
    return dispositivo


def test_procura_na_resolucao_do_fluxo(app, aceita, tirar, rodar, esperar_fim):
    aceita.achados[tuple(AREA)] = VISTO
    rodar(clicar(tirar()), resolucao=MENOR)
    esperar_fim()
    assert aceita.trocas == [(MENOR, 0), ("restaurar", 3)] and cliques(aceita)[0][2:] == (160, 205)


# ---- salvar ----


def test_salvar_aceita_e_guarda_o_bloco(app, tmp_path, tirar):
    nome = tirar()
    assert salvar(app, "f", [clicar(nome, "right", True, 3, 80)], resolucao=ATUAL) is None
    salvo = json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))
    assert salvo["blocos"] == [clicar(nome, "right", True, 3, 80)] and salvo["resolucao"] == ATUAL


@pytest.mark.parametrize(
    "campo,valor",
    [("referencia", None), ("x", None), ("largura", 0), ("semelhanca", 0), ("semelhanca", 101), ("semelhanca", 9.5), ("prazo", -1), ("prazo", 3601),
     ("prazo", "10"), ("botao", "x"), ("duplo", "sim"), ("modo", "figura")],
)  # fmt: skip
def test_salvar_recusa_a_acao_incompleta_com_o_motivo(app, tirar, campo, valor):
    recusa = salvar(app, "f", [clicar(tirar()) | {campo: valor}], resolucao=ATUAL)
    assert recusa["caminho"] == [0] and "Clicar em" in recusa["motivo"]


def test_salvar_recusa_a_referencia_que_nao_existe(app):
    app.abrir_editor()
    assert salvar(app, "f", [clicar("0123456789abcdef.png")], resolucao=ATUAL)["caminho"] == [0]


def test_salvar_recusa_sem_a_resolucao_do_fluxo(app, tirar):
    assert salvar(app, "f", [clicar(tirar())]) is not None


def test_aceita_o_prazo_de_0_a_3600(app, tirar):
    nome = tirar()
    for prazo in (0, 3600, 2.5):
        assert salvar(app, "f", [clicar(nome, prazo=prazo)], "f" if prazo != 0 else None, resolucao=ATUAL) is None


# ---- a imagem de referência anda com o fluxo ----


def imagens_de(tmp_path, nome="f"):
    pasta = tmp_path / "fluxos" / nome
    return sorted(a.name for a in pasta.iterdir()) if pasta.is_dir() else []


def test_a_imagem_fica_na_pasta_do_fluxo_vai_com_o_renomear_e_some_ao_apagar_a_acao(app, tmp_path, tirar):
    nome = tirar()
    assert salvar(app, "f", [clicar(nome)], resolucao=ATUAL) is None
    assert imagens_de(tmp_path) == [nome]
    app.fechar_editor()
    app.abrir_editor("f")
    assert salvar(app, "g", [clicar(nome)], original="f", resolucao=ATUAL) is None
    assert imagens_de(tmp_path, "g") == [nome] and imagens_de(tmp_path, "f") == []
    app.fechar_editor()
    app.abrir_editor("g")
    assert salvar(app, "g", [texto("x")], original="g") is None
    assert imagens_de(tmp_path, "g") == []


def test_excluir_o_fluxo_apaga_a_imagem(app, tmp_path, tirar):
    assert salvar(app, "f", [clicar(tirar())], resolucao=ATUAL) is None
    app.fechar_editor()
    assert app.excluir_fluxo("f") is None and not (tmp_path / "fluxos" / "f").exists()


def test_exportar_e_importar_levam_a_imagem_e_o_fluxo_clica(app, dispositivo, escolha, tmp_path, tirar):
    nome = tirar()
    assert salvar(app, "f", [clicar(nome)], resolucao=ATUAL) is None
    app.fechar_editor()
    escolha.caminho = str(tmp_path / "levar.clicker")
    assert app.exportar("P", [], ["f"]) == {"salvo": "levar.clicker"}
    with zipfile.ZipFile(tmp_path / "levar.clicker") as z:
        assert f"imagens/f/{nome}" in z.namelist()
    assert app.excluir_fluxo("f") is None
    assert app.importar() == {"importado": {"particao": "P", "gravacoes": 0, "fluxos": 1}}
    assert imagens_de(tmp_path) == [nome]
    dispositivo.achados[tuple(AREA)] = VISTO
    app.selecionar_fluxo("f")
    dispositivo.ao_atalho("executar")
