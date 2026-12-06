import json
import zipfile

import pytest

import clicker_bot.app as modulo_app
from conftest import ETAPAS


def gravacao(duracao=72.4):
    return {"resolucao": [1920, 1080], "duracao": duracao, "ajustes": {"velocidade": 1, "ciclos": None}, "etapas": ETAPAS}


def fluxo(*nomes):
    return {"repeticao": 1, "gravacoes": [{"nome": n, "velocidade": 1, "ciclos": 1} for n in nomes]}


@pytest.fixture
def pacote(tmp_path, escolha):
    """Monta o .clicker à mão (como veio de outro PC) e faz a janela de abrir escolhê-lo."""
    caminho = tmp_path / "saida" / "vindo.clicker"
    caminho.parent.mkdir()
    escolha.caminho = str(caminho)

    def pacote(nome="Da mãe", gravacoes=None, fluxos=None, manifesto=..., extras=None):
        if manifesto is ...:
            manifesto = {"versao": 1, "nome": nome}
        with zipfile.ZipFile(caminho, "w") as z:
            if manifesto is not None:
                z.writestr("exportacao.json", manifesto if isinstance(manifesto, str) else json.dumps(manifesto))
            for n, d in (gravacoes or {}).items():
                z.writestr(f"gravacoes/{n}.json", d if isinstance(d, str) else json.dumps(d))
            for n, d in (fluxos or {}).items():
                z.writestr(f"fluxos/{n}.json", d if isinstance(d, str) else json.dumps(d))
            for n, d in (extras or {}).items():
                z.writestr(n, d)
        return caminho

    return pacote


def particao_de(app, aba, nome):
    itens = app.listar()["gravacoes"] if aba == "gravacao" else app.listar_fluxos()["fluxos"]
    return next(i["particao"] for i in itens if i["nome"] == nome)


def estado(tmp_path, app):
    """Tudo que a importação pode mexer: arquivos, organização e o que a página lista."""
    arquivos = {str(a.relative_to(tmp_path)): a.read_bytes() for a in tmp_path.rglob("*.json") if "saida" not in a.parts}
    return arquivos, app.listar(), app.listar_fluxos()


def test_gravacoes_e_fluxos_entram_numa_particao_com_o_nome_da_exportacao(app, pacote):
    pacote(gravacoes={"A": gravacao(), "B": gravacao()}, fluxos={"F": fluxo("A", "B")})
    assert app.importar() == {"importado": {"particao": "Da mãe", "gravacoes": 2, "fluxos": 1}}
    assert app.listar()["particoes"] == ["Da mãe"] and app.listar_fluxos()["particoes"] == ["Da mãe"]
    assert particao_de(app, "gravacao", "A") == particao_de(app, "gravacao", "B") == particao_de(app, "fluxo", "F") == "Da mãe"
    assert [g["nome"] for g in app.listar_fluxos()["fluxos"][0]["gravacoes"]] == ["A", "B"]


def test_so_cria_a_particao_do_tipo_que_veio(app, pacote):
    pacote(gravacoes={"A": gravacao()})
    app.importar()
    assert app.listar_fluxos()["particoes"] == []


def test_particao_que_ja_existe_recebe_os_itens(app, pacote, criar):
    criar("Velha")
    app.renomear("Velha", "Velha", None, "da mãe")
    pacote(gravacoes={"A": gravacao()})
    app.importar()
    assert app.listar()["particoes"] == ["da mãe"]
    assert particao_de(app, "gravacao", "A") == "da mãe" and particao_de(app, "gravacao", "Velha") == "da mãe"


def test_nome_de_exportacao_comprido_demais_vira_o_nome_da_particao_cortado(app, pacote):
    pacote(nome="x" * 60, gravacoes={"A": gravacao()})
    assert app.importar()["importado"]["particao"] == "x" * modulo_app.MAX_PARTICAO
    assert app.listar()["particoes"] == ["x" * modulo_app.MAX_PARTICAO]


def test_o_fluxo_importado_usa_a_gravacao_que_veio_ou_uma_que_ja_existe(app, pacote, criar):
    criar("Daqui")
    pacote(gravacoes={"A": gravacao()}, fluxos={"F": fluxo("A", "Daqui")})
    assert "importado" in app.importar()
    assert app.selecionar_fluxo("F") is None


def test_cancelar_a_janela_de_abrir_nao_faz_nada(app, escolha):
    escolha.caminho = None
    assert app.importar() == {}
    assert escolha.pedidos[0][0] == "abrir"


def test_exportar_e_importar_de_volta_em_outro_app(app, criar, criar_fluxo, escolha, tmp_path, notificacoes):
    criar("A")
    criar_fluxo("F", ["A"])
    pasta = tmp_path / "saida"
    pasta.mkdir()
    escolha.caminho = str(pasta / "levar.clicker")
    assert app.exportar("Levar", [], ["F"]) == {"salvo": "levar.clicker"}
    outro = tmp_path / "outro"
    outro.mkdir()
    novo = modulo_app.App(app._dispositivo, outro, lambda *_: None, arquivo=escolha)
    assert novo.importar()["importado"] == {"particao": "Levar", "gravacoes": 1, "fluxos": 1}
    assert [g["nome"] for g in novo.listar()["gravacoes"]] == ["A"]


# nomes que já existem

@pytest.fixture
def com_conflito(app, pacote, criar, criar_fluxo, tmp_path):
    criar("A")
    criar("Velha", duracao=5.0)
    criar_fluxo("F", ["A"])
    criar_fluxo("Outro", ["A", "Velha"])
    app.renomear("A", "A", None, "Casa")
    app.salvar_agendamento({"hora": "07:30", "dias": [0], "data": None, "tipo": "gravacao", "nome": "A", "repeticoes": 1, "antecedencia": 5})
    app.salvar_agendamento({"hora": "08:30", "dias": [0], "data": None, "tipo": "fluxo", "nome": "F", "repeticoes": 1, "antecedencia": 5})
    ponto = tmp_path / "pontos_de_parada"
    ponto.mkdir()
    (ponto / "F.json").write_text('{"gravacao": 0, "repeticao": 0}')
    (ponto / "Outro.json").write_text('{"gravacao": 0, "repeticao": 0}')
    pacote(gravacoes={"A": gravacao(9.0), "Nova": gravacao()}, fluxos={"F": fluxo("A", "Nova")})


def test_conflitos_geram_um_aviso_so_com_todos_e_nada_muda_antes(app, com_conflito, tmp_path):
    antes = estado(tmp_path, app)
    resposta = app.importar()
    assert resposta == {"conflitos": [{"tipo": "gravacao", "nome": "A"}, {"tipo": "fluxo", "nome": "F"}]}
    assert estado(tmp_path, app) == antes


def test_cancelar_o_aviso_nao_importa_nada(app, com_conflito, tmp_path):
    antes = estado(tmp_path, app)
    app.importar()
    app.cancelar_importacao()
    assert estado(tmp_path, app) == antes
    assert "erro" in app.confirmar_importacao()
    assert estado(tmp_path, app) == antes


def test_sim_substitui_move_para_a_particao_e_mantem_as_referencias(app, com_conflito, tmp_path):
    app.importar()
    assert app.confirmar_importacao() == {"importado": {"particao": "Da mãe", "gravacoes": 2, "fluxos": 1}}
    assert json.loads((tmp_path / "gravacoes" / "A.json").read_text())["duracao"] == 9.0
    fluxos = {f["nome"]: [g["nome"] for g in f["gravacoes"]] for f in app.listar_fluxos()["fluxos"]}
    assert fluxos == {"F": ["A", "Nova"], "Outro": ["A", "Velha"]}
    assert particao_de(app, "gravacao", "A") == particao_de(app, "gravacao", "Nova") == particao_de(app, "fluxo", "F") == "Da mãe"
    # o fluxo que já existia e usava A segue funcionando, e os agendamentos seguem apontando para os mesmos nomes
    assert app.selecionar_fluxo("Outro") is None
    assert {(a["tipo"], a["nome"]) for a in app.agendamentos()} == {("gravacao", "A"), ("fluxo", "F")}
    assert (tmp_path / "gravacoes" / "Velha.json").exists()


def test_o_item_substituido_perde_o_ponto_de_parada_e_os_outros_ficam(app, com_conflito, tmp_path):
    app.importar()
    app.confirmar_importacao()
    assert not (tmp_path / "pontos_de_parada" / "F.json").exists()
    assert (tmp_path / "pontos_de_parada" / "Outro.json").exists()


def test_o_historico_do_antigo_fica(app, com_conflito, tmp_path):
    marca = tmp_path / "historico"
    marca.mkdir()
    (marca / "x.json").write_text("{}")
    app.importar()
    app.confirmar_importacao()
    assert (marca / "x.json").read_text() == "{}"


def test_o_conflito_e_por_nome_sem_diferenciar_maiusculas(app, pacote, criar):
    criar("abrir")
    pacote(gravacoes={"Abrir": gravacao()})
    assert app.importar() == {"conflitos": [{"tipo": "gravacao", "nome": "Abrir"}]}


def test_gravacao_e_fluxo_com_o_mesmo_nome_nao_conflitam(app, pacote, criar):
    criar("Mesmo")
    pacote(fluxos={"Mesmo": fluxo("Mesmo")})
    assert "importado" in app.importar()


# arquivos que não servem

DANIFICADOS = {
    "sem manifesto": lambda p: p(manifesto=None, gravacoes={"A": gravacao()}),
    "manifesto que não é json": lambda p: p(manifesto="{", gravacoes={"A": gravacao()}),
    "manifesto sem nome": lambda p: p(manifesto={"versao": 1}, gravacoes={"A": gravacao()}),
    "nome de exportação inválido": lambda p: p(nome="a/b", gravacoes={"A": gravacao()}),
    "versão desconhecida": lambda p: p(manifesto={"versao": 2, "nome": "X"}, gravacoes={"A": gravacao()}),
    "gravação com json inválido": lambda p: p(gravacoes={"A": gravacao(), "B": "{"}),
    "gravação fora do formato": lambda p: p(gravacoes={"A": gravacao(), "B": {"resolucao": "x"}}),
    "fluxo fora do formato": lambda p: p(gravacoes={"A": gravacao()}, fluxos={"F": {"repeticao": 0, "gravacoes": []}}),
    "fluxo com gravação que não existe": lambda p: p(gravacoes={"A": gravacao()}, fluxos={"F": fluxo("A", "Fantasma")}),
    "nome inválido dentro do zip": lambda p: p(gravacoes={"A": gravacao()}, extras={"gravacoes/CON.json": json.dumps(gravacao())}),
    "caminho estranho": lambda p: p(gravacoes={"A": gravacao()}, extras={"gravacoes/../../fora.json": json.dumps(gravacao())}),
    "caminho absoluto": lambda p: p(gravacoes={"A": gravacao()}, extras={"/fora.json": "{}"}),
    "arquivo desconhecido": lambda p: p(gravacoes={"A": gravacao()}, extras={"extra.txt": "x"}),
    "nome repetido sem diferenciar maiúsculas": lambda p: p(gravacoes={"A": gravacao(), "a": gravacao()}),
}


@pytest.mark.parametrize("quebra", DANIFICADOS.values(), ids=DANIFICADOS)
def test_arquivo_danificado_e_recusado_sem_importar_nada(app, pacote, criar, tmp_path, quebra):
    criar("Antiga")
    app.renomear("Antiga", "Antiga", None, "Casa")
    antes = estado(tmp_path, app)
    quebra(pacote)
    assert "erro" in app.importar()
    assert estado(tmp_path, app) == antes
    assert not (tmp_path / "fluxos").exists()


def test_arquivo_que_nao_e_zip_e_recusado(app, escolha, tmp_path):
    texto = tmp_path / "texto.clicker"
    texto.write_text("isto não é um zip")
    escolha.caminho = str(texto)
    assert "erro" in app.importar()
    escolha.caminho = str(tmp_path / "nao_existe.clicker")
    assert "erro" in app.importar()


def test_falha_no_meio_desfaz_tudo(app, com_conflito, tmp_path, monkeypatch):
    antes = estado(tmp_path, app)
    real, chamadas = modulo_app.escrever_json, []

    def falha_na_terceira(arquivo, dados, novo=False):
        chamadas.append(arquivo)
        if len(chamadas) == 3:
            raise OSError("disco cheio")
        return real(arquivo, dados, novo)

    monkeypatch.setattr(modulo_app, "escrever_json", falha_na_terceira)
    app.importar()
    assert "erro" in app.confirmar_importacao()
    monkeypatch.undo()
    assert len(chamadas) == 3
    assert estado(tmp_path, app) == antes
    assert not (tmp_path / "gravacoes" / "Nova.json").exists()


def test_sim_num_conflito_so_de_maiusculas_apaga_o_antigo_e_troca_as_referencias(app, pacote, criar, criar_fluxo, tmp_path):
    criar("abrir")
    criar_fluxo("rotina", ["abrir"])
    app.salvar_agendamento({"hora": "07:30", "dias": [0], "data": None, "tipo": "gravacao", "nome": "abrir", "repeticoes": 1, "antecedencia": 5})
    app.salvar_agendamento({"hora": "08:30", "dias": [0], "data": None, "tipo": "fluxo", "nome": "rotina", "repeticoes": 1, "antecedencia": 5})
    ponto = tmp_path / "pontos_de_parada"
    ponto.mkdir()
    (ponto / "rotina.json").write_text('{"gravacao": 0, "repeticao": 0}')
    pacote(gravacoes={"Abrir": gravacao()}, fluxos={"Rotina": fluxo("Abrir")})
    assert len(app.importar()["conflitos"]) == 2
    app.confirmar_importacao()
    assert [g["nome"] for g in app.listar()["gravacoes"]] == ["Abrir"]
    assert [(f["nome"], f["particao"]) for f in app.listar_fluxos()["fluxos"]] == [("Rotina", "Da mãe")]
    assert app.listar()["gravacoes"][0]["particao"] == "Da mãe"
    assert [a.name for a in (tmp_path / "gravacoes").iterdir()] == ["Abrir.json"]
    assert [a.name for a in (tmp_path / "fluxos").iterdir()] == ["Rotina.json"]
    assert not (ponto / "rotina.json").exists()
    assert {(a["tipo"], a["nome"]) for a in app.agendamentos()} == {("gravacao", "Abrir"), ("fluxo", "Rotina")}


def test_falha_apos_apagar_o_antigo_de_outra_caixa_devolve_o_antigo(app, pacote, criar, tmp_path, monkeypatch):
    criar("abrir")
    pacote(gravacoes={"Abrir": gravacao(9.0), "Nova": gravacao()})
    antes = estado(tmp_path, app)
    real, chamadas = modulo_app.escrever_json, []

    def falha_na_segunda(arquivo, dados, novo=False):
        chamadas.append(arquivo)
        if len(chamadas) == 2:
            raise OSError("disco cheio")
        return real(arquivo, dados, novo)

    app.importar()
    monkeypatch.setattr(modulo_app, "escrever_json", falha_na_segunda)
    assert "erro" in app.confirmar_importacao()
    monkeypatch.undo()
    assert estado(tmp_path, app) == antes
    assert [a.name for a in (tmp_path / "gravacoes").iterdir()] == ["abrir.json"]
