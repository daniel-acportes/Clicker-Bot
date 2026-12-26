"""O catálogo do motor e do transcritor (ADRs 0010 e 0011) e os downloads deles para a pasta `modelos` dos dados do app."""

import errno
import shutil
import time
import zipfile
from contextlib import suppress
from http.client import HTTPException
from threading import Event, Thread
from urllib.request import urlopen

from clicker_bot import atualizacao

MOTOR = "motor-b13714"  # a pasta leva a versão: trocar de motor baixa de novo
_HF = "https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8-GGUF/resolve/160d75aebaf1c56c6bd3b8b195e14d2a2b9b52a2/"
CATALOGO = [  # endereços com revisão fixa; o `.zip` é o motor
    {"nome": "motor.zip", "url": "https://github.com/ggml-org/llama.cpp/releases/download/b13714/llama-b13714-bin-win-vulkan-x64.zip",
     "tamanho": 31191817, "sha256": "30a96b8e4fdcbe33ad5b5b9fb23be2562c5d8f5371afb90e4247ec4ebe0d58e1"},
    {"nome": "PaddleOCR-VL-1.8-GGUF.gguf", "url": _HF + "PaddleOCR-VL-1.8-GGUF.gguf",
     "tamanho": 935768736, "sha256": "01583c92c074f87c87b6b79f40097848fdc79c752eb312dd77dfed4af61414ac"},
    {"nome": "PaddleOCR-VL-1.8-GGUF-mmproj.gguf", "url": _HF + "PaddleOCR-VL-1.8-GGUF-mmproj.gguf",
     "tamanho": 881770560, "sha256": "7562bdda11508e21e988791409a01b2e65a7e7dd97d8ecd5baec475ec76ab567"},
]
FOLGA = 300_000_000  # o motor extraído, e um pouco para o Windows
ARQUIVOS_DO_MOTOR = "llama-server.exe"
ESPERA_DO_ANTIVIRUS = 30  # segundos: ele segura por uns 2 s os .exe recém-extraídos, e trocar o nome é recusado


def trocar_nome(origem, destino):
    fim = time.monotonic() + ESPERA_DO_ANTIVIRUS
    while True:
        try:
            return origem.replace(destino)
        except PermissionError:
            if time.monotonic() >= fim:
                raise
            time.sleep(0.2)


class Modelos:
    """O estado, o download (numa thread, que continua um parcial) e a remoção. `ao_mudar(estado)` é chamado a cada mudança."""

    def __init__(self, pasta, abrir=urlopen, ao_mudar=lambda estado: None, catalogo=CATALOGO):
        self._pasta, self._abrir, self._ao_mudar, self._catalogo = pasta, abrir, ao_mudar, catalogo
        self.motor = pasta / MOTOR
        self.transcritor = tuple(pasta / a["nome"] for a in catalogo if not a["nome"].endswith(".zip"))  # o modelo e o projetor de imagens
        self._baixando, self._cancelar = False, Event()
        self._progresso, self._erro = 0, ""

    def estado(self):
        """{"estado": "nao_baixado" | "baixando" | "pronto" | "erro", "progresso", "tamanho" (o download todo), "ocupa", "erro"}."""
        ocupa = 0
        with suppress(OSError):
            ocupa = sum(a.stat().st_size for a in self._pasta.rglob("*") if a.is_file())
        como = "baixando" if self._baixando else "pronto" if all(map(self._pronto, self._catalogo)) else "erro" if self._erro else "nao_baixado"
        return {"estado": como, "progresso": self._progresso, "tamanho": sum(a["tamanho"] for a in self._catalogo), "ocupa": ocupa, "erro": self._erro}

    def pronto(self):
        return all(map(self._pronto, self._catalogo))

    def _pronto(self, a):
        """O arquivo conferido: só ganha o nome final depois do SHA-256, então basta o nome e o tamanho (não relê gigabytes)."""
        if a["nome"].endswith(".zip"):
            return (self.motor / ARQUIVOS_DO_MOTOR).is_file()
        with suppress(OSError):
            return (self._pasta / a["nome"]).stat().st_size == a["tamanho"]
        return False

    def baixar(self):
        """Começa a baixar o que falta. Devolve o motivo, se não dá para começar."""
        if self._baixando:
            return None
        falta = 0
        for a in self._catalogo:
            if not self._pronto(a):
                parcial = self._pasta / f"{a['nome']}.part"
                falta += a["tamanho"] - (parcial.stat().st_size if parcial.is_file() else 0)
        try:
            self._pasta.mkdir(parents=True, exist_ok=True)
            livre = shutil.disk_usage(self._pasta).free
        except OSError:
            return "Não foi possível criar a pasta dos modelos."
        if livre < falta + FOLGA:
            return f"Falta espaço em disco: são precisos {(falta + FOLGA) / 1e9:.1f} GB livres.".replace(".", ",", 1)
        self._cancelar.clear()
        self._baixando, self._erro, self._progresso = True, "", 0
        self._ao_mudar(self.estado())
        Thread(target=self._rodar, daemon=True).start()

    def cancelar(self):
        self._cancelar.set()  # o parcial fica: baixar de novo continua dele

    def apagar(self):
        """Apaga o motor, o transcritor e os parciais. Devolve o motivo, se não der."""
        if self._baixando:
            return "Cancele o download antes de apagar."
        shutil.rmtree(self._pasta, ignore_errors=True)
        self._erro = ""
        self._ao_mudar(self.estado())
        if self._pasta.exists():
            return "Não foi possível apagar todos os arquivos. Feche o que os estiver usando e tente de novo."

    def _rodar(self):
        total, feito = sum(a["tamanho"] for a in self._catalogo), 0
        atual = None

        def progresso(porcento, a):
            novo = (feito + porcento * a["tamanho"] // 100) * 100 // total
            if novo > self._progresso:
                self._progresso = novo
                self._ao_mudar(self.estado())

        try:
            for atual in self._catalogo:
                if not self._pronto(atual):
                    parcial = self._pasta / f"{atual['nome']}.part"
                    atualizacao.baixar(atual, parcial, lambda p: progresso(p, atual), self._abrir, retomar=True, cancelado=self._cancelar.is_set)
                    if atual["nome"].endswith(".zip"):
                        self._extrair(parcial)
                    else:
                        trocar_nome(parcial, self._pasta / atual["nome"])
                feito += atual["tamanho"]
                progresso(0, {"tamanho": 0})
        except atualizacao.Cancelado:
            pass
        except (atualizacao.ArquivoDiferente, ValueError, zipfile.BadZipFile):
            with suppress(OSError):
                (self._pasta / f"{atual['nome']}.part").unlink()
            self._erro = f"O arquivo {atual['nome']} veio diferente do esperado e foi apagado. Baixe de novo."
        except (OSError, HTTPException) as erro:
            self._erro = ("O disco encheu durante o download. Libere espaço e baixe de novo para continuar." if getattr(erro, "errno", None) == errno.ENOSPC
                          else "O Windows não deixou gravar na pasta dos modelos. Feche o que a estiver usando e baixe de novo para continuar." if isinstance(erro, PermissionError)
                          else "A internet caiu ou o servidor não respondeu. Baixe de novo para continuar de onde parou.")
        finally:
            self._baixando = False
            self._ao_mudar(self.estado())

    def _extrair(self, pacote):
        """Extrai o motor já conferido numa pasta à parte, que só vira a do motor quando completa."""
        destino = self.motor.with_name(MOTOR + ".part")
        shutil.rmtree(destino, ignore_errors=True)
        with zipfile.ZipFile(pacote) as z:
            raiz = destino.resolve()
            if any(not (raiz / nome).resolve().is_relative_to(raiz) for nome in z.namelist()):
                raise ValueError("o pacote do motor tem um caminho que sai da pasta")
            z.extractall(destino)
        shutil.rmtree(self.motor, ignore_errors=True)
        trocar_nome(destino, self.motor)
        pacote.unlink()
