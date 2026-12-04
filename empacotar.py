"""Gera o instalador em dist/. Precisa do Inno Setup 6. Rode na raiz: .venv\\Scripts\\python empacotar.py"""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from clicker_bot import VERSAO

RAIZ = Path(__file__).parent
INSTALADOR = RAIZ / "dist" / f"Clicker-Bot-{VERSAO}.exe"


def empacotar():
    pacote = RAIZ / "clicker_bot"
    with TemporaryDirectory() as pasta:
        subprocess.run(
            [sys.executable, "-m", "PyInstaller", "--windowed", "--name", "Clicker-Bot"]
            + ["--icon", pacote / "icone.ico", "--add-data", f"{pacote / 'ui'};clicker_bot/ui", "--paths", RAIZ]
            + ["--distpath", pasta, "--workpath", f"{pasta}/build", "--specpath", pasta, pacote / "__main__.py"],
            check=True,
        )
        inno = Path(os.environ["LOCALAPPDATA"], "Programs", "Inno Setup 6", "ISCC.exe")
        programa = Path(pasta, "Clicker-Bot")
        subprocess.run([inno, "/Q", f"/DVERSAO={VERSAO}", f"/DPROGRAMA={programa}", RAIZ / "instalador.iss"], check=True)
    return INSTALADOR


if __name__ == "__main__":
    print(empacotar())
