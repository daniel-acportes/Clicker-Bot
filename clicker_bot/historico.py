import base64
import json
import os
import re
import shutil
import stat
from collections import deque
from contextlib import suppress
from datetime import datetime
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Event, RLock, Thread

LIMITE_DE_BYTES = 1 << 30  # soma das fotos
MAX_EXECUCOES = 200
LINHAS_GUARDADAS = 1000  # decisões e laços por execução
FOTOS_POR_SEGUNDO = 5  # no máximo, contando as dos cliques
SEGUNDOS_ENTRE_FOTOS = 1
ESPERA_DA_THREAD = 0.05  # o clique a acorda antes
NOME_DA_THREAD = "fotos-do-historico"
RESULTADOS = {"terminou", "interrompida", "erro"}
ARQUIVO_DE_FOTO = re.compile(r"\d+\.jpg")
ID_DE_EXECUCAO = re.compile(r"[\w-]+")


def apagar_pasta(pasta):
    """Diz se apagou. Neste PC as pastas do repositório ganham sozinhas o atributo somente leitura, que o Windows recusa."""

    def liberar(funcao, caminho, _erro):
        os.chmod(caminho, stat.S_IWRITE)
        funcao(caminho)

    try:
        shutil.rmtree(pasta, onexc=liberar)
    except OSError:
        return False
    return True


class Registro:
    """Uma execução em curso. `clique` roda na thread da execução; o resto, na thread das fotos (`passo` também pode ser chamado direto)."""

    def __init__(self, historico, id, dados, dispositivo, fotos):
        self._historico, self.id, self._dados, self._dispositivo, self._fotos = historico, id, dados, dispositivo, fotos
        self._pasta = historico.pasta / id
        self._inicio = dispositivo.agora()
        self._fila = SimpleQueue()  # (tempo, x, y) dos cliques que ainda não foram anotados
        self._acordar, self._parar = Event(), Event()
        self._arquivos = deque()  # (nome, bytes) das fotos que ainda existem, da mais antiga
        self._n = 0
        self._linhas = deque(maxlen=LINHAS_GUARDADAS)  # as decisões da execução, gravadas no execucao.json ao terminar; num laço longo, só as últimas
        self._recuo = 0  # quantos fluxos de dentro estão rodando: o recuo das linhas
        self._ultima = None  # tempo da última foto tentada
        self._atual = None  # nome da última foto que deu certo: a que recebe os cliques
        self.thread = None

    def _tempo(self):
        return round(self._dispositivo.agora() - self._inicio, 4)

    def clique(self, x, y):
        """Só enfileira: nunca espera nem toca no disco."""
        if self._fotos:
            self._fila.put((self._tempo(), x, y))
            self._acordar.set()

    def _linha(self, texto, resultado, ramo):
        self._linhas.append({"tempo": self._tempo(), "texto": texto, "resultado": resultado, "ramo": ramo} | ({"recuo": self._recuo} if self._recuo else {}))

    def fluxo(self, nome):
        """Anota que o bloco Fluxo começou: as linhas seguintes ficam recuadas até `sair_do_fluxo`."""
        self._linha(f"Fluxo {nome}", None, "fluxo")
        self._recuo += 1

    def sair_do_fluxo(self):
        self._recuo -= 1

    def decisao(self, condicoes, resultado, ramo):
        """Anota uma decisão: só guarda na memória, como `clique`."""
        nome = "ENTÃO" if ramo == "entao" else "SENÃO"
        verdade = "verdadeiro" if resultado else "falso"
        self._linha(f"Decisão: {condicoes} → {verdade}, seguiu pelo {nome}", resultado, ramo)

    def laco(self, texto):
        """Anota a saída ou o limite de um "Repetir até"."""
        self._linha(texto, None, None)

    def calculo(self, texto):
        self._linha(texto, None, "calculo")

    def transcricao(self, texto):
        self._linha(texto, None, "transcricao")

    def ai(self, texto, ramo):
        self._linha(texto, None, ramo)

    def clicar_em(self, texto):
        self._linha(texto, None, "clicar_em")

    def passo(self):
        """Fotografa se passou 1 s ou se houve clique (e a última foto tem mais de 1/FOTOS_POR_SEGUNDO s), e anota os cliques."""
        agora = self._tempo()
        cliques = []
        with suppress(Empty):
            while True:
                cliques.append(self._fila.get_nowait())
        desde = None if self._ultima is None else agora - self._ultima
        if (desde is None or desde >= 1 / FOTOS_POR_SEGUNDO) and (cliques or desde is None or desde >= SEGUNDOS_ENTRE_FOTOS):
            self._fotografar(agora)
        for tempo, x, y in cliques:
            if self._atual:  # os rápidos demais vão na foto mais próxima: a última
                self._anotar({"arquivo": self._atual, "tempo": tempo, "clique": [x, y]})

    def _fotografar(self, agora):
        self._ultima = agora
        nome = f"{self._n:06d}.jpg"
        self._n += 1
        arquivo = self._pasta / nome
        try:
            area = self._dispositivo.fotografar(arquivo)
            tamanho = arquivo.stat().st_size
            self._anotar({"arquivo": nome, "tempo": agora, "area": area})
        except Exception:  # uma foto que falha não pode parar nada
            with suppress(OSError):
                arquivo.unlink()
            return
        self._atual = nome
        self._arquivos.append((nome, tamanho))
        self._historico.somar(self.id, tamanho)
        self._historico.aparar(self.id, self._arquivos)

    def _anotar(self, linha):
        with open(self._pasta / "fotos.jsonl", "a", encoding="utf-8") as saida:
            saida.write(json.dumps(linha) + "\n")

    def correr(self):
        if not self._fotos:  # com fotos, cada uma já apara
            self._historico.aparar(self.id)  # nesta thread: apagar execuções antigas demora
        while self._fotos:
            ultimo = self._parar.is_set()  # antes do passo: o último clique também ganha foto
            self._acordar.clear()
            with suppress(Exception):
                self.passo()
            if ultimo:
                break
            self._acordar.wait(ESPERA_DA_THREAD)

    def terminar(self, resultado, motivo=None):
        """Não espera a foto em andamento."""
        self._parar.set()
        self._acordar.set()
        with suppress(Exception):
            self._historico.escrever(
                self._pasta / "execucao.json",
                self._dados
                | {
                    "fim": self._dispositivo.hora().isoformat(),
                    "duracao": self._tempo(),
                    "resultado": resultado,
                    "motivo": motivo,
                }
                | ({"linhas": list(self._linhas)} if self._linhas else {}),
            )
        self._historico.encerrar(self.id)

    def esperar(self, segundos):
        if self.thread:
            self.thread.join(segundos)


class Historico:
    """A pasta `historico/`: uma subpasta por execução, com execucao.json, as fotos e o fotos.jsonl (só de acréscimo)."""

    def __init__(self, pasta, escrever):
        self.pasta = pasta / "historico"
        self.escrever = escrever  # grava um json por um temporário (App.escrever_json)
        self._trava = RLock()
        self._tamanhos = None  # id -> bytes das fotos, lido do disco uma vez e mantido na memória depois
        self._ativa = None

    def _lidos(self):
        if self._tamanhos is None:
            self._tamanhos = {}
            with suppress(OSError):
                for pasta in sorted(os.scandir(self.pasta), key=lambda e: e.name):
                    with suppress(OSError):
                        self._tamanhos[pasta.name] = sum(
                            f.stat().st_size for f in os.scandir(pasta.path) if ARQUIVO_DE_FOTO.fullmatch(f.name)
                        )
        return self._tamanhos

    def comecar(self, dispositivo, tipo, nome, agendado, fotos):
        """Abre o registro de uma execução que começa agora. Sem registro (None) se o histórico falhar: a execução segue sem ele."""
        try:
            hora = dispositivo.hora()
            with self._trava:
                base = f"{hora:%Y-%m-%d_%H-%M-%S}"
                self.pasta.mkdir(exist_ok=True)
                n = max((int(i[-3:]) for i in os.listdir(self.pasta) if i.startswith(base)), default=-1) + 1
                while True:  # o nome ordena por início e é único
                    id = f"{base}-{n:03d}"
                    try:
                        (self.pasta / id).mkdir()
                        break
                    except FileExistsError:
                        n += 1
                if self._tamanhos is not None:
                    self._tamanhos[id] = 0
                self._ativa = id
            dados = {"tipo": tipo, "nome": nome, "inicio": hora.isoformat(), "fim": None, "agendado": agendado}
            self.escrever(self.pasta / id / "execucao.json", dados)
            registro = Registro(self, id, dados, dispositivo, fotos)
            registro.thread = Thread(target=registro.correr, name=NOME_DA_THREAD, daemon=True)
            registro.thread.start()
            return registro
        except Exception:
            return None

    def somar(self, id, bytes):
        with self._trava:
            if id in (self._tamanhos or ()):
                self._tamanhos[id] += bytes

    def encerrar(self, id):
        with self._trava:
            if self._ativa == id:
                self._ativa = None

    def aparar(self, atual, arquivos=()):
        """Tira o que passa do limite: as execuções mais antigas e, se só a `atual` passa, as fotos mais antigas dela.
        Uma pasta que não dá para apagar deixa de contar, para não derrubar as mais novas."""
        with suppress(Exception):
            with self._trava:
                tamanhos = self._lidos()
                for id in sorted(tamanhos):
                    if len(tamanhos) <= MAX_EXECUCOES and sum(tamanhos.values()) <= LIMITE_DE_BYTES:
                        break
                    if id != atual:
                        apagar_pasta(self.pasta / id)
                        del tamanhos[id]
                while arquivos and sum(tamanhos.values()) > LIMITE_DE_BYTES:
                    nome, bytes = arquivos.popleft()
                    with suppress(OSError):
                        (self.pasta / atual / nome).unlink()
                    tamanhos[atual] -= bytes

    def listar(self):
        """Da mais recente para a mais antiga. Uma pasta danificada fica de fora."""
        itens = []
        with suppress(OSError):
            for pasta in sorted(os.scandir(self.pasta), key=lambda e: e.name, reverse=True):
                with suppress(OSError, ValueError, KeyError, TypeError):
                    dados = json.loads(Path(pasta.path, "execucao.json").read_text(encoding="utf-8"))
                    resultado, motivo = dados.get("resultado"), dados.get("motivo")
                    if dados["fim"] is None:
                        resultado, motivo = ("em andamento", None) if pasta.name == self._ativa else ("interrompida", "O app foi fechado durante a execução.")
                    if not (dados["tipo"] in ("gravacao", "fluxo") and type(dados["nome"]) is str and resultado in RESULTADOS | {"em andamento"}):
                        continue
                    datetime.fromisoformat(dados["inicio"])
                    itens.append(
                        {
                            "id": pasta.name,
                            "tipo": dados["tipo"],
                            "nome": dados["nome"],
                            "inicio": dados["inicio"],
                            "duracao": dados["duracao"] if dados["fim"] is not None else None,
                            "agendado": bool(dados["agendado"]),
                            "resultado": resultado,
                            "motivo": motivo,
                            "fotos": sum(ARQUIVO_DE_FOTO.fullmatch(f.name) is not None for f in os.scandir(pasta.path)),
                        }
                    )
        return itens

    def _de(self, id):
        """A pasta da execução, ou None se o `id` que veio da página não é o nome de uma."""
        if isinstance(id, str) and ID_DE_EXECUCAO.fullmatch(id):
            return self.pasta / id

    def fotos(self, id):
        """As fotos da execução por tempo, cada uma com os cliques marcados nela. Foto que sumiu e linha incompleta ficam de fora."""
        pasta = self._de(id)
        if not pasta:
            return []
        try:
            linhas = (pasta / "fotos.jsonl").read_text(encoding="utf-8").splitlines()
        except (OSError, ValueError):
            return []
        fotos = {}
        for linha in linhas:
            with suppress(ValueError, KeyError, TypeError):
                dados = json.loads(linha)
                nome = dados["arquivo"]
                if not (isinstance(nome, str) and ARQUIVO_DE_FOTO.fullmatch(nome)):
                    continue
                if "clique" in dados:
                    if nome in fotos:
                        x, y = dados["clique"]
                        fotos[nome]["cliques"].append([x, y])
                else:
                    fotos[nome] = {"arquivo": nome, "tempo": dados["tempo"], "area": dados["area"], "cliques": []}
        return sorted((f for f in fotos.values() if (pasta / f["arquivo"]).is_file()), key=lambda f: f["tempo"])

    def linhas(self, id):
        """As decisões da execução (o que `Registro.decisao` anotou); vazio se não há ou o arquivo está danificado."""
        pasta = self._de(id)
        if pasta:
            with suppress(OSError, ValueError, KeyError, TypeError):
                linhas = json.loads((pasta / "execucao.json").read_text(encoding="utf-8")).get("linhas", [])
                return [l for l in linhas if isinstance(l, dict) and isinstance(l.get("texto"), str)]
        return []

    def foto(self, id, arquivo):
        pasta = self._de(id)
        if pasta and isinstance(arquivo, str) and ARQUIVO_DE_FOTO.fullmatch(arquivo):
            with suppress(OSError):
                return "data:image/jpeg;base64," + base64.b64encode((pasta / arquivo).read_bytes()).decode()

    def apagar(self):
        """Diz se apagou tudo."""
        with self._trava:
            tudo = True
            with suppress(OSError):
                for pasta in os.scandir(self.pasta):
                    tudo = apagar_pasta(pasta.path) and tudo
            self._tamanhos = None
            return tudo
