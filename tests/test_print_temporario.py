"""O print temporário: a ação "Print guardado" no modo temporário e a condição de imagem que compara a área com ele."""

import json

import pytest

from conftest import salvar
from test_clique import ATUAL, MENOR
from test_decisao import aberto, digitado, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)
from test_fluxo_dentro import arquivo, executar, fluxo, motivo_do_erro
from test_lacos import ate_

AREA = [10, 20, 5, 4]
MUDOU = b"mudou"


@pytest.fixture
def rodar(app, dispositivo):
    """Salva o fluxo "f" (na resolução de agora, que as condições de imagem exigem), seleciona e aperta o atalho de executar."""

    def rodar(*blocos):
        assert salvar(app, "f", list(blocos), resolucao=ATUAL) is None
        app.selecionar_fluxo("f")
        dispositivo.ao_atalho("executar")

    return rodar


def decisao(condicao, entao="E", senao="S"):
    """A decisão com `condicao`; `entao` e `senao`: o texto digitado em cada ramo, ou a fila dele."""
    fila = lambda x: [texto(x)] if type(x) is str else x  # noqa: E731
    return {"tipo": "decisao", "juncao": "e", "condicoes": [condicao], "entao": fila(entao), "senao": fila(senao)}


def print_(nome="a"):
    return {"tipo": "print", "temporario": nome}


def comparar(nome="a", semelhanca=95, negar=False, area=AREA):
    return {"tipo": "imagem", "x": area[0], "y": area[1], "largura": area[2], "altura": area[3], "temporario": nome, "semelhanca": semelhanca, "negar": negar}


@pytest.fixture
def muda_depois_do_print(dispositivo):
    """A tela muda assim que um print é tirado (o print guarda a de antes)."""
    tirar = dispositivo.guardar_print

    def guardar(arquivo_):
        area = tirar(arquivo_)
        dispositivo.recortes[tuple(AREA)] = MUDOU
        return area

    dispositivo.guardar_print = guardar


def prints_do_usuario(tmp_path):
    return tmp_path.with_name(tmp_path.name + "-documentos")


# ---- o formato ----


def test_salva_a_acao_temporaria_como_veio(app, tmp_path):
    assert salvar(app, "f", [print_("antes")]) is None
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["blocos"] == [print_("antes")]


@pytest.mark.parametrize("bloco", [print_(""), print_("   "), print_("x" * 41), print_(3), print_("a") | {"nome": "b"}, {"tipo": "print", "temporario": None}])
def test_salvar_recusa_o_print_temporario_sem_nome_valido(app, bloco):
    assert salvar(app, "f", [bloco])["caminho"] == [0]


def test_o_nome_de_40_caracteres_vale_e_o_print_guardado_continua_igual(app):
    assert salvar(app, "f", [print_("x" * 40), {"tipo": "print"}, {"tipo": "print", "nome": "foto"}]) is None


# ---- a execução da ação ----


def test_o_print_temporario_fotografa_sem_deixar_nada_nos_prints_nem_no_historico(rodar, app, dispositivo, tmp_path, esperar_fim):
    rodar(print_())
    esperar_fim()
    [foto] = dispositivo.prints
    assert not foto.exists() and not prints_do_usuario(tmp_path).exists()
    assert not any("print" in str(l).lower() for l in app.linhas_da_execucao(app.historico()[0]["id"]))


def test_o_nome_do_print_temporario_nao_interpreta_variaveis(rodar, dispositivo, esperar_fim):
    rodar(print_("{hoje}"), decisao(comparar("{hoje}")))
    assert esperar_fim() and dispositivo.prints


def test_tirar_de_novo_com_o_mesmo_nome_troca_o_anterior(rodar, app, dispositivo, esperar_fim, muda_depois_do_print):
    dispositivo.recortes[tuple(AREA)] = b"tela"
    rodar(print_(), print_(), decisao(comparar(), "igual", "diferente"))  # o segundo print guarda a tela já mudada
    esperar_fim()
    assert digitado(dispositivo) == "igual"


# ---- a condição ----


def decidir(rodar, dispositivo, esperar_fim, condicao):
    rodar(print_(), decisao(condicao, "E", "S"))
    esperar_fim()
    return digitado(dispositivo)


def test_a_area_igual_a_do_print_e_verdadeira(rodar, dispositivo, esperar_fim):
    assert decidir(rodar, dispositivo, esperar_fim, comparar()) == "E"


def test_a_tela_que_mudou_e_falsa_e_o_nao_inverte(rodar, dispositivo, esperar_fim, muda_depois_do_print):
    assert decidir(rodar, dispositivo, esperar_fim, comparar()) == "S"


def test_o_nao_diz_que_a_tela_mudou(rodar, dispositivo, esperar_fim, muda_depois_do_print):
    assert decidir(rodar, dispositivo, esperar_fim, comparar(negar=True)) == "E"


def test_a_semelhanca_minima_vale(rodar, dispositivo, esperar_fim, muda_depois_do_print):
    dispositivo.recortes[tuple(AREA)] = b"tela"
    # a tela de agora tem 3 de 5 bytes iguais ao print ("tela" x "telas"): 60%
    tirar = dispositivo.guardar_print
    dispositivo.guardar_print = lambda a: (area := tirar(a), dispositivo.recortes.__setitem__(tuple(AREA), b"tel!!"), area)[2]
    assert decidir(rodar, dispositivo, esperar_fim, comparar(semelhanca=60)) == "E"


def test_no_repetir_ate_a_condicao_com_print_temporario_encerra_a_volta(rodar, dispositivo, esperar_fim, muda_depois_do_print):
    rodar(print_(), ate_(texto("x"), condicoes=[comparar(negar=True)], limite={"voltas": 3}))
    esperar_fim()
    assert digitado(dispositivo) == ""


def test_antes_do_print_a_execucao_para_com_o_motivo(rodar, app, dispositivo, esperar_fim):
    rodar(decisao(comparar("depois"), "E", "S"), print_("depois"))
    esperar_fim()
    assert motivo_do_erro(app) == "O print temporário depois ainda não foi tirado." and digitado(dispositivo) == ""


def test_o_print_dura_entre_as_repeticoes_da_execucao(app, dispositivo, esperar_fim):
    tirar = dispositivo.guardar_print

    def guardar(arquivo_):
        area = tirar(arquivo_)
        dispositivo.abertos = ["notepad.exe"]  # da segunda repetição em diante
        return area

    dispositivo.guardar_print = guardar
    assert salvar(app, "f", [{"tipo": "decisao", "juncao": "e", "condicoes": [aberto()], "entao": [decisao(comparar(), "E", "S")], "senao": [print_()]}], resolucao=ATUAL) is None
    app.selecionar_fluxo("f")
    assert app.salvar_repeticao(2) is None
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert digitado(dispositivo) == "E"


def test_a_condicao_respeita_a_resolucao_do_fluxo(app, dispositivo, esperar_fim):
    dispositivo.aceitos = [ATUAL, MENOR]
    assert salvar(app, "f", [print_(), decisao(comparar(), "E", "S")], resolucao=MENOR) is None
    app.selecionar_fluxo("f")
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert [t[0] for t in dispositivo.trocas] == [MENOR, "restaurar"] and digitado(dispositivo) == "E"


def test_o_print_e_tirado_na_resolucao_da_condicao(app, dispositivo, esperar_fim):
    dispositivo.aceitos = [ATUAL, MENOR]
    tirar, tamanhos = dispositivo.guardar_print, []
    dispositivo.guardar_print = lambda a: (tamanhos.append(list(dispositivo.tela)), tirar(a))[1]
    assert salvar(app, "f", [print_(), decisao(comparar(), "E", "S")], resolucao=MENOR) is None
    app.selecionar_fluxo("f")
    dispositivo.ao_atalho("executar")
    esperar_fim()
    assert tamanhos == [MENOR]


def test_a_condicao_recorta_com_a_area_que_o_print_devolveu(rodar, dispositivo, esperar_fim):
    tirar, comparar_com = dispositivo.guardar_print, dispositivo.semelhanca_do_print
    dispositivo.guardar_print = lambda a: (tirar(a), [-10, -5, 30, 20])[1]
    recebidas = []
    dispositivo.semelhanca_do_print = lambda *a: (recebidas.append(a[3:]), comparar_com(*a[:3]))[1]
    rodar(print_(), decisao(comparar(), "E", "S"))
    esperar_fim()
    assert recebidas == [([-10, -5, 30, 20],)]


# ---- os fluxos de dentro ----


def test_o_de_dentro_nao_ve_o_print_do_de_fora(app, dispositivo, esperar_fim):
    assert salvar(app, "B", [decisao(comparar(), "E", "S"), print_()], resolucao=ATUAL) is None
    assert salvar(app, "A", [print_(), fluxo("B")]) is None
    executar(app, dispositivo)
    esperar_fim()
    assert motivo_do_erro(app) == 'No fluxo "B": O print temporário a ainda não foi tirado.'


def test_o_de_fora_nao_ve_o_print_do_de_dentro(app, dispositivo, esperar_fim):
    assert salvar(app, "B", [print_()]) is None
    assert salvar(app, "A", [fluxo("B"), decisao(comparar(), "E", "S"), print_()], resolucao=ATUAL) is None
    executar(app, dispositivo)
    esperar_fim()
    assert motivo_do_erro(app) == "O print temporário a ainda não foi tirado."


def test_o_de_dentro_usa_os_proprios_prints(app, dispositivo, esperar_fim):
    assert salvar(app, "B", [print_(), decisao(comparar(), "E", "S")], resolucao=ATUAL) is None
    assert salvar(app, "A", [print_(), fluxo("B")]) is None
    executar(app, dispositivo)
    esperar_fim()
    assert digitado(dispositivo) == "E"


# ---- apagar ----


def test_o_arquivo_some_no_fim_mesmo_com_erro(rodar, app, dispositivo, esperar_fim, tmp_path):
    rodar(print_(), decisao(comparar("outro"), "E", "S"), print_("outro"))
    esperar_fim()
    assert motivo_do_erro(app)
    assert not dispositivo.prints[0].exists()


def test_os_restos_de_uma_execucao_interrompida_somem_na_abertura(app, dispositivo, notificacoes, tmp_path):
    from clicker_bot.app import App

    resto = tmp_path / "prints_temporarios" / "velho.png"
    resto.parent.mkdir()
    resto.write_bytes(b"png")
    App(dispositivo, tmp_path, lambda evento, dados=None: None)
    assert not resto.exists()


# ---- salvar a condição ----


def test_salva_a_condicao_com_o_print_tirado_no_mesmo_fluxo(app, tmp_path):
    assert salvar(app, "f", [print_(), decisao(comparar())], resolucao=ATUAL) is None
    salvo = json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))
    assert salvo["blocos"][1]["condicoes"] == [comparar()] and not (tmp_path / "fluxos" / "f").exists()  # sem imagem de referência na pasta do fluxo


def test_salvar_recusa_o_print_que_nenhuma_acao_do_fluxo_tira_com_o_motivo(app, tmp_path):
    recusa = salvar(app, "f", [print_("a"), decisao(comparar("b"))], resolucao=ATUAL)
    assert recusa["caminho"] == [1] and recusa["motivo"].startswith('Nenhuma ação "Print temporário"') and "b" in recusa["motivo"] and not (tmp_path / "fluxos" / "f.json").exists()


def test_o_print_tirado_so_no_fluxo_de_dentro_nao_vale(app):
    assert salvar(app, "B", [print_()]) is None
    assert salvar(app, "A", [fluxo("B"), decisao(comparar())], resolucao=ATUAL)["caminho"] == [1]


def test_a_acao_dentro_de_um_laco_vale(app):
    assert salvar(app, "f", [{"tipo": "repetir", "vezes": 2, "blocos": [print_()]}, ate_(texto("x"), condicoes=[comparar()], limite={"voltas": 2})], resolucao=ATUAL) is None


@pytest.mark.parametrize("mudanca", [{"referencia": "0123456789abcdef.png"}, {"modo": "existe"}, {"semelhanca": 0}, {"temporario": ""}, {"temporario": "x" * 41}, {"largura": 0}])
def test_salvar_recusa_a_condicao_temporaria_fora_do_formato(app, mudanca):
    assert salvar(app, "f", [print_(), decisao(comparar() | mudanca)], resolucao=ATUAL)["caminho"] == [1]


def test_testar_agora_avisa_que_o_print_so_existe_durante_a_execucao(app, dispositivo):
    resposta = app.testar_condicao(comparar())
    assert resposta.keys() == {"motivo"} and "execução" in resposta["motivo"] and not dispositivo.enviadas
