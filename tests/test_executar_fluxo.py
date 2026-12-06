import json

import pytest

from conftest import ETAPAS
from test_executar import A, BAIXO, INICIO, TECLA_A, ate, esperar_fim, teclas_e_botoes  # noqa: F401 (fixture)
from conftest import fila_de_gravacoes


def item(nome, velocidade=1, ciclos=1):
    return {"nome": nome, "velocidade": velocidade, "ciclos": ciclos}


def rola(tempo, dy=-120):
    """Etapa que não deixa nada preso: só o instante em que foi enviada interessa."""
    return {"tempo": tempo, "tipo": "rolagem", "dx": 0, "dy": dy, "x": 1, "y": 2}


@pytest.fixture
def rodar(app, tmp_path, dispositivo):
    """Cria o fluxo "f" com os itens dados, seleciona e aperta o atalho de executar."""

    def rodar(itens, **campos):
        pasta = tmp_path / "fluxos"
        pasta.mkdir(exist_ok=True)
        (pasta / "f.json").write_text(json.dumps({"versao": 2, "repeticao": 1, "blocos": [{"tipo": "gravacao"} | i for i in itens]} | campos), encoding="utf-8")
        app.selecionar_fluxo("f")
        dispositivo.ao_atalho("executar")

    return rodar


# ---- seleção única ----


def test_selecionar_fluxo_tira_a_selecao_da_gravacao_e_vice_versa(app, criar, criar_fluxo):
    criar("g")
    criar_fluxo("f")
    app.selecionar("g")
    app.selecionar_fluxo("f")
    assert app.listar()["selecionada"] is None
    assert app.listar_fluxos()["selecionado"] == "f"
    app.selecionar("g")
    assert app.listar()["selecionada"] == "g"
    assert app.listar_fluxos()["selecionado"] is None


def test_renomear_gravacao_nao_mexe_na_selecao_do_fluxo_de_mesmo_nome(app, criar, criar_fluxo):
    criar("X")
    criar_fluxo("X")
    app.selecionar_fluxo("X")
    assert app.renomear("X", "Y") is None
    assert app.listar_fluxos()["selecionado"] == "X"
    app.selecionar("Y")
    app.selecionar_fluxo("X")
    assert app.excluir("Y") is None
    assert app.listar_fluxos()["selecionado"] == "X"


def test_renomear_e_excluir_fluxo_nao_mexem_na_selecao_da_gravacao_de_mesmo_nome(app, criar, criar_fluxo):
    criar("X")
    criar_fluxo("X")
    app.selecionar("X")
    assert app.salvar_fluxo("Z", [item("a")], original="X") is None
    assert app.listar()["selecionada"] == "X"
    assert app.excluir_fluxo("Z") is None
    assert app.listar()["selecionada"] == "X"


def test_renomear_o_fluxo_selecionado_mantem_a_selecao_e_excluir_limpa(app, criar_fluxo):
    criar_fluxo("velho")
    app.selecionar_fluxo("velho")
    assert app.salvar_fluxo("novo", [item("a")], original="velho") is None
    assert app.listar_fluxos()["selecionado"] == "novo"
    assert app.excluir_fluxo("novo") is None
    assert app.listar_fluxos()["selecionado"] is None


def test_salvar_gravacao_nova_seleciona_ela_e_tira_a_do_fluxo(app, criar_fluxo, dispositivo):
    criar_fluxo("f")
    app.selecionar_fluxo("f")
    dispositivo.atalho_de_gravar()
    dispositivo.tecla(A, True)
    dispositivo.tecla(A, False)
    dispositivo.atalho_de_gravar()
    assert app.salvar("nova") is None
    assert app.listar()["selecionada"] == "nova"
    assert app.listar_fluxos()["selecionado"] is None


# ---- repetição salva no fluxo ----


def test_ajustes_do_fluxo_trazem_nome_e_repeticao_e_os_da_gravacao_trazem_nome(app, criar, criar_fluxo):
    criar("g")
    criar_fluxo("f", repeticao=None)
    app.selecionar("g")
    assert app.ajustes() == {"nome": "g", "velocidade": 1, "ciclos": None}
    app.selecionar_fluxo("f")
    assert app.ajustes() == {"nome": "f", "repeticao": None}


def test_fluxo_sem_gravacoes_nao_tem_popup(app, criar_fluxo):
    criar_fluxo("f", gravacoes=())
    app.selecionar_fluxo("f")
    assert app.ajustes() is None


@pytest.mark.parametrize("repeticao", [1, 5, 99, None])
def test_salvar_repeticao_grava_no_fluxo_selecionado_sem_mexer_no_resto(app, criar_fluxo, tmp_path, repeticao):
    criar_fluxo("f", gravacoes=("a", "b"))
    app.selecionar_fluxo("f")
    assert app.salvar_repeticao(repeticao) is None
    salvo = fila_de_gravacoes(json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8")))
    assert salvo == {"repeticao": repeticao, "gravacoes": [item("a"), item("b")]}
    assert app.ajustes()["repeticao"] == repeticao


@pytest.mark.parametrize("repeticao", [0, 100, -1, 2.5, "3", True, [1]])
def test_repeticao_invalida_e_recusada_e_nao_grava(app, criar_fluxo, tmp_path, repeticao):
    criar_fluxo("f", repeticao=4)
    app.selecionar_fluxo("f")
    assert isinstance(app.salvar_repeticao(repeticao), str)
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["repeticao"] == 4


def test_salvar_repeticao_sem_fluxo_selecionado_devolve_o_motivo(app, criar):
    criar("g")
    app.selecionar("g")
    assert "fluxo" in app.salvar_repeticao(2)


# ---- execução ----


def test_roda_em_ordem_com_a_velocidade_e_os_ciclos_do_fluxo_e_sem_pausa_entre_gravacoes(
    app, criar, rodar, dispositivo, esperar_fim
):
    criar("a", duracao=4, ajustes={"velocidade": 3, "ciclos": None}, etapas=[rola(1, 1)])
    criar("b", duracao=2, ajustes={"velocidade": 1, "ciclos": 7}, etapas=[rola(1, 2)])
    rodar([item("a", 2, 2), item("b", 1, 1)])
    assert esperar_fim() == [["inicio", None], ["fim", {}]]
    # a: ciclos de 2 s (4 s a 2×) com a rolagem em 0,5 s; b começa no fim previsto de a
    assert [e["dy"] for _, e in dispositivo.enviadas] == [1, 1, 2]
    assert [i for i, _ in dispositivo.enviadas] == pytest.approx([INICIO + 0.5, INICIO + 2.5, INICIO + 5])
    assert dispositivo.agora() == INICIO + 6


def test_repete_o_fluxo_inteiro_sem_pausa_extra(app, criar, rodar, dispositivo, esperar_fim):
    criar("a", duracao=4, etapas=[rola(1, 1)])
    criar("b", duracao=2, etapas=[rola(1, 2)])
    rodar([item("a"), item("b")], repeticao=3)
    esperar_fim()
    assert [e["dy"] for _, e in dispositivo.enviadas] == [1, 2] * 3
    assert [i for i, _ in dispositivo.enviadas] == pytest.approx([INICIO + 6 * v + t for v in range(3) for t in (1, 5)])
    assert dispositivo.agora() == INICIO + 18


def test_repeticao_ate_parar_so_termina_pelo_atalho(app, criar, rodar, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 12.2  # logo depois da terceira volta
    criar("a", duracao=4)
    rodar([item("a")], repeticao=None)
    ate(lambda: len(dispositivo.enviadas) == 3 * len(ETAPAS))
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert len(dispositivo.enviadas) == 3 * len(ETAPAS)


def test_atalho_para_o_fluxo_na_hora_e_solta_o_que_ficou_preso(app, criar, rodar, dispositivo, esperar_fim):
    dispositivo.travar_a_partir_de = INICIO + 30
    criar("a", duracao=60, etapas=[{"tempo": 1} | BAIXO, {"tempo": 2} | TECLA_A])
    criar("b")
    rodar([item("a"), item("b")])
    ate(lambda: len(dispositivo.enviadas) == 2)
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert sorted(teclas_e_botoes(dispositivo)[2:], key=str) == [("left", False), (A, False)]
    assert len(dispositivo.enviadas) == 4  # "b" nunca começou


def _sumiu(app, criar, dispositivo):
    return "b"


def _danificada(app, criar, dispositivo):
    criar("b", etapas="lixo")
    return "b"


def _outra_resolucao(app, criar, dispositivo):
    criar("b", resolucao=[800, 600])
    return "b"


@pytest.mark.parametrize("preparar", [_sumiu, _danificada, _outra_resolucao])
def test_gravacao_com_problema_no_fluxo_nao_envia_nada_e_o_aviso_diz_qual(
    app, criar, rodar, dispositivo, notificadas, preparar
):
    criar("a")
    culpada = preparar(app, criar, dispositivo)
    rodar([item("a"), item(culpada)])
    avisos = [n for n in notificadas() if n[0] == "aviso"]
    assert len(avisos) == 1 and f'"{culpada}"' in avisos[0][1]
    assert dispositivo.enviadas == []
    assert app.fechar() is not None  # nada ficou executando


def test_fluxo_sem_gravacoes_nao_executa_e_avisa(app, criar_fluxo, dispositivo, notificadas):
    criar_fluxo("f", gravacoes=())
    app.selecionar_fluxo("f")
    notificadas()
    dispositivo.ao_atalho("executar")
    avisos = [n for n in notificadas() if n[0] == "aviso"]
    assert len(avisos) == 1 and "fluxo" in avisos[0][1]
    assert dispositivo.enviadas == []


def test_fluxo_apagado_depois_de_selecionado_avisa_e_nao_envia(app, criar_fluxo, dispositivo, notificadas, tmp_path):
    criar_fluxo("f")
    app.selecionar_fluxo("f")
    (tmp_path / "fluxos" / "f.json").unlink()
    notificadas()
    dispositivo.ao_atalho("executar")
    assert [n[0] for n in notificadas()] == ["aviso"]
    assert dispositivo.enviadas == []
