"""A ação Transcrever: a limpeza do texto, a validação, a execução com o motor falso, o histórico e a conferência antes do primeiro clique."""

import json
import time

import pytest

from clicker_bot.motor import ErroNoMotor, PrazoEsgotado
from clicker_bot.transcricao import LIMITE, sem_latex
from conftest import salvar
from test_agendamentos import SEXTA, agendar, avisos, em  # noqa: F401 (fixture)
from test_decisao import digitado, texto
from test_executar import INICIO, ate, esperar_fim  # noqa: F401 (fixture)
from test_fluxo_dentro import fluxo
from test_lacos import linhas, repetir
from test_variaveis import fixa, progressiva, rodar  # noqa: F401 (fixture)


def transcrever(destino="t", prazo=300):
    return {"tipo": "transcrever", "onde": "tela", "variavel": destino, "prazo": prazo}


T = fixa("t", "antes", "string")


# ---- a limpeza ----


@pytest.mark.parametrize("lido, limpo", [
    (r"\(5^{2} \times 3\)", "5² × 3"),
    (r"b) \((3 + 7) \times 2^{3} - 15\)", "b) (3 + 7) × 2³ - 15"),
    (r"\(144 \div 12 - 2,5\)", "144 ÷ 12 - 2,5"),
    (r"\(2^{n+1} \div \sqrt{16} = 5\%\)", "2ⁿ⁺¹ ÷ √16 = 5%"),
    (r"\(x^{2} + y_{1} = 10^{-3}\)", "x² + y₁ = 10⁻³"),
    (r"25 °C, \(\frac{1}{2}\) xícara", "25 °C, 1/2 xícara"),
    (r"\(2\frac{1}{2}\)", "2 1/2"),
    (r"\(\frac{a+b}{\sqrt{c+1}}\)", "(a+b)/(√(c+1))"),
    (r"\(x^2 \geq 4\)", "x² ≥ 4"),
    (r"\(\frac12 + \frac{3}4 + \frac 5{6}\)", "1/2 + 3/4 + 5/6"),
    (r"\(\sqrt[3]{8} + 2\sqrt[n]{x+1} - \sqrt9\)", "³√8 + 2 ⁿ√(x+1) - √9"),
    (r"\(2^{0,5}\)", "2^(0,5)"),
    (r"\[3 \cdot 4\]", "3 · 4"),
    (r"\(30^{\circ}\)", "30°"),
    (r"\(\text{área} = 5\)", "área = 5"),
    ("R$ 24,00 ou US$ 5\nPague $5 ou $10 hoje", None),
    ("C:\\times\\frac\\nova pasta", None),
    ("a_b e 2^3 {x}", None),
    ("", None),
])  # fmt: skip
def test_limpeza(lido, limpo):
    assert sem_latex(lido) == (lido if limpo is None else limpo)


# ---- salvar ----


def test_transcrever_vai_no_arquivo_e_o_editor_o_recebe_de_volta(app, tmp_path):
    assert salvar(app, "f", [transcrever()], variaveis=[T]) is None
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["blocos"] == [transcrever()]
    app.abrir_editor("f")
    assert app.dados_do_editor()["blocos"] == [transcrever()]


@pytest.mark.parametrize("bloco, trecho", [
    (transcrever("nada"), "não existe"),
    (transcrever("n"), "texto de regra fixa"),
    (transcrever("p"), "texto de regra fixa"),
    (transcrever("l"), "array"),
    (transcrever(None), "Transcrever"),
    (transcrever(prazo=59), "30 minutos"),
    (transcrever(prazo=1801), "30 minutos"),
    (transcrever(prazo=None), "30 minutos"),
    (transcrever() | {"onde": "lua"}, "Transcrever"),
    (transcrever() | {"x": 1}, "Transcrever"),
])
def test_salvar_recusa(app, bloco, trecho):
    variaveis = [T, fixa("n", 1), progressiva("p"), {"nome": "l", "tipo": "string", "regra": "lista", "itens": ["a"]}]
    recusa = salvar(app, "f", [bloco], variaveis=variaveis)
    assert recusa["caminho"] == [0] and trecho in recusa["motivo"]


def test_renomear_e_usos(app):
    assert app.renomear_variavel([transcrever(), repetir(transcrever("T"))], "t", "lido") == [transcrever("lido"), repetir(transcrever("lido"))]
    assert app.usos_da_variavel([transcrever()], "T") == ["Transcrever (bloco 1)"]


# ---- executar ----


def test_guarda_o_texto_com_as_quebras_de_linha_e_segue(app, dispositivo, esperar_fim, rodar, motor, transcritor, tmp_path):
    motor.respostas = ["Olá\n\\(5^{2}\\)"]
    rodar([T], transcrever(), texto("[{t}]"))
    esperar_fim()
    assert digitado(dispositivo) == "[Olá\n5²]"
    [pedido] = motor.pedidos
    assert pedido["texto"] == "OCR:" and pedido["imagem"] == dispositivo.imagem and 0 < pedido["prazo"] <= 300
    assert motor.fechado
    assert not (tmp_path / "prints_temporarios").exists()
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["variaveis"] == [T]


def test_tela_sem_texto_deixa_a_variavel_vazia(app, dispositivo, esperar_fim, rodar, motor, transcritor):
    motor.respostas = [" \n"]
    rodar([T], transcrever(), texto("[{t}]"))
    esperar_fim()
    assert digitado(dispositivo) == "[]"
    assert [l["texto"] for l in linhas(app)] == ["Transcrever a tela inteira → t: nenhum texto"]


def test_o_historico_mostra_o_comeco_do_texto(app, esperar_fim, rodar, motor, transcritor):
    motor.respostas = ["linha 1\nlinha 2 " + "x" * 300]
    rodar([T], transcrever())
    esperar_fim()
    [linha] = linhas(app)
    assert linha["texto"].startswith("Transcrever a tela inteira → t: “linha 1 linha 2 xxx") and linha["texto"].endswith("x…”") and len(linha["texto"]) < 200
    assert linha["ramo"] == "transcricao"


@pytest.mark.parametrize("resposta, tamanho", [("a" * (LIMITE + 5), LIMITE), (("abc", False), 3)])
def test_corta_e_avisa_no_historico(app, dispositivo, esperar_fim, rodar, motor, transcritor, resposta, tamanho):
    motor.respostas = [resposta]
    rodar([T], transcrever(), texto("{t}"))
    esperar_fim()
    assert len(digitado(dispositivo)) == tamanho
    assert "cortado" in linhas(app)[0]["texto"]


@pytest.mark.parametrize("falha, trecho", [(PrazoEsgotado(), "5 min"), (ErroNoMotor("o motor fechou no meio da leitura"), "fechou no meio")])
def test_a_falha_para_a_execucao_com_o_motivo_e_fecha_o_motor(app, dispositivo, esperar_fim, rodar, motor, transcritor, falha, trecho):
    motor.respostas = [falha]
    rodar([T], texto("{t}"), transcrever(), texto("depois"))
    assert trecho in esperar_fim()[-1][1]["aviso"]
    assert digitado(dispositivo) == "antes" and motor.fechado
    [execucao] = app.historico()
    assert execucao["resultado"] == "erro" and "Transcrever" in execucao["motivo"]


def test_parar_interrompe_a_leitura(app, dispositivo, esperar_fim, rodar, motor, transcritor):
    motor.demorar = True
    rodar([T], transcrever(), texto("depois"))
    ate(lambda: motor.pedidos)
    antes = time.monotonic()
    dispositivo.ao_atalho("executar")
    assert esperar_fim()[-1] == ["fim", {}] and time.monotonic() - antes < 1
    assert dispositivo.enviadas == [] and motor.fechado


def test_avancar_encerra_a_leitura_e_segue_com_a_variavel_como_estava(app, dispositivo, esperar_fim, rodar, motor, transcritor):
    motor.demorar = True
    rodar([T], transcrever(), texto("{t}"))
    ate(lambda: motor.pedidos)
    dispositivo.ao_atalho("avancar")
    assert esperar_fim()[-1] == ["fim", {}]
    assert digitado(dispositivo) == "antes"


def test_o_tempo_de_execucao_corta_a_leitura_sem_erro(app, dispositivo, esperar_fim, motor, transcritor):
    motor.respostas = [PrazoEsgotado()]
    assert salvar(app, "f", [transcrever(), texto("depois")], variaveis=[T]) is None
    app.selecionar_fluxo("f")
    assert app.salvar_repeticao(None, 60) is None
    dispositivo.ao_atalho("executar")
    assert esperar_fim()[-1] == ["fim", {}]
    assert dispositivo.enviadas == [] and motor.pedidos[0]["prazo"] == pytest.approx(60)


def test_o_mesmo_motor_serve_as_leituras_da_execucao(app, dispositivo, esperar_fim, rodar, motor, transcritor):
    motor.respostas = ["a", "b", "c"]
    rodar([T], repetir(transcrever(), texto("{t}"), vezes=3))
    esperar_fim()
    assert digitado(dispositivo) == "abc" and motor.fechamentos == 1


# ---- sem o transcritor ----


def test_sem_o_transcritor_a_execucao_e_recusada_antes_do_primeiro_clique(app, dispositivo, rodar, notificadas, motor):
    rodar([T], texto("antes"), repetir(transcrever()))
    [aviso] = avisos(notificadas, "aviso")
    assert "Inteligência artificial" in aviso
    assert dispositivo.enviadas == [] and motor.pedidos == []


def test_tambem_num_fluxo_de_dentro(app, dispositivo, notificadas):
    assert salvar(app, "B", [transcrever()], variaveis=[T]) is None
    assert salvar(app, "A", [texto("a"), fluxo("B")]) is None
    app.selecionar_fluxo("A")
    dispositivo.ao_atalho("executar")
    [aviso] = avisos(notificadas, "aviso")
    assert 'No fluxo "B"' in aviso and dispositivo.enviadas == []


def test_o_agendamento_recusado_avisa(app, agendar, dispositivo, notificadas):
    assert salvar(app, "f", [transcrever()], variaveis=[T]) is None
    agendar(tipo="fluxo", nome="f")
    notificadas()
    em(dispositivo, SEXTA, 8)
    app.conferir_agendamentos()
    [aviso] = avisos(notificadas)
    assert "transcritor" in aviso and dispositivo.enviadas == []


def test_exportar_e_importar_levam_a_acao(app, escolha, tmp_path):
    assert salvar(app, "f", [transcrever()], variaveis=[T]) is None
    escolha.caminho = str(tmp_path / "pacote.clicker")
    assert "salvo" in app.exportar("P", [], ["f"])
    assert app.excluir_fluxo("f") is None
    assert "importado" in app.importar()
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["blocos"] == [transcrever()]


def test_abrir_a_tela_de_download_mostra_a_janela_e_leva_a_aba(app, principal, notificadas):
    app.abrir_inteligencia_artificial()
    assert principal.pedidos == ["mostrar"] and notificadas() == [["abrir_ia", None]]


# ---- uma área ou um print temporário ----


AREA = {"x": -300, "y": 40, "largura": 200, "altura": 100}  # origem negativa: um monitor à esquerda do principal
NA_AREA = (-300, 40, 200, 100)


def na_area(**campos):
    return transcrever() | {"onde": "area"} | AREA | campos


def do_print(nome="a", **campos):
    return transcrever() | {"onde": "print", "temporario": nome} | campos


def print_(nome="a"):
    return {"tipo": "print", "temporario": nome}


@pytest.mark.parametrize("bloco", [na_area(), do_print(), do_print(**AREA)])
def test_as_tres_fontes_vao_no_arquivo(app, tmp_path, bloco):
    assert salvar(app, "f", [print_(), bloco], variaveis=[T], resolucao=[1920, 1080]) is None
    salvo = json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))
    assert salvo["blocos"][1] == bloco and salvo.get("resolucao") == ([1920, 1080] if "x" in bloco else None)


@pytest.mark.parametrize("bloco, trecho", [
    (na_area(x=None), "Transcrever"),
    (na_area(largura=0), "Transcrever"),
    (transcrever() | {"onde": "area"}, "Transcrever"),
    (transcrever() | {"temporario": "a"}, "Transcrever"),
    (do_print(None), "Transcrever"),
    (do_print(x=1), "Transcrever"),
    (do_print("b"), "Nenhuma ação"),
])
def test_salvar_recusa_a_fonte_incompleta(app, bloco, trecho):
    recusa = salvar(app, "f", [print_(), bloco], variaveis=[T], resolucao=[1920, 1080])
    assert recusa["caminho"] == [1] and trecho in recusa["motivo"]


def lido_de(app, dispositivo, esperar_fim, motor, *blocos, resolucao=(1920, 1080)):
    assert salvar(app, "f", list(blocos), variaveis=[T], resolucao=list(resolucao)) is None
    app.selecionar_fluxo("f")
    dispositivo.ao_atalho("executar")
    fim = esperar_fim()[-1][1]
    return [p["imagem"] for p in motor.pedidos], fim


def test_so_a_area_chega_ao_transcritor(app, dispositivo, esperar_fim, motor, transcritor):
    dispositivo.recortes[NA_AREA] = b"so a area"
    assert lido_de(app, dispositivo, esperar_fim, motor, na_area()) == ([b"so a area"], {})
    assert [l["texto"] for l in linhas(app)] == ["Transcrever a área em -300, 40 → t: “texto lido”"]


def test_o_print_e_lido_como_era_quando_foi_tirado(app, dispositivo, esperar_fim, motor, transcritor):
    dispositivo.imagem, dispositivo.recortes[NA_AREA] = b"antes", b"pedaco de antes"

    def depois(*a):
        dispositivo.imagem, dispositivo.recortes[NA_AREA] = b"depois", b"pedaco de depois"
        return "lido", True

    perguntar = motor.perguntar
    motor.perguntar = lambda *a: (perguntar(*a), depois())[1]
    assert lido_de(app, dispositivo, esperar_fim, motor, print_(), do_print(), do_print(**AREA))[0] == [b"antes", b"pedaco de antes"]
    assert [l["texto"] for l in linhas(app)] == [
        "Transcrever o print temporário a → t: “lido”", "Transcrever o print temporário a, área em -300, 40 → t: “lido”",
    ]


def test_ler_um_print_que_ainda_nao_existe_para_com_o_motivo(app, dispositivo, esperar_fim, motor, transcritor):
    imagens, fim = lido_de(app, dispositivo, esperar_fim, motor, do_print(), print_())
    assert imagens == [] and "O print temporário a ainda não foi tirado." in fim["aviso"]


@pytest.mark.parametrize("bloco, trocas", [(na_area(), [[1600, 900]]), (transcrever(), [])])
def test_so_a_area_da_tela_troca_a_resolucao(app, dispositivo, esperar_fim, motor, transcritor, bloco, trocas):
    dispositivo.aceitos = [[1920, 1080], [1600, 900]]
    lido_de(app, dispositivo, esperar_fim, motor, bloco, resolucao=(1600, 900))
    assert [t for t, _ in dispositivo.trocas if t != "restaurar"] == trocas


def test_ler_o_print_nao_troca_a_resolucao_da_tela(app, criar, dispositivo, esperar_fim, motor, transcritor):
    """Uma gravação deixou a tela em outra resolução: o print já foi tirado, e lê-lo não mexe nela."""
    dispositivo.aceitos = [[1920, 1080], [1600, 900]]
    criar("g")
    gravacao = {"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": 1}
    lido_de(app, dispositivo, esperar_fim, motor, print_(), gravacao, do_print(**AREA), resolucao=(1600, 900))
    assert [t for t, _ in dispositivo.trocas] == [[1600, 900], [1920, 1080]]
