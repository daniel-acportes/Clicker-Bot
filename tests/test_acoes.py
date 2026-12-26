"""Ações sem ponto: combinação de teclas, texto, espera, rolagem e print guardado, como o dispositivo as recebe."""

import json
import time

import pytest

from conftest import salvar
from test_executar import INICIO, ate, esperar_fim  # noqa: F401 (fixture)

CTRL, SHIFT, C, VK_PACKET = 0xA2, 0xA0, 0x43, 0xE7
CTRL_SHIFT_C = {"nome": "Ctrl+Shift+C", "vk": C, "modificadores": ["ctrl", "shift"]}


def teclas(atalho=None):
    return {"tipo": "teclas", "atalho": atalho or CTRL_SHIFT_C}


def texto(t):
    return {"tipo": "texto", "texto": t}


def esperar(segundos):
    return {"tipo": "esperar", "segundos": segundos}


def rolar(direcao="baixo", cliques=1):
    return {"tipo": "rolar", "direcao": direcao, "cliques": cliques}


PRINT = {"tipo": "print"}


@pytest.fixture
def rodar(app, dispositivo):
    """Salva o fluxo "f" com os blocos, seleciona e aperta o atalho de executar."""

    def rodar(*blocos):
        assert salvar(app, "f", list(blocos)) is None
        app.selecionar_fluxo("f")
        dispositivo.ao_atalho("executar")

    return rodar


def enviadas(dispositivo):
    return [e for _, e in dispositivo.enviadas]


# ---- combinação de teclas ----


def test_teclas_aperta_os_modificadores_primeiro_e_solta_na_ordem_inversa(rodar, dispositivo, esperar_fim):
    rodar(teclas())
    esperar_fim()
    assert [(e["vk"], e["pressionar"]) for e in enviadas(dispositivo)] == [
        (CTRL, True), (SHIFT, True), (C, True), (C, False), (SHIFT, False), (CTRL, False),
    ]  # fmt: skip


def test_teclas_sem_modificador_aperta_e_solta_a_tecla(rodar, dispositivo, esperar_fim):
    rodar(teclas({"nome": "F5", "vk": 0x74, "modificadores": []}))
    esperar_fim()
    assert [(e["vk"], e["pressionar"]) for e in enviadas(dispositivo)] == [(0x74, True), (0x74, False)]


# ---- digitar texto ----


def test_texto_chega_inteiro_como_unicode_com_acentos_e_cedilha(rodar, dispositivo, esperar_fim):
    rodar(texto("Olá, ação! 😀"))
    esperar_fim()
    etapas = enviadas(dispositivo)
    assert {e["vk"] for e in etapas} == {VK_PACKET}  # não depende do layout do teclado
    apertadas = b"".join(e["scan"].to_bytes(2, "little") for e in etapas if e["pressionar"])
    assert apertadas.decode("utf-16-le") == "Olá, ação! 😀"
    assert [e["pressionar"] for e in etapas] == [True, False] * (len(etapas) // 2)


def test_a_quebra_de_linha_vira_enter(rodar, dispositivo, esperar_fim):
    rodar(texto("a\nb\r\nc"))
    esperar_fim()
    assert [(e["vk"], e["scan"]) for e in enviadas(dispositivo) if e["pressionar"]] == [(VK_PACKET, 97), (0x0D, 0), (VK_PACKET, 98), (0x0D, 0), (VK_PACKET, 99)]


def test_parar_no_meio_do_texto_deixa_o_resto_sem_digitar(rodar, dispositivo, esperar_fim, monkeypatch):
    enviar = dispositivo.enviar

    def parar_no_quinto(etapa):
        enviar(etapa)
        if len(dispositivo.enviadas) == 5:
            dispositivo.ao_atalho("executar")

    monkeypatch.setattr(dispositivo, "enviar", parar_no_quinto)
    rodar(texto("a" * 500))
    esperar_fim()
    assert [e["pressionar"] for e in enviadas(dispositivo)] == [True, False] * 3  # a tecla em curso é solta


# ---- esperar ----


def test_esperar_usa_o_relogio_do_dispositivo_e_o_que_vem_depois_conta_dali(rodar, criar, dispositivo, esperar_fim):
    criar("g", duracao=1, etapas=[{"tempo": 0.5, "tipo": "rolagem", "dx": 0, "dy": -1, "x": 1, "y": 2}])
    rodar(esperar(2.5), {"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": 1})
    esperar_fim()
    assert dispositivo.enviadas[0][0] == INICIO + 3.0  # 2,5 s de espera e, só então, os 0,5 s da gravação


def test_avancar_encerra_a_espera_e_segue_para_o_bloco_seguinte(rodar, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 1
    rodar(esperar(5), teclas())
    time.sleep(0.05)
    assert dispositivo.enviadas == []
    dispositivo.ao_atalho("avancar")
    esperar_fim()
    assert len(dispositivo.enviadas) == 6


def test_parar_interrompe_a_espera_sem_executar_o_resto(rodar, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 1
    rodar(esperar(5), teclas())
    time.sleep(0.05)
    dispositivo.ao_atalho("executar")
    assert esperar_fim()[-1] == ["fim", {}]
    assert dispositivo.enviadas == []


def test_acoes_rodam_uma_apos_a_outra_sem_pausa(rodar, dispositivo, esperar_fim):
    rodar(teclas(), texto("a"), rolar(), PRINT)
    esperar_fim()
    assert {i for i, _ in dispositivo.enviadas} == {INICIO}
    assert dispositivo.agora() == INICIO


# ---- rolar ----


@pytest.mark.parametrize("direcao, dy", [("cima", 120), ("baixo", -120)])
def test_rolar_manda_um_clique_da_roda_por_vez_sem_mover_o_cursor(rodar, dispositivo, esperar_fim, direcao, dy):
    rodar(rolar(direcao, 3))
    esperar_fim()
    etapas = enviadas(dispositivo)
    assert [e["dy"] for e in etapas] == [dy] * 3
    assert all("x" not in e for e in etapas)


# ---- print guardado ----


def pasta_dos_prints(tmp_path):
    return tmp_path.with_name(tmp_path.name + "-documentos") / "Clicker-Bot" / "Prints" / "f"


def test_print_grava_um_png_em_documentos_com_a_hora_no_nome(rodar, dispositivo, tmp_path, esperar_fim):
    rodar(PRINT)
    esperar_fim()
    arquivo = pasta_dos_prints(tmp_path) / "2026-12-04 07-00-00.png"
    assert dispositivo.prints == [arquivo] and arquivo.read_bytes() == b"png"


def test_dois_prints_no_mesmo_segundo_nao_se_sobrescrevem(rodar, dispositivo, tmp_path, esperar_fim):
    rodar(PRINT, PRINT)
    esperar_fim()
    assert len(set(dispositivo.prints)) == 2 and all(a.exists() for a in dispositivo.prints)


def test_limpar_o_historico_e_renomear_o_fluxo_nao_mexem_nos_prints(app, rodar, dispositivo, tmp_path, esperar_fim):
    rodar(PRINT)
    esperar_fim()
    [arquivo] = dispositivo.prints
    assert app.apagar_historico() is None
    assert salvar(app, "g", [PRINT], original="f") is None
    assert arquivo.exists() and not (pasta_dos_prints(tmp_path).with_name("g")).exists()


# ---- salvar ----


@pytest.mark.parametrize(
    "bloco",
    [
        {"tipo": "teclas", "atalho": None}, {"tipo": "teclas", "atalho": {"nome": "X", "vk": 0, "modificadores": []}},
        texto(""), esperar(0), esperar(3601), esperar("2"), rolar("lado"), rolar("baixo", 0), rolar("baixo", 100), {"tipo": "print", "x": 1},
    ],
)  # fmt: skip
def test_salvar_recusa_acao_incompleta_e_aponta_o_bloco(app, criar, bloco):
    criar("g")
    recusa = salvar(app, "f", [{"tipo": "gravacao", "nome": "g", "velocidade": 1, "ciclos": 1}, bloco])
    assert recusa["caminho"] == [1] and recusa["motivo"]
    assert app.listar_fluxos()["fluxos"] == []


def test_salvar_guarda_as_acoes_e_o_editor_as_recebe_de_volta(app, tmp_path):
    blocos = [teclas({"nome": "Ctrl+A", "vk": 0x41, "modificadores": ["ctrl"]}), texto("olá"), esperar(2.5), rolar("cima", 4), PRINT]
    assert salvar(app, "f", blocos) is None
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["blocos"] == blocos
    app.abrir_editor("f")
    assert app.dados_do_editor()["blocos"] == blocos


def test_o_atalho_de_uma_acao_pode_ser_uma_tecla_que_digita(app):
    assert salvar(app, "f", [teclas({"nome": "A", "vk": 0x41, "modificadores": []})]) is None


# ---- escolher as teclas ----


def test_escolher_teclas_devolve_o_que_o_usuario_apertou_sem_gravar_nada(app, dispositivo, tmp_path):
    assert app.escolher_teclas() is None
    assert app.teclas_escolhidas() is None  # ainda não apertou
    dispositivo.pressionar_atalho("A", 0x41)  # uma tecla que digita: o atalho do app a recusaria
    assert app.teclas_escolhidas() == {"nome": "A", "vk": 0x41, "modificadores": []}
    assert app.teclas_escolhidas() is None
    assert not (tmp_path / "config.json").exists()


def test_cancelar_a_escolha_das_teclas(app, dispositivo):
    app.escolher_teclas()
    app.cancelar_escolha()
    assert dispositivo.ao_escolher is None and app.teclas_escolhidas() is None


def test_nao_escolhe_teclas_durante_uma_execucao(rodar, app, dispositivo):
    dispositivo.travar_a_partir_de = INICIO + 1
    rodar(esperar(5))
    time.sleep(0.05)
    assert app.escolher_teclas() and dispositivo.ao_escolher is None
    dispositivo.ao_atalho("executar")


# ---- ponto de parada ----


def test_fluxo_com_acoes_mantem_o_ponto_de_parada_e_avisa_que_nem_todos_os_blocos_sao_gravacoes(app, rodar, dispositivo, tmp_path, notificadas, esperar_fim):
    rodar(esperar(1), texto("a"), PRINT)
    esperar_fim()
    (tmp_path / "pontos_de_parada").mkdir(exist_ok=True)
    (tmp_path / "pontos_de_parada" / "f.json").write_text(json.dumps({"bloco": 1, "repeticao": 0}), encoding="utf-8")
    notificadas()
    dispositivo.ao_atalho("executar")
    assert notificadas() == [["ponto", {"nome": "f", "gravacao": 2, "total": 3, "blocos": True}]]
    app.executar(True)
    ate(lambda: len(dispositivo.prints) == 2)
    assert [e["scan"] for e in enviadas(dispositivo) if e["pressionar"]] == [ord("a")] * 2  # o texto do bloco 2 rodou de novo, o esperar não
