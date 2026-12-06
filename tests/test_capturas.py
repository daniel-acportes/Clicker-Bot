import re

from capturas import JANELAS, TELAS
from conftest import PAGINA, PAGINA_DO_EDITOR


def test_toda_janela_tem_print():
    """Janela nova: ponha em TELAS os passos que a abrem e em JANELAS o nome da tela."""
    janelas = [j for pagina in (PAGINA, PAGINA_DO_EDITOR) for j in re.findall(r'<dialog id="([^"]+)"', pagina.read_text(encoding="utf-8"))]
    assert sorted(JANELAS) == sorted(janelas)
    assert set(JANELAS.values()) <= set(TELAS)
