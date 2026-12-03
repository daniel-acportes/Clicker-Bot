"""Mouse e teclado reais do Windows. Sem regra de negócio: fora da suíte, conferido à mão."""

import ctypes
import math
import time
from contextlib import contextmanager
from threading import Thread

from pynput import keyboard, mouse
from pynput._util.win32 import INPUT, INPUT_union, KEYBDINPUT, MOUSEINPUT, SendInput

user32 = ctypes.windll.user32
user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p

MARCA = 0x0C11C3E2  # identifica, nos hooks, as entradas geradas pela execução
VK_PACKET = 0xE7
TECLA_DESCE = {0x0100, 0x0104}
# O Alt direito fica de fora: no teclado brasileiro ele é o AltGr, usado para digitar.
MODIFICADORES = {0xA0: "shift", 0xA1: "shift", 0xA2: "ctrl", 0xA3: "ctrl", 0xA4: "alt"}
BOTOES = {
    0x0201: ("left", True), 0x0202: ("left", False),
    0x0204: ("right", True), 0x0205: ("right", False),
    0x0207: ("middle", True), 0x0208: ("middle", False),
}  # fmt: skip
BOTOES_X = {0x020B: True, 0x020C: False}
RODAS = {0x020A: "dy", 0x020E: "dx"}
# Flags do SendInput: (apertar, soltar) de cada botão e o mouseData dos extras.
ENVIO_BOTOES = {"left": (0x2, 0x4, 0), "right": (0x8, 0x10, 0), "middle": (0x20, 0x40, 0), "x1": (0x80, 0x100, 1), "x2": (0x80, 0x100, 2)}
MOVER, RODA, RODA_H, VIRTUAL, ABSOLUTO = 0x1, 0x800, 0x1000, 0x4000, 0x8000
TECLA_ESTENDIDA, TECLA_SOLTA, TECLA_UNICODE = 0x1, 0x2, 0x4


@contextmanager
def pixels_fisicos():
    anterior = user32.SetThreadDpiAwarenessContext(-4)
    try:
        yield
    finally:
        user32.SetThreadDpiAwarenessContext(anterior)


class Dispositivo:
    def __init__(self):
        self._atalhos = {}
        self._ao_atalho = None
        self._ao_capturar = None
        self._modificadores = set()
        self._engolidas = set()
        self._mouse = None
        self._teclado = keyboard.Listener(win32_event_filter=self._tecla)
        self._teclado.start()

    def agora(self):
        return time.perf_counter()

    def esperar(self, instante, parar):
        """Espera até `instante` ou até `parar` ser acionado."""
        # O Event.wait é impreciso no Windows: ele cobre o grosso e o sleep, os últimos 20 ms.
        parar.wait(instante - self.agora() - 0.02)
        while not parar.is_set() and (resto := instante - self.agora()) > 0:
            time.sleep(min(resto, 0.002))

    def enviar(self, etapa):
        if etapa["tipo"] == "tecla":
            vk, scan, flags = etapa["vk"], etapa["scan"], TECLA_ESTENDIDA * etapa["estendida"]
            flags |= 0 if etapa["pressionar"] else TECLA_SOLTA
            if vk == VK_PACKET:
                vk, flags = 0, flags | TECLA_UNICODE
            itens = [INPUT(type=1, value=INPUT_union(ki=KEYBDINPUT(vk, scan, flags, 0, MARCA)))]
        else:
            with pixels_fisicos():
                x0, y0, largura, altura = (user32.GetSystemMetrics(n) for n in (76, 77, 78, 79))
            mover = MOUSEINPUT(
                math.ceil((etapa["x"] - x0) * 65536 / largura),
                math.ceil((etapa["y"] - y0) * 65536 / altura),
                0, MOVER | ABSOLUTO | VIRTUAL, 0, MARCA,
            )  # fmt: skip
            if etapa["tipo"] == "rolagem":
                agir = [(RODA, etapa["dy"]), (RODA_H, etapa["dx"])]
            else:
                apertar, soltar, extra = ENVIO_BOTOES[etapa["botao"]]
                agir = [(apertar if etapa["pressionar"] else soltar, extra)]
            itens = [INPUT(type=0, value=INPUT_union(mi=mover))] + [
                INPUT(type=0, value=INPUT_union(mi=MOUSEINPUT(0, 0, dados & 0xFFFFFFFF, flags, 0, MARCA)))
                for flags, dados in agir
                if dados or flags < RODA  # não manda rolagem de zero
            ]
        SendInput(len(itens), (INPUT * len(itens))(*itens), ctypes.sizeof(INPUT))

    def resolucao(self):
        """Tamanho da área de trabalho inteira, com todos os monitores."""
        with pixels_fisicos():
            return [user32.GetSystemMetrics(78), user32.GetSystemMetrics(79)]

    def definir_atalhos(self, atalhos, ao_atalho):
        self._atalhos, self._ao_atalho = atalhos, ao_atalho

    def iniciar_captura(self, ao_capturar):
        self._ao_capturar = ao_capturar
        self._mouse = mouse.Listener(win32_event_filter=self._evento_do_mouse)
        self._mouse.start()
        self._mouse.wait()

    def parar_captura(self):
        self._ao_capturar = None
        self._mouse.stop()

    def _combina(self, atalho):
        # As duas fontes juntas ignoram o Ctrl que a própria execução aperta e o que ficou
        # marcado porque o soltar aconteceu na tela de bloqueio.
        apertados = {MODIFICADORES[vk] for vk in self._modificadores if user32.GetAsyncKeyState(vk) & 0x8000}
        return apertados == set(atalho["modificadores"])

    # Os dois métodos abaixo rodam dentro do hook: o Windows o remove se demorarem.

    def _tecla(self, msg, dados):
        vk, scan, desce = dados.vkCode, dados.scanCode, msg in TECLA_DESCE
        # Códigos acima de 0xFF são teclas que o Windows inventa, como o Ctrl do AltGr.
        if dados.dwExtraInfo == MARCA or (scan > 0xFF and vk != VK_PACKET):
            return False
        if vk in MODIFICADORES:
            (self._modificadores.add if desce else self._modificadores.discard)(vk)
        if desce and vk not in self._engolidas:
            for nome, atalho in self._atalhos.items():
                if vk == atalho["vk"] and self._combina(atalho):
                    self._engolidas.add(vk)
                    Thread(target=self._ao_atalho, args=(nome,), daemon=True).start()
        if vk in self._engolidas:
            if not desce:
                self._engolidas.discard(vk)
            self._teclado.suppress_event()
        if capturar := self._ao_capturar:
            capturar(
                {"tipo": "tecla", "vk": vk, "scan": scan, "estendida": bool(dados.flags & 1), "pressionar": desce}
            )
        return False

    def _evento_do_mouse(self, msg, dados):
        capturar = self._ao_capturar
        if not capturar or dados.dwExtraInfo == MARCA:
            return False
        posicao = {"x": dados.pt.x, "y": dados.pt.y}
        alto = dados.mouseData >> 16
        if msg in RODAS:
            giro = {"dx": 0, "dy": 0, RODAS[msg]: ctypes.c_short(alto).value}
            capturar({"tipo": "rolagem"} | giro | posicao)
        elif msg in BOTOES or msg in BOTOES_X:
            botao, desce = BOTOES.get(msg) or (f"x{alto}", BOTOES_X[msg])
            capturar({"tipo": "botao", "botao": botao, "pressionar": desce} | posicao)
        return False
