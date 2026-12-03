"""Só a decisão dos atalhos: sem hooks e sem enviar nada ao Windows."""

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
