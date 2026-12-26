"""Versão nova do app nas releases do GitHub."""

import hashlib
import json
import re
from http.client import HTTPException
from urllib.request import Request, urlopen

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


class ArquivoDiferente(OSError):
    """O que veio não tem o SHA-256 publicado."""


class Cancelado(Exception):
    pass


def baixar(nova, destino, progresso, abrir=urlopen, retomar=False, cancelado=lambda: False):
    """Baixa `nova` ({"url", "sha256", "tamanho"}) em `destino`, chamando `progresso` com a porcentagem. Lança um erro se falhar ou vier diferente.
    Com `retomar`, continua um `destino` parcial (pede o resto ao servidor; se ele não aceitar, recomeça) e uma interrupção lança OSError,
    deixando o parcial. `cancelado()` verdadeiro lança Cancelado."""
    hash_, baixado, porcento = hashlib.sha256(), 0, -1
    if retomar and destino.is_file() and destino.stat().st_size <= nova["tamanho"]:
        with open(destino, "rb") as antes:
            while bloco := antes.read(1 << 20):
                hash_.update(bloco)
                baixado += len(bloco)
    if not baixado or baixado < nova["tamanho"]:
        url = Request(nova["url"], headers={"Range": f"bytes={baixado}-"}) if baixado else nova["url"]
        with abrir(url, timeout=30) as resposta:
            if baixado and getattr(resposta, "status", None) != 206:
                hash_, baixado = hashlib.sha256(), 0
            with open(destino, "ab" if baixado else "wb") as saida:
                while bloco := resposta.read(1 << 16):
                    if cancelado():
                        raise Cancelado
                    saida.write(bloco)
                    hash_.update(bloco)
                    baixado += len(bloco)
                    if (agora := min(100, baixado * 100 // max(1, nova["tamanho"]))) != porcento:
                        porcento = agora
                        progresso(porcento)
    if retomar and baixado < nova["tamanho"]:
        raise OSError("o download foi interrompido")
    if hash_.hexdigest() != nova["sha256"]:
        raise ArquivoDiferente("o arquivo baixado não é o publicado")
