"""O editor de fluxos visto pelo App: abrir, travar o fluxo em edição e salvar a árvore de blocos."""

import json

from conftest import salvar


def bloco(nome="g", velocidade=1, ciclos=1):
    return {"tipo": "gravacao", "nome": nome, "velocidade": velocidade, "ciclos": ciclos}


def guardado(tmp_path, nome):
    return json.loads((tmp_path / "fluxos" / f"{nome}.json").read_text(encoding="utf-8"))


def particao_do_fluxo(app, nome):
    return next(f["particao"] for f in app.listar_fluxos()["fluxos"] if f["nome"] == nome)


# --- abrir e fechar ---


def test_o_mais_abre_o_editor_vazio_e_o_editar_abre_o_fluxo(app, editor, criar_fluxo):
    criar_fluxo("f", gravacoes=("a", "b"))
    assert app.dados_do_editor() is None
    assert app.abrir_editor() is None
    assert editor.pedidos == ["abrir"]
    assert app.dados_do_editor() == {"original": None, "nome": "", "icone": "account_tree", "blocos": [], "variaveis": []}
    app.fechar_editor()
    assert app.abrir_editor("f") is None
    dados = app.dados_do_editor()
    assert (dados["original"], dados["nome"], dados["icone"]) == ("f", "f", "account_tree")
    assert [b["nome"] for b in dados["blocos"]] == ["a", "b"] and dados["blocos"][0]["tipo"] == "gravacao"


def test_so_um_editor_fica_aberto_e_pedir_outro_traz_o_aberto_para_a_frente(app, editor, criar_fluxo):
    criar_fluxo("f")
    criar_fluxo("g")
    app.abrir_editor("f")
    assert app.abrir_editor("g") is None
    assert app.abrir_editor() is None
    assert editor.pedidos == ["abrir", "trazer", "trazer"]
    assert app.dados_do_editor()["original"] == "f"


def test_fluxo_que_nao_existe_ou_esta_danificado_nao_abre_o_editor(app, editor, tmp_path):
    (tmp_path / "fluxos").mkdir()
    (tmp_path / "fluxos" / "ruim.json").write_text("{", encoding="utf-8")
    for nome in ("sumiu", "ruim", "../fora", 5, ""):
        assert isinstance(app.abrir_editor(nome), str)
    assert editor.pedidos == [] and app.dados_do_editor() is None


def test_fechar_o_editor_libera_o_proximo_e_pode_ser_pedido_de_novo(app, editor):
    app.abrir_editor()
    app.fechar_editor()
    app.fechar_editor()
    assert editor.pedidos == ["abrir", "fechar"]
    app.abrir_editor()
    assert editor.pedidos == ["abrir", "fechar", "abrir"]


def test_o_editor_aberto_nao_atrapalha_a_janela_principal(app, editor, criar, criar_fluxo):
    criar("g")
    criar_fluxo("f")
    app.abrir_editor("f")
    app.selecionar("g")
    assert app.listar()["selecionada"] == "g"
    assert [f["nome"] for f in app.listar_fluxos()["fluxos"]] == ["f"]


# --- a trava do fluxo em edição ---


def test_executar_o_fluxo_em_edicao_e_recusado_com_o_motivo(app, criar, criar_fluxo, dispositivo, notificadas):
    criar("g")
    criar_fluxo("f")
    app.selecionar_fluxo("f")
    app.abrir_editor("f")
    app.executar()
    [(evento, motivo)] = notificadas()
    assert evento == "aviso" and "editor" in motivo
    assert dispositivo.enviadas == []


def test_executar_outro_fluxo_ou_uma_gravacao_continua_valendo(app, criar, criar_fluxo, dispositivo, notificadas):
    criar("g")
    criar_fluxo("f")
    criar_fluxo("outro")
    app.abrir_editor("f")
    app.selecionar_fluxo("outro")
    app.executar()
    assert notificadas()[0][0] == "inicio"


def test_executar_volta_a_valer_quando_o_editor_fecha(app, criar, criar_fluxo, notificadas):
    criar("g")
    criar_fluxo("f")
    app.selecionar_fluxo("f")
    app.abrir_editor("f")
    app.fechar_editor()
    app.executar()
    assert notificadas()[0][0] == "inicio"


def test_excluir_o_fluxo_em_edicao_e_recusado_e_o_arquivo_fica(app, criar_fluxo, tmp_path):
    criar_fluxo("f")
    criar_fluxo("g")
    app.abrir_editor("f")
    assert "editor" in app.excluir_fluxo("F")
    assert (tmp_path / "fluxos" / "f.json").exists()
    assert app.excluir_fluxo("g") is None
    app.fechar_editor()
    assert app.excluir_fluxo("f") is None


def test_o_fluxo_novo_ainda_sem_nome_nao_trava_nenhum_outro(app, criar_fluxo):
    criar_fluxo("f")
    app.abrir_editor()
    assert app.excluir_fluxo("f") is None


def test_salvar_um_fluxo_novo_pelo_editor_passa_a_trava_para_o_nome_salvo(app, criar, notificadas):
    criar("g")
    app.abrir_editor()
    assert app.salvar_fluxo("novo", [bloco()]) is None
    assert app.dados_do_editor()["original"] == "novo"
    assert "editor" in app.excluir_fluxo("novo")


def test_renomear_pelo_editor_leva_a_trava_junto(app, criar, criar_fluxo, tmp_path):
    criar("g")
    criar_fluxo("velho")
    app.abrir_editor("velho")
    assert app.salvar_fluxo("novo", [bloco()], "velho") is None
    assert (tmp_path / "fluxos" / "novo.json").exists() and not (tmp_path / "fluxos" / "velho.json").exists()
    assert "editor" in app.excluir_fluxo("novo")
    assert app.dados_do_editor()["nome"] == "novo"


# --- salvar a árvore ---


def test_salvar_grava_a_arvore_com_icone_e_a_lista_se_atualiza(app, criar, tmp_path, notificadas):
    criar("a")
    criar("b")
    app.abrir_editor()
    assert app.salvar_fluxo(" Rotina ", [bloco("a", 2.5, 3), bloco("b", 1, None)], None, "mail") is None
    assert guardado(tmp_path, "Rotina") == {"versao": 2, "repeticao": 1, "blocos": [bloco("a", 2.5, 3), bloco("b", 1, None)]}
    [lido] = app.listar_fluxos()["fluxos"]
    assert (lido["nome"], lido["icone"], lido["particao"]) == ("Rotina", "mail", None)
    assert ["fluxos", None] in notificadas()


def test_fluxo_novo_nasce_sem_particao_e_o_editado_mantem_a_dele(app, criar, criar_fluxo):
    criar("g")
    criar_fluxo("f")
    assert app.criar_particao("fluxo", "Casa") is None
    assert app.mover_item("fluxo", "f", "Casa", 0) is None
    assert app.salvar_fluxo("novo", [bloco()]) is None
    assert particao_do_fluxo(app, "novo") is None
    assert app.salvar_fluxo("f2", [bloco()], "f") is None
    assert particao_do_fluxo(app, "f2") == "Casa"


def test_editar_mantem_a_repeticao_e_o_tempo_do_fluxo(app, criar, criar_fluxo, tmp_path):
    criar("g")
    criar_fluxo("f", repeticao=None, tempo=600)
    assert app.salvar_fluxo("f", [bloco()], "f") is None
    assert (guardado(tmp_path, "f")["repeticao"], guardado(tmp_path, "f")["tempo"]) == (None, 600)


def test_fluxo_sem_blocos_e_recusado(app, tmp_path):
    assert isinstance(app.salvar_fluxo("f", []), str)
    assert not (tmp_path / "fluxos").exists()


def test_bloco_de_gravacao_que_sumiu_e_recusado_com_o_caminho_do_bloco(app, criar, tmp_path):
    criar("a")
    recusa = app.salvar_fluxo("f", [bloco("a"), bloco("sumiu"), bloco("a")])
    assert recusa == {"motivo": "A gravação sumiu não existe mais.", "caminho": [1]}
    assert not (tmp_path / "fluxos").exists()


def test_bloco_com_ajuste_fora_do_limite_aponta_o_bloco(app, criar):
    criar("a")
    recusa = app.salvar_fluxo("f", [bloco("a"), bloco("a", 9)])
    assert recusa["caminho"] == [1] and "velocidade" in recusa["motivo"]


def test_blocos_fora_do_formato_viram_texto_e_nunca_excecao(app, criar):
    criar("a")
    for lixo in (None, "a", [None], [{"tipo": "decisao"}], [bloco("a") | {"extra": 1}], [{"tipo": "gravacao", "nome": "a"}]):
        assert isinstance(app.salvar_fluxo("f", lixo), str)


def test_salvar_com_nome_invalido_ou_repetido_continua_recusado_como_hoje(app, criar, criar_fluxo):
    criar("g")
    criar_fluxo("f")
    assert "nome" in salvar(app, "", [bloco()])
    assert "Já existe" in app.salvar_fluxo("F", [bloco()])


# --- tema ---


def test_trocar_o_tema_avisa_as_janelas(app, notificadas):
    app.salvar_tema("claro", "#3b7ef0")
    assert notificadas() == [["tema", {"modo": "claro", "cor": "#3b7ef0"}]]
    app.salvar_tema("escuro", "cor errada")
    assert notificadas() == []
