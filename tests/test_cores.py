import re
from pathlib import Path

import pytest

UI = Path(__file__).parent.parent / "clicker_bot" / "ui"
COR = re.compile(
    r"#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b|\b(?:rgb|hsl)a?\(\s*\d[^)]*\)"
    r"|(?<![-\w])(?:white|black|gr[ae]y|red|green|blue|yellow|orange)(?![-\w])",
    re.I,
)
PERMITIDAS = re.compile(
    r"rgba\(0, ?0, ?0, ?[^)]+\)"  # sombras pretas translúcidas
    r"|#e5484d\b"  # vermelho de perigo
    r'|<div class="cores">.*?</div>'  # paleta oferecida no modal de temas
    r"|como #3b7ef0",  # exemplo no texto do modal de temas
    re.S,
)


def cores_fixas(texto):
    return COR.findall(PERMITIDAS.sub("", texto))


@pytest.mark.parametrize("arquivo", ["style.css", "index.html", *(js.name for js in UI.glob("*.js"))])
def test_toda_cor_da_interface_vem_dos_tokens(arquivo):
    assert cores_fixas((UI / arquivo).read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("cor", ["#abc", "#12345678", "rgb(1, 2, 3)", "rgba(255, 255, 255, .5)", "hsl(10 20% 30%)", "white"])
def test_cor_fixa_e_encontrada(cor):
    assert cores_fixas(f"a {{ color: {cor}; box-shadow: 0 0 9px rgba(0, 0, 0, .5); }}") == [cor]
