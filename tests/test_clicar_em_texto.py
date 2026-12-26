"""A ação "Clicar em", no modo texto: lê a tela (ou a área) com o OCR e clica no centro das palavras da primeira ocorrência, até o prazo."""

import json

import pytest

from clicker_bot.dispositivo import SemOcr
from conftest import salvar
from test_clicar_em import AREA, cliques, rodar  # noqa: F401 (fixture)
from test_clique import ATUAL, MENOR, aceita  # noqa: F401 (fixture)
from test_decisao import digitado, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)

# uma linha do OCR é uma lista de palavras (texto, x, y, largura, altura), em pixels da tela
MENU = [("Arquivo", 10, 10, 50, 20), ("Salvar", 100, 10, 40, 20), ("como", 150, 12, 30, 20)]


def clicar(procurado="Salvar", area=None, botao="left", duplo=False, prazo=10):
    bloco = {"tipo": "clicar_em", "modo": "texto", "texto": procurado, "onde": "tela" if area is None else "area", "botao": botao, "duplo": duplo, "prazo": prazo}
    return bloco if area is None else bloco | dict(zip(("x", "y", "largura", "altura"), area))


def no_centro(dispositivo):
    return {c[2:] for c in cliques(dispositivo)}


# ---- achar ----


@pytest.mark.parametrize(
    "procurado,centro",
    [
        ("Salvar", (120, 20)),  # 100 + 40/2, 10 + 20/2
        ("salvar   COMO", (140, 21)),  # o retângulo que junta as duas palavras: 100 a 180, 10 a 32
        ("  arquivo ", (35, 20)),
        ("var co", (140, 21)),  # um pedaço de cada palavra: as duas
        ("salv", (120, 20)),
    ],
)
def test_clica_no_centro_das_palavras_achadas_sem_diferenciar_maiusculas_nem_espacos(app, dispositivo, rodar, esperar_fim, procurado, centro):  # noqa: F811
    dispositivo.linhas[None] = [MENU]
    rodar(clicar(procurado), resolucao=None)
    esperar_fim()
    assert [c[:2] for c in cliques(dispositivo)] == [("left", True), ("left", False)] and no_centro(dispositivo) == {centro}
    assert [i["resultado"] for i in app.historico()] == ["terminou"]


def test_palavra_do_ocr_so_de_espacos_nao_atrapalha(dispositivo, rodar, esperar_fim):  # noqa: F811
    dispositivo.linhas[None] = [[("Salvar", 100, 10, 40, 20), (" ", 145, 10, 3, 20), ("como", 150, 12, 30, 20)]]
    rodar(clicar("salvar como"), resolucao=None)
    esperar_fim()
    assert no_centro(dispositivo) == {(140, 21)}


def test_com_varias_ocorrencias_clica_na_primeira_em_ordem_de_leitura(dispositivo, rodar, esperar_fim):  # noqa: F811
    dispositivo.linhas[None] = [[("Abrir", 10, 10, 40, 20)], [("Fechar", 10, 50, 40, 20), ("salvar", 60, 50, 40, 20), ("Salvar", 110, 50, 40, 20)], [("Salvar", 10, 90, 40, 20)]]
    rodar(clicar(), resolucao=None)
    esperar_fim()
    assert no_centro(dispositivo) == {(80, 60)}


def test_o_texto_precisa_estar_numa_linha_so(app, dispositivo, rodar, esperar_fim):  # noqa: F811
    dispositivo.linhas[None] = [[("Arquivo", 10, 10, 50, 20), ("Salvar", 100, 10, 40, 20)], [("como", 10, 50, 30, 20)]]
    rodar(clicar("Salvar como", prazo=0), resolucao=None)
    esperar_fim()
    assert cliques(dispositivo) == [] and "não achou" in app.historico()[0]["motivo"]


def test_botao_e_clique_duplo_como_no_modo_imagem(dispositivo, rodar, esperar_fim):  # noqa: F811
    dispositivo.linhas[None] = [MENU]
    rodar(clicar(botao="right", duplo=True), resolucao=None)
    esperar_fim()
    assert [c[:2] for c in cliques(dispositivo)] == [("right", True), ("right", False)] * 2 and no_centro(dispositivo) == {(120, 20)}


def test_na_area_le_so_a_area_marcada_na_resolucao_do_fluxo(aceita, rodar, esperar_fim):  # noqa: F811
    aceita.linhas[tuple(AREA)] = [MENU]
    rodar(clicar(area=AREA), resolucao=MENOR)
    esperar_fim()
    assert no_centro(aceita) == {(120, 20)} and [t[0] for t in aceita.trocas] == [MENOR, "restaurar"]


def test_na_tela_inteira_nao_troca_a_resolucao(aceita, rodar, esperar_fim):  # noqa: F811
    aceita.linhas[None] = [MENU]
    rodar(clicar(), resolucao=None)
    esperar_fim()
    assert no_centro(aceita) == {(120, 20)} and aceita.trocas == []


def test_procura_de_novo_duas_vezes_por_segundo_ate_achar(dispositivo, rodar, esperar_fim, monkeypatch):  # noqa: F811
    chamadas = []

    def ler(area):
        chamadas.append(dispositivo.relogio)
        return [MENU] if len(chamadas) == 3 else []

    monkeypatch.setattr(dispositivo, "ler_linhas", ler)
    rodar(clicar(), resolucao=None)
    esperar_fim()
    assert [round(c - chamadas[0], 1) for c in chamadas] == [0, 0.5, 1] and no_centro(dispositivo) == {(120, 20)}


@pytest.mark.parametrize("area,onde", [(None, "na tela"), (AREA, "na área em 100, 100")])
def test_sem_achar_no_prazo_a_execucao_para_com_o_motivo(app, dispositivo, rodar, esperar_fim, area, onde):  # noqa: F811
    rodar(clicar(prazo=1, area=area), texto("depois"), resolucao=None if area is None else ATUAL)
    aviso = esperar_fim()[-1][1]["aviso"]
    assert f"não achou o texto “Salvar” {onde}" in aviso and f"não achou o texto “Salvar” {onde}" in app.historico()[0]["motivo"]
    assert app.historico()[0]["resultado"] == "erro" and digitado(dispositivo) == "" and cliques(dispositivo) == []


def test_sem_o_idioma_do_ocr_para_com_o_motivo(app, dispositivo, rodar, esperar_fim):  # noqa: F811
    dispositivo.sem_ocr = True
    rodar(clicar(), resolucao=None)
    itens = esperar_fim()
    assert app.historico()[0]["resultado"] == "erro" and SemOcr.MOTIVO in app.historico()[0]["motivo"] and SemOcr.MOTIVO in itens[-1][1]["aviso"]
    assert cliques(dispositivo) == []


# ---- salvar ----


def test_salvar_guarda_o_bloco_na_tela_sem_resolucao_e_na_area_com_ela(app, tmp_path):
    app.abrir_editor()
    assert salvar(app, "f", [clicar("Salvar", botao="middle", prazo=2.5)]) is None
    salvo = json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))
    assert salvo["blocos"] == [clicar("Salvar", botao="middle", prazo=2.5)] and salvo.get("resolucao") is None
    assert salvar(app, "g", [clicar(area=AREA)]) is not None  # a área só vale na resolução em que foi marcada
    assert salvar(app, "g", [clicar(area=AREA)], resolucao=ATUAL) is None


@pytest.mark.parametrize(
    "mudar",
    [{"texto": ""}, {"texto": "   "}, {"texto": "a" * 201}, {"texto": None}, {"onde": "janela"}, {"onde": "area"}, {"prazo": 3601}, {"botao": "x"},
     {"referencia": "0123456789abcdef.png"}, {"modo": "imagem"}],
)  # fmt: skip
def test_salvar_recusa_o_modo_texto_incompleto_com_o_motivo(app, mudar):
    app.abrir_editor()
    recusa = salvar(app, "f", [clicar() | mudar], resolucao=ATUAL)
    assert recusa["caminho"] == [0] and "Clicar em" in recusa["motivo"]


def test_aceita_texto_de_200_caracteres(app):
    app.abrir_editor()
    assert salvar(app, "f", [clicar("a" * 200)]) is None


# ---- com variável ----


def com_variavel(app, dispositivo, valor, *blocos, tipo="string"):
    assert salvar(app, "f", list(blocos), variaveis=[{"nome": "opção", "tipo": tipo, "regra": "fixo", "valor": valor}]) is None
    app.selecionar_fluxo("f")
    dispositivo.ao_atalho("executar")


def test_a_variavel_no_texto_vira_o_valor_na_hora_de_clicar_e_o_historico_o_mostra(app, dispositivo, esperar_fim):  # noqa: F811
    dispositivo.linhas[None] = [MENU]
    com_variavel(app, dispositivo, "salvar\n", clicar("{Opção} como"))
    esperar_fim()
    assert no_centro(dispositivo) == {(140, 21)}
    [execucao] = app.historico()
    assert [linha["texto"] for linha in app.linhas_da_execucao(execucao["id"])] == ["Clicar em “salvar como”"]


def test_a_variavel_numerica_sai_no_formato_dela(app, dispositivo, esperar_fim):  # noqa: F811
    dispositivo.linhas[None] = [[("Total", 10, 10, 40, 20), ("2,50", 60, 10, 20, 20)]]
    com_variavel(app, dispositivo, 2.5, clicar("total {opção}"), tipo="double")
    esperar_fim()
    assert no_centro(dispositivo) == {(45, 20)}


@pytest.mark.parametrize("valor, motivo", [("", "vazio"), ("  \n ", "vazio"), ("a" * 201, "200 caracteres")])
def test_o_texto_montado_vazio_ou_longo_demais_para_com_o_motivo(app, dispositivo, esperar_fim, valor, motivo):  # noqa: F811
    com_variavel(app, dispositivo, valor, clicar("{opção}"), texto("depois"))
    esperar_fim()
    assert app.historico()[0]["resultado"] == "erro" and motivo in app.historico()[0]["motivo"] and "a" * 201 not in app.historico()[0]["motivo"]
    assert digitado(dispositivo) == "" and cliques(dispositivo) == []


def test_variavel_que_nao_existe_e_recusada_dizendo_como_corrigir_e_chaves_soltas_continuam_texto(app, dispositivo, rodar, esperar_fim):  # noqa: F811
    app.abrir_editor()
    recusa = salvar(app, "f", [clicar("{Enviar}")])
    assert recusa["caminho"] == [0] and "Enviar não existe" in recusa["motivo"] and "tire as chaves" in recusa["motivo"]
    dispositivo.linhas[None] = [[("{", 10, 10, 10, 20), ("a}", 30, 10, 10, 20)]]
    rodar(clicar("{ a}"), resolucao=None)
    esperar_fim()
    assert no_centro(dispositivo) == {(25, 20)}


def test_o_fluxo_antigo_com_chaves_no_texto_abre_e_so_nao_executa(app, dispositivo, notificadas):
    app.abrir_editor()
    assert not salvar(app, "f", [clicar("Enviar")])
    arquivo = app._fluxos / "f.json"
    arquivo.write_text(arquivo.read_text(encoding="utf-8").replace("Enviar", "{Enviar}"), encoding="utf-8")
    assert not app.listar_fluxos()["danificados"] and app.abrir_editor("f") is None
    app.fechar_editor()
    app.selecionar_fluxo("f")
    app.executar()
    [motivo] = [n[1] for n in notificadas() if n[0] == "aviso"]
    assert "Enviar não existe" in motivo and "tire as chaves" in motivo and cliques(dispositivo) == []


def test_renomear_e_apagar_a_variavel_contam_o_clicar_em(app):
    blocos = [clicar("ok {n}"), clicar() | {"texto": None}]  # o segundo, ainda incompleto no editor
    assert app.renomear_variavel(blocos, "N", "m")[0]["texto"] == "ok {m}"
    [uso] = app.usos_da_variavel(blocos, "n")
    assert "Clicar em" in uso and "bloco 1" in uso
