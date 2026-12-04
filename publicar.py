"""Monta o instalador e o publica como release no GitHub. Só rode quando o usuário mandar publicar.

Antes: aumente VERSAO em clicker_bot/__init__.py, faça o commit e envie ao GitHub.
"""

import subprocess

from clicker_bot import VERSAO
from empacotar import empacotar


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


if git("status", "--porcelain"):
    raise SystemExit("Há mudanças sem commit: o instalador não seria o do GitHub.")
commit = git("rev-parse", "HEAD")
git("fetch", "-q")
if not git("branch", "-r", "--contains", commit):
    raise SystemExit("Envie o commit ao GitHub antes de publicar.")
subprocess.run(
    ["gh", "release", "create", f"v{VERSAO}", empacotar(), "--target", commit, "--title", f"Clicker-Bot {VERSAO}", "--generate-notes"],
    check=True,
)
