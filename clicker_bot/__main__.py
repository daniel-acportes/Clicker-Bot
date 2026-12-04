import ctypes
import json
import time
import winreg
import winsound
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from pathlib import Path

import webview

from clicker_bot.app import App
from clicker_bot.dispositivo import Dispositivo

RAIZ = Path(__file__).parent.parent
SW_MINIMIZE, SW_SHOWMINNOACTIVE = 6, 7
WM_SYSCOMMAND, SC_RESTORE = 0x0112, 0xF120


def cor_de_fundo(modo):
    """Cor da janela antes da primeira pintura, para não piscar no tema errado.
    Só o modo "sistema" depende do Windows."""
    if modo != "sistema":
        return "#ECECEC" if modo == "claro" else "#202020"
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        ) as chave:
            claro = winreg.QueryValueEx(chave, "AppsUseLightTheme")[0]
    except OSError:
        claro = False
    return "#ECECEC" if claro else "#202020"


def bipe(frequencia):
    with suppress(RuntimeError):  # sem saída de som, o app continua
        winsound.Beep(frequencia, 120)


def mostrar(evento, dados):
    user32, alca = ctypes.windll.user32, janela.native.Handle.ToInt32()
    if evento == "atalho":  # só a página precisa saber: sem som e sem mexer na janela
        pass
    elif evento == "inicio":
        # O minimizar comum ativa outra janela mesmo quando o app não está na frente.
        na_frente = user32.GetForegroundWindow() == alca
        user32.ShowWindow(alca, SW_MINIMIZE if na_frente else SW_SHOWMINNOACTIVE)
        bipe(880)
    else:
        if evento == "fim":
            bipe(587)
        if user32.IsIconic(alca):  # em uma janela maximizada, restaurar a diminuiria
            # Restaurar com ShowWindow a partir desta thread deixa o WebView2 em branco e sem cliques.
            user32.SendMessageW(alca, WM_SYSCOMMAND, SC_RESTORE, 0)
        user32.SetForegroundWindow(alca)
    janela.run_js(f"aoNotificar({json.dumps(evento)}, {json.dumps(dados)})")


def mostrar_com_tema():
    """O WebView2 pinta um fundo próprio antes da página: a janela só aparece depois do tema."""
    limite = time.monotonic() + 3
    while time.monotonic() < limite and not janela.evaluate_js("!!document.documentElement.dataset.theme"):
        time.sleep(0.02)
    time.sleep(0.1)  # tempo de a página pintar
    janela.show()


fila = ThreadPoolExecutor(1)
app = App(Dispositivo(), RAIZ, lambda evento, dados=None: fila.submit(mostrar, evento, dados))
janela = webview.create_window(
    "Clicker-Bot",
    str(RAIZ / "clicker_bot" / "ui" / "index.html"),
    js_api=app,
    width=1000,
    height=720,
    background_color=cor_de_fundo(app.tema()["modo"]),
    hidden=True,
)
janela.events.loaded += mostrar_com_tema
janela.events.closing += app.fechar
janela.events.restored += app.janela_voltou
janela.events.maximized += app.janela_voltou
webview.start()
