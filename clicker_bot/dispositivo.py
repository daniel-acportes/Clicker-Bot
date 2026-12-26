"""Mouse e teclado reais do Windows. Sem regra de negócio: fora da suíte, conferido à mão."""

import ctypes
import base64
import math
import os
import subprocess
import tempfile
import time
from contextlib import contextmanager
from ctypes import wintypes
from datetime import datetime
from pathlib import Path
from threading import Thread

from pynput import keyboard, mouse
from pynput._util.win32 import INPUT, INPUT_union, KEYBDINPUT, MOUSEINPUT, SendInput

user32 = ctypes.windll.user32
user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_uint32), ("dwMemoryLoad", ctypes.c_uint32), ("ullTotalPhys", ctypes.c_uint64), ("resto", ctypes.c_uint64 * 6)]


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


class SemOcr(Exception):
    """O Windows não tem o idioma do OCR instalado (ADR 0005)."""

    MOTIVO = "O Windows não tem um idioma com reconhecimento de texto (OCR) instalado. Instale o pacote de idioma em Configurações > Hora e idioma."


# Lê as palavras de um PNG com o OCR do Windows (Windows.Media.Ocr), pelo PowerShell 5.1, que já chega ao WinRT sem pacote novo:
# uma por linha, "número da linha<TAB>x<TAB>y<TAB>largura<TAB>altura<TAB>texto", em pixels do PNG. Sai com 3 quando não há idioma do OCR.
OCR_DO_POWERSHELL = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | select -First 1
function Esperar($op, [Type]$tipo) { $t = $asTask.MakeGenericMethod($tipo).Invoke($null, @($op)); $t.Wait(-1) | Out-Null; $t.Result }
[void][Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
[void][Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
[void][Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$motor = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $motor) { exit 3 }
$f = Esperar ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:CLICKER_OCR)) ([Windows.Storage.StorageFile])
$s = Esperar ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$d = Esperar ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder])
$b = Esperar ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$s.Dispose()
$n = 0
foreach ($l in (Esperar ($motor.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult])).Lines) {
  "L`t$n`t$($l.Text)"
  foreach ($w in $l.Words) { $q = $w.BoundingRect; "P`t$n`t$([int]$q.X)`t$([int]$q.Y)`t$([int]$q.Width)`t$([int]$q.Height)`t$($w.Text)" }
  $n++
}
"""
CREATE_NO_WINDOW = 0x08000000  # o app empacotado não tem console: sem isso, cada leitura piscaria uma janela


PROCESSO_LEITURA_LIMITADA = 0x1000  # PROCESS_QUERY_LIMITED_INFORMATION: basta para o nome, e vale até para processos elevados
SM_CMONITORS, MONITOR_PRINCIPAL = 80, 1
DM_BITSPERPEL, DM_PELSWIDTH, DM_PELSHEIGHT, DM_DISPLAYFREQUENCY = 0x40000, 0x80000, 0x100000, 0x400000
CDS_FULLSCREEN = 0x4  # temporária: não vai para o registro
ESPERA_DA_TROCA = 3  # segundos


class DEVMODEW(ctypes.Structure):
    """O DEVMODEW na forma de tela (a união com a de impressora tem o mesmo tamanho)."""

    _fields_ = [
        ("dmDeviceName", wintypes.WCHAR * 32), ("dmSpecVersion", wintypes.WORD), ("dmDriverVersion", wintypes.WORD),
        ("dmSize", wintypes.WORD), ("dmDriverExtra", wintypes.WORD), ("dmFields", wintypes.DWORD),
        ("dmPosition", wintypes.POINTL), ("dmDisplayOrientation", wintypes.DWORD), ("dmDisplayFixedOutput", wintypes.DWORD),
        ("dmColor", ctypes.c_short), ("dmDuplex", ctypes.c_short), ("dmYResolution", ctypes.c_short),
        ("dmTTOption", ctypes.c_short), ("dmCollate", ctypes.c_short), ("dmFormName", wintypes.WCHAR * 32),
        ("dmLogPixels", wintypes.WORD), ("dmBitsPerPel", wintypes.DWORD), ("dmPelsWidth", wintypes.DWORD),
        ("dmPelsHeight", wintypes.DWORD), ("dmDisplayFlags", wintypes.DWORD), ("dmDisplayFrequency", wintypes.DWORD),
        ("dmICMMethod", wintypes.DWORD), ("dmICMIntent", wintypes.DWORD), ("dmMediaType", wintypes.DWORD),
        ("dmDitherType", wintypes.DWORD), ("dmReserved1", wintypes.DWORD), ("dmReserved2", wintypes.DWORD),
        ("dmPanningWidth", wintypes.DWORD), ("dmPanningHeight", wintypes.DWORD),
    ]  # fmt: skip


user32.ChangeDisplaySettingsExW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(DEVMODEW), wintypes.HWND, wintypes.DWORD, ctypes.c_void_p]
user32.EnumDisplaySettingsW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(DEVMODEW)]
user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
user32.MonitorFromPoint.restype = wintypes.HMONITOR
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
ctypes.windll.gdi32.GetPixel.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
ctypes.windll.gdi32.GetPixel.restype = wintypes.DWORD


def _modos():
    """Todos os modos do monitor principal, como o Windows os lista."""
    modos, i = [], 0
    while True:
        modo = DEVMODEW(dmSize=ctypes.sizeof(DEVMODEW))
        if not user32.EnumDisplaySettingsW(None, i, ctypes.byref(modo)):
            return modos
        modos.append(modo)
        i += 1


@contextmanager
def pixels_fisicos():
    anterior = user32.SetThreadDpiAwarenessContext(-4)
    try:
        yield
    finally:
        user32.SetThreadDpiAwarenessContext(anterior)


def _pixels(imagem):
    """Os bytes BGRA de um Bitmap do System.Drawing, linha a linha (32 bits por pixel: sem sobra no fim da linha)."""
    import clr  # demora para carregar e só serve aqui

    clr.AddReference("System.Drawing")
    from System import Array, Byte
    from System.Drawing import Rectangle
    from System.Drawing.Imaging import ImageLockMode, PixelFormat
    from System.Runtime.InteropServices import Marshal

    quadro = imagem.LockBits(Rectangle(0, 0, imagem.Width, imagem.Height), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb)
    try:
        bytes_ = Array.CreateInstance(Byte, quadro.Stride * imagem.Height)
        Marshal.Copy(quadro.Scan0, bytes_, 0, len(bytes_))
        return bytes(bytes_)
    finally:
        imagem.UnlockBits(quadro)


AMOSTRA_DA_BUSCA = 32  # pixels da referência que filtram as posições antes da conta completa


def procurar(tela, referencia, tolerancia, minimo):
    """A melhor ocorrência de `referencia` (h, w, 3) em `tela` (H, W, 3), as duas em uint8: (x, y, semelhança) do canto de cima à esquerda,
    ou None se nenhuma chega a `minimo` (0 a 1). A semelhança é a da condição de imagem: a fração dos pixels com cada canal a no máximo
    `tolerancia` do da referência. No empate, a primeira em ordem de leitura.

    shortcut: as posições passam antes por uma amostra de pixels da referência (metade das cores mais raras na tela, metade espalhada),
    com uma folga estatística; uma ocorrência cujas diferenças caiam quase todas na amostra, ou uma fraca (abaixo da melhor achada) feita
    só de cores comuns, escapa. Se isso aparecer na prática, aumente AMOSTRA_DA_BUSCA ou a folga."""
    import numpy as np
    from numpy.lib.stride_tricks import sliding_window_view

    (altura, largura, _), (h, w, _) = tela.shape, referencia.shape
    if not h or not w or h > altura or w > largura:
        return None
    n, pixels = h * w, referencia.reshape(-1, 3)
    linhas, colunas = altura - h + 1, largura - w + 1

    def cor(rgb):  # 4 bits por canal
        rgb = rgb.astype(np.int32) >> 4
        return rgb[..., 0] << 8 | rgb[..., 1] << 4 | rgb[..., 2]

    k = min(n, AMOSTRA_DA_BUSCA)
    raras = np.argsort(np.bincount(cor(tela).ravel(), minlength=4096)[cor(pixels)], kind="stable")[: k // 2]
    resto = np.setdiff1d(np.arange(n), raras)
    amostra = np.concatenate([raras, np.random.default_rng(0).choice(resto, min(len(resto), k - len(raras)), replace=False)])
    canais = [np.ascontiguousarray(tela[..., c]) for c in range(3)]
    acertos = np.zeros((linhas, colunas), np.uint8)
    for i in amostra:
        dy, dx = divmod(int(i), w)
        bate = None
        for c in range(3):
            v = int(pixels[i, c])
            baixo, alto = max(v - tolerancia, 0), min(v + tolerancia, 255)
            # em uint8, o que fica abaixo de `baixo` dá a volta e passa de alto - baixo: um teste só para os dois lados
            este = canais[c][dy : dy + linhas, dx : dx + colunas] - np.uint8(baixo) <= alto - baixo
            bate = este if bate is None else bate & este
        acertos += bate

    janelas = sliding_window_view(tela, (h, w, 3))[:, :, 0]
    alvo = referencia.astype(np.int16)

    def iguais(ys, xs):
        return (np.abs(janelas[ys, xs].astype(np.int16) - alvo) <= tolerancia).all(-1).sum((1, 2))

    # as posições que a amostra mais aponta primeiro: a semelhança exata da melhor sobe o mínimo e corta quase todas as outras
    topo = np.sort(np.argpartition(acertos.ravel(), -64)[-64:] if acertos.size > 64 else np.arange(acertos.size))
    ys, xs = np.divmod(topo, colunas)
    contas = iguais(ys, xs)
    j = int(np.argmax(contas))  # o primeiro máximo: a primeira em ordem de leitura
    melhor = (int(contas[j]), int(ys[j]), int(xs[j]))
    m, a = max(minimo, melhor[0] / n), len(amostra)
    folga = a * (1 - m) + 3 * np.sqrt(a * m * (1 - m)) + 1
    ys, xs = np.nonzero(acertos >= a - folga)  # em ordem de leitura
    por_vez = max(1, 4_000_000 // (n * 3))
    for i in range(0, len(ys), por_vez):
        y, x = ys[i : i + por_vez], xs[i : i + por_vez]
        contas = iguais(y, x)
        j = int(np.argmax(contas))
        if (-contas[j], y[j], x[j]) < (-melhor[0], melhor[1], melhor[2]):
            melhor = (int(contas[j]), int(y[j]), int(x[j]))
        if melhor[0] == n and (melhor[1], melhor[2]) <= (y[-1], x[-1]):
            break  # nada passa de igual, e o que falta vem depois em ordem de leitura
    return None if melhor[0] / n < minimo else (melhor[2], melhor[1], melhor[0] / n)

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

    def memoria(self):
        """Os bytes de memória do PC."""
        estado = MEMORYSTATUSEX(dwLength=ctypes.sizeof(MEMORYSTATUSEX))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(estado))
        return estado.ullTotalPhys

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
        elif etapa["tipo"] == "roda":  # um clique da roda onde o cursor estiver: sem MOVER
            itens = [INPUT(type=0, value=INPUT_union(mi=MOUSEINPUT(0, 0, etapa["dy"] & 0xFFFFFFFF, RODA, 0, MARCA)))]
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

    def modos(self):
        """As resoluções [largura, altura] que o monitor principal aceita."""
        return [list(t) for t in sorted({(m.dmPelsWidth, m.dmPelsHeight) for m in _modos()}, reverse=True)]

    def monitores(self):
        return user32.GetSystemMetrics(SM_CMONITORS)

    def escala(self):
        """A escala do Windows no monitor principal, em %."""
        with pixels_fisicos():
            monitor = user32.MonitorFromPoint(wintypes.POINT(0, 0), MONITOR_PRINCIPAL)
            dpi_x, dpi_y = ctypes.c_uint(), ctypes.c_uint()
            if ctypes.windll.shcore.GetDpiForMonitor(monitor, 0, ctypes.byref(dpi_x), ctypes.byref(dpi_y)):
                return 100
        return round(dpi_x.value * 100 / 96)

    def trocar_resolucao(self, largura, altura):
        """Troca a resolução sem gravar no registro: o Windows a desfaz se o app morrer (ADR 0003)."""
        candidatos = [m for m in _modos() if (m.dmPelsWidth, m.dmPelsHeight) == (largura, altura)]
        if not candidatos:
            raise OSError(f"o monitor não aceita {largura}×{altura}")
        modo = max(candidatos, key=lambda m: (m.dmBitsPerPel, m.dmDisplayFrequency))
        modo.dmFields = DM_BITSPERPEL | DM_PELSWIDTH | DM_PELSHEIGHT | DM_DISPLAYFREQUENCY
        if codigo := user32.ChangeDisplaySettingsExW(None, ctypes.byref(modo), None, CDS_FULLSCREEN, None):
            raise OSError(f"o Windows não trocou a resolução para {largura}×{altura} (código {codigo})")
        time.sleep(ESPERA_DA_TROCA)  # o monitor fica preto enquanto se ajusta

    def restaurar_resolucao(self):
        """Volta à resolução guardada no registro, a de antes da troca."""
        user32.ChangeDisplaySettingsExW(None, None, None, 0, None)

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

    def guardar_print(self, arquivo):
        """Salva a tela inteira em PNG, no tamanho real. Devolve a área fotografada: [x, y, largura, altura]."""
        import clr  # demora para carregar e só serve aqui

        clr.AddReference("System.Drawing")
        from System.Drawing import Bitmap, Graphics
        from System.Drawing.Imaging import ImageFormat

        with pixels_fisicos():
            x, y, largura, altura = (user32.GetSystemMetrics(n) for n in (76, 77, 78, 79))
            tela = Bitmap(largura, altura)
            try:
                da_tela = Graphics.FromImage(tela)
                da_tela.CopyFromScreen(x, y, 0, 0, tela.Size)
                da_tela.Dispose()
                tela.Save(str(arquivo), ImageFormat.Png)
            finally:
                tela.Dispose()
        return [x, y, largura, altura]

    def recortar_tela(self, arquivo, area):
        """Salva em PNG, no tamanho real, a área [x, y, largura, altura] da tela de agora."""
        recorte = self._recorte(area)
        try:
            from System.Drawing.Imaging import ImageFormat

            recorte.Save(str(arquivo), ImageFormat.Png)
        finally:
            recorte.Dispose()

    def ler_texto(self, area):
        """O texto que o OCR do Windows lê na área [x, y, largura, altura] da tela de agora, ou na tela inteira (None), uma linha da tela por linha. Lança SemOcr sem o idioma."""
        return "\n".join(texto for texto, _ in self._ocr(area))

    def ler_linhas(self, area):
        """As linhas que o OCR do Windows lê na área [x, y, largura, altura] da tela de agora, ou na tela inteira (None), em ordem de leitura: cada uma
        é a lista das palavras dela, (texto, x, y, largura, altura), em pixels da tela. Lança SemOcr sem o idioma."""
        return [palavras for _, palavras in self._ocr(area)]

    def _ocr(self, area):
        """As linhas do OCR na área (None: a tela inteira): cada uma é (o texto dela como o OCR o dá, as palavras dela como em `ler_linhas`)."""
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "ocr.png"
            if area:
                self.recortar_tela(arquivo, area)
                x0, y0 = area[:2]
            else:
                x0, y0 = self.guardar_print(arquivo)[:2]  # a tela inteira pode começar fora de 0, 0 (um monitor à esquerda do principal)
            comando = base64.b64encode(OCR_DO_POWERSHELL.encode("utf-16-le")).decode()
            lido = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", comando],
                capture_output=True, stdin=subprocess.DEVNULL, timeout=30, creationflags=CREATE_NO_WINDOW, env=os.environ | {"CLICKER_OCR": str(arquivo)},
            )  # fmt: skip
        if lido.returncode == 3:
            raise SemOcr(SemOcr.MOTIVO)
        if lido.returncode:
            raise OSError(f"o OCR do Windows falhou: {lido.stderr.decode('utf-8', 'replace').strip()[:200]}")
        linhas = {}
        for registro in lido.stdout.decode("utf-8", "replace").splitlines():
            if registro.startswith("L\t"):  # o texto da linha vem antes das palavras dela
                _, n, texto = registro.split("\t", 2)
                linhas[n] = (texto, [])
            else:
                _, n, x, y, largura, altura, texto = registro.split("\t", 6)
                linhas[n][1].append((texto, x0 + int(x), y0 + int(y), int(largura), int(altura)))
        return list(linhas.values())

    def semelhanca(self, arquivo, area, tolerancia):
        """A fração (0 a 1) dos pixels da área [x, y, largura, altura] da tela de agora que diferem, em cada canal, no máximo `tolerancia`
        dos do PNG `arquivo`. Um PNG de outro tamanho que a área não se parece com nada: 0."""
        import clr  # demora para carregar e só serve aqui

        clr.AddReference("System.Drawing")
        from System.Drawing import Bitmap

        return self._semelhante(self._recorte(area), Bitmap(str(arquivo)), tolerancia)

    def semelhanca_do_print(self, arquivo, area, tolerancia, tirado):
        """Como `semelhanca`, mas `arquivo` é um print da tela inteira (`guardar_print`, que devolveu `tirado`): compara com a mesma área dele."""
        recorte = self._parte_do_print(arquivo, area, tirado)
        return self._semelhante(self._recorte(area), recorte, tolerancia) if recorte else 0.0

    def recortar_print(self, destino, arquivo, area, tirado):
        """Salva em PNG a área [x, y, largura, altura] da tela como estava no print da tela inteira `arquivo` (`guardar_print`, que devolveu `tirado`)."""
        if not (recorte := self._parte_do_print(arquivo, area, tirado)):
            raise OSError("a área marcada não cabe no print")
        try:
            from System.Drawing.Imaging import ImageFormat

            recorte.Save(str(destino), ImageFormat.Png)
        finally:
            recorte.Dispose()

    @staticmethod
    def _parte_do_print(arquivo, area, tirado):
        """Um Bitmap (que quem chama descarta) com a área do print, ou None se ela não cabe nele: a tela mudou de tamanho desde que ele foi tirado. A área está em
        coordenadas da tela e o print começa na origem da tela virtual (`tirado[:2]`), que pode ser negativa (um monitor à esquerda ou acima do principal)."""
        import clr  # demora para carregar e só serve aqui

        clr.AddReference("System.Drawing")
        from System.Drawing import Bitmap, Rectangle

        x, y, largura, altura = area
        print_ = Bitmap(str(arquivo))
        try:
            return print_.Clone(Rectangle(x - tirado[0], y - tirado[1], largura, altura), print_.PixelFormat)
        except Exception:
            return None
        finally:
            print_.Dispose()

    @staticmethod
    def _semelhante(agora, referencia, tolerancia):
        """A fração dos pixels dos dois Bitmaps (que a função descarta) que diferem no máximo `tolerancia` em cada canal; de tamanhos diferentes: 0."""
        try:
            if (agora.Width, agora.Height) != (referencia.Width, referencia.Height):
                return 0.0
            a, b = _pixels(agora), _pixels(referencia)
        finally:
            agora.Dispose()
            referencia.Dispose()
        iguais = sum(
            abs(a[i] - b[i]) <= tolerancia and abs(a[i + 1] - b[i + 1]) <= tolerancia and abs(a[i + 2] - b[i + 2]) <= tolerancia
            for i in range(0, len(a), 4)
        )
        return iguais / (len(a) // 4)

    def procurar_imagem(self, arquivo, area, tolerancia, minimo):
        """A melhor ocorrência do PNG `arquivo` em qualquer lugar da área [x, y, largura, altura] da tela de agora: (x, y, semelhança),
        com x e y do canto de cima à esquerda na tela, ou None se nenhuma chega a `minimo` (0 a 1). Veja `procurar`."""
        import clr  # demora para carregar e só serve aqui
        import numpy as np

        clr.AddReference("System.Drawing")
        from System.Drawing import Bitmap

        def matriz(imagem):  # BGR, linha a linha
            return np.frombuffer(_pixels(imagem), np.uint8).reshape(imagem.Height, imagem.Width, 4)[..., :3]

        agora, referencia = self._recorte(area), Bitmap(str(arquivo))
        try:
            achado = procurar(matriz(agora), matriz(referencia), tolerancia, minimo)
        finally:
            agora.Dispose()
            referencia.Dispose()
        return achado and (area[0] + achado[0], area[1] + achado[1], achado[2])

    @staticmethod
    def _recorte(area):
        """Um Bitmap (que quem chama descarta) com a área [x, y, largura, altura] da tela de agora."""
        import clr  # demora para carregar e só serve aqui

        clr.AddReference("System.Drawing")
        from System.Drawing import Bitmap, Graphics

        x, y, largura, altura = area
        recorte = Bitmap(largura, altura)
        try:
            desenho = Graphics.FromImage(recorte)
            with pixels_fisicos():
                desenho.CopyFromScreen(x, y, 0, 0, recorte.Size)
            desenho.Dispose()
        except Exception:
            recorte.Dispose()
            raise
        return recorte

    def posicao_do_cursor(self):
        """Onde o cursor está, em pixels da tela: (x, y)."""
        ponto = wintypes.POINT()
        with pixels_fisicos():
            if not user32.GetCursorPos(ctypes.byref(ponto)):
                raise OSError("o Windows não deu a posição do cursor")
        return ponto.x, ponto.y

    def cor_do_pixel(self, x, y):
        """A cor (r, g, b) do pixel da tela em (x, y)."""
        gdi32 = ctypes.windll.gdi32
        with pixels_fisicos():  # o ponto foi marcado em pixels físicos: com escala acima de 100%, outro contexto lê outro pixel
            contexto = user32.GetDC(None)
            try:
                cor = gdi32.GetPixel(contexto, x, y)
            finally:
                user32.ReleaseDC(None, contexto)
        if cor == 0xFFFFFFFF:  # CLR_INVALID: fora da tela
            raise OSError(f"o Windows não leu o pixel {x}, {y}")
        return cor & 0xFF, cor >> 8 & 0xFF, cor >> 16 & 0xFF

    def executaveis_abertos(self):
        """Os nomes (só o arquivo, como "notepad.exe") dos executáveis que têm janela visível, mesmo minimizada."""
        nomes, kernel32 = set(), ctypes.windll.kernel32
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def janela(hwnd, _):
            if user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd):  # sem título são janelas de apoio
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                processo = kernel32.OpenProcess(PROCESSO_LEITURA_LIMITADA, False, pid.value)
                if processo:
                    caminho, tamanho = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
                    if kernel32.QueryFullProcessImageNameW(processo, 0, caminho, ctypes.byref(tamanho)):
                        nomes.add(Path(caminho.value).name)
                    kernel32.CloseHandle(processo)
            return True

        user32.EnumWindows(janela, 0)
        return sorted(nomes)

    def documentos(self):
        """A pasta Documentos do usuário, onde quer que o Windows a tenha posto (OneDrive, outro disco)."""
        pasta = ctypes.c_wchar_p()
        # FOLDERID_DOCUMENTS
        guid = (ctypes.c_ubyte * 16).from_buffer_copy(bytes.fromhex("D0 9A D3 FD 8F 23 AF 46 AD B4 6C 85 48 03 69 C7".replace(" ", "")))
        if ctypes.windll.shell32.SHGetKnownFolderPath(guid, 0, None, ctypes.byref(pasta)):
            raise OSError("o Windows não disse onde ficam os Documentos")
        try:
            return Path(pasta.value)
        finally:
            ctypes.windll.ole32.CoTaskMemFree(pasta)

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
