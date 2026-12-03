import winreg
from pathlib import Path

import webview

from clicker_bot.app import App

RAIZ = Path(__file__).parent.parent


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


app = App(None, RAIZ)
webview.create_window(
    "Clicker-Bot",
    str(RAIZ / "clicker_bot" / "ui" / "index.html"),
    js_api=app,
    width=1000,
    height=720,
    background_color=cor_de_fundo(),
)
webview.start()
