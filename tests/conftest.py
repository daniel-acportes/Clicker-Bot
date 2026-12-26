import json
import os
import shutil
import time
from datetime import datetime
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Event

import pytest
from playwright.sync_api import sync_playwright

from clicker_bot.dispositivo import SemOcr
from clicker_bot.app import MANTER, App, mudar_item
from clicker_bot.motor import Interrompido
from clicker_bot.regras import FILAS

PAGINA = Path(__file__).parent.parent / "clicker_bot" / "ui" / "index.html"
PAGINA_DO_EDITOR = PAGINA.with_name("editor.html")
PAGINA_DE_MARCAR = PAGINA.with_name("marcar.html")

ETAPAS = [
    {"tempo": 0.5, "tipo": "botao", "botao": "left", "pressionar": True, "x": 10, "y": 20},
    {"tempo": 0.6, "tipo": "botao", "botao": "left", "pressionar": False, "x": 10, "y": 20},
    {"tempo": 1.0, "tipo": "rolagem", "dx": 0, "dy": -120, "x": 10, "y": 20},
    {"tempo": 2.0, "tipo": "tecla", "vk": 65, "scan": 30, "estendida": False, "pressionar": True},
    {"tempo": 2.1, "tipo": "tecla", "vk": 65, "scan": 30, "estendida": False, "pressionar": False},
]


class DispositivoFalso:
    """Faz o papel do Windows: os métodos de baixo são o que o usuário faz no computador."""

    def __init__(self):
        self.relogio = 100.0
        self.tela = [1920, 1080]
        self.aceitos = None  # modos que o monitor aceita; None: só a resolução atual
        self.monitores_ligados = 1
        self.escala_atual = 100  # a escala do Windows, em %
        self.trocas = []  # (resolução ou "restaurar", quantas etapas já tinham sido enviadas)
        self.original = None  # a resolução de antes da primeira troca
        self.falhar_na_troca = False
        self.ao_capturar = None
        self.enviadas = []  # (instante, etapa)
        self.travar_a_partir_de = None  # instante em que a espera só acaba quando mandam parar
        self.falhar_no_envio = None  # número (de 0) do envio que lança erro, uma única vez
        self.ao_escolher = None  # espera a próxima tecla, como o dispositivo real
        self.ocupados = set()  # nomes de atalhos que outro programa já usa
        self.soltou = Event()  # o usuário soltou as teclas do atalho; limpo = ainda segurando
        self.soltou.set()
        self.esperas_de_soltar = []  # instante em que cada espera começou
        self.esperando_soltar = False
        self.memoria_do_pc = 17_000_000_000
        self.hora_local = datetime(2026, 12, 4, 7, 0)  # uma sexta-feira
        self.bloqueada = False  # a tela está bloqueada
        self.fotos = []  # arquivos que `fotografar` recebeu
        self.falhar_na_foto = False
        self.foto_lenta = None  # Event: cada foto só termina quando ele for acionado
        self.prints = []  # arquivos que `guardar_print` recebeu
        self.telas_tiradas = {}  # arquivo de `guardar_print` -> cópia de `recortes` na hora: o que a tela mostrava em cada área
        self.imagem = b"png"  # o que `guardar_print` grava: a tela de agora, para marcar
        self.abertos = []  # nomes dos executáveis com janela aberta agora (minimizada ou não)
        self.falhar_ao_listar = False
        self.cursor = (0, 0)  # onde o cursor está agora
        self.cores = {}  # (x, y) -> (r, g, b) do pixel da tela; o que não está aqui é preto
        self.falhar_na_cor = False
        self.recortes = {}  # (x, y, largura, altura) -> bytes do que a tela mostra nessa área; o que não está aqui é b"tela"
        self.falhar_no_recorte = False
        self.achados = {}  # (x, y, largura, altura) -> (x, y, semelhança) da referência achada nessa área; o que não está aqui não acha
        self.textos = {}  # (x, y, largura, altura), ou None para a tela inteira -> o texto que o OCR lê ali; o que não está aqui é ""
        self.linhas = {}  # (x, y, largura, altura), ou None para a tela inteira -> as linhas que o OCR lê ali, cada uma uma lista de (texto, x, y, largura, altura)
        self.sem_ocr = False  # o Windows não tem o idioma do OCR

    def agora(self):
        return self.relogio

    def memoria(self):
        return self.memoria_do_pc

    def hora(self):
        return self.hora_local

    def tela_bloqueada(self):
        return self.bloqueada

    def resolucao(self):
        return self.tela

    def modos(self):
        return self.aceitos if self.aceitos is not None else [self.tela]

    def monitores(self):
        return self.monitores_ligados

    def escala(self):
        return self.escala_atual

    def trocar_resolucao(self, largura, altura):
        if self.falhar_na_troca:
            raise OSError("o Windows não trocou a resolução")
        self.original = self.original or self.tela
        self.tela = [largura, altura]
        self.trocas.append(([largura, altura], len(self.enviadas)))

    def restaurar_resolucao(self):
        self.tela, self.original = self.original or self.tela, None
        self.trocas.append(("restaurar", len(self.enviadas)))

    def fotografar(self, arquivo):
        self.fotos.append(arquivo)
        if self.foto_lenta:
            self.foto_lenta.wait(5)
        if self.falhar_na_foto:
            raise OSError("falha na foto")
        arquivo.write_bytes(b"jpeg")
        return [0, 0, 1920, 1080]

    def guardar_print(self, arquivo):
        self.prints.append(arquivo)
        arquivo.write_bytes(self.imagem)
        self.telas_tiradas[arquivo] = dict(self.recortes)
        return [0, 0, *self.tela]

    def executaveis_abertos(self):
        if self.falhar_ao_listar:
            raise OSError("o Windows não listou as janelas")
        return list(self.abertos)

    def posicao_do_cursor(self):
        return self.cursor

    def recortar_tela(self, arquivo, area):
        if self.falhar_no_recorte:
            raise OSError("o Windows não recortou a tela")
        arquivo.write_bytes(self.recortes.get(tuple(area), b"tela"))

    def semelhanca(self, arquivo, area, tolerancia):
        """A fração dos bytes do arquivo que batem com os da tela de agora (um byte faz as vezes de um pixel)."""
        antes, agora = arquivo.read_bytes(), self.recortes.get(tuple(area), b"tela")
        return sum(a == b for a, b in zip(antes, agora)) / max(len(antes), len(agora))

    def semelhanca_do_print(self, arquivo, area, tolerancia, tirado=None):
        """Como `semelhanca`, com o print de tela inteira `arquivo`: compara com o que a tela mostrava na área quando o print foi tirado."""
        antes, agora = self.telas_tiradas[arquivo].get(tuple(area), b"tela"), self.recortes.get(tuple(area), b"tela")
        return sum(a == b for a, b in zip(antes, agora)) / max(len(antes), len(agora))

    def recortar_print(self, destino, arquivo, area, tirado):
        destino.write_bytes(self.telas_tiradas[arquivo].get(tuple(area), b"tela"))

    def procurar_imagem(self, arquivo, area, tolerancia, minimo):
        achado = self.achados.get(tuple(area))
        return achado if achado and achado[2] >= minimo else None

    def ler_texto(self, area):
        if self.sem_ocr:
            raise SemOcr(SemOcr.MOTIVO)
        return self.textos.get(area and tuple(area), "")

    def ler_linhas(self, area):
        if self.sem_ocr:
            raise SemOcr(SemOcr.MOTIVO)
        return self.linhas.get(area and tuple(area), [])

    def cor_do_pixel(self, x, y):
        if self.falhar_na_cor:
            raise OSError("o Windows não leu o pixel")
        return self.cores.get((x, y), (0, 0, 0))

    def definir_atalhos(self, atalhos, ao_atalho):
        self.atalhos, self.ao_atalho = atalhos, ao_atalho

    def iniciar_captura(self, ao_capturar):
        self.ao_capturar = ao_capturar

    def parar_captura(self):
        self.ao_capturar = None

    def escolher_atalho(self, ao_escolher):
        self.ao_escolher = ao_escolher

    def cancelar_escolha(self):
        self.ao_escolher = None

    def atalho_livre(self, atalho):
        return atalho["nome"] not in self.ocupados

    def pressionar_atalho(self, nome, vk, *modificadores):
        """O usuário aperta uma combinação enquanto o App espera a escolha."""
        ao_escolher, self.ao_escolher = self.ao_escolher, None
        ao_escolher({"nome": nome, "vk": vk, "modificadores": list(modificadores)})

    def esperar(self, instante, parar):
        if self.travar_a_partir_de is not None and instante >= self.travar_a_partir_de:
            parar.wait(5)
        elif not parar.is_set():
            self.relogio = max(self.relogio, instante)

    def esperar_soltar(self, parar):
        self.esperas_de_soltar.append(self.relogio)
        self.esperando_soltar = True
        while not (self.soltou.is_set() or parar.is_set()):
            time.sleep(0.001)
        self.esperando_soltar = False

    def enviar(self, etapa):
        if self.falhar_no_envio == len(self.enviadas):
            self.falhar_no_envio = None
            raise OSError("falha ao enviar")
        self.enviadas.append((self.relogio, etapa))

    def passar(self, segundos):
        self.relogio += segundos

    def tecla(self, vk, pressionar):
        if self.ao_capturar:
            self.ao_capturar({"tipo": "tecla", "vk": vk, "scan": vk, "estendida": False, "pressionar": pressionar})

    def botao(self, botao, pressionar, x=10, y=20):
        if self.ao_capturar:
            self.ao_capturar({"tipo": "botao", "botao": botao, "pressionar": pressionar, "x": x, "y": y})

    def atalho_de_gravar(self):
        """Ctrl+F9: o F9 não chega à captura, mas o Ctrl chega."""
        self.tecla(CTRL, True)
        self.ao_atalho("gravar")
        self.tecla(CTRL, False)


CTRL = 0xA2


@pytest.fixture
def dispositivo():
    return DispositivoFalso()


@pytest.fixture
def notificacoes():
    return SimpleQueue()


class EscolhaDeArquivo:
    """Faz o papel da janela de salvar/abrir do Windows: `caminho` é o que o usuário escolheria (None: cancelou)."""

    def __init__(self):
        self.caminho = None
        self.pedidos = []  # (modo, nome sugerido)

    def __call__(self, modo, sugestao):
        self.pedidos.append((modo, sugestao))
        return self.caminho


@pytest.fixture
def escolha():
    return EscolhaDeArquivo()


class JanelaDoEditor:
    """Faz o papel do __main__: guarda o que o App pediu à segunda janela ("abrir", "trazer" ou "fechar")."""

    def __init__(self):
        self.pedidos = []

    def __call__(self, acao):
        self.pedidos.append(acao)


@pytest.fixture
def editor():
    return JanelaDoEditor()


class JanelaDeMarcar(JanelaDoEditor):
    """Faz o papel do __main__ para a janela de marcar na tela: guarda os pedidos ("abrir" ou "fechar")."""


@pytest.fixture(autouse=True)
def sem_pausa(monkeypatch):
    """Os testes contam o tempo de cada bloco: a pausa ao fim deles só vale onde o teste a liga (test_pausa.py)."""
    monkeypatch.setattr("clicker_bot.app.PAUSA_PADRAO", 0)


@pytest.fixture
def marcador():
    return JanelaDeMarcar()


@pytest.fixture
def principal():
    """Faz o papel do __main__ para a janela principal: guarda os pedidos ("esconder" ou "mostrar", para marcar na tela pelo ajuste rápido)."""
    return JanelaDoEditor()


class MotorFalso:
    """Faz o papel do módulo do motor: `respostas`, uma por pergunta, são um texto, (texto, inteiro) ou a exceção a lançar."""

    def __init__(self):
        self.respostas, self.pedidos = [], []
        self.demorar = False  # a resposta só acaba quando mandam interromper
        self.fechado, self.fechamentos = True, 0

    def perguntar(self, arquivos, texto, imagem, prazo, interromper):
        self.fechado = False
        self.pedidos.append({"arquivos": arquivos, "texto": texto, "imagem": imagem, "prazo": prazo})
        if self.demorar and interromper.wait(5):
            raise Interrompido
        resposta = self.respostas.pop(0) if self.respostas else "texto lido"
        if isinstance(resposta, Exception):
            raise resposta
        return resposta if isinstance(resposta, tuple) else (resposta, True)

    def responder(self, arquivos, instrucao, texto, esquema, raciocinio, vezes, prazo, interromper):
        """O que o bloco AI pede: `respostas`, uma por pergunta, são um dict (o JSON do modelo), um texto qualquer, a exceção a lançar
        ou a lista das `vezes` respostas; sem a lista, todas vêm iguais."""
        self.fechado = False
        self.pedidos.append({"arquivos": arquivos, "instrucao": instrucao, "texto": texto, "esquema": esquema, "raciocinio": raciocinio, "vezes": vezes, "prazo": prazo})
        if self.demorar and interromper.wait(5):
            raise Interrompido
        resposta = self.respostas.pop(0)
        if isinstance(resposta, Exception):
            raise resposta
        vieram = resposta if isinstance(resposta, list) else [resposta] * vezes
        assert len(vieram) == vezes
        return [r if isinstance(r, str) else json.dumps(r) for r in vieram]

    def fechar(self):
        self.fechado = True
        self.fechamentos += 1


@pytest.fixture
def motor():
    return MotorFalso()


@pytest.fixture
def transcritor(app, monkeypatch):
    """O transcritor está baixado."""
    monkeypatch.setattr(app._modelos, "_pronto", lambda arquivo: True)


@pytest.fixture
def modelo(app, monkeypatch):
    """O Qwen3.5 9B está baixado e em uso; o transcritor, não."""
    monkeypatch.setattr(app._modelos, "_pronto", lambda arquivo: "9B" in arquivo["nome"] or arquivo["nome"].endswith(".zip"))
    app._ia["modelo"] = "qwen3.5-9b"


@pytest.fixture
def app(dispositivo, tmp_path, notificacoes, escolha, editor, marcador, principal, motor):
    documentos = tmp_path.with_name(tmp_path.name + "-documentos")  # fora da pasta de dados, como no Windows
    return App(dispositivo, tmp_path, lambda evento, dados=None: notificacoes.put([evento, dados]), arquivo=escolha, editor=editor, marcador=marcador, documentos=documentos, janela=principal, motor=motor)


def todos(blocos):
    """Os blocos da fila e, dentro deles, os dos ramos e laços."""
    for bloco in blocos:
        yield bloco
        for fila in FILAS if isinstance(bloco, dict) else ():
            if isinstance(bloco.get(fila), list):
                yield from todos(bloco[fila])


def salvar(app, nome, itens, original=None, icone=None, particao=MANTER, resolucao=None, variaveis=None):
    """Salva um fluxo como o editor faria, com `itens` ({"nome", "velocidade", "ciclos"}) viram blocos de gravação. As gravações
    que faltam em disco são criadas, e `particao` (o editor não a escolhe) é posta no fluxo depois de salvo. `resolucao`: a dos pontos marcados; `variaveis`: as do fluxo."""
    blocos = [{"tipo": "gravacao"} | i for i in itens] if isinstance(itens, list) else itens
    for bloco in todos(blocos) if isinstance(blocos, list) else ():
        arquivo = isinstance(bloco, dict) and bloco.get("tipo") != "fluxo" and app._arquivo(bloco.get("nome"))  # o nome do bloco Fluxo é de um fluxo, não de uma gravação
        if arquivo and not arquivo.exists():
            arquivo.parent.mkdir(exist_ok=True)
            arquivo.write_text(json.dumps({"resolucao": [1920, 1080], "duracao": 1, "ajustes": {"velocidade": 1, "ciclos": None}, "etapas": ETAPAS}), encoding="utf-8")
    motivo = app.salvar_fluxo(nome, blocos, original, icone, resolucao, variaveis)
    if motivo is None and particao is not MANTER:
        app._organizar("fluxo", lambda itens, ps: mudar_item(itens, ps, nome.strip(), nome.strip(), None, "account_tree", particao))
    return motivo


@pytest.fixture
def notificadas(notificacoes):
    """Devolve o que o App avisou desde a última chamada."""

    def notificadas():
        itens = []
        try:
            while True:
                itens.append(notificacoes.get_nowait())
        except Empty:
            return itens

    return notificadas


@pytest.fixture
def criar(tmp_path):
    """Grava um arquivo de gravação válido, com os campos trocados por quem chama."""

    def criar(nome, **campos):
        dados = {
            "resolucao": [1920, 1080],
            "duracao": 72.4,
            "ajustes": {"velocidade": 1, "ciclos": None},
            "etapas": ETAPAS,
        } | campos
        pasta = tmp_path / "gravacoes"
        pasta.mkdir(exist_ok=True)
        (pasta / f"{nome}.json").write_text(json.dumps(dados), encoding="utf-8")

    return criar


def fila_de_gravacoes(dados):
    """Um fluxo salvo no formato novo, só com blocos de gravação, visto como a fila de gravações de antes dos blocos."""
    blocos = dados.pop("blocos")
    assert dados.pop("versao") == 2 and all(b.pop("tipo") == "gravacao" for b in blocos)
    return dados | {"gravacoes": blocos}


@pytest.fixture
def criar_fluxo(tmp_path):
    """Grava um arquivo de fluxo válido, com os campos trocados por quem chama."""

    def criar_fluxo(nome, gravacoes=("g",), **campos):
        dados = {
            "versao": 2,
            "repeticao": 1,
            "blocos": [{"tipo": "gravacao", "nome": g, "velocidade": 1, "ciclos": 1} for g in gravacoes],
        } | campos
        pasta = tmp_path / "fluxos"
        pasta.mkdir(exist_ok=True)
        (pasta / f"{nome}.json").write_text(json.dumps(dados), encoding="utf-8")

    return criar_fluxo


@pytest.fixture(scope="session")
def navegador():
    with sync_playwright() as p:
        edge = p.chromium.launch(channel="msedge")
        novo = edge.new_context

        def new_context(**opcoes):
            contexto = novo(**opcoes)
            contexto.on("weberror", lambda e: ERROS_DE_PAGINA.append(f"{e.error} ({e.page.url})" if e.page else str(e.error)))
            return contexto

        edge.new_context = new_context
        yield edge
        edge.close()


ERROS_DE_PAGINA = []


@pytest.fixture(autouse=True)
def sem_erro_de_pagina():
    """Reprova o teste em que o JavaScript de uma página lançou um erro, mesmo que o que ele confere esteja certo: um script que não carrega some em silêncio."""
    ERROS_DE_PAGINA.clear()
    yield
    assert ERROS_DE_PAGINA == []


@pytest.fixture
def abrir(navegador, app, notificadas):
    """Abre a tela ligada ao App real, no lugar da ponte do pywebview."""
    contextos = []

    def abrir(**opcoes):
        contexto = navegador.new_context(offline=True, **opcoes)
        contextos.append(contexto)
        pagina = contexto.new_page()
        pagina.expose_function("chamarApp", lambda metodo, args: getattr(app, metodo)(*args))
        pagina.expose_function("notificadas", notificadas)
        pagina.add_init_script(
            """setInterval(async () => {
                for (const [evento, dados] of await window.notificadas()) aoNotificar(evento, dados);
            }, 30);
            window.pywebview = { api: new Proxy({}, {
                get: (_, metodo) => (...args) => window.chamarApp(metodo, args) }) };"""
        )
        pagina.goto(PAGINA.as_uri())
        return pagina

    yield abrir
    for contexto in contextos:
        contexto.close()


@pytest.fixture
def abrir_parado(abrir):
    """Abre a tela com reduced-motion: sem animação o Playwright não espera os elementos assentarem.
    Os testes da animação e do reduced-motion em si usam `abrir` direto."""
    return lambda **opcoes: abrir(reduced_motion="reduce", **opcoes)


@pytest.fixture
def abrir_editor(navegador, app):
    """Pede o editor ao App real e abre a página dele (a segunda janela) com a mesma ponte. Sem animação, para os elementos assentarem.
    Não ouve as notificações: quem as ouve é a janela principal, como no __main__ (o tema o editor recebe por `aoNotificar`)."""
    contextos = []

    def abrir_editor(nome=None, **opcoes):
        assert app.abrir_editor(nome) is None
        contexto = navegador.new_context(offline=True, reduced_motion="reduce", viewport={"width": 1280, "height": 800}, **opcoes)
        contextos.append(contexto)
        pagina = contexto.new_page()
        pagina.expose_function("chamarApp", lambda metodo, args: getattr(app, metodo)(*args))
        pagina.add_init_script(
            """window.pywebview = { api: new Proxy({}, {
                get: (_, metodo) => (...args) => window.chamarApp(metodo, args) }) };"""
        )
        pagina.goto(PAGINA_DO_EDITOR.as_uri())
        return pagina

    yield abrir_editor
    for contexto in contextos:
        contexto.close()


CORES_DAS_FOTOS = {"vermelho": "#e00000", "verde": "#00c000", "azul": "#0000e0"}


@pytest.fixture(scope="session")
def jpegs(navegador, tmp_path_factory):
    """Uma foto JPEG de verdade (1280×540, a tela de 2560×1080 reduzida à metade) de cada cor."""
    pasta = tmp_path_factory.mktemp("jpegs")
    pagina = navegador.new_page(viewport={"width": 1280, "height": 540})
    for nome, cor in CORES_DAS_FOTOS.items():
        pagina.set_content(f'<body style="margin:0;background:{cor}"></body>')
        (pasta / f"{nome}.jpg").write_bytes(pagina.screenshot(type="jpeg", quality=90))
    pagina.close()
    return pasta


@pytest.fixture
def criar_execucao(tmp_path, jpegs):
    """Escreve no disco uma execução do histórico no formato que o App lê. `fotos`: (tempo, cliques[, cor]) de cada uma;
    sem cor, as fotos alternam entre vermelho, verde e azul."""

    def criar_execucao(id, nome="g", fotos=(), tipo="gravacao", resultado="terminou", motivo=None, inicio="2026-12-04T07:30:00",
                       duracao=12.0, agendado=False, area=(0, 0, 2560, 1080), apagadas=(), linhas=()):
        pasta = tmp_path / "historico" / id
        pasta.mkdir(parents=True)
        dados = {"tipo": tipo, "nome": nome, "inicio": inicio, "fim": inicio, "agendado": agendado,
                 "duracao": duracao, "resultado": resultado, "motivo": motivo} | ({"linhas": list(linhas)} if linhas else {})
        (pasta / "execucao.json").write_text(json.dumps(dados), encoding="utf-8")
        linhas = []
        for n, (tempo, cliques, *cor) in enumerate(fotos):
            arquivo = f"{n:06d}.jpg"
            origem = jpegs / f"{cor[0] if cor else list(CORES_DAS_FOTOS)[n % 3]}.jpg"
            if n not in apagadas:
                try:
                    os.link(origem, pasta / arquivo)
                except OSError:
                    shutil.copy(origem, pasta / arquivo)
            linhas.append({"arquivo": arquivo, "tempo": tempo, "area": list(area)})
            linhas += [{"arquivo": arquivo, "tempo": tempo, "clique": list(c)} for c in cliques]
        (pasta / "fotos.jsonl").write_text("".join(json.dumps(linha) + "\n" for linha in linhas), encoding="utf-8")

    return criar_execucao


@pytest.fixture(scope="session")
def png_de_teste(navegador):
    """A tela de mentira de 640×360: metade esquerda vermelha, a direita azul e um pixel branco em (20, 10)."""
    pagina = navegador.new_page(viewport={"width": 640, "height": 360})
    pagina.set_content(
        '<body style="margin:0;background:linear-gradient(90deg,#e00000 50%,#0000e0 50%)">'
        '<div style="position:absolute;left:20px;top:10px;width:1px;height:1px;background:#fff"></div></body>'
    )
    png = pagina.screenshot(type="png")
    pagina.close()
    return png


@pytest.fixture
def abrir_marcar(navegador, app, dispositivo):
    """Pede ao App marcar na tela (com o editor aberto, como é de verdade) e abre a página de marcar com a mesma ponte.
    `iniciar=False` só abre a página: o pedido já foi feito, por exemplo pelo botão do editor."""
    contextos = []

    def abrir_marcar(resolucao=None, iniciar=True, **opcoes):
        if iniciar:
            if not app.editor_aberto():
                assert app.abrir_editor() is None
            assert app.iniciar_marcacao(resolucao) is None
        contexto = navegador.new_context(offline=True, reduced_motion="reduce", **({"viewport": {"width": 1280, "height": 720}} | opcoes))
        contextos.append(contexto)
        pagina = contexto.new_page()
        pagina.expose_function("chamarApp", lambda metodo, args: getattr(app, metodo)(*args))
        pagina.add_init_script(
            """window.pywebview = { api: new Proxy({}, {
                get: (_, metodo) => (...args) => window.chamarApp(metodo, args) }) };"""
        )
        pagina.goto(PAGINA_DE_MARCAR.as_uri())
        return pagina

    yield abrir_marcar
    for contexto in contextos:
        contexto.close()
