"""Mouse e teclado reais do Windows. Sem regra de negócio: fora da suíte, conferido à mão."""

import ctypes
import math
import time
from contextlib import contextmanager
from datetime import datetime
from threading import Thread

from pynput import keyboard, mouse
from pynput._util.win32 import INPUT, INPUT_union, KEYBDINPUT, MOUSEINPUT, SendInput

user32 = ctypes.windll.user32
user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p

SESSAO_ATUAL, DADOS_DA_SESSAO, BLOQUEADA = -1, 25, 0  # do WTSQuerySessionInformation
QUALIDADE_DA_FOTO = 60
MARCA = 0x0C11C3E2  # identifica, nos hooks, as entradas geradas pela execução
VK_PACKET = 0xE7
TECLA_DESCE = {0x0100, 0x0104}
# O Alt direito fica de fora: no teclado brasileiro ele é o AltGr, usado para digitar.
MODIFICADORES = {0xA0: "shift", 0xA1: "shift", 0xA2: "ctrl", 0xA3: "ctrl", 0xA4: "alt"}
TECLAS_MODIFICADORAS = {0x10, 0x11, 0x12, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}  # inclusive o AltGr
VK_ESC, VK_SEM_FUNCAO = 0x1B, 0xE8
ORDEM = ("ctrl", "alt", "shift")
NOME_DA_TECLA = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift"}
MOD_DO_HOTKEY = {"alt": 0x1, "ctrl": 0x2, "shift": 0x4}
ESPERA_MAXIMA_DO_SOLTAR = 5  # segundos
MOD_NOREPEAT, ID_DO_TESTE = 0x4000, 0x1C1C
BOTOES = {
    0x0201: ("left", True), 0x0202: ("left", False),
    0x0204: ("right", True), 0x0205: ("right", False),
    0x0207: ("middle", True), 0x0208: ("middle", False),
}  # fmt: skip
BOTOES_X = {0x020B: True, 0x020C: False}
MOVEU, INTERVALO_DO_TRAJETO = 0x0200, 0.015  # segundos: um ponto por quadro da tela basta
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
        self._ao_escolher = None
        self._modificadores = set()
        self._soltas = set()  # modificadores que a execução soltou com o usuário ainda os apertando
        self._engolidas = set()
        self._mouse = None
        self._ultimo_ponto = 0  # instante do último ponto do trajeto
        self._teclado = keyboard.Listener(win32_event_filter=self._tecla)
        self._teclado.start()

    def agora(self):
        return time.perf_counter()

    def hora(self):
        return datetime.now()

    def tela_bloqueada(self):
        """Bloqueada, a execução clicaria e digitaria em lugar nenhum."""
        dados, tamanho = ctypes.POINTER(ctypes.c_long)(), ctypes.c_ulong()
        wts = ctypes.windll.wtsapi32
        if not wts.WTSQuerySessionInformationW(
            None, SESSAO_ATUAL, DADOS_DA_SESSAO, ctypes.byref(dados), ctypes.byref(tamanho)
        ):
            return False
        estado = dados[4]  # SessionFlags, depois de Level, alinhamento, SessionId e SessionState
        wts.WTSFreeMemory(dados)
        return estado == BLOQUEADA

    def esperar(self, instante, parar):
        """Espera até `instante` ou até `parar` ser acionado."""
        # O Event.wait é impreciso no Windows: ele cobre o grosso e o sleep, os últimos 20 ms.
        parar.wait(instante - self.agora() - 0.02)
        while not parar.is_set() and (resto := instante - self.agora()) > 0:
            time.sleep(min(resto, 0.002))

    def esperar_soltar(self, parar):
        """Espera o usuário soltar os modificadores e a tecla do atalho, ou até `parar` ser acionado."""
        # O Windows não diz se ainda estão apertados a tecla engolida e o modificador que a execução soltou,
        # e o soltar do usuário pode ter se perdido na tela de bloqueio: só esses dois têm limite.
        fim = self.agora() + ESPERA_MAXIMA_DO_SOLTAR
        while not parar.wait(0.01) and (self._apertados() or self._engolidas and self.agora() < fim):
            if self.agora() >= fim:
                self._soltas.clear()

    def enviar(self, etapa):
        if etapa["tipo"] == "tecla":
            vk, scan, flags = etapa["vk"], etapa["scan"], TECLA_ESTENDIDA * etapa["estendida"]
            if vk in self._modificadores:
                if not etapa["pressionar"]:
                    self._soltas.add(vk)
                elif vk not in self._soltas and not user32.GetAsyncKeyState(vk) & 0x8000:
                    self._modificadores.discard(vk)  # o usuário o soltou na tela de bloqueio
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
            elif etapa["tipo"] == "movimento":
                agir = []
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

    def fotografar(self, arquivo):
        """Salva a tela inteira em JPEG, na metade da resolução. Devolve a área fotografada: [x, y, largura, altura]."""
        import clr  # demora para carregar e só serve aqui

        clr.AddReference("System.Drawing")
        from System import Int64
        from System.Drawing import Bitmap, Graphics
        from System.Drawing.Drawing2D import InterpolationMode
        from System.Drawing.Imaging import Encoder, EncoderParameter, EncoderParameters, ImageCodecInfo

        jpeg = next(c for c in ImageCodecInfo.GetImageEncoders() if c.MimeType == "image/jpeg")
        qualidade = EncoderParameters(1)
        qualidade.Param[0] = EncoderParameter(Encoder.Quality, Int64(QUALIDADE_DA_FOTO))
        with pixels_fisicos():
            x, y, largura, altura = (user32.GetSystemMetrics(n) for n in (76, 77, 78, 79))
            tela, foto = Bitmap(largura, altura), Bitmap(largura // 2, altura // 2)
            try:
                da_tela, da_foto = Graphics.FromImage(tela), Graphics.FromImage(foto)
                da_tela.CopyFromScreen(x, y, 0, 0, tela.Size)
                da_foto.InterpolationMode = InterpolationMode.HighQualityBilinear
                da_foto.DrawImage(tela, 0, 0, foto.Width, foto.Height)
                da_tela.Dispose()
                da_foto.Dispose()
                foto.Save(str(arquivo), jpeg, qualidade)
            finally:
                tela.Dispose()
                foto.Dispose()
        return [x, y, largura, altura]

    def definir_atalhos(self, atalhos, ao_atalho):
        self._atalhos, self._ao_atalho = atalhos, ao_atalho

    def escolher_atalho(self, ao_escolher):
        """A próxima tecla que não seja modificador é engolida e entregue como atalho."""
        self._ao_escolher = ao_escolher

    def cancelar_escolha(self):
        self._ao_escolher = None

    def atalho_livre(self, atalho):
        """Tenta registrar o atalho no Windows: falha se outro programa já o usa."""
        mods = sum(MOD_DO_HOTKEY[m] for m in atalho["modificadores"]) | MOD_NOREPEAT
        if not user32.RegisterHotKey(None, ID_DO_TESTE, mods, atalho["vk"]):
            return False
        user32.UnregisterHotKey(None, ID_DO_TESTE)  # na mesma thread que registrou
        return True

    def iniciar_captura(self, ao_capturar):
        self._ao_capturar = ao_capturar
        self._mouse = mouse.Listener(win32_event_filter=self._evento_do_mouse)
        self._mouse.start()
        self._mouse.wait()

    def parar_captura(self):
        self._ao_capturar = None
        self._mouse.stop()

    def _apertados(self):
        # As duas fontes juntas ignoram o Ctrl que a própria execução aperta e o que ficou
        # marcado porque o soltar aconteceu na tela de bloqueio.
        return {
            MODIFICADORES[vk]
            for vk in self._modificadores.copy()  # a execução o altera em outra thread
            if vk in self._soltas or user32.GetAsyncKeyState(vk) & 0x8000
        }

    def _combina(self, atalho):
        return self._apertados() == set(atalho["modificadores"])

    def _sem_menu(self, atalho):
        """O Alt de um atalho chega ao programa em foco e, ao soltar, abriria a barra de menus:
        uma tecla sem função no meio impede isso."""
        if "alt" in atalho["modificadores"]:
            itens = [
                INPUT(type=1, value=INPUT_union(ki=KEYBDINPUT(VK_SEM_FUNCAO, 0, flags, 0, MARCA)))
                for flags in (0, TECLA_SOLTA)
            ]
            SendInput(2, (INPUT * 2)(*itens), ctypes.sizeof(INPUT))

    def _disparar(self, nome, atalho, ao_atalho):
        self._sem_menu(atalho)
        ao_atalho(nome)

    def _escolhida(self, ao_escolher, vk, scan, estendida, apertados):
        buffer = ctypes.create_unicode_buffer(64)
        user32.GetKeyNameTextW((scan << 16) | (estendida << 24), buffer, 64)
        # shortcut: o nome vem do layout do teclado; Pause e poucas outras saem com nome estranho, só na tela
        tecla = buffer.value or f"0x{vk:02X}"
        mods = [m for m in ORDEM if m in apertados]
        atalho = {"nome": "+".join([NOME_DA_TECLA[m] for m in mods] + [tecla]), "vk": vk, "modificadores": mods}
        self._sem_menu(atalho)
        ao_escolher(atalho)

    # Os dois métodos abaixo rodam dentro do hook: o Windows o remove se demorarem.

    def _tecla(self, msg, dados):
        vk, scan, desce = dados.vkCode, dados.scanCode, msg in TECLA_DESCE
        # Códigos acima de 0xFF são teclas que o Windows inventa, como o Ctrl do AltGr.
        if dados.dwExtraInfo == MARCA or (scan > 0xFF and vk != VK_PACKET):
            return False
        if vk in MODIFICADORES:
            self._soltas.discard(vk)
            (self._modificadores.add if desce else self._modificadores.discard)(vk)
        escolher, ao_atalho = self._ao_escolher, self._ao_atalho  # outra thread pode zerá-los a qualquer hora
        if desce and vk not in self._engolidas:
            if escolher:  # escolhendo, nenhum atalho dispara
                if vk not in TECLAS_MODIFICADORAS:
                    self._ao_escolher, apertados = None, self._apertados()
                    if vk != VK_ESC or apertados:  # o Esc sozinho só cancela e chega à página
                        self._engolidas.add(vk)
                        args = (escolher, vk, scan, bool(dados.flags & 1), apertados)
                        Thread(target=self._escolhida, args=args, daemon=True).start()
            elif ao_atalho:
                for nome, atalho in self._atalhos.items():
                    if vk == atalho["vk"] and self._combina(atalho):
                        self._engolidas.add(vk)
                        Thread(target=self._disparar, args=(nome, atalho, ao_atalho), daemon=True).start()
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
        if msg == MOVEU and (agora := self.agora()) - self._ultimo_ponto >= INTERVALO_DO_TRAJETO:
            self._ultimo_ponto = agora
            capturar({"tipo": "movimento"} | posicao)
        elif msg in RODAS:
            giro = {"dx": 0, "dy": 0, RODAS[msg]: ctypes.c_short(alto).value}
            capturar({"tipo": "rolagem"} | giro | posicao)
        elif msg in BOTOES or msg in BOTOES_X:
            botao, desce = BOTOES.get(msg) or (f"x{alto}", BOTOES_X[msg])
            capturar({"tipo": "botao", "botao": botao, "pressionar": desce} | posicao)
        return False
