import json
import zipfile

from playwright.sync_api import expect

from conftest import ETAPAS
from conftest import fila_de_gravacoes


def pacote_em(tmp_path, escolha, gravacoes=("Da mãe",), fluxos=None, nome="Pacote da mãe", bom=True):
    caminho = tmp_path / "vindo.clicker"
    escolha.caminho = str(caminho)
    with zipfile.ZipFile(caminho, "w") as z:
        z.writestr("exportacao.json", json.dumps({"versao": 1 if bom else 9, "nome": nome}))
        for n in gravacoes:
            z.writestr(f"gravacoes/{n}.json", json.dumps({"resolucao": [1920, 1080], "duracao": 3, "ajustes": {"velocidade": 1, "ciclos": None}, "etapas": ETAPAS}))
        for n, usa in (fluxos or {}).items():
            z.writestr(f"fluxos/{n}.json", json.dumps({"repeticao": 1, "gravacoes": [{"nome": g, "velocidade": 1, "ciclos": 1} for g in usa]}))


def importar(pagina):
    pagina.get_by_role("button", name="Importar", exact=True).click()


def test_importar_mostra_a_particao_e_avisa(abrir_parado, tmp_path, escolha):
    pacote_em(tmp_path, escolha, fluxos={"Rotina": ["Da mãe"]})
    pagina = abrir_parado()
    importar(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("Pacote da mãe")
    expect(pagina.locator("#lista .particao[data-particao='Pacote da mãe'] .gravacao[data-nome='Da mãe']")).to_have_count(1)
    expect(pagina.locator("#lista-fluxos .particao[data-particao='Pacote da mãe'] .gravacao[data-nome='Rotina']")).to_have_count(1)


def test_conflito_pergunta_uma_vez_listando_tudo_e_cancelar_nao_importa(abrir_parado, criar, criar_fluxo, tmp_path, escolha):
    criar("Da mãe")
    criar_fluxo("Rotina", ["Da mãe"])
    pacote_em(tmp_path, escolha, ("Da mãe", "Outra"), {"Rotina": ["Outra"]})
    pagina = abrir_parado()
    importar(pagina)
    aviso = pagina.get_by_role("dialog", name="Substituir ao importar")
    expect(aviso).to_contain_text("Gravação: Da mãe")
    expect(aviso).to_contain_text("Fluxo: Rotina")
    aviso.get_by_role("button", name="Cancelar").click()
    expect(aviso).not_to_be_visible()
    expect(pagina.locator("#lista .gravacao")).to_have_count(1)
    assert fila_de_gravacoes(json.loads((tmp_path / "fluxos" / "Rotina.json").read_text()))["gravacoes"][0]["nome"] == "Da mãe"


def test_substituir_importa_e_mostra(abrir_parado, criar, tmp_path, escolha):
    criar("Da mãe")
    pacote_em(tmp_path, escolha, ("Da mãe", "Outra"))
    pagina = abrir_parado()
    importar(pagina)
    pagina.get_by_role("dialog", name="Substituir ao importar").get_by_role("button", name="Substituir", exact=True).click()
    expect(pagina.locator("#lista .particao[data-particao='Pacote da mãe'] .gravacao")).to_have_count(2)
    expect(pagina.locator("#aviso")).to_contain_text("Importado")


def test_arquivo_danificado_avisa_o_erro(abrir_parado, tmp_path, escolha):
    pacote_em(tmp_path, escolha, bom=False)
    pagina = abrir_parado()
    importar(pagina)
    expect(pagina.locator("#aviso")).to_contain_text("danificado")
    expect(pagina.locator("#lista .gravacao")).to_have_count(0)


def test_cancelar_a_janela_de_abrir_nao_faz_nada(abrir_parado, escolha):
    escolha.caminho = None
    pagina = abrir_parado()
    importar(pagina)
    expect(pagina.locator("#aviso")).to_be_hidden()
    assert escolha.pedidos[0][0] == "abrir"
