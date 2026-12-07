"""A condição de imagem: o print de referência da área marcada, a semelhança, as imagens junto do fluxo (salvar, renomear, excluir, descartar), a exportação e a importação."""

import json
import zipfile

import pytest

from conftest import salvar
from test_clique import ATUAL
from test_decisao import digitado, linhas, texto
from test_executar import esperar_fim  # noqa: F401 (fixture)

AREA = [10, 20, 5, 4]
TELA = bytes(range(100))  # um byte faz as vezes de um pixel


def imagem(referencia, semelhanca=95, negar=False, area=AREA, **modo):
    return {"tipo": "imagem", "x": area[0], "y": area[1], "largura": area[2], "altura": area[3], "referencia": referencia, "semelhanca": semelhanca, "negar": negar} | modo


def decisao(condicao, entao="E", senao="S"):
    return {"tipo": "decisao", "juncao": "e", "condicoes": [condicao], "entao": [texto(entao)], "senao": [texto(senao)]}


@pytest.fixture
def tirar(app, dispositivo):
    """O que o editor faz ao marcar uma área para a imagem: devolve o nome da referência, tirada da tela `tela` (editor aberto)."""

    def tirar(tela=TELA, area=AREA):
        dispositivo.recortes[tuple(area)] = tela
        if not app.editor_aberto():
            assert app.abrir_editor() is None
        assert app.iniciar_marcacao(None, referencia=True) is None
        assert app.marcado({"area": area}) is None
        marcado = app.marcacao()
        assert marcado["area"] == area
        return marcado["referencia"]

    return tirar


def pasta_do(tmp_path, nome="f"):
    return tmp_path / "fluxos" / nome


def imagens_de(tmp_path, nome="f"):
    pasta = pasta_do(tmp_path, nome)
    return sorted(a.name for a in pasta.iterdir()) if pasta.is_dir() else []


def com_diferencas(n):
    """A tela de agora com `n` bytes (pixels) diferentes da referência."""
    return bytes((b + 1) % 256 if i < n else b for i, b in enumerate(TELA))


# ---- tirar o print de referência ----


def test_marcar_a_area_tira_o_print_dela_e_a_miniatura_o_mostra(app, tirar):
    nome = tirar()
    assert app.imagem_da_referencia(nome).startswith("data:image/png;base64,")
    assert app.imagem_da_referencia("0123456789abcdef.png") is None
    assert app.imagem_da_referencia("../config.json") is None


def test_o_print_e_tirado_depois_de_a_janela_de_marcar_sumir(app, dispositivo, marcador, tirar):
    antes = dispositivo.relogio
    tirar()
    assert marcador.pedidos == ["abrir", "fechar"] and dispositivo.relogio > antes


def test_marcar_para_imagem_so_aceita_area(app, tirar):
    app.abrir_editor()
    app.iniciar_marcacao(None, referencia=True)
    assert app.imagem_para_marcar()["referencia"] is True
    assert app.marcado({"ponto": [1, 2]})
    assert app.marcacao() is None and app.imagem_para_marcar()


def test_a_falha_ao_recortar_cancela_a_marcacao_com_o_motivo(app, dispositivo, editor):
    dispositivo.falhar_no_recorte = True
    app.abrir_editor()
    app.iniciar_marcacao(None, referencia=True)
    app.marcado({"area": AREA})
    assert app.marcacao()["cancelada"] and editor.pedidos[-1] == "mostrar"


# ---- a semelhança ----


@pytest.mark.parametrize("diferentes,esperado", [(0, True), (5, True), (6, False)])
def test_verdadeira_com_pelo_menos_95_por_cento_dos_pixels_iguais(app, dispositivo, tirar, diferentes, esperado):
    nome = tirar()
    dispositivo.recortes[tuple(AREA)] = com_diferencas(diferentes)
    assert app.testar_condicao(imagem(nome)) == {"resultado": esperado}


def test_a_semelhanca_minima_e_a_que_o_usuario_escolheu(app, dispositivo, tirar):
    nome = tirar()
    dispositivo.recortes[tuple(AREA)] = com_diferencas(30)
    assert app.testar_condicao(imagem(nome, 70)) == {"resultado": True}
    assert app.testar_condicao(imagem(nome, 71)) == {"resultado": False}


def test_a_negacao_inverte_o_resultado(app, tirar):
    assert app.testar_condicao(imagem(tirar(), negar=True)) == {"resultado": False}


def test_testar_agora_espera_o_editor_sumir_e_o_mostra_de_novo(app, dispositivo, editor, tirar):
    nome = tirar()
    antes, pedidos = dispositivo.relogio, len(editor.pedidos)
    assert app.testar_condicao(imagem(nome))
    assert dispositivo.relogio > antes and editor.pedidos[pedidos:] == ["esconder", "mostrar"]


def test_testar_agora_diz_o_motivo_se_a_referencia_sumiu(app):
    app.abrir_editor()
    assert "motivo" in app.testar_condicao(imagem("0123456789abcdef.png"))


# ---- existe na área ----


@pytest.mark.parametrize("achado,esperado", [((12, 21, 1.0), True), ((12, 21, 0.95), True), ((12, 21, 0.94), False), (None, False)])
def test_existe_na_area_e_verdadeira_com_a_referencia_em_qualquer_lugar_dela(app, dispositivo, tirar, achado, esperado):
    nome = tirar()
    dispositivo.recortes[tuple(AREA)] = bytes(reversed(TELA))  # a área não é igual à referência
    dispositivo.achados[tuple(AREA)] = achado
    assert app.testar_condicao(imagem(nome, modo="existe")) == {"resultado": esperado}
    assert app.testar_condicao(imagem(nome, modo="existe", negar=True)) == {"resultado": not esperado}


def test_o_modo_igual_e_o_de_sem_modo_comparam_a_area_inteira(app, dispositivo, tirar):
    nome = tirar()
    dispositivo.achados[tuple(AREA)] = None  # a busca não acharia: o modo igual não a usa
    assert app.testar_condicao(imagem(nome, modo="igual")) == {"resultado": True}
    assert app.testar_condicao(imagem(nome)) == {"resultado": True}


def test_salva_o_modo_e_recusa_um_modo_que_nao_existe(app, tmp_path, tirar):
    nome = tirar()
    assert salvar(app, "f", [decisao(imagem(nome, modo="existe"))], resolucao=ATUAL) is None
    assert json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))["blocos"][0]["condicoes"][0]["modo"] == "existe"
    assert salvar(app, "f", [decisao(imagem(nome, modo="perto"))], original="f", resolucao=ATUAL) is not None


# ---- salvar ----


def test_salva_a_condicao_e_leva_a_referencia_para_a_pasta_do_fluxo(app, tmp_path, tirar):
    nome = tirar()
    assert salvar(app, "f", [decisao(imagem(nome))], resolucao=ATUAL) is None
    salvo = json.loads((tmp_path / "fluxos" / "f.json").read_text(encoding="utf-8"))
    assert salvo["blocos"][0]["condicoes"] == [imagem(nome)] and salvo["resolucao"] == ATUAL
    assert imagens_de(tmp_path) == [nome] and (pasta_do(tmp_path) / nome).read_bytes() == TELA
    assert app.imagem_da_referencia(nome)  # a miniatura continua depois de salvar


@pytest.mark.parametrize(
    "mudanca",
    [{"referencia": None}, {"referencia": "../config.json"}, {"x": None}, {"largura": 0}, {"semelhanca": 0}, {"semelhanca": 101}, {"semelhanca": 95.5}, {"onde": "ponto"}],
)
def test_salvar_recusa_a_condicao_sem_area_ou_sem_referencia_ou_fora_do_formato(app, tmp_path, tirar, mudanca):
    condicao = imagem(tirar()) | mudanca
    recusa = salvar(app, "f", [decisao(condicao)], resolucao=ATUAL)
    assert recusa["caminho"] == [0] and recusa["motivo"]
    assert not (tmp_path / "fluxos" / "f.json").exists() and imagens_de(tmp_path) == []


def test_salvar_recusa_a_referencia_que_nao_existe(app, tmp_path):
    app.abrir_editor()
    assert salvar(app, "f", [decisao(imagem("0123456789abcdef.png"))], resolucao=ATUAL)["caminho"] == [0]


def test_salvar_recusa_a_imagem_sem_a_resolucao_do_fluxo(app, tirar):
    assert salvar(app, "f", [decisao(imagem(tirar()))]) is not None


def test_tirar_outro_print_substitui_o_anterior_sem_deixar_arquivo_velho(app, tmp_path, tirar):
    primeiro = tirar()
    assert salvar(app, "f", [decisao(imagem(primeiro))], resolucao=ATUAL) is None
    app.fechar_editor()
    app.abrir_editor("f")
    segundo = tirar(bytes(reversed(TELA)))
    assert salvar(app, "f", [decisao(imagem(segundo))], original="f", resolucao=ATUAL) is None
    assert imagens_de(tmp_path) == [segundo] and (pasta_do(tmp_path) / segundo).read_bytes() == bytes(reversed(TELA))


def test_tirar_outro_print_e_descartar_mantem_o_que_estava_salvo(app, tmp_path, tirar):
    primeiro = tirar()
    assert salvar(app, "f", [decisao(imagem(primeiro))], resolucao=ATUAL) is None
    app.fechar_editor()
    app.abrir_editor("f")
    tirar(bytes(reversed(TELA)))
    app.fechar_editor()
    assert imagens_de(tmp_path) == [primeiro]
    assert not (tmp_path / "editor_imagens").exists()


def test_descartar_um_fluxo_novo_nao_deixa_imagem_orfa(app, tmp_path, tirar):
    nome = tirar()
    app.fechar_editor()
    assert app.imagem_da_referencia(nome) is None and not (tmp_path / "editor_imagens").exists()
    assert not (tmp_path / "fluxos").exists() or not any((tmp_path / "fluxos").iterdir())


def test_tirar_o_bloco_ou_a_condicao_apaga_a_imagem_ao_salvar(app, tmp_path, tirar):
    nome = tirar()
    assert salvar(app, "f", [decisao(imagem(nome))], resolucao=ATUAL) is None
    app.fechar_editor()
    app.abrir_editor("f")
    assert salvar(app, "f", [texto("x")], original="f") is None
    assert imagens_de(tmp_path) == [] and not pasta_do(tmp_path).exists()


def test_a_mesma_referencia_em_duas_condicoes_fica_uma_vez(app, tmp_path, tirar):
    nome = tirar()
    assert salvar(app, "f", [decisao(imagem(nome)), decisao(imagem(nome, 80))], resolucao=ATUAL) is None
    assert imagens_de(tmp_path) == [nome]


# ---- renomear e excluir ----


def test_renomear_o_fluxo_leva_as_imagens(app, tmp_path, tirar):
    nome = tirar()
    assert salvar(app, "f", [decisao(imagem(nome))], resolucao=ATUAL) is None
    app.fechar_editor()
    app.abrir_editor("f")
    assert salvar(app, "g", [decisao(imagem(nome))], original="f", resolucao=ATUAL) is None
    assert imagens_de(tmp_path, "g") == [nome] and imagens_de(tmp_path, "f") == []
    assert app.testar_condicao(imagem(nome)) == {"resultado": True}


def test_renomear_e_tirar_outro_print_no_mesmo_salvar(app, tmp_path, tirar):
    primeiro = tirar()
    assert salvar(app, "f", [decisao(imagem(primeiro))], resolucao=ATUAL) is None
    novo = tirar(bytes(reversed(TELA)))
    assert salvar(app, "g", [decisao(imagem(novo))], original="f", resolucao=ATUAL) is None
    assert imagens_de(tmp_path, "g") == [novo] and not pasta_do(tmp_path, "f").exists()


def test_excluir_o_fluxo_apaga_as_imagens(app, tmp_path, tirar):
    nome = tirar()
    assert salvar(app, "f", [decisao(imagem(nome))], resolucao=ATUAL) is None
    app.fechar_editor()
    assert app.excluir_fluxo("f") is None
    assert not pasta_do(tmp_path).exists()


# ---- executar ----


@pytest.fixture
def rodar(app, dispositivo):
    def rodar(*blocos, resolucao=ATUAL):
        assert salvar(app, "f", list(blocos), resolucao=resolucao) is None
        app.fechar_editor()
        app.selecionar_fluxo("f")
        dispositivo.ao_atalho("executar")

    return rodar


def test_a_execucao_segue_pelo_ramo_da_imagem_e_o_historico_a_descreve(app, dispositivo, tirar, rodar, esperar_fim):  # noqa: F811
    nome = tirar()
    rodar(decisao(imagem(nome)))
    esperar_fim()
    assert digitado(dispositivo) == "E" and linhas(app)[0]["resultado"] is True and "referência" in linhas(app)[0]["texto"]


def test_a_execucao_vai_pelo_senao_quando_a_tela_mudou(app, dispositivo, tirar, rodar, esperar_fim):  # noqa: F811
    nome = tirar()
    dispositivo.recortes[tuple(AREA)] = bytes(reversed(TELA))
    rodar(decisao(imagem(nome)))
    esperar_fim()
    assert digitado(dispositivo) == "S"


def test_existe_na_area_na_execucao_e_no_historico(app, dispositivo, tirar, rodar, esperar_fim):  # noqa: F811
    nome = tirar()
    dispositivo.achados[tuple(AREA)] = (11, 22, 1.0)
    rodar(decisao(imagem(nome, modo="existe")), decisao(imagem(nome, modo="existe", negar=True), "!", "."))
    esperar_fim()
    assert digitado(dispositivo) == "E."
    assert "imagem existe na área" in linhas(app)[0]["texto"] and "imagem não existe na área" in linhas(app)[1]["texto"]


# ---- exportar e importar ----


def exportado(app, escolha, tmp_path):
    escolha.caminho = str(tmp_path / "levar.clicker")
    assert app.exportar("P", [], ["f"]) == {"salvo": "levar.clicker"}
    return tmp_path / "levar.clicker"


def test_exportar_leva_as_imagens_e_importar_as_traz_e_o_fluxo_funciona(app, dispositivo, escolha, tmp_path, tirar):
    nome = tirar()
    assert salvar(app, "f", [decisao(imagem(nome))], resolucao=ATUAL) is None
    app.fechar_editor()
    pacote = exportado(app, escolha, tmp_path)
    with zipfile.ZipFile(pacote) as z:
        assert f"imagens/f/{nome}" in z.namelist() and z.read(f"imagens/f/{nome}") == TELA
    assert app.excluir_fluxo("f") is None
    assert app.importar() == {"importado": {"particao": "P", "gravacoes": 0, "fluxos": 1}}
    assert imagens_de(tmp_path) == [nome]
    app.selecionar_fluxo("f")
    dispositivo.ao_atalho("executar")


def test_importar_sobre_um_fluxo_que_ja_existe_troca_as_imagens(app, escolha, tmp_path, tirar):
    antigo = tirar()
    assert salvar(app, "f", [decisao(imagem(antigo))], resolucao=ATUAL) is None
    app.fechar_editor()
    pacote = exportado(app, escolha, tmp_path)
    app.abrir_editor("f")
    novo = tirar(bytes(reversed(TELA)))
    assert salvar(app, "f", [decisao(imagem(novo))], original="f", resolucao=ATUAL) is None
    app.fechar_editor()
    assert app.importar() == {"conflitos": [{"tipo": "fluxo", "nome": "f"}]}
    assert "importado" in app.confirmar_importacao()
    assert imagens_de(tmp_path) == [antigo] and (pasta_do(tmp_path) / antigo).read_bytes() == TELA


def test_importar_recusa_o_pacote_sem_a_imagem_que_o_fluxo_usa(app, escolha, tmp_path, tirar):
    nome = tirar()
    assert salvar(app, "f", [decisao(imagem(nome))], resolucao=ATUAL) is None
    app.fechar_editor()
    pacote = exportado(app, escolha, tmp_path)
    sem = tmp_path / "sem.clicker"
    with zipfile.ZipFile(pacote) as origem, zipfile.ZipFile(sem, "w") as destino:
        for item in origem.namelist():
            if not item.startswith("imagens/"):
                destino.writestr(item, origem.read(item))
    app.excluir_fluxo("f")
    escolha.caminho = str(sem)
    assert "erro" in app.importar()
    assert not pasta_do(tmp_path).exists()


def test_importar_recusa_imagem_com_nome_que_foge_da_pasta(app, escolha, tmp_path):
    pacote = tmp_path / "ruim.clicker"
    with zipfile.ZipFile(pacote, "w") as z:
        z.writestr("exportacao.json", json.dumps({"versao": 1, "nome": "P"}))
        z.writestr("imagens/f/..%2Fx.png", b"x")
    escolha.caminho = str(pacote)
    assert "erro" in app.importar()
