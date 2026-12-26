"""Sem hooks e sem enviar nada ao Windows: a decisão dos atalhos e o recorte do print temporário."""

from threading import Event, Thread
from types import SimpleNamespace

import pytest

from clicker_bot import dispositivo as modulo

CTRL, F10, DESCE, SOBE = 0xA2, 0x79, 0x0100, 0x0101


class Engolida(Exception):
    pass


@pytest.fixture
def windows(monkeypatch):
    """Teclas que o Windows considera apertadas."""
    apertadas = set()

    def engolir():
        raise Engolida

    listener = SimpleNamespace(start=lambda: None, suppress_event=engolir)
    monkeypatch.setattr(modulo.keyboard, "Listener", lambda **_: listener)
    monkeypatch.setattr(modulo.user32, "GetAsyncKeyState", lambda vk: 0x8000 * (vk in apertadas), raising=False)
    monkeypatch.setattr(modulo, "SendInput", lambda *_: 1)
    return apertadas


@pytest.fixture
def usuario(windows):
    aparelho = modulo.Dispositivo()
    aparelho.definir_atalhos({"executar": {"vk": F10, "modificadores": ["ctrl"]}}, lambda nome: None)

    def tecla(vk, msg):
        (windows.add if msg == DESCE else windows.discard)(vk)
        try:
            aparelho._tecla(msg, SimpleNamespace(vkCode=vk, scanCode=1, flags=0, dwExtraInfo=None))
        except Engolida:
            return True
        return False

    return aparelho, tecla


def enviar_ctrl(aparelho, windows, pressionar):
    aparelho.enviar({"tipo": "tecla", "vk": CTRL, "scan": 29, "estendida": False, "pressionar": pressionar})
    (windows.add if pressionar else windows.discard)(CTRL)


def test_atalho_com_ctrl_vale_mesmo_se_a_execucao_soltou_o_ctrl(usuario, windows):
    aparelho, tecla = usuario
    tecla(CTRL, DESCE)
    enviar_ctrl(aparelho, windows, True)
    enviar_ctrl(aparelho, windows, False)
    assert tecla(F10, DESCE)


def test_ctrl_solto_na_tela_de_bloqueio_nao_conta(usuario, windows):
    aparelho, tecla = usuario
    tecla(CTRL, DESCE)
    windows.clear()
    enviar_ctrl(aparelho, windows, True)
    enviar_ctrl(aparelho, windows, False)
    assert not tecla(F10, DESCE)


SHIFT, F9, ESQUERDA = 0xA0, 0x78, 0x25


@pytest.fixture
def com_avancar(usuario):
    aparelho, tecla = usuario
    avancar = {"vk": F9, "modificadores": ["ctrl", "shift"]}
    aparelho.definir_atalhos({"avancar": avancar}, lambda nome: None)
    return aparelho, tecla


def espera_em_segundo_plano(aparelho, parar=None):
    parar = parar or Event()
    fio = Thread(target=aparelho.esperar_soltar, args=(parar,), daemon=True)
    fio.start()
    return fio, parar


def solta_em(fio, segundos=0.3):
    fio.join(segundos)
    return not fio.is_alive()


def test_esperar_soltar_volta_na_hora_com_o_usuario_de_maos_livres(com_avancar):
    aparelho, _ = com_avancar
    fio, _ = espera_em_segundo_plano(aparelho)
    assert solta_em(fio)


def test_esperar_soltar_espera_modificadores_e_a_tecla_do_atalho(com_avancar):
    aparelho, tecla = com_avancar
    tecla(CTRL, DESCE), tecla(SHIFT, DESCE)
    assert tecla(F9, DESCE)
    fio, _ = espera_em_segundo_plano(aparelho)
    assert not solta_em(fio)
    tecla(CTRL, SOBE), tecla(SHIFT, SOBE)
    assert not solta_em(fio)  # a tecla do atalho ainda está apertada
    tecla(F9, SOBE)
    assert solta_em(fio)


def test_esperar_soltar_desiste_quando_mandam_parar(com_avancar):
    aparelho, tecla = com_avancar
    tecla(CTRL, DESCE), tecla(SHIFT, DESCE), tecla(F9, DESCE)
    fio, parar = espera_em_segundo_plano(aparelho)
    assert not solta_em(fio, 0.05)
    parar.set()
    assert solta_em(fio)


def test_esperar_soltar_ignora_o_ctrl_que_a_execucao_aperta_e_solta(com_avancar, windows):
    aparelho, _ = com_avancar
    enviar_ctrl(aparelho, windows, True)
    enviar_ctrl(aparelho, windows, False)
    fio, _ = espera_em_segundo_plano(aparelho)
    assert solta_em(fio)


def test_esperar_soltar_nao_trava_para_sempre_com_um_soltar_perdido(com_avancar, windows, monkeypatch):
    aparelho, tecla = com_avancar
    monkeypatch.setattr(modulo, "ESPERA_MAXIMA_DO_SOLTAR", 0.1)
    tecla(CTRL, DESCE), tecla(SHIFT, DESCE), tecla(F9, DESCE)
    fio, _ = espera_em_segundo_plano(aparelho)
    assert not solta_em(fio)  # segurar os modificadores não tem limite
    windows.clear()  # soltou na tela de bloqueio: nenhum soltar chega ao app
    assert solta_em(fio, 1)


def test_esperar_soltar_nao_trava_com_um_ctrl_que_a_execucao_soltou_e_o_usuario_largou_na_tela_de_bloqueio(
    com_avancar, windows, monkeypatch
):
    aparelho, tecla = com_avancar
    monkeypatch.setattr(modulo, "ESPERA_MAXIMA_DO_SOLTAR", 0.1)
    tecla(CTRL, DESCE)
    enviar_ctrl(aparelho, windows, False)  # nenhum soltar do usuário chega ao app
    fio, _ = espera_em_segundo_plano(aparelho)
    assert solta_em(fio, 1)


# ---- o recorte do print temporário ----


def bitmap(largura, altura, vermelho=None):
    """Um Bitmap branco, com o retângulo `vermelho` ([x, y, largura, altura]) pintado."""
    import clr

    clr.AddReference("System.Drawing")
    from System.Drawing import Bitmap, Color

    imagem = Bitmap(largura, altura)
    for x in range(largura):
        for y in range(altura):
            dentro = vermelho and vermelho[0] <= x < vermelho[0] + vermelho[2] and vermelho[1] <= y < vermelho[1] + vermelho[3]
            imagem.SetPixel(x, y, Color.Red if dentro else Color.White)
    return imagem


@pytest.mark.parametrize("origem", [(-10, -5), (0, 0)])
def test_o_print_temporario_e_recortado_a_partir_da_origem_da_tela_virtual(monkeypatch, tmp_path, origem):
    """Com um monitor à esquerda ou acima do principal, a tela virtual (e o print) começa em coordenadas negativas."""
    area = [2, 3, 4, 4]
    arquivo = tmp_path / "print.png"
    imagem = bitmap(30, 20, [area[0] - origem[0], area[1] - origem[1], 4, 4])
    imagem.Save(str(arquivo))
    imagem.Dispose()
    monkeypatch.setattr(modulo.user32, "GetSystemMetrics", lambda indice: {76: origem[0], 77: origem[1]}[indice], raising=False)
    monkeypatch.setattr(modulo.Dispositivo, "_recorte", staticmethod(lambda a: bitmap(a[2], a[3], [0, 0, a[2], a[3]])))
    assert modulo.Dispositivo().semelhanca_do_print(arquivo, area, 10, [*origem, 30, 20]) == 1.0
    monkeypatch.setattr(modulo.Dispositivo, "_recorte", staticmethod(lambda a: _aberto(tmp_path / "parte.png")))
    modulo.Dispositivo().recortar_print(tmp_path / "parte.png", arquivo, area, [*origem, 30, 20])
    assert modulo.Dispositivo().semelhanca_do_print(arquivo, area, 10, [*origem, 30, 20]) == 1.0
    with pytest.raises(OSError, match="não cabe"):
        modulo.Dispositivo().recortar_print(tmp_path / "fora.png", arquivo, [28, 3, 40, 4], [*origem, 30, 20])


def _aberto(arquivo):
    from System.Drawing import Bitmap

    return Bitmap(str(arquivo))
