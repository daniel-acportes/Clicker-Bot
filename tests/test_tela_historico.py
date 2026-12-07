"""A aba Histórico: a lista das execuções, a janela que mostra as fotos uma a uma ou como vídeo, a chave das fotos e o apagar.
O vídeo anda pelo relógio falso do Playwright (`clock`): o teste avança o tempo e confere a foto que aparece."""

import re
import time
from datetime import datetime, timedelta

import pytest
from playwright.sync_api import expect

AGORA = datetime(2026, 12, 4, 8, 0)
VERMELHO, VERDE, AZUL = "vermelho", "verde", "azul"
NOVA, ANTIGA = "2026-12-04_07-30-00-000", "2026-12-03_18-00-00-000"
VELOCIDADES = ["1×", "2×", "4×", "8×", "16×"]

# a cor do meio da foto que está na tela, para saber qual foto é
COR_DA_FOTO = """(nome) => {
    const img = document.querySelector('#ver-execucao .quadro img');
    if (!img || img.hidden || !img.complete || !img.naturalWidth) return false;
    const tela = document.createElement('canvas'); tela.width = tela.height = 1;
    const c = tela.getContext('2d');
    c.drawImage(img, img.naturalWidth / 2, img.naturalHeight / 2, 1, 1, 0, 0, 1, 1);
    const [r, g, b] = c.getImageData(0, 0, 1, 1).data;
    return { vermelho: r > 150 && g < 90 && b < 90, verde: g > 120 && r < 90 && b < 90, azul: b > 150 && r < 90 && g < 90 }[nome];
}"""


def fotos_a_cada_segundo(n, cliques=()):
    return [(float(i), list(cliques)) for i in range(n)]


def cartoes(pagina):
    return pagina.locator("#lista-historico .execucao")


def janela(pagina):
    return pagina.locator("#ver-execucao")


def legenda(pagina):
    return janela(pagina).locator(".legenda")


def ver_foto(pagina, cor):
    """Espera pela foto daquela cor. Sem `wait_for_function`: ele conta com o relógio da página, que está parado."""
    for _ in range(100):
        if pagina.evaluate(COR_DA_FOTO, cor):
            return
        time.sleep(0.05)
    pytest.fail(f"a foto {cor} não apareceu")


def ir_ao_historico(pagina):
    pagina.get_by_role("tab", name="Histórico").click()
    return pagina


@pytest.fixture
def historico_aberto(abrir_parado):
    def historico_aberto(**opcoes):
        return ir_ao_historico(abrir_parado(**opcoes))

    return historico_aberto


def abrir_execucao(pagina, nome="g"):
    cartoes(pagina).filter(has_text=nome).first.click()
    expect(janela(pagina)).to_be_visible()


@pytest.fixture
def execucao_aberta(historico_aberto, criar_execucao):
    """Cria a execução (com as fotos dadas), abre a tela e a execução; o relógio da página fica parado."""

    def execucao_aberta(fotos, restantes=None, **campos):
        criar_execucao(NOVA, fotos=fotos, **campos)
        pagina = historico_aberto()
        pagina.clock.install(time=AGORA)
        abrir_execucao(pagina)
        if fotos:
            expect(legenda(pagina)).to_contain_text(f"Foto 1 de {restantes or len(fotos)}")  # `restantes`: as que não foram apagadas
        pagina.clock.pause_at(AGORA + timedelta(minutes=1))
        return pagina

    return execucao_aberta


def botao(pagina, nome):
    return janela(pagina).get_by_role("button", name=nome)


def esperar(condicao):
    for _ in range(100):
        if condicao():
            return
        time.sleep(0.05)
    pytest.fail("a condição não chegou")


def avancar(pagina, ms):
    pagina.clock.run_for(ms)


# ---- a aba e a lista ----


def test_a_aba_existe_e_sem_execucoes_convida(historico_aberto):
    pagina = historico_aberto()
    expect(pagina.get_by_role("heading", name="Histórico")).to_be_visible()
    expect(pagina.locator("#vazio-historico")).to_contain_text("Nenhuma execução ainda")
    expect(cartoes(pagina)).to_have_count(0)
    expect(pagina.get_by_role("button", name="Apagar histórico")).to_be_hidden()  # nada a apagar
    for fora in ("Gravar", "Executar", "Novo fluxo", "Novo agendamento"):  # os botões das outras abas saem de cena
        expect(pagina.get_by_role("button", name=fora, exact=True)).to_be_hidden()


def test_lista_da_mais_recente_para_a_mais_antiga_com_nome_data_duracao_e_resultado(historico_aberto, criar_execucao):
    criar_execucao(ANTIGA, nome="Abrir planilha", inicio="2026-12-03T18:00:00", duracao=72.4)
    criar_execucao(NOVA, nome="Fechamento", tipo="fluxo", inicio="2026-12-04T07:30:00", duracao=3.0)
    pagina = historico_aberto()
    expect(cartoes(pagina)).to_have_count(2)
    novo, antigo = cartoes(pagina).nth(0), cartoes(pagina).nth(1)
    expect(novo).to_contain_text("Fechamento")
    expect(novo).to_contain_text("04/12/2026 · 07:30")
    expect(novo).to_contain_text("0:03")
    expect(novo).to_contain_text("Terminou")
    expect(antigo).to_contain_text("Abrir planilha")
    expect(antigo).to_contain_text("03/12/2026 · 18:00")
    expect(antigo).to_contain_text("1:12")


def test_a_que_deu_erro_se_destaca_e_mostra_o_motivo(historico_aberto, criar_execucao):
    criar_execucao(ANTIGA, nome="Boa", inicio="2026-12-03T18:00:00")
    criar_execucao(NOVA, nome="Ruim", resultado="erro", motivo="falha ao enviar")
    pagina = historico_aberto()
    ruim, boa = cartoes(pagina).filter(has_text="Ruim"), cartoes(pagina).filter(has_text="Boa")
    expect(ruim).to_contain_text("Erro")
    expect(ruim).to_contain_text("falha ao enviar")  # o motivo está à vista, sem hover
    expect(ruim).to_have_css("border-top-color", "rgb(229, 72, 77)")  # o vermelho de perigo
    expect(boa).not_to_have_css("border-top-color", "rgb(229, 72, 77)")


def test_interrompida_mostra_o_resultado_e_o_motivo_sem_o_vermelho_do_erro(historico_aberto, criar_execucao):
    criar_execucao(NOVA, nome="Parada", resultado="interrompida", motivo="O app foi fechado durante a execução.", duracao=None)
    pagina = historico_aberto()
    carta = cartoes(pagina).first
    expect(carta).to_contain_text("Interrompida")
    expect(carta).to_contain_text("O app foi fechado durante a execução.")
    expect(carta).to_contain_text("—")  # sem duração conhecida
    expect(carta).not_to_have_css("border-top-color", "rgb(229, 72, 77)")


def test_quantas_fotos_aparece_no_hover(historico_aberto, criar_execucao):
    criar_execucao(NOVA, fotos=fotos_a_cada_segundo(3))
    criar_execucao(ANTIGA, nome="Sem", inicio="2026-12-03T18:00:00")
    pagina = historico_aberto()
    com, sem = cartoes(pagina).filter(has_text="g").first, cartoes(pagina).filter(has_text="Sem")
    expect(com.locator(".fotos-n")).to_have_css("opacity", "0")
    com.hover()
    expect(com.locator(".fotos-n")).to_have_text("3 fotos")
    expect(com.locator(".fotos-n")).to_have_css("opacity", "1")
    sem.hover()
    expect(sem.locator(".fotos-n")).to_have_text("Sem fotos")


def test_a_lista_se_atualiza_ao_abrir_a_aba(abrir_parado, criar_execucao):
    pagina = abrir_parado()
    criar_execucao(NOVA, nome="Nova")  # apareceu depois da tela abrir
    ir_ao_historico(pagina)
    expect(cartoes(pagina).filter(has_text="Nova")).to_be_visible()


def test_a_lista_se_atualiza_quando_uma_execucao_termina(historico_aberto, criar, app, dispositivo):
    criar("g", ajustes={"velocidade": 1, "ciclos": 1})  # um ciclo: termina sozinha
    app.selecionar("g")
    pagina = historico_aberto()
    expect(pagina.locator("#vazio-historico")).to_be_visible()
    dispositivo.ao_atalho("executar")
    expect(cartoes(pagina)).to_have_count(1)
    expect(cartoes(pagina).first).to_contain_text("Terminou")
    expect(pagina.locator("#vazio-historico")).to_be_hidden()
    expect(pagina.get_by_role("button", name="Apagar histórico")).to_be_visible()


# ---- a execução aberta ----


def test_abre_na_primeira_foto_e_a_janela_ocupa_quase_toda_a_tela(execucao_aberta):
    pagina = execucao_aberta(fotos_a_cada_segundo(4), duracao=3.0)
    modal = janela(pagina)
    expect(modal).to_contain_text("g")
    expect(legenda(pagina)).to_contain_text("Foto 1 de 4")
    ver_foto(pagina, VERMELHO)
    tela = pagina.viewport_size
    caixa, quadro = modal.bounding_box(), modal.locator(".quadro").bounding_box()
    assert caixa["width"] >= 0.9 * tela["width"] and caixa["height"] >= 0.9 * tela["height"]
    assert quadro["width"] >= 0.8 * tela["width"]  # a foto da tela inteira fica legível
    assert quadro["width"] / quadro["height"] == pytest.approx(2560 / 1080, rel=0.02)


def test_setas_do_teclado_andam_foto_a_foto(execucao_aberta):
    pagina = execucao_aberta(fotos_a_cada_segundo(5))
    ver_foto(pagina, VERMELHO)
    pagina.keyboard.press("ArrowRight")
    expect(legenda(pagina)).to_contain_text("Foto 2 de 5")
    ver_foto(pagina, VERDE)
    pagina.keyboard.press("ArrowRight")
    ver_foto(pagina, AZUL)
    pagina.keyboard.press("ArrowLeft")
    expect(legenda(pagina)).to_contain_text("Foto 2 de 5")
    ver_foto(pagina, VERDE)
    pagina.keyboard.press("End")
    expect(legenda(pagina)).to_contain_text("Foto 5 de 5")
    pagina.keyboard.press("ArrowRight")  # não passa do fim
    expect(legenda(pagina)).to_contain_text("Foto 5 de 5")
    pagina.keyboard.press("Home")
    expect(legenda(pagina)).to_contain_text("Foto 1 de 5")
    pagina.keyboard.press("ArrowLeft")
    expect(legenda(pagina)).to_contain_text("Foto 1 de 5")


def test_a_legenda_diz_o_instante_e_os_cliques_da_foto(execucao_aberta):
    pagina = execucao_aberta([(0.0, []), (75.0, [(10, 10), (20, 20)])])
    expect(legenda(pagina)).to_contain_text("0:00")
    pagina.keyboard.press("ArrowRight")
    expect(legenda(pagina)).to_contain_text("1:15")
    expect(legenda(pagina)).to_contain_text("2 cliques")


def test_a_barra_de_tempo_leva_a_foto_do_instante(execucao_aberta):
    pagina = execucao_aberta(fotos_a_cada_segundo(10))
    barra = janela(pagina).get_by_role("slider", name="Tempo da execução")
    caixa = barra.bounding_box()
    pagina.mouse.click(caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2)
    expect(legenda(pagina)).to_contain_text("Foto 5 de 10")
    pagina.mouse.click(caixa["x"] + caixa["width"] - 2, caixa["y"] + caixa["height"] / 2)
    expect(legenda(pagina)).to_contain_text("Foto 10 de 10")
    pagina.mouse.click(caixa["x"] + 2, caixa["y"] + caixa["height"] / 2)
    expect(legenda(pagina)).to_contain_text("Foto 1 de 10")


def test_a_barra_de_tempo_marca_as_fotos_com_clique(execucao_aberta):
    fotos = [(0.0, []), (1.0, [(5, 5)]), (2.0, []), (3.0, [(6, 6), (7, 7)]), (4.0, [(8, 8)])]
    pagina = execucao_aberta(fotos)
    marcas = janela(pagina).locator("canvas.marcas")
    expect(marcas).to_have_attribute("data-marcas", "3")
    assert marcas.evaluate("c => c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some((v, i) => i % 4 === 3 && v > 0)")


def clique_na_foto(pagina):
    """As posições (de 0 a 1) das marcas dentro da foto à mostra."""
    quadro = janela(pagina).locator(".quadro").bounding_box()
    marcas = janela(pagina).locator(".quadro .marca")
    posicoes = []
    for marca in marcas.all():
        c = marca.bounding_box()
        posicoes.append(((c["x"] + c["width"] / 2 - quadro["x"]) / quadro["width"], (c["y"] + c["height"] / 2 - quadro["y"]) / quadro["height"]))
    return posicoes


def test_cada_clique_e_marcado_na_posicao_dele_na_foto(execucao_aberta):
    pagina = execucao_aberta([(0.0, [(640, 540)]), (1.0, [(2560, 1080), (0, 0)]), (2.0, [])])
    expect(janela(pagina).locator(".quadro .marca")).to_have_count(1)
    (x, y), = clique_na_foto(pagina)
    assert (x, y) == pytest.approx((0.25, 0.5), abs=0.01)
    pagina.keyboard.press("ArrowRight")
    expect(janela(pagina).locator(".quadro .marca")).to_have_count(2)
    assert [c for par in clique_na_foto(pagina) for c in par] == pytest.approx([1, 1, 0, 0], abs=0.01)
    pagina.keyboard.press("ArrowRight")
    expect(janela(pagina).locator(".quadro .marca")).to_have_count(0)


def test_a_posicao_do_clique_vale_a_area_fotografada_e_clique_fora_dela_nao_aparece(execucao_aberta):
    # a foto é de um monitor à esquerda do principal: x de -1920 a 0
    pagina = execucao_aberta([(0.0, [(-960, 270), (500, 100)])], area=(-1920, 0, 1920, 1080))
    expect(janela(pagina).locator(".quadro .marca")).to_have_count(1)  # o clique no outro monitor não está nesta foto
    (x, y), = clique_na_foto(pagina)
    assert (x, y) == pytest.approx((0.5, 0.25), abs=0.01)
    quadro = janela(pagina).locator(".quadro").bounding_box()
    assert quadro["width"] / quadro["height"] == pytest.approx(1920 / 1080, rel=0.02)


# ---- o vídeo ----


def test_tem_as_velocidades_de_1_a_16_e_comeca_em_1(execucao_aberta):
    pagina = execucao_aberta(fotos_a_cada_segundo(3))
    modal = janela(pagina)
    expect(modal.get_by_role("radio")).to_have_count(len(VELOCIDADES))
    for nome in VELOCIDADES:
        expect(modal.get_by_role("radio", name=nome, exact=True)).to_have_count(1)
    expect(modal.get_by_role("radio", name="1×", exact=True)).to_be_checked()


def test_reproduzir_segue_o_tempo_real_de_cada_foto(execucao_aberta):
    pagina = execucao_aberta([(0.0, []), (0.2, []), (3.0, []), (3.2, []), (3.4, [])])
    botao(pagina, "Reproduzir").click()
    expect(botao(pagina, "Pausar")).to_be_visible()
    avancar(pagina, 300)
    expect(legenda(pagina)).to_contain_text("Foto 2 de 5")
    avancar(pagina, 2000)  # t = 2,3 s: a próxima só chega em 3 s
    expect(legenda(pagina)).to_contain_text("Foto 2 de 5")
    avancar(pagina, 800)
    expect(legenda(pagina)).to_contain_text("Foto 3 de 5")
    ver_foto(pagina, AZUL)


def test_a_velocidade_muda_sem_recomecar(execucao_aberta):
    pagina = execucao_aberta(fotos_a_cada_segundo(40))
    botao(pagina, "Reproduzir").click()
    avancar(pagina, 1000)
    expect(legenda(pagina)).to_contain_text("Foto 2 de 40")
    janela(pagina).get_by_role("radio", name="8×").check()
    expect(legenda(pagina)).to_contain_text("Foto 2 de 40")  # continua de onde estava
    avancar(pagina, 500)  # 0,5 s a 8× = 4 s de vídeo
    expect(legenda(pagina)).to_contain_text("Foto 6 de 40")
    janela(pagina).get_by_role("radio", name="16×").check()
    avancar(pagina, 500)  # 8 s de vídeo
    expect(legenda(pagina)).to_contain_text("Foto 14 de 40")
    janela(pagina).get_by_role("radio", name="2×").check()
    avancar(pagina, 1000)  # 2 s de vídeo
    expect(legenda(pagina)).to_contain_text("Foto 16 de 40")


def test_pausa_segura_a_foto_e_reproduzir_continua_dali(execucao_aberta):
    pagina = execucao_aberta(fotos_a_cada_segundo(10))
    botao(pagina, "Reproduzir").click()
    avancar(pagina, 2500)
    expect(legenda(pagina)).to_contain_text("Foto 3 de 10")
    botao(pagina, "Pausar").click()
    expect(botao(pagina, "Reproduzir")).to_be_visible()
    avancar(pagina, 5000)
    expect(legenda(pagina)).to_contain_text("Foto 3 de 10")
    botao(pagina, "Reproduzir").click()
    avancar(pagina, 500)  # 2,5 + 0,5 = 3,0 s
    expect(legenda(pagina)).to_contain_text("Foto 4 de 10")


def test_no_fim_o_video_para_e_reproduzir_volta_ao_comeco(execucao_aberta):
    pagina = execucao_aberta(fotos_a_cada_segundo(3))
    botao(pagina, "Reproduzir").click()
    avancar(pagina, 5000)
    expect(legenda(pagina)).to_contain_text("Foto 3 de 3")
    expect(botao(pagina, "Reproduzir")).to_be_visible()
    botao(pagina, "Reproduzir").click()
    expect(legenda(pagina)).to_contain_text("Foto 1 de 3")
    avancar(pagina, 1000)
    expect(legenda(pagina)).to_contain_text("Foto 2 de 3")


def test_seta_do_teclado_pausa_o_video(execucao_aberta):
    pagina = execucao_aberta(fotos_a_cada_segundo(10))
    botao(pagina, "Reproduzir").click()
    avancar(pagina, 1000)
    pagina.keyboard.press("ArrowRight")
    expect(legenda(pagina)).to_contain_text("Foto 3 de 10")
    expect(botao(pagina, "Reproduzir")).to_be_visible()
    avancar(pagina, 5000)
    expect(legenda(pagina)).to_contain_text("Foto 3 de 10")


def test_arrastar_a_barra_durante_o_video_continua_dali(execucao_aberta):
    pagina = execucao_aberta(fotos_a_cada_segundo(10))
    botao(pagina, "Reproduzir").click()
    barra = janela(pagina).get_by_role("slider", name="Tempo da execução")
    caixa = barra.bounding_box()
    pagina.mouse.click(caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2)  # t = 4,5 s
    expect(legenda(pagina)).to_contain_text("Foto 5 de 10")
    expect(botao(pagina, "Pausar")).to_be_visible()  # seguiu tocando
    avancar(pagina, 600)  # 5,1 s
    expect(legenda(pagina)).to_contain_text("Foto 6 de 10")


def test_fechar_a_janela_para_o_video_e_nao_busca_mais_fotos(execucao_aberta, app, monkeypatch):
    chamadas = []
    original = app.foto
    monkeypatch.setattr(app, "foto", lambda id, arquivo: chamadas.append(arquivo) or original(id, arquivo))
    pagina = execucao_aberta(fotos_a_cada_segundo(30))
    botao(pagina, "Reproduzir").click()
    avancar(pagina, 1000)
    pagina.keyboard.press("Escape")
    expect(janela(pagina)).to_be_hidden()
    pagina.wait_for_timeout(300)  # o que já estava a caminho chega
    antes = len(chamadas)
    avancar(pagina, 10000)
    pagina.wait_for_timeout(300)
    assert len(chamadas) == antes


# ---- execução longa ----


def test_execucao_longa_abre_sem_um_elemento_por_foto_e_carrega_so_as_necessarias(historico_aberto, criar_execucao, app, monkeypatch):
    chamadas = []
    original = app.foto
    monkeypatch.setattr(app, "foto", lambda id, arquivo: chamadas.append(arquivo) or original(id, arquivo))
    criar_execucao(NOVA, fotos=fotos_a_cada_segundo(3000, [(100, 100)]), duracao=3000.0)
    pagina = historico_aberto()
    pagina.clock.install(time=AGORA)
    inicio = time.monotonic()
    abrir_execucao(pagina)
    expect(legenda(pagina)).to_contain_text("Foto 1 de 3000")
    assert time.monotonic() - inicio < 10
    assert pagina.evaluate("document.querySelectorAll('#ver-execucao *').length") < 100
    expect(janela(pagina).locator(".quadro .marca")).to_have_count(1)
    ver_foto(pagina, VERMELHO)
    assert len(chamadas) < 40
    pagina.keyboard.press("End")
    expect(legenda(pagina)).to_contain_text("Foto 3000 de 3000")
    pagina.keyboard.press("Home")
    pagina.clock.pause_at(AGORA + timedelta(minutes=1))
    janela(pagina).get_by_role("radio", name="16×").check()
    botao(pagina, "Reproduzir").click()
    avancar(pagina, 3000)  # 48 s de vídeo
    expect(legenda(pagina)).to_contain_text("Foto 49 de 3000")
    pagina.wait_for_timeout(300)
    assert len(chamadas) < 150
    assert pagina.evaluate("document.querySelectorAll('#ver-execucao *').length") < 100


# ---- sem fotos ou com fotos que faltam ----


def test_execucao_sem_fotos_diz_isso_e_mostra_o_resto(historico_aberto, criar_execucao):
    criar_execucao(NOVA, nome="Sem fotos", tipo="fluxo", resultado="erro", motivo="falha ao enviar", duracao=65.0, agendado=True)
    pagina = historico_aberto()
    abrir_execucao(pagina, "Sem fotos")
    modal = janela(pagina)
    expect(modal.locator(".sem-fotos")).to_contain_text("Esta execução não tem fotos")
    expect(modal).to_contain_text("Sem fotos")  # o nome
    expect(modal).to_contain_text("04/12/2026 · 07:30")
    expect(modal).to_contain_text("1:05")
    expect(modal).to_contain_text("Erro")
    expect(modal).to_contain_text("falha ao enviar")
    expect(modal.get_by_role("button", name="Reproduzir")).to_be_hidden()
    expect(modal.locator(".quadro")).to_be_hidden()
    pagina.keyboard.press("ArrowRight")  # sem fotos, as setas não fazem nada nem quebram
    expect(modal).to_be_visible()


def test_foto_que_sumiu_do_disco_fica_de_fora_e_o_aviso_diz_que_faltam(execucao_aberta):
    # a 2ª e a 3ª fotos foram apagadas para liberar espaço: sobram a 1ª, a 4ª e a 5ª, com 13 s entre as duas primeiras
    pagina = execucao_aberta([(0.0, []), (1.0, []), (2.0, []), (13.0, []), (14.0, [])], apagadas=(1, 2), restantes=3)
    expect(legenda(pagina)).to_contain_text("Foto 1 de 3")  # as que restam
    expect(janela(pagina).locator(".faltam-fotos")).to_contain_text("Algumas fotos desta execução não estão mais salvas")


def test_execucao_completa_nao_mostra_aviso_de_fotos_que_faltam(execucao_aberta):
    pagina = execucao_aberta(fotos_a_cada_segundo(5), duracao=4.4)
    expect(legenda(pagina)).to_contain_text("Foto 1 de 5")
    expect(janela(pagina).locator(".faltam-fotos")).to_be_hidden()


def test_foto_que_some_depois_de_listada_avisa_na_foto_e_as_outras_seguem(execucao_aberta, app, monkeypatch):
    original = app.foto
    monkeypatch.setattr(app, "foto", lambda id, arquivo: None if arquivo == "000001.jpg" else original(id, arquivo))
    pagina = execucao_aberta(fotos_a_cada_segundo(3))
    pagina.keyboard.press("ArrowRight")
    expect(legenda(pagina)).to_contain_text("Foto 2 de 3")
    expect(janela(pagina).locator(".foto-falta")).to_contain_text("Esta foto não está mais salva")
    pagina.keyboard.press("ArrowRight")
    expect(legenda(pagina)).to_contain_text("Foto 3 de 3")
    ver_foto(pagina, AZUL)
    expect(janela(pagina).locator(".foto-falta")).to_be_hidden()


def test_fechar_e_abrir_outra_execucao_mostra_as_fotos_dela(historico_aberto, criar_execucao):
    criar_execucao(ANTIGA, nome="Antiga", inicio="2026-12-03T18:00:00", fotos=[(0.0, [], AZUL), (1.0, [], AZUL)])
    criar_execucao(NOVA, nome="Nova", fotos=[(0.0, [], VERDE), (1.0, [], VERDE), (2.0, [], VERDE)])
    pagina = historico_aberto()
    abrir_execucao(pagina, "Nova")
    ver_foto(pagina, VERDE)
    pagina.keyboard.press("Escape")
    expect(janela(pagina)).to_be_hidden()
    abrir_execucao(pagina, "Antiga")
    expect(legenda(pagina)).to_contain_text("Foto 1 de 2")
    ver_foto(pagina, AZUL)


# ---- a chave das fotos ----


def test_a_chave_liga_e_desliga_as_fotos_e_avisa_o_que_elas_mostram(historico_aberto, app):
    pagina = historico_aberto()
    chave = pagina.get_by_role("switch", name="Fotos da tela")
    expect(chave).to_be_checked()
    expect(pagina.locator("#aba-historico")).to_contain_text("mostram tudo que está na tela")
    chave.click(force=True)
    expect(chave).not_to_be_checked()
    esperar(lambda: app.fotos_ligadas() is False)
    expect(pagina.locator("#aba-historico .estado")).to_have_text("Desligadas")
    expect(pagina.locator("#aba-historico")).to_contain_text("mostram tudo que está na tela")  # o aviso não some
    chave.click(force=True)
    expect(chave).to_be_checked()
    esperar(lambda: app.fotos_ligadas() is True)


def test_a_chave_comeca_como_o_app_guardou(abrir_parado, app):
    assert app.ligar_fotos(False) is None
    pagina = ir_ao_historico(abrir_parado())
    expect(pagina.get_by_role("switch", name="Fotos da tela")).not_to_be_checked()
    expect(pagina.locator("#aba-historico .estado")).to_have_text("Desligadas")


def test_se_o_app_recusa_a_chave_volta_e_avisa(historico_aberto, app, monkeypatch):
    monkeypatch.setattr(app, "ligar_fotos", lambda ligadas: "Não foi possível salvar a escolha das fotos.")
    pagina = historico_aberto()
    chave = pagina.get_by_role("switch", name="Fotos da tela")
    chave.click(force=True)
    expect(pagina.locator("#aviso")).to_contain_text("Não foi possível salvar a escolha das fotos.")
    expect(chave).to_be_checked()


# ---- apagar o histórico ----


def abrir_apagar(pagina):
    pagina.get_by_role("button", name="Apagar histórico").click()
    modal = pagina.get_by_role("dialog", name="Apagar histórico")
    expect(modal).to_be_visible()
    return modal


def test_apagar_pede_confirmacao_em_tom_de_perigo_e_voltar_nao_apaga(historico_aberto, criar_execucao, app):
    criar_execucao(NOVA)
    pagina = historico_aberto()
    modal = abrir_apagar(pagina)
    expect(modal).to_have_class(re.compile("perigo"))
    expect(modal).to_contain_text("não poderão ser recuperadas")
    expect(modal.get_by_role("button", name="Apagar", exact=True)).to_have_css("border-top-color", "rgb(229, 72, 77)")
    modal.get_by_role("button", name="Voltar").click()
    expect(modal).to_be_hidden()
    assert len(app.historico()) == 1
    expect(cartoes(pagina)).to_have_count(1)
    abrir_apagar(pagina)
    pagina.keyboard.press("Escape")
    assert len(app.historico()) == 1


def test_confirmar_apaga_tudo_e_a_tela_volta_a_convidar(historico_aberto, criar_execucao, app):
    criar_execucao(NOVA, fotos=fotos_a_cada_segundo(2))
    criar_execucao(ANTIGA, inicio="2026-12-03T18:00:00")
    pagina = historico_aberto()
    modal = abrir_apagar(pagina)
    modal.get_by_role("button", name="Apagar", exact=True).click()
    expect(modal).to_be_hidden()
    expect(cartoes(pagina)).to_have_count(0)
    expect(pagina.locator("#vazio-historico")).to_be_visible()
    expect(pagina.get_by_role("button", name="Apagar histórico")).to_be_hidden()
    assert app.historico() == []


def test_se_o_app_recusa_apagar_o_motivo_aparece_na_janela_e_nada_some(historico_aberto, criar_execucao, app, monkeypatch):
    criar_execucao(NOVA)
    monkeypatch.setattr(app, "apagar_historico", lambda: "Não dá para apagar o histórico durante uma execução.")
    pagina = historico_aberto()
    modal = abrir_apagar(pagina)
    modal.get_by_role("button", name="Apagar", exact=True).click()
    expect(modal.get_by_role("alert")).to_contain_text("Não dá para apagar o histórico durante uma execução.")
    expect(modal).to_be_visible()
    expect(cartoes(pagina)).to_have_count(1)


def test_o_botao_de_apagar_so_existe_na_aba_do_historico(historico_aberto, criar_execucao):
    criar_execucao(NOVA)
    pagina = historico_aberto()
    expect(pagina.get_by_role("button", name="Apagar histórico")).to_be_visible()
    pagina.get_by_role("tab", name="Gravações").click()
    expect(pagina.get_by_role("button", name="Apagar histórico")).to_be_hidden()


# ---- as linhas das decisões e dos laços ----


def test_a_execucao_mostra_as_linhas_das_decisoes_e_dos_lacos_com_o_instante(execucao_aberta):
    linhas = [
        {"tempo": 1.2, "texto": "Decisão: notepad.exe aberto → verdadeiro, seguiu pelo ENTÃO", "resultado": True, "ramo": "entao"},
        {"tempo": 65.0, "texto": "Repetir até: saiu depois de 3 voltas", "resultado": None, "ramo": None},
    ]
    pagina = execucao_aberta(fotos_a_cada_segundo(2), linhas=linhas, tipo="fluxo")
    lista = janela(pagina).get_by_role("list", name="Decisões e laços")
    expect(lista.get_by_role("listitem")).to_have_count(2)
    expect(lista.get_by_role("listitem").nth(0)).to_contain_text("0:01")
    expect(lista.get_by_role("listitem").nth(0)).to_contain_text("seguiu pelo ENTÃO")
    expect(lista.get_by_role("listitem").nth(1)).to_contain_text("1:05")
    expect(lista.get_by_role("listitem").nth(1)).to_contain_text("3 voltas")


def test_as_linhas_de_um_fluxo_de_dentro_aparecem_recuadas_abaixo_da_linha_do_fluxo(execucao_aberta):
    linhas = [
        {"tempo": 1.0, "texto": "Fluxo B", "resultado": None, "ramo": "fluxo"},
        {"tempo": 1.5, "texto": "Decisão: notepad.exe aberto → verdadeiro, seguiu pelo ENTÃO", "resultado": True, "ramo": "entao", "recuo": 1},
    ]
    pagina = execucao_aberta(fotos_a_cada_segundo(2), linhas=linhas, tipo="fluxo")
    itens = janela(pagina).get_by_role("list", name="Decisões e laços").get_by_role("listitem")
    expect(itens.nth(0)).to_contain_text("Fluxo B")
    recuos = [itens.nth(i).evaluate("e => parseFloat(getComputedStyle(e).paddingLeft)") for i in (0, 1)]
    assert recuos[0] == 0 and recuos[1] > 0


def test_execucao_sem_linhas_nao_mostra_a_lista(execucao_aberta):
    pagina = execucao_aberta(fotos_a_cada_segundo(2))
    expect(janela(pagina).locator(".linhas-execucao")).to_be_hidden()
