"""A aba Inteligência artificial: o transcritor e os modelos do bloco AI, com o tamanho, o estado e os botões de cada um."""

import pytest
from playwright.sync_api import expect

Q9, Q4, OSS = "qwen3.5-9b", "qwen3.5-4b", "gpt-oss-20b"


def abrir_ia(abrir):
    pagina = abrir()
    pagina.get_by_role("tab", name="Inteligência artificial").click()
    expect(item(pagina, OSS).locator(".estado")).to_have_text("Não baixado")  # a leitura do App já chegou
    return pagina


def item(pagina, id="transcritor"):
    return pagina.locator(f'#aba-ia [data-item="{id}"]')


def estado(pagina, **itens):
    """O evento "modelos" com o estado trocado em cada item (`transcritor`, `q9`, `q4`, `oss`)."""
    ids = {"q9": Q9, "q4": Q4, "oss": OSS}
    pagina.evaluate("""async (t) => { const d = await api().inteligencia_artificial();
      Object.assign(d.transcritor, t.transcritor); for (const m of d.modelos) Object.assign(m, t[m.id]); aoNotificar("modelos", d); }""",
                    {ids.get(k, k): v for k, v in itens.items()})  # fmt: skip


def test_mostra_o_transcritor_o_tamanho_e_o_estado(abrir):
    pagina = abrir_ia(abrir)
    painel = item(pagina)
    for texto in ("Transcritor", "1,8 GB", "Não baixado"):
        expect(painel).to_contain_text(texto)
    expect(painel.get_by_role("button", name="Baixar")).to_be_visible()
    for nome in ("Cancelar", "Apagar", "Usar"):
        expect(painel.get_by_role("button", name=nome)).to_be_hidden()
    expect(pagina.locator("#flutuantes button:visible")).to_have_count(0)


def test_lista_os_tres_modelos_com_o_tamanho_e_o_recomendado(abrir):
    pagina = abrir_ia(abrir)
    for id, nome, tamanho in ((Q9, "Qwen3.5 9B", "6,2 GB"), (Q4, "Qwen3.5 4B", "3,0 GB"), (OSS, "gpt-oss-20b", "12,1 GB")):
        expect(item(pagina, id)).to_contain_text(nome)
        expect(item(pagina, id)).to_contain_text(tamanho)
        expect(item(pagina, id).get_by_role("button", name="Baixar")).to_be_visible()
        expect(item(pagina, id).get_by_role("group", name="Nível do raciocínio")).to_be_hidden()
    expect(pagina.locator("#aba-ia .selo-recomendado:visible")).to_have_count(1)
    expect(item(pagina, Q9).locator(".selo-recomendado")).to_be_visible()
    expect(item(pagina, Q4)).to_contain_text("acerta menos")


@pytest.mark.parametrize("id, chave", [("transcritor", "transcritor"), (Q4, "q4")])
def test_os_quatro_estados(abrir, id, chave):
    pagina = abrir_ia(abrir)
    painel = item(pagina, id)
    estado(pagina, **{chave: {"estado": "baixando", "progresso": 37, "ocupa": 100}})
    expect(painel).to_contain_text("37%")
    expect(painel.get_by_role("button", name="Cancelar")).to_be_visible()
    expect(painel.get_by_role("button", name="Baixar")).to_be_hidden()
    expect(item(pagina, Q9).get_by_role("progressbar")).to_be_hidden()  # só o que está baixando
    estado(pagina, **{chave: {"estado": "pronto", "ocupa": 1848731113}})
    expect(painel).to_contain_text("Pronto")
    expect(painel.get_by_role("button", name="Apagar")).to_be_visible()
    estado(pagina, **{chave: {"estado": "erro", "erro": "A internet caiu.", "ocupa": 10}})
    expect(painel.get_by_role("alert")).to_have_text("A internet caiu.")
    expect(painel.get_by_role("button", name="Baixar")).to_be_visible()


def test_baixar_cancelar_usar_e_escolher_o_raciocinio_vao_ao_app(abrir, app, monkeypatch):
    pedidos = []
    for metodo in ("baixar_modelo", "cancelar_download", "usar_modelo", "definir_raciocinio"):
        monkeypatch.setattr(app, metodo, lambda *a, metodo=metodo: pedidos.append((metodo, *a)))
    pagina = abrir_ia(abrir)
    item(pagina, Q4).get_by_role("button", name="Baixar").click()
    estado(pagina, q4={"estado": "baixando"})
    item(pagina, Q4).get_by_role("button", name="Cancelar").click()
    estado(pagina, q4={"estado": "pronto", "em_uso": True}, oss={"estado": "pronto"})
    expect(item(pagina, Q4).locator(".estado")).to_have_text("Em uso")
    expect(item(pagina, Q4).get_by_role("button", name="Usar")).to_be_hidden()
    item(pagina, OSS).get_by_role("button", name="Usar").click()
    estado(pagina, q4={"estado": "pronto", "em_uso": False}, oss={"estado": "pronto", "em_uso": True})
    expect(item(pagina, Q4).get_by_role("group", name="Nível do raciocínio")).to_be_hidden()
    niveis = item(pagina, OSS).get_by_role("group", name="Nível do raciocínio").get_by_role("button")
    expect(niveis).to_have_text(["Baixo", "Médio", "Alto"])
    expect(niveis.nth(0)).to_have_attribute("aria-pressed", "true")
    niveis.nth(2).click()
    pagina.wait_for_timeout(200)
    assert pedidos == [("baixar_modelo", Q4), ("cancelar_download",), ("usar_modelo", OSS), ("definir_raciocinio", OSS, "alto")]


def test_o_qwen_so_oferece_o_raciocinio_ligado(abrir):
    pagina = abrir_ia(abrir)
    estado(pagina, q9={"estado": "pronto", "em_uso": True})
    expect(item(pagina, Q9).get_by_role("group", name="Nível do raciocínio").get_by_role("button")).to_have_text(["Ligado"])


def test_o_aviso_de_memoria_nao_impede_de_baixar(abrir, dispositivo):
    dispositivo.memoria_do_pc = 8_500_000_000
    pagina = abrir_ia(abrir)
    expect(item(pagina, Q9)).to_contain_text("Grande demais para a memória")
    expect(item(pagina, Q9).get_by_role("button", name="Baixar")).to_be_enabled()
    expect(item(pagina, Q4).locator(".aviso-memoria")).to_be_hidden()


def test_apagar_pede_confirmacao_dizendo_o_espaco(abrir, app, monkeypatch):
    pedidos = []
    monkeypatch.setattr(app, "apagar_modelo", lambda item: pedidos.append(item))
    pagina = abrir_ia(abrir)
    estado(pagina, q9={"estado": "pronto", "ocupa": 6169341984})
    item(pagina, Q9).get_by_role("button", name="Apagar").click()
    dialogo = pagina.get_by_role("dialog")
    expect(dialogo).to_contain_text("Apagar o Qwen3.5 9B")
    expect(dialogo).to_contain_text("6,2 GB")
    dialogo.get_by_role("button", name="Cancelar").click()
    assert not pedidos
    item(pagina, Q9).get_by_role("button", name="Apagar").click()
    pagina.get_by_role("dialog").get_by_role("button", name="Apagar").click()
    expect(pagina.locator("#aviso")).to_contain_text("6,2 GB")
    assert pedidos == [Q9]
