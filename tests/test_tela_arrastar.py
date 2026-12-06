import json
import re

from playwright.sync_api import expect

import clicker_bot.app as clicker_bot_app
from conftest import salvar


def tile(pagina, nome, lista="#lista"):
    return pagina.locator(f'{lista} .gravacao[data-nome="{nome}"]')


def secao(pagina, nome, lista="#lista"):
    return pagina.locator(f'{lista} .particao[data-particao="{nome}"]')


def nomes(pagina, container, lista="#lista"):
    return pagina.locator(f"{lista} {container} .gravacao .nome")


def organizacao(tmp_path):
    return json.loads((tmp_path / "organizacao.json").read_text(encoding="utf-8"))


def centro(locator):
    c = locator.bounding_box()
    return c["x"] + c["width"] / 2, c["y"] + c["height"] / 2


def pegar(pagina, locator):
    """Aperta o mouse no meio do item e o arrasta além dos 10px que iniciam o arraste."""
    x, y = centro(locator)
    pagina.mouse.move(x, y)
    pagina.mouse.down()
    pagina.mouse.move(x + 14, y + 14, steps=3)


def levar(pagina, x, y):
    pagina.mouse.move(x, y, steps=10)


def antes_de(locator):
    c = locator.bounding_box()
    return c["x"] + 12, c["y"] + c["height"] / 2


def depois_de(locator):
    c = locator.bounding_box()
    return c["x"] + c["width"] - 6, c["y"] + c["height"] / 2


# uma janela alta: a zona dos sem partição, as partições e as vazias cabem juntas, sem rolar
def montar(app, criar):
    """Sem partição: a. Casa: b, c. Trabalho: d. Estudos: vazia."""
    for n in "abcd":
        criar(n)
    app.renomear("b", "b", None, "Casa")
    app.renomear("c", "c", None, "Casa")
    app.renomear("d", "d", None, "Trabalho")
    app.renomear("a", "a", None, "Estudos")
    app.renomear("a", "a", None, None)


# --- itens ---


def test_arrastar_para_outra_particao_muda_partição_e_posição(abrir_parado, criar, app, tmp_path):
    montar(app, criar)
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    pegar(pagina, tile(pagina, "a"))
    levar(pagina, *antes_de(tile(pagina, "c")))
    pagina.mouse.up()
    expect(nomes(pagina, '.particao[data-particao="Casa"]')).to_have_text(["b", "a", "c"])
    expect(tile(pagina, "a")).to_have_attribute("data-particao", "Casa")
    assert organizacao(tmp_path)["gravacao"]["itens"]["a"]["particao"] == "Casa"
    outra = abrir_parado(viewport={"width": 1000, "height": 1600})  # volta ao reabrir
    expect(nomes(outra, '.particao[data-particao="Casa"]')).to_have_text(["b", "a", "c"])


def test_arrastar_para_depois_do_ultimo_e_dentro_da_mesma_particao(abrir_parado, criar, app):
    montar(app, criar)
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    pegar(pagina, tile(pagina, "b"))
    levar(pagina, *depois_de(tile(pagina, "c")))
    pagina.mouse.up()
    expect(nomes(pagina, '.particao[data-particao="Casa"]')).to_have_text(["c", "b"])
    assert [g["nome"] for g in app.listar()["gravacoes"] if g["particao"] == "Casa"] == ["c", "b"]


def test_arrastar_para_sem_particao_mesmo_sem_nenhum_item_la(abrir_parado, criar, app, tmp_path):
    montar(app, criar)
    app.renomear("a", "a", None, "Trabalho")  # agora nada fica sem partição
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    pegar(pagina, tile(pagina, "d"))
    zona = pagina.locator("#lista .sem-particao")
    expect(zona).to_be_visible()  # durante o arraste a zona aparece, tracejada
    assert zona.evaluate("e => getComputedStyle(e).outlineStyle") == "dashed"
    levar(pagina, *centro(zona))
    pagina.mouse.up()
    expect(nomes(pagina, ".sem-particao")).to_have_text(["d"])
    assert "particao" not in organizacao(tmp_path)["gravacao"]["itens"]["d"]
    expect(pagina.locator("#lista .sem-particao")).to_have_css("min-height", "0px")  # solta: a zona some de novo


def test_soltar_numa_particao_vazia_a_coloca_nela_e_ela_volta_ao_normal(abrir_parado, criar, app):
    montar(app, criar)
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    expect(secao(pagina, "Estudos")).to_have_class(re.compile(r"\bvazia\b"))
    pegar(pagina, tile(pagina, "d"))
    levar(pagina, *centro(secao(pagina, "Estudos")))
    expect(secao(pagina, "Estudos")).to_have_class(re.compile(r"\balvo-queda\b"))
    pagina.mouse.up()
    expect(secao(pagina, "Estudos")).not_to_have_class(re.compile(r"\bvazia\b"))
    expect(nomes(pagina, '.particao[data-particao="Estudos"]')).to_have_text(["d"])
    expect(secao(pagina, "Trabalho")).to_have_class(re.compile(r"\bvazia\b"))  # a que ficou sem itens vai para o fim


def test_o_arraste_tem_feedback_e_esc_cancela(abrir_parado, criar, app, tmp_path):
    montar(app, criar)
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    antes = (tmp_path / "organizacao.json").read_bytes()
    pegar(pagina, tile(pagina, "a"))
    expect(tile(pagina, "a")).to_have_class(re.compile(r"\barrastando\b"))
    levar(pagina, *antes_de(tile(pagina, "c")))
    marcador = pagina.locator("#marcador-queda")
    expect(marcador).to_be_visible()
    assert tile(pagina, "a").evaluate("e => getComputedStyle(e.querySelector('.tile')).boxShadow") != "none"
    assert secao(pagina, "Casa").evaluate("e => getComputedStyle(e).outlineStyle") == "dashed"
    pagina.keyboard.press("Escape")
    expect(tile(pagina, "a")).not_to_have_class(re.compile(r"\barrastando\b"))
    expect(marcador).to_be_hidden()
    pagina.mouse.up()
    pagina.wait_for_timeout(150)
    assert (tmp_path / "organizacao.json").read_bytes() == antes
    expect(nomes(pagina, ".sem-particao")).to_have_text(["a"])
    assert app.listar()["selecionada"] is None  # arrastar não seleciona


def test_um_clique_sem_arrastar_continua_selecionando(abrir_parado, criar, app):
    montar(app, criar)
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    pagina.get_by_role("button", name="b 1:12").click()
    assert app.listar()["selecionada"] == "b"


def test_falha_ao_gravar_avisa_e_nada_muda(abrir_parado, criar, app, tmp_path, monkeypatch):
    montar(app, criar)
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    antes = (tmp_path / "organizacao.json").read_bytes()

    def falha(*args, **kw):
        raise OSError("sem espaço")

    monkeypatch.setattr(clicker_bot_app, "escrever_json", falha)
    pegar(pagina, tile(pagina, "a"))
    levar(pagina, *antes_de(tile(pagina, "c")))
    pagina.mouse.up()
    expect(pagina.locator("#aviso")).to_contain_text("Não foi possível mover. Nada foi alterado.")
    expect(nomes(pagina, '.particao[data-particao="Casa"]')).to_have_text(["b", "c"])
    expect(nomes(pagina, ".sem-particao")).to_have_text(["a"])
    assert (tmp_path / "organizacao.json").read_bytes() == antes


def test_arrastar_um_fluxo(abrir_parado, criar, criar_fluxo, app, tmp_path):
    criar("g")
    for n in ("f1", "f2", "f3"):
        criar_fluxo(n, ["g"])
    salvar(app, "f3", [{"nome": "g", "velocidade": 1, "ciclos": 1}], "f3", None, "Rotinas")
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    pagina.get_by_role("tab", name="Fluxos").click()
    pegar(pagina, tile(pagina, "f2", "#lista-fluxos"))
    levar(pagina, *antes_de(tile(pagina, "f3", "#lista-fluxos")))
    pagina.mouse.up()
    expect(nomes(pagina, '.particao[data-particao="Rotinas"]', "#lista-fluxos")).to_have_text(["f2", "f3"])
    assert organizacao(tmp_path)["fluxo"]["itens"]["f2"]["particao"] == "Rotinas"
    assert "particao" not in organizacao(tmp_path).get("gravacao", {}).get("itens", {}).get("g", {})


# --- partições ---


def titulo(pagina, nome, lista="#lista"):
    return secao(pagina, nome, lista).get_by_role("button", name=f"Renomear partição {nome}")


def test_arrastar_o_titulo_muda_a_ordem_das_particoes(abrir_parado, criar, app, tmp_path):
    montar(app, criar)
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    expect(pagina.locator("#lista .titulo-particao .texto")).to_have_text(["Casa", "Trabalho", "Estudos"])
    pegar(pagina, titulo(pagina, "Trabalho"))
    expect(secao(pagina, "Trabalho")).to_have_class(re.compile(r"\barrastando\b"))
    levar(pagina, *centro(titulo(pagina, "Casa")))
    expect(pagina.locator("#marcador-queda")).to_be_visible()
    pagina.mouse.up()
    expect(pagina.locator("#lista .titulo-particao .texto")).to_have_text(["Trabalho", "Casa", "Estudos"])
    assert organizacao(tmp_path)["gravacao"]["particoes"] == ["Trabalho", "Casa", "Estudos"]
    expect(pagina.locator("#aba-gravacoes .trilha-rolagem button")).to_have_text(["Trabalho", "Casa", "Estudos"])
    # arrastar não abre o renomear
    expect(pagina.locator("#renomear-particao[open]")).to_have_count(0)


def test_as_vazias_seguem_no_fim_ao_arrastar_uma_particao_cheia(abrir_parado, criar, app):
    montar(app, criar)
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    pegar(pagina, titulo(pagina, "Casa"))
    levar(pagina, *centro(secao(pagina, "Estudos")))  # além das vazias
    pagina.mouse.up()
    expect(pagina.locator("#lista .titulo-particao .texto")).to_have_text(["Trabalho", "Casa", "Estudos"])


def test_um_clique_no_titulo_continua_renomeando(abrir_parado, criar, app):
    montar(app, criar)
    pagina = abrir_parado(viewport={"width": 1000, "height": 1600})
    titulo(pagina, "Casa").click()
    expect(pagina.get_by_role("dialog", name="Renomear partição")).to_be_visible()
