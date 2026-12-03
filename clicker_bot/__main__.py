import ctypes
import json
import winreg
import winsound
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import webview

from clicker_bot.app import App
from clicker_bot.dispositivo import Dispositivo

RAIZ = Path(__file__).parent.parent
SW_MINIMIZE, SW_SHOWMINNOACTIVE, SW_RESTORE = 6, 7, 9


def cor_de_fundo():
    """Cor da janela antes da primeira pintura, para não piscar no tema errado."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        ) as chave:
            claro = winreg.QueryValueEx(chave, "AppsUseLightTheme")[0]
    except OSError:
        claro = False
    return "#ECECEC" if claro else "#202020"


def mostrar(evento, dados):
    user32, alca = ctypes.windll.user32, janela.native.Handle.ToInt32()
    if evento == "atalho":  # só a página precisa saber: sem som e sem mexer na janela
        pass
    elif evento == "inicio":
        winsound.Beep(880, 120)
        # O minimizar comum ativa outra janela mesmo quando o app não está na frente.
        na_frente = user32.GetForegroundWindow() == alca
        user32.ShowWindow(alca, SW_MINIMIZE if na_frente else SW_SHOWMINNOACTIVE)
    else:
        if evento == "fim":
            winsound.Beep(587, 120)
        if user32.IsIconic(alca):  # em uma janela maximizada, restaurar a diminuiria
            user32.ShowWindow(alca, SW_RESTORE)
        user32.SetForegroundWindow(alca)
    janela.run_js(f"aoNotificar({json.dumps(evento)}, {json.dumps(dados)})")


fila = ThreadPoolExecutor(1)
app = App(Dispositivo(), RAIZ, lambda evento, dados=None: fila.submit(mostrar, evento, dados))
janela = webview.create_window(
    "Clicker-Bot",
    str(RAIZ / "clicker_bot" / "ui" / "index.html"),
    js_api=app,
    width=1000,
    height=720,
    background_color=cor_de_fundo(),
)
janela.events.closing += app.fechar
webview.start()
