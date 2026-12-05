import re

from capturas import JANELAS, TELAS
from conftest import PAGINA


def test_toda_janela_tem_print():
    """Janela nova: ponha em TELAS os passos que a abrem e em JANELAS o nome da tela."""
    janelas = re.findall(r'<dialog id="([^"]+)"', PAGINA.read_text(encoding="utf-8"))
    assert sorted(JANELAS) == sorted(janelas)
    assert set(JANELAS.values()) <= set(TELAS)
