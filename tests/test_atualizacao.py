import hashlib
import io
import json
import time
from urllib.error import URLError

import pytest
from playwright.sync_api import expect

from clicker_bot.app import App
from clicker_bot.atualizacao import baixar, procurar

CONTEUDO = b"instalador" * 20_000
SHA = hashlib.sha256(CONTEUDO).hexdigest()


def release(**campos):
    arquivo = {"name": "Clicker-Bot-3.1.0.exe", "browser_download_url": "https://x/y.exe", "digest": f"sha256:{SHA}", "size": len(CONTEUDO)}
    return {"tag_name": "v3.1.0", "assets": [arquivo]} | campos


def responde(dados):
    corpo = dados if isinstance(dados, bytes) else json.dumps(dados).encode()
    return lambda url, timeout: io.BytesIO(corpo)


def sem_internet(url, timeout):
    raise URLError("sem rede")


@pytest.mark.parametrize("tag, atual, ha", [
    ("v3.1.0", "3.0.0", True), ("v3.10.0", "3.9.0", True), ("3.0.1", "3.0.0", True),
    ("v3.0.0", "3.0.0", False), ("v2.9.9", "3.0.0", False), ("v3.9.0", "3.10.0", False),
])  # fmt: skip
def test_so_ha_versao_nova_se_o_numero_for_maior(tag, atual, ha):
    assert bool(procurar(atual, responde(release(tag_name=tag)))) is ha


@pytest.mark.parametrize("resposta", [
    b"", b"<html>", b"\xff", [], {}, release(tag_name="beta"), release(tag_name=None), release(assets=[]),
    release(assets=[{"name": "a.exe"}]), release(assets=[release()["assets"][0] | {"digest": None}]),
])  # fmt: skip
def test_resposta_inesperada_nao_avisa_nada(resposta):
    assert procurar("3.0.0", responde(resposta)) is None


def test_sem_internet_nao_avisa_nada():
    assert procurar("3.0.0", sem_internet) is None


def test_baixa_mostrando_o_progresso(tmp_path):
    passos = []
    baixar(procurar("3.0.0", responde(release())), tmp_path / "i.exe", passos.append, responde(CONTEUDO))
    assert (tmp_path / "i.exe").read_bytes() == CONTEUDO
    assert passos == sorted(set(passos)) and passos[-1] == 100


@pytest.mark.parametrize("veio", [CONTEUDO[:-1], b"x" * len(CONTEUDO), b""])
def test_arquivo_incompleto_ou_diferente_e_recusado(tmp_path, veio):
    with pytest.raises(OSError):
        baixar(procurar("3.0.0", responde(release())), tmp_path / "i.exe", lambda p: None, responde(veio))


@pytest.fixture
def atualizavel(dispositivo, tmp_path, notificacoes):
    """App instalado, com uma versão nova publicada. `.veio` é o que o download entrega."""

    def abrir_url(url, timeout):
        return io.BytesIO(app.veio if url.endswith(".exe") else json.dumps(release(tag_name="v99.0.0")).encode())

    instalados = []
    app = App(dispositivo, tmp_path, lambda e, d=None: notificacoes.put([e, d]), lambda a: instalados.append(a.read_bytes()), abrir_url)
    app.veio, app.instalados = CONTEUDO, instalados
    return app


def esperar(notificadas, campo):
    vistas, limite = [], time.monotonic() + 5
    while time.monotonic() < limite:
        vistas += [d for e, d in notificadas() if e == "atualizacao"]
        if any(campo in d for d in vistas):
            return vistas
        time.sleep(0.01)
    raise AssertionError(vistas)


def test_atualizar_baixa_e_instala(atualizavel, notificadas):
    assert atualizavel.atualizar() == "Não há versão nova."
    atualizavel.procurar_atualizacao()
    assert atualizavel.versao_nova() == "99.0.0"
    assert atualizavel.atualizar() is None
    esperar(notificadas, "progresso")
    limite = time.monotonic() + 5
    while not atualizavel.instalados and time.monotonic() < limite:
        time.sleep(0.01)
    assert atualizavel.instalados == [CONTEUDO]


def test_arquivo_diferente_nao_e_instalado(atualizavel, notificadas):
    atualizavel.veio = b"outro"
    atualizavel.procurar_atualizacao()
    atualizavel.atualizar()
    assert "Não foi possível atualizar" in esperar(notificadas, "erro")[-1]["erro"]
    assert atualizavel.instalados == []


def test_nao_atualiza_gravando_nem_com_gravacao_sem_nome(atualizavel, dispositivo):
    atualizavel.procurar_atualizacao()
    atualizavel.gravar()
    assert "durante uma gravação" in atualizavel.atualizar()
    dispositivo.passar(1)
    dispositivo.botao("left", True)
    dispositivo.botao("left", False)
    dispositivo.passar(1)
    atualizavel.gravar()
    assert "Dê um nome" in atualizavel.atualizar()
    assert atualizavel.instalados == []


def test_nao_atualiza_executando(atualizavel, dispositivo, criar):
    atualizavel.procurar_atualizacao()
    criar("g")
    atualizavel.selecionar("g")
    dispositivo.travar_a_partir_de = 0
    atualizavel.executar()
    assert "execução" in atualizavel.atualizar()
    atualizavel.fechar()


def test_botao_so_aparece_com_versao_nova(abrir_parado):
    expect(abrir_parado().get_by_role("button", name="Atualizar o app")).to_be_hidden()


def test_tela_mostra_o_progresso_e_a_falha(abrir_parado):
    pagina = abrir_parado()
    pagina.evaluate("aoNotificar('atualizacao', { versao: '99.0.0' })")
    pagina.get_by_role("button", name="Atualizar o app").click()
    modal = pagina.get_by_role("dialog", name="Atualizar")
    expect(modal).to_contain_text("versão 99.0.0")
    modal.get_by_role("button", name="Atualizar").click()
    expect(modal.get_by_role("alert")).to_have_text("Não há versão nova.")  # o motivo que o App devolve
    pagina.evaluate("aoNotificar('atualizacao', { progresso: 40 })")
    expect(modal.get_by_role("button", name="Baixando 40%")).to_be_disabled()
    pagina.evaluate("aoNotificar('atualizacao', { erro: 'Falhou.' })")
    expect(modal.get_by_role("alert")).to_have_text("Falhou.")
    expect(modal.get_by_role("button", name="Atualizar")).to_be_enabled()


def test_atualizar_avisa_se_o_app_nao_pode_fechar(atualizavel, notificadas):
    atualizavel._instalar = lambda arquivo: False
    atualizavel.procurar_atualizacao()
    atualizavel.atualizar()
    assert esperar(notificadas, "erro")[-1]["erro"]
