"""O catálogo do motor, do transcritor (ADRs 0010 e 0011) e dos modelos do bloco AI, e os downloads deles para a pasta `modelos` dos dados do app."""

import errno
import shutil
import time
import zipfile
from contextlib import suppress
from http.client import HTTPException
from threading import Event, Thread
from urllib.request import urlopen

from clicker_bot import atualizacao
from clicker_bot.historico import apagar_pasta

MOTOR = "motor-b13714"  # a pasta leva a versão: trocar de motor baixa de novo
_HF = "https://huggingface.co/"
_MOTOR = {"nome": "motor.zip", "url": "https://github.com/ggml-org/llama.cpp/releases/download/b13714/llama-b13714-bin-win-vulkan-x64.zip",
          "tamanho": 31191817, "sha256": "30a96b8e4fdcbe33ad5b5b9fb23be2562c5d8f5371afb90e4247ec4ebe0d58e1"}
_PADDLE = _HF + "PaddlePaddle/PaddleOCR-VL-1.8-GGUF/resolve/160d75aebaf1c56c6bd3b8b195e14d2a2b9b52a2/"
TRANSCRITOR = "transcritor"
CATALOGO = {  # os arquivos de cada item, que se baixa e apaga sozinho; endereços com revisão fixa, e o `.zip` é o motor, de que todos precisam
    TRANSCRITOR: [
        _MOTOR,
        {"nome": "PaddleOCR-VL-1.8-GGUF.gguf", "url": _PADDLE + "PaddleOCR-VL-1.8-GGUF.gguf",
         "tamanho": 935768736, "sha256": "01583c92c074f87c87b6b79f40097848fdc79c752eb312dd77dfed4af61414ac"},
        {"nome": "PaddleOCR-VL-1.8-GGUF-mmproj.gguf", "url": _PADDLE + "PaddleOCR-VL-1.8-GGUF-mmproj.gguf",
         "tamanho": 881770560, "sha256": "7562bdda11508e21e988791409a01b2e65a7e7dd97d8ecd5baec475ec76ab567"},
    ],
    "qwen3.5-9b": [
        _MOTOR,
        {"nome": "Qwen_Qwen3.5-9B-Q4_K_M.gguf",
         "url": _HF + "bartowski/Qwen_Qwen3.5-9B-GGUF/resolve/182be2fd6c7bc44887d88a91cb03ff009cc9f549/Qwen_Qwen3.5-9B-Q4_K_M.gguf",
         "tamanho": 6169341984, "sha256": "d784ce9eda1a5a7b51e8f705a9e6310844bf4f173654d115823c775fdea56d43"},
    ],
    "qwen3.5-4b": [
        _MOTOR,
        {"nome": "Qwen_Qwen3.5-4B-Q4_K_M.gguf",
         "url": _HF + "bartowski/Qwen_Qwen3.5-4B-GGUF/resolve/4168f45a16a1290d65a4ec0fa312ae917a4c15d6/Qwen_Qwen3.5-4B-Q4_K_M.gguf",
         "tamanho": 3013027808, "sha256": "13c16f426047e2de38cd075bdade4a7bcbc8c774384876f677740cda65f8a983"},
    ],
    "gpt-oss-20b": [
        _MOTOR,
        {"nome": "gpt-oss-20b-MXFP4.gguf",
         "url": _HF + "ggml-org/gpt-oss-20b-GGUF/resolve/41e8a94d15d62070b36cf4553a0250717ecf46b8/gpt-oss-20b-MXFP4.gguf",
         "tamanho": 12109566624, "sha256": "27cd6c432c7672cb812a92f611cf3ba7bbc35928262bb1e1253ff4ee6ae35901"},
    ],
}  # fmt: skip
# Os modelos do bloco AI, na ordem da tela: `raciocinio` são os níveis que cada um aceita (o primeiro é o padrão).
MODELOS = {
    "qwen3.5-9b": {"nome": "Qwen3.5 9B", "recomendado": True, "sobre": "Acerta bem e pesa metade do gpt-oss-20b.", "raciocinio": ["ligado"]},
    "qwen3.5-4b": {"nome": "Qwen3.5 4B", "recomendado": False, "sobre": "Mais leve e mais rápido, mas acerta menos.", "raciocinio": ["ligado"]},
    "gpt-oss-20b": {"nome": "gpt-oss-20b", "recomendado": False, "sobre": "Acertou um pouco mais nos nossos testes, mas ocupa quase toda a memória de um PC com 16 GB. Deixa escolher quanto ele raciocina.", "raciocinio": ["baixo", "medio", "alto"]},
}
NIVEIS = {"baixo": "low", "medio": "medium", "alto": "high"}


def raciocinio(modelo, nivel=None):
    """As opções que o motor passa ao `modelo` para raciocinar no `nivel` (None: desligado). O gpt-oss não desliga: fica no Baixo."""
    return {"reasoning_effort": NIVEIS.get(nivel, "low")} if "baixo" in MODELOS[modelo]["raciocinio"] else {"enable_thinking": nivel is not None}


RESTO_DO_PC = 4_000_000_000  # shortcut: a memória que o Windows e os outros programas usam é estimada, e a da placa de vídeo não conta; medir as duas se o aviso errar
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
    """O estado, o download (numa thread, que continua um parcial) e a remoção. `ao_mudar()` é chamado a cada mudança."""

    def __init__(self, pasta, abrir=urlopen, ao_mudar=lambda: None, catalogo=CATALOGO):
        self._pasta, self._abrir, self._ao_mudar, self._catalogo = pasta, abrir, ao_mudar, catalogo
        self.motor = pasta / MOTOR
        self._baixando, self._cancelar = None, Event()  # o item que está baixando: um por vez, porque o motor é o mesmo
        self._progresso, self._erros = 0, {}

    def arquivos(self, item):
        """Os arquivos do modelo de `item`, na ordem do catálogo: no transcritor, o modelo e o projetor de imagens."""
        return tuple(self._pasta / a["nome"] for a in self._catalogo[item] if not a["nome"].endswith(".zip"))

    def estado(self, item):
        """{"estado": "nao_baixado" | "baixando" | "pronto" | "erro", "progresso", "tamanho" (o download todo), "ocupa" (o que apagar libera), "erro"}."""
        erro = self._erros.get(item, "")
        como = "baixando" if self._baixando == item else "pronto" if self.pronto(item) else "erro" if erro else "nao_baixado"
        return {"estado": como, "progresso": self._progresso if self._baixando == item else 0, "tamanho": sum(a["tamanho"] for a in self._catalogo[item]),
                "ocupa": self._ocupa(item), "erro": erro}

    def pronto(self, item):
        return all(map(self._pronto, self._catalogo[item]))

    def em_uso(self, preferido, itens):
        """O `preferido`, se está baixado; senão, o que foi baixado há mais tempo entre `itens`. None: nenhum."""
        prontos = [i for i in itens if self.pronto(i)]
        if preferido in prontos:
            return preferido
        with suppress(OSError):
            return min(prontos, key=lambda i: self.arquivos(i)[0].stat().st_mtime, default=None)
        return None

    def _no_disco(self, item):
        """Os arquivos de `item` e os parciais deles que existem, sem o motor."""
        return [a for arquivo in self.arquivos(item) for a in (arquivo, arquivo.with_name(arquivo.name + ".part")) if a.is_file()]

    def _sozinho(self, item):
        """Nenhum outro item está no disco: apagar este leva o motor junto."""
        return not any(self._no_disco(outro) for outro in self._catalogo if outro != item)

    def _ocupa(self, item):
        with suppress(OSError):
            arquivos = [a for a in self._pasta.rglob("*") if a.is_file()] if self._sozinho(item) else self._no_disco(item)
            return sum(a.stat().st_size for a in arquivos)
        return 0

    def _pronto(self, a):
        """O arquivo conferido: só ganha o nome final depois do SHA-256, então basta o nome e o tamanho (não relê gigabytes)."""
        if a["nome"].endswith(".zip"):
            return (self.motor / ARQUIVOS_DO_MOTOR).is_file()
        with suppress(OSError):
            return (self._pasta / a["nome"]).stat().st_size == a["tamanho"]
        return False

    def baixar(self, item):
        """Começa a baixar o que falta de `item`. Devolve o motivo, se não dá para começar."""
        if self._baixando == item:
            return None
        if self._baixando:
            return "Já há um download em andamento. Espere terminar ou cancele-o."
        falta = 0
        for a in self._catalogo[item]:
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
        self._erros.pop(item, None)
        self._baixando, self._progresso = item, 0
        self._ao_mudar()
        Thread(target=self._rodar, args=[item], daemon=True).start()

    def cancelar(self):
        self._cancelar.set()  # o parcial fica: baixar de novo continua dele

    def apagar(self, item):
        """Apaga o que é só de `item`, com os parciais, e o motor, se nenhum outro ficou. Devolve o motivo, se não der."""
        if self._baixando:
            return "Cancele o download antes de apagar."
        if self._sozinho(item):
            apagar_pasta(self._pasta)
        for arquivo in self._no_disco(item):
            with suppress(OSError):
                arquivo.unlink()
        self._erros.pop(item, None)
        self._ao_mudar()
        if self._no_disco(item) or self._sozinho(item) and self._pasta.exists():
            return "Não foi possível apagar todos os arquivos. Feche o que os estiver usando e tente de novo."

    def _rodar(self, item):
        total, feito = sum(a["tamanho"] for a in self._catalogo[item]), 0
        atual = None

        def progresso(porcento, a):
            novo = (feito + porcento * a["tamanho"] // 100) * 100 // total
            if novo > self._progresso:
                self._progresso = novo
                self._ao_mudar()

        try:
            for atual in self._catalogo[item]:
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
            self._erros[item] = f"O arquivo {atual['nome']} veio diferente do esperado e foi apagado. Baixe de novo."
        except (OSError, HTTPException) as erro:
            self._erros[item] = ("O disco encheu durante o download. Libere espaço e baixe de novo para continuar." if getattr(erro, "errno", None) == errno.ENOSPC
                                 else "O Windows não deixou gravar na pasta dos modelos. Feche o que a estiver usando e baixe de novo para continuar." if isinstance(erro, PermissionError)
                                 else "A internet caiu ou o servidor não respondeu. Baixe de novo para continuar de onde parou.")
        finally:
            self._baixando = None
            self._ao_mudar()

    def _extrair(self, pacote):
        """Extrai o motor já conferido numa pasta à parte, que só vira a do motor quando completa."""
        destino = self.motor.with_name(MOTOR + ".part")
        apagar_pasta(destino)
        with zipfile.ZipFile(pacote) as z:
            raiz = destino.resolve()
            if any(not (raiz / nome).resolve().is_relative_to(raiz) for nome in z.namelist()):
                raise ValueError("o pacote do motor tem um caminho que sai da pasta")
            z.extractall(destino)
        apagar_pasta(self.motor)
        trocar_nome(destino, self.motor)
        pacote.unlink()
