"""Versão nova do app nas releases do GitHub."""

import hashlib
import json
import re
from http.client import HTTPException
from urllib.request import urlopen

ULTIMA = "https://api.github.com/repos/daniel-acportes/Clicker-Bot/releases/latest"


def numero(versao):
    return tuple(int(n) for n in versao.split("."))


def procurar(atual, abrir=urlopen):
    """{"versao", "url", "sha256", "tamanho"} da última release se for mais nova que `atual`; senão, ou se algo falhar, None."""
    try:
        with abrir(ULTIMA, timeout=15) as resposta:
            release = json.load(resposta)
        versao = re.fullmatch(r"v?(\d+(?:\.\d+)*)", release["tag_name"])[1]
        arquivo = next(a for a in release["assets"] if a["name"].endswith(".exe"))
        sha256 = re.fullmatch(r"sha256:([0-9a-f]{64})", arquivo["digest"])[1]
        if numero(versao) > numero(atual):
            return {"versao": versao, "url": arquivo["browser_download_url"], "sha256": sha256, "tamanho": int(arquivo["size"])}
    except (OSError, HTTPException, ValueError, KeyError, TypeError, StopIteration):  # sem internet ou resposta inesperada
        pass


def baixar(nova, destino, progresso, abrir=urlopen):
    """Baixa o instalador em `destino`, chamando `progresso` com a porcentagem. Lança um erro se falhar ou vier diferente."""
    hash_, baixado, porcento = hashlib.sha256(), 0, -1
    with abrir(nova["url"], timeout=30) as resposta, open(destino, "wb") as saida:
        while bloco := resposta.read(1 << 16):
            saida.write(bloco)
            hash_.update(bloco)
            baixado += len(bloco)
            if (agora := min(100, baixado * 100 // max(1, nova["tamanho"]))) != porcento:
                porcento = agora
                progresso(porcento)
    if hash_.hexdigest() != nova["sha256"]:
        raise OSError("o arquivo baixado não é o publicado")
