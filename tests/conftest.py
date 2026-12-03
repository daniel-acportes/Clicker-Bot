import json
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from clicker_bot.app import App

PAGINA = Path(__file__).parent.parent / "clicker_bot" / "ui" / "index.html"

ETAPAS = [
    {"tempo": 0.5, "tipo": "botao", "botao": "left", "pressionar": True, "x": 10, "y": 20},
    {"tempo": 0.6, "tipo": "botao", "botao": "left", "pressionar": False, "x": 10, "y": 20},
    {"tempo": 1.0, "tipo": "rolagem", "dx": 0, "dy": -120, "x": 10, "y": 20},
    {"tempo": 2.0, "tipo": "tecla", "vk": 65, "scan": 30, "estendida": False, "pressionar": True},
    {"tempo": 2.1, "tipo": "tecla", "vk": 65, "scan": 30, "estendida": False, "pressionar": False},
]


class DispositivoFalso:
    pass


@pytest.fixture
def dispositivo():
    return DispositivoFalso()


@pytest.fixture
def app(dispositivo, tmp_path):
    return App(dispositivo, tmp_path)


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


@pytest.fixture(scope="session")
def navegador():
    with sync_playwright() as p:
        edge = p.chromium.launch(channel="msedge")
        yield edge
        edge.close()


@pytest.fixture
def abrir(navegador, app):
    """Abre a tela ligada ao App real, no lugar da ponte do pywebview."""
    contextos = []

    def abrir(**opcoes):
        contexto = navegador.new_context(offline=True, **opcoes)
        contextos.append(contexto)
        pagina = contexto.new_page()
        pagina.expose_function("chamarApp", lambda metodo, args: getattr(app, metodo)(*args))
        pagina.add_init_script(
            """window.pywebview = { api: new Proxy({}, {
                get: (_, metodo) => (...args) => window.chamarApp(metodo, args) }) };"""
        )
        pagina.goto(PAGINA.as_uri())
        return pagina

    yield abrir
    for contexto in contextos:
        contexto.close()
