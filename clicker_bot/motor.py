"""O motor que roda os modelos (o llama-server do ADR 0010): abre o processo no primeiro uso, faz uma pergunta por vez e o fecha.
Esconde o processo, a porta, a chave e o HTTP."""

import base64
import ctypes
import json
import secrets
import socket
import subprocess
import time
from contextlib import suppress
from http.client import HTTPConnection, HTTPException
from os import environ
from queue import Empty, SimpleQueue
from threading import Thread

CONTEXTO = 16384  # tokens da imagem e da resposta: uma tela de 1920×1080 usa 1.230
CONTEXTO_DA_AI = 12288  # tokens por resposta do bloco AI: o texto mais longo (ai.MAX_LIDO), cheio de números, usa 9.300; mais do que isto deixou o Qwen3.5 9B mais lento
RESPOSTAS_JUNTAS = 3
RACIOCINIO = ["--reasoning-budget", "1500", "--reasoning-budget-message", " Já pensei o bastante; vou responder."]  # tokens: sem teto, o modelo pensa até acabar o prazo
MAX_RESPOSTA = 12000  # tokens: mais do que os 20.000 caracteres que o app guarda, e um modelo que se repete para aqui
MORRE_COM_O_APP = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE


class Interrompido(Exception):
    """Mandaram parar ou avançar no meio da pergunta."""


class PrazoEsgotado(Exception):
    """A resposta não chegou no prazo."""


class TextoLongo(Exception):
    """A pergunta não cabe no contexto do modelo."""


class ErroNoMotor(RuntimeError):
    """O motor não abriu, fechou no meio ou recusou a pergunta."""


class LimitesDoGrupo(ctypes.Structure):  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    _fields_ = [
        ("tempos", ctypes.c_int64 * 2), ("LimitFlags", ctypes.c_uint32), ("conjunto", ctypes.c_size_t * 2), ("processos", ctypes.c_uint32),
        ("afinidade", ctypes.c_size_t), ("prioridade", ctypes.c_uint32 * 2), ("contadores", ctypes.c_uint64 * 6), ("memoria", ctypes.c_size_t * 4),
    ]  # fmt: skip


kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateJobObjectW.restype = ctypes.c_void_p
kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
kernel32.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
kernel32.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]


def _grupo():
    """Um grupo de processos que o Windows encerra quando o app acaba, mesmo à força: a alça dele nunca é fechada."""
    grupo = kernel32.CreateJobObjectW(None, None)
    limites = LimitesDoGrupo(LimitFlags=MORRE_COM_O_APP)
    if not grupo or not kernel32.SetInformationJobObject(grupo, 9, ctypes.byref(limites), ctypes.sizeof(limites)):
        raise ctypes.WinError(ctypes.get_last_error())
    return grupo


class Motor:
    """Um modelo por vez: perguntar a outro fecha o anterior. Só uma thread o usa (a da execução)."""

    def __init__(self, comando):
        self._comando = [str(c) for c in comando]  # o llama-server.exe
        self._processo = self._saindo = self._arquivos = self._grupo = None

    def perguntar(self, arquivos, texto, imagem, prazo, interromper):
        """A resposta do modelo `arquivos` (ele e o projetor de imagens) ao `texto` com a `imagem` (PNG): (resposta, se veio inteira).
        O `prazo` (segundos) conta também o carregamento, e o evento `interromper` a encerra. Lança Interrompido, PrazoEsgotado ou ErroNoMotor;
        em todos eles o motor fecha, porque o llama-server não larga uma imagem pela metade."""
        [resposta] = self._perguntar(arquivos, {
            "temperature": 0, "max_tokens": MAX_RESPOSTA,
            "messages": [{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(imagem).decode()}},
                {"type": "text", "text": texto},
            ]}],
        }, prazo, interromper)  # fmt: skip
        return resposta

    def responder(self, arquivos, instrucao, texto, esquema, raciocinio, vezes, prazo, interromper):
        """`vezes` respostas (textos, até RESPOSTAS_JUNTAS) do modelo `arquivos` ao `texto`, seguindo a `instrucao` e na forma do `esquema` (JSON Schema).
        `raciocinio`: as opções do modelo (modelos.raciocinio). O resto é como em `perguntar`, e lança também TextoLongo."""
        # `n`: o motor lê o texto uma vez só e o divide entre as respostas. Uma resposta só é a mais provável; mais de uma precisa poder variar.
        return [r for r, _ in self._perguntar(arquivos, {
            "n": vezes, "temperature": 0.7 if vezes > 1 else 0, "seed": 100, "max_tokens": MAX_RESPOSTA,
            "messages": [{"role": "system", "content": instrucao}, {"role": "user", "content": texto}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "resposta", "schema": esquema}},
            "chat_template_kwargs": raciocinio,
        }, prazo, interromper)]  # fmt: skip

    def _perguntar(self, arquivos, corpo, prazo, interromper):
        fim = time.monotonic() + prazo

        def conferir():
            if interromper.is_set():
                raise Interrompido
            if time.monotonic() >= fim:
                raise PrazoEsgotado

        try:
            self._abrir(arquivos, conferir)
            return self._pedir(json.dumps(corpo).encode(), conferir)
        except BaseException:
            self.fechar()
            raise

    def fechar(self):
        """Encerra o motor e libera a memória. Vale chamar mais de uma vez. Não espera o Windows terminar: com o PC ocupado, leva segundos."""
        if self._processo:
            self._processo.kill()
            self._saindo, self._processo = self._processo, None

    def _abrir(self, arquivos, conferir):
        if self._processo and self._processo.poll() is None and self._arquivos == arquivos:
            return
        self.fechar()
        while self._saindo and self._saindo.poll() is None:  # dois modelos juntos podem não caber na memória
            conferir()
            time.sleep(0.02)
        with socket.socket() as livre:
            livre.bind(("127.0.0.1", 0))
            self._porta = livre.getsockname()[1]
        self._chave, self._arquivos = secrets.token_hex(32), arquivos
        modelo, *projetor = arquivos  # só o transcritor tem o projetor de imagens
        opcoes = ["--mmproj", str(projetor[0]), "-c", str(CONTEXTO), "--parallel", "1"] if projetor else [
            "-c", str(CONTEXTO_DA_AI * RESPOSTAS_JUNTAS), "--parallel", str(RESPOSTAS_JUNTAS), *RACIOCINIO]
        try:
            self._grupo = self._grupo or _grupo()
            self._processo = subprocess.Popen(
                [*self._comando, "-m", str(modelo), *opcoes, "--cache-ram", "0", "--offline",
                 "--host", "127.0.0.1", "--port", str(self._porta)],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW,
                env=environ | {"LLAMA_API_KEY": self._chave},  # na linha de comando, outro programa a leria
            )  # fmt: skip
            if not kernel32.AssignProcessToJobObject(self._grupo, int(self._processo._handle)):
                raise ctypes.WinError(ctypes.get_last_error())
        except OSError as erro:
            raise ErroNoMotor(f"o motor não abriu: {erro}") from erro
        while True:
            conferir()
            if (codigo := self._processo.poll()) is not None:
                raise ErroNoMotor(f"o motor não abriu (código {codigo})")
            with suppress(OSError, HTTPException):
                if self._http("GET", "/health", espera=0.25)[0] == 200:  # curto: numa porta ainda fechada, o Windows insiste por 2 s
                    return
            time.sleep(0.05)

    def _http(self, metodo, rota, corpo=None, espera=None):
        conexao = HTTPConnection("127.0.0.1", self._porta, timeout=espera)  # direto: o urllib passaria pelo proxy do Windows
        try:
            conexao.request(metodo, rota, corpo, {"Content-Type": "application/json", "Authorization": f"Bearer {self._chave}"})
            resposta = conexao.getresponse()
            return resposta.status, resposta.read()
        finally:
            conexao.close()

    def _pedir(self, corpo, conferir):
        """As respostas do pedido `corpo`: [(texto, se veio inteiro)]."""
        fila = SimpleQueue()

        def pedir():
            try:
                fila.put(self._http("POST", "/v1/chat/completions", corpo))
            except (OSError, HTTPException) as erro:
                fila.put(erro)

        Thread(target=pedir, daemon=True).start()  # fechar o motor solta quem ficou esperando
        while True:
            conferir()
            with suppress(Empty):
                veio = fila.get(timeout=0.05)
                break
        if isinstance(veio, Exception):
            raise ErroNoMotor("o motor fechou no meio da leitura") from veio
        codigo, dados = veio
        try:
            dados = json.loads(dados)
            if codigo != 200 and dados["error"].get("type") == "exceed_context_size_error":
                raise TextoLongo
            if codigo != 200:
                raise ErroNoMotor(f"o motor recusou a leitura: {dados['error']['message']}")
            return [(e["message"]["content"] or "", e["finish_reason"] != "length") for e in dados["choices"]]
        except (ValueError, KeyError, IndexError, TypeError) as erro:
            raise ErroNoMotor(f"o motor deu uma resposta que o app não entende (código {codigo})") from erro
