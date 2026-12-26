"""Os modos salvos do bloco AI: guardar, usar em outro fluxo, renomear, apagar e o arquivo danificado."""

import json

import pytest

from clicker_bot.modos import DO_APP
from conftest import salvar
from test_ai import VARIAVEIS, bloco_ai
from test_variaveis import fixa, progressiva

COM_TOTAL = [*VARIAVEIS, fixa("total", 0, "double")]
RECIBO = bloco_ai(("loja", "o nome da loja", ["Sol", "Lua"]), ("total", "o valor"), raciocinio=True, abreviacoes=True, prazo=600, na_duvida="mais_votada")


@pytest.fixture
def arquivo(tmp_path):
    return tmp_path / "modos.json"


def nomes(app):
    return [m["nome"] for m in app.modos_salvos()["modos"]]


def test_guarda_a_configuracao_sem_a_variavel_lida_nem_os_ramos(app, arquivo):
    assert app.modos_salvos() == {"modos": [], "aviso": None}
    assert app.salvar_modo(" Recibo ", RECIBO | {"respondeu": [{"tipo": "esperar", "segundos": 1}]}, COM_TOTAL) is None
    [modo] = json.loads(arquivo.read_text(encoding="utf-8"))
    assert modo == {
        "nome": "Recibo", "modo": "livre", "contexto": "O texto é um recibo.", "prazo": 600, "raciocinio": True, "conferir": True, "na_duvida": "mais_votada", "abreviacoes": True,
        "resposta": [{"variavel": "loja", "descricao": "o nome da loja", "valores": ["Sol", "Lua"], "tipo": "string"}, {"variavel": "total", "descricao": "o valor", "tipo": "double"}],
    }  # fmt: skip


@pytest.mark.parametrize("bloco", [
    bloco_ai(modo="escolha", opcoes=4) | {"resposta": [{"variavel": "loja", "recebe": "texto"}, {"variavel": "total", "recebe": "posicao"}]},
    bloco_ai(modo="calculo", abreviacoes=True) | {"resposta": [{"variavel": "loja"}]},
])
def test_o_modo_salvo_mantem_as_regras_do_modo_de_que_partiu(app, bloco):
    assert app.salvar_modo("Meu", bloco, COM_TOTAL) is None
    r = app.usar_modo("meu", COM_TOTAL, "lido")
    assert r["novas"] == [] and bloco | r["campos"] == bloco and r["campos"]["modo"] == bloco["modo"]
    assert salvar(app, "f", [bloco | r["campos"]], variaveis=COM_TOTAL) is None


def test_usar_diz_o_que_falta_aproveita_as_iguais_e_nao_toca_nas_de_outro_tipo(app):
    app.salvar_modo("Recibo", RECIBO, COM_TOTAL)
    r = app.usar_modo("Recibo", [fixa("Loja", "", "string"), fixa("total", 5)], None)
    assert [x["variavel"] for x in r["campos"]["resposta"]] == ["Loja", "total_2"] and r["trocadas"] == {"total_2": "total"}
    assert r["novas"] == [{"nome": "total_2", "tipo": "double", "regra": "fixo", "valor": 0}]
    r = app.usar_modo("Recibo", [progressiva("total")], "loja")  # nem a que o bloco lê, nem a que não é fixa
    assert [v["nome"] for v in r["novas"]] == ["loja_2", "total_2"]
    assert "não existe mais" in app.usar_modo("outro", [], None)


def test_um_nome_ja_salvo_pede_confirmacao_e_os_do_app_sao_recusados(app):
    app.salvar_modo("Recibo", RECIBO, COM_TOTAL)
    outro = bloco_ai(contexto="Outro.")
    assert app.salvar_modo("RECIBO", outro, VARIAVEIS) == {"existe": "Recibo"}
    assert app.usar_modo("Recibo", COM_TOTAL, None)["campos"]["contexto"] == "O texto é um recibo."
    assert app.salvar_modo("RECIBO", outro, VARIAVEIS, True) is None
    assert nomes(app) == ["RECIBO"] and app.usar_modo("recibo", COM_TOTAL, None)["campos"]["contexto"] == "Outro."
    for nome in (*DO_APP, "livre", "", "  ", "a" * 41, None):
        assert "modo" in app.salvar_modo(nome, RECIBO, COM_TOTAL, True)
    assert nomes(app) == ["RECIBO"]


def test_um_bloco_incompleto_nao_vira_modo(app):
    assert "contexto" in app.salvar_modo("a", bloco_ai(contexto=""), VARIAVEIS)
    assert "não existe" in app.salvar_modo("a", bloco_ai(("nada", "")), VARIAVEIS)
    assert "formato" in app.salvar_modo("a", {"tipo": "ai"}, VARIAVEIS)
    assert app.salvar_modo("a", bloco_ai(ler=None), VARIAVEIS) is None  # o modo não guarda a que a AI lê


def test_renomear_e_apagar_nao_mexem_nos_fluxos(app, tmp_path):
    app.salvar_modo("Recibo", RECIBO, COM_TOTAL)
    app.salvar_modo("Chat", bloco_ai(), VARIAVEIS)
    assert nomes(app) == ["Chat", "Recibo"]
    salvar(app, "f", [bloco_ai() | app.usar_modo("Recibo", COM_TOTAL, "lido")["campos"]], variaveis=COM_TOTAL)
    antes = (tmp_path / "fluxos" / "f.json").read_bytes()
    assert "Já existe" in app.renomear_modo("Recibo", "chat") and "modo do app" in app.renomear_modo("Recibo", "LIVRE")
    assert app.renomear_modo("Recibo", "recibo") is None and app.renomear_modo("recibo", "Nota") is None
    assert nomes(app) == ["Chat", "Nota"] and "não existe mais" in app.renomear_modo("recibo", "x")
    assert app.apagar_modo("nota") is None and nomes(app) == ["Chat"]
    assert (tmp_path / "fluxos" / "f.json").read_bytes() == antes


@pytest.mark.parametrize("conteudo, sobram", [("{", []), ("{}", []), ('[1, {"nome": "x"}]', []), (None, ["Recibo"])])
def test_o_arquivo_danificado_fica_a_parte_e_e_avisado_uma_vez(app, arquivo, conteudo, sobram):
    if conteudo is None:  # um modo bom junto de um ruim
        app.salvar_modo("Recibo", RECIBO, COM_TOTAL)
        conteudo = json.dumps([*json.loads(arquivo.read_text(encoding="utf-8")), {"nome": "Ruim", "modo": "outro"}])
    arquivo.write_text(conteudo, encoding="utf-8")
    r = app.modos_salvos()
    assert [m["nome"] for m in r["modos"]] == sobram and "cópia" in r["aviso"]
    assert arquivo.with_name("modos.json.danificado").read_text(encoding="utf-8") == conteudo
    assert app.modos_salvos()["aviso"] is None and nomes(app) == sobram


def test_uma_falha_de_disco_mostra_o_motivo_e_nao_perde_os_modos(app, arquivo, monkeypatch):
    app.salvar_modo("Recibo", RECIBO, COM_TOTAL)
    antes = arquivo.read_bytes()

    def falhar(*_):
        raise OSError("disco cheio")

    with monkeypatch.context() as m:
        m.setattr("clicker_bot.modos.escrever_json", falhar)
        for motivo in (app.salvar_modo("b", RECIBO, COM_TOTAL), app.renomear_modo("Recibo", "c"), app.apagar_modo("Recibo")):
            assert "Não foi possível" in motivo
    assert arquivo.read_bytes() == antes and nomes(app) == ["Recibo"]
    arquivo.unlink()
    arquivo.mkdir()  # não dá para ler
    assert app.modos_salvos()["modos"] == [] and "ler" in app.modos_salvos()["aviso"]
    assert "Não foi possível" in app.salvar_modo("b", RECIBO, COM_TOTAL) and "Não foi possível" in app.usar_modo("Recibo", [], None)
