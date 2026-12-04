import json

import pytest

A = 65


def salva(tmp_path, nome):
    return json.loads((tmp_path / "gravacoes" / f"{nome}.json").read_text(encoding="utf-8"))


@pytest.fixture
def regravar_a(app, dispositivo):
    """Regrava `nome` com a tecla A, em 3 s, e deixa a substituição esperando a confirmação."""

    def regravar_a(nome="g"):
        assert app.regravar(nome) is None
        dispositivo.passar(1)
        dispositivo.tecla(A, True)
        dispositivo.tecla(A, False)
        dispositivo.passar(2)
        dispositivo.atalho_de_gravar()

    return regravar_a


def test_regravar_comeca_a_gravar_e_o_atalho_termina_pedindo_a_substituicao(app, criar, dispositivo, notificadas, regravar_a):
    criar("g")
    regravar_a()
    assert notificadas() == [["inicio", None], ["fim", {"substituir": "g"}]]


def test_confirmar_troca_etapas_duracao_e_resolucao_e_mantem_os_ajustes(app, criar, dispositivo, regravar_a, tmp_path):
    criar("g", ajustes={"velocidade": 2.5, "ciclos": 7}, resolucao=[800, 600])
    regravar_a()
    assert app.substituir() is None
    dados = salva(tmp_path, "g")
    assert dados["resolucao"] == [1920, 1080]
    assert dados["duracao"] == 3
    assert dados["ajustes"] == {"velocidade": 2.5, "ciclos": 7}
    assert [(e["vk"], e["pressionar"]) for e in dados["etapas"]] == [(A, True), (A, False)]
    assert app.listar()["selecionada"] == "g"
    assert [g["nome"] for g in app.listar()["gravacoes"]] == ["g"]


def test_ate_a_confirmacao_o_arquivo_antigo_fica_intacto(app, criar, regravar_a, tmp_path):
    criar("g")
    antes = (tmp_path / "gravacoes" / "g.json").read_bytes()
    regravar_a()
    assert (tmp_path / "gravacoes" / "g.json").read_bytes() == antes


def test_falha_ao_substituir_mantem_o_antigo_e_a_nova_para_tentar_de_novo(app, criar, regravar_a, monkeypatch, tmp_path):
    criar("g")
    antes = (tmp_path / "gravacoes" / "g.json").read_bytes()
    regravar_a()

    def disco_cheio(dados, arquivo, **_):
        arquivo.write("{")
        raise OSError("disco cheio")

    with monkeypatch.context() as m:
        m.setattr(json, "dump", disco_cheio)
        assert app.substituir()
    assert (tmp_path / "gravacoes" / "g.json").read_bytes() == antes
    assert list((tmp_path / "gravacoes").iterdir()) == [tmp_path / "gravacoes" / "g.json"]
    assert app.substituir() is None
    assert salva(tmp_path, "g")["duracao"] == 3


def test_descartar_deixa_a_antiga_como_estava_e_libera_o_gravar(app, criar, regravar_a, tmp_path):
    criar("g")
    antes = (tmp_path / "gravacoes" / "g.json").read_bytes()
    regravar_a()
    app.descartar()
    assert (tmp_path / "gravacoes" / "g.json").read_bytes() == antes
    assert app.substituir()  # nada pendente
    assert app.fechar() is True


def test_sem_nada_gravado_a_antiga_continua_e_o_app_avisa(app, criar, dispositivo, notificadas, tmp_path):
    criar("g")
    antes = (tmp_path / "gravacoes" / "g.json").read_bytes()
    assert app.regravar("g") is None
    dispositivo.atalho_de_gravar()
    assert notificadas()[-1] == ["fim", {"aviso": "Nada foi gravado."}]
    assert (tmp_path / "gravacoes" / "g.json").read_bytes() == antes
    assert app.substituir()


def test_ajustes_ilegiveis_ou_arquivo_sumido_usam_os_padrao(app, criar, regravar_a, tmp_path):
    criar("g")
    regravar_a()
    (tmp_path / "gravacoes" / "g.json").write_text("{", encoding="utf-8")
    assert app.substituir() is None
    assert salva(tmp_path, "g")["ajustes"] == {"velocidade": 1, "ciclos": None}
    criar("h")
    regravar_a("h")
    (tmp_path / "gravacoes" / "h.json").unlink()
    assert app.substituir() is None
    assert salva(tmp_path, "h")["duracao"] == 3


def test_gravar_depois_de_uma_regravacao_cria_uma_gravacao_nova(app, criar, dispositivo, notificadas, regravar_a):
    criar("g")
    for fim in (app.substituir, app.descartar):
        regravar_a()
        fim()
        notificadas()
        dispositivo.atalho_de_gravar()
        dispositivo.tecla(A, True)
        dispositivo.tecla(A, False)
        dispositivo.atalho_de_gravar()
        assert notificadas()[-1] == ["fim", {"nomear": True}]
        assert app.salvar(f"nova {fim.__name__}") is None


def test_gravar_depois_de_uma_regravacao_sem_nada_gravado_pede_nome(app, criar, dispositivo, notificadas):
    criar("g")
    app.regravar("g")
    dispositivo.atalho_de_gravar()
    notificadas()
    dispositivo.atalho_de_gravar()
    dispositivo.tecla(A, True)
    dispositivo.tecla(A, False)
    dispositivo.atalho_de_gravar()
    assert notificadas()[-1] == ["fim", {"nomear": True}]


def test_nome_que_nao_e_de_gravacao_e_recusado_sem_comecar(app, criar, dispositivo, notificadas):
    criar("g")
    for nome in ("outra", "", "a/b", None, 3):
        assert isinstance(app.regravar(nome), str)
    assert dispositivo.ao_capturar is None
    assert notificadas() == []


def test_recusado_nao_muda_o_destino_de_uma_gravacao_em_curso(app, criar, dispositivo, notificadas):
    criar("g")
    criar("h")
    assert app.regravar("g") is None
    assert isinstance(app.regravar("h"), str)  # já gravando
    dispositivo.tecla(A, True)
    dispositivo.tecla(A, False)
    dispositivo.atalho_de_gravar()
    assert notificadas()[-1] == ["fim", {"substituir": "g"}]


def test_recusado_nao_muda_o_destino_de_uma_pendente(app, criar, notificadas, regravar_a, tmp_path):
    criar("g")
    criar("h")
    regravar_a("g")
    notificadas()
    assert isinstance(app.regravar("h"), str)  # pendente
    assert app.substituir() is None
    assert salva(tmp_path, "g")["duracao"] == 3
    assert salva(tmp_path, "h")["duracao"] == 72.4


def test_nao_regrava_executando(app, criar, dispositivo):
    criar("g")
    app.selecionar("g")
    dispositivo.travar_a_partir_de = 0
    app.executar()
    try:
        assert isinstance(app.regravar("g"), str)
        assert dispositivo.ao_capturar is None
    finally:
        app.executar()


def test_regravacao_pendente_avisa_com_palavras_que_servem_e_segura_o_fechar(app, criar, dispositivo, notificadas, regravar_a):
    criar("g")
    regravar_a()
    notificadas()
    dispositivo.atalho_de_gravar()
    app.executar()
    app.fechar()
    avisos = [d for e, d in notificadas() if e == "aviso"]
    assert len(avisos) == 3
    assert not any("Dê um nome" in a for a in avisos)
    assert app.fechar() is False
