"""Roda só os testes ligados aos arquivos do commit. A suíte inteira roda na main e antes do push dela (pre-push)."""

import subprocess
import sys
from pathlib import Path

TESTES = Path("tests")
MUDAM_TUDO = {"conftest.py", "pytest.ini", "requirements.txt"}
DAS_TRES_JANELAS = {"base.js", "aparencia.js", "tokens.css"}  # a principal, o editor e a de marcar carregam estes


def escolher(arquivos):
    """Os testes a rodar: [tests] é a suíte inteira, e [] é nenhum."""
    escolhidos = set()
    for arquivo in map(Path, arquivos):
        if arquivo.name in MUDAM_TUDO or arquivo.parts[0] == ".githooks":
            return [TESTES]
        if arquivo.parts[0] == "clicker_bot":  # os testes sem navegador, que são rápidos
            escolhidos |= {t for t in TESTES.glob("test_*.py") if not t.name.startswith("test_tela")}
        if arquivo.parts[:2] == ("clicker_bot", "ui"):  # historico.js: test_tela_historico*.py
            telas = set(TESTES.glob("test_tela*.py"))
            if arquivo.name in DAS_TRES_JANELAS:
                escolhidos |= telas
            else:  # sem testes com o nome dele (index.html, comum.js, style.css...), toda a janela principal o usa
                tela = "editor" if arquivo.stem.startswith("editor_") else arquivo.stem  # os editor_*.js são pedaços de um script só
                escolhidos |= set(TESTES.glob(f"test_tela_{tela}*.py")) or {t for t in telas if not t.name.startswith(("test_tela_editor", "test_tela_marcar"))}
        if arquivo.parent == TESTES:  # capturas.py: test_capturas.py
            escolhidos.add(TESTES / f"test_{arquivo.name.removeprefix('test_')}")
    return sorted(t for t in escolhidos if t.exists())


if __name__ == "__main__":
    git = lambda *args: subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.splitlines()  # noqa: E731
    testes = [TESTES] if git("branch", "--show-current") == ["main"] else escolher(git("diff", "--cached", "--name-only"))
    if testes:
        sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q", "-x", "-n", "4", *testes]))
