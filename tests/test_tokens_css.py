"""Toda variável CSS usada na interface existe: um var(--nome) sem definição deixa a cor ou a medida vazia sem erro nenhum."""
import re
from pathlib import Path

UI = Path(__file__).resolve().parent.parent / "clicker_bot" / "ui"


def test_toda_variavel_css_usada_esta_definida():
    arquivos = [p for p in UI.iterdir() if p.suffix in (".css", ".js", ".html")]
    texto = "\n".join(p.read_text(encoding="utf-8") for p in arquivos)
    usadas = set(re.findall(r"var\(\s*(--[\w-]+)", texto))
    # definida num bloco CSS ("--nome:") ou pelo JS (setProperty("--nome", ...))
    definidas = set(re.findall(r"(--[\w-]+)\s*:", texto)) | set(
        re.findall(r"""setProperty\(\s*['"`](--[\w-]+)""", texto))
    assert usadas - definidas == set()
