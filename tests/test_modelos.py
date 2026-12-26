"""O catálogo e os downloads do transcritor, contra um servidor HTTP local de mentira."""

import hashlib
import io
import stat
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread, Timer

import pytest

from clicker_bot import modelos
from clicker_bot.modelos import CATALOGO, Modelos


def zipado(*entradas):
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w") as z:
        for nome in entradas or ("llama-server.exe", "ggml.dll"):
            z.writestr(nome, nome * 100)
    return saida.getvalue()


class Servidor(BaseHTTPRequestHandler):
    arquivos, pedidos, cortar, sem_range, segurar = {}, [], {}, False, None

    def do_GET(self):
        nome = self.path.lstrip("/")
        dados, inicio = self.arquivos[nome], 0
        faixa = self.headers.get("Range")
        self.pedidos.append((nome, faixa))
        if faixa and not self.sem_range:
            inicio = int(faixa.removeprefix("bytes=").rstrip("-"))
        self.send_response(206 if inicio else 200)
        self.send_header("Content-Length", str(len(dados) - inicio))
        self.end_headers()
        resto = dados[inicio : self.cortar.pop(nome, None)]  # a internet caiu: chega menos do que o prometido
        meio = len(resto) // 2
        self.wfile.write(resto[:meio])
        if self.segurar:
            self.segurar.wait(5)
        self.wfile.write(resto[meio:])

    def log_message(self, *a):
        pass


@pytest.fixture
def servidor():
    Servidor.arquivos = {"motor.zip": zipado(), "modelo.gguf": bytes(range(256)) * 2000, "mmproj.gguf": b"m" * 300_000}
    Servidor.pedidos, Servidor.cortar, Servidor.sem_range, Servidor.segurar = [], {}, False, None
    http = ThreadingHTTPServer(("127.0.0.1", 0), Servidor)
    Thread(target=http.serve_forever, daemon=True).start()
    yield Servidor, f"http://127.0.0.1:{http.server_address[1]}/"
    http.shutdown()
    http.server_close()


@pytest.fixture
def criar(servidor, tmp_path):
    def criar(**trocas):
        _, base = servidor
        catalogo = [
            {"nome": nome, "url": base + nome, "tamanho": len(dados), "sha256": hashlib.sha256(dados).hexdigest()} | trocas.get(nome.split(".")[0], {})
            for nome, dados in Servidor.arquivos.items()
        ]
        estados = []
        return Modelos(tmp_path / "modelos", ao_mudar=estados.append, catalogo=catalogo), estados

    return criar


def terminar(m):
    fim = time.monotonic() + 10
    while m.estado()["estado"] == "baixando":
        assert time.monotonic() < fim
        time.sleep(0.01)
    return m.estado()


def test_o_catalogo_usa_enderecos_com_revisao_fixa():
    urls = [a["url"] for a in CATALOGO]
    assert any("b13714" in u and "win-vulkan-x64" in u for u in urls)
    assert all("/resolve/160d75aebaf1c56c6bd3b8b195e14d2a2b9b52a2/" in u for u in urls if "huggingface" in u)
    assert all(len(a["sha256"]) == 64 and a["tamanho"] > 0 for a in CATALOGO) and len(CATALOGO) == 3


def test_baixa_tudo_num_progresso_so_e_extrai_o_motor(criar, tmp_path):
    m, estados = criar()
    assert m.estado()["estado"] == "nao_baixado" and m.estado()["tamanho"] == sum(len(d) for d in Servidor.arquivos.values())
    assert m.baixar() is None
    assert terminar(m)["estado"] == "pronto"
    pasta = tmp_path / "modelos"
    assert (pasta / "modelo.gguf").read_bytes() == Servidor.arquivos["modelo.gguf"]
    assert (m.motor / "llama-server.exe").is_file() and not list(pasta.glob("*.part")) and not (pasta / "motor.zip").exists()
    progresso = [e["progresso"] for e in estados if e["estado"] == "baixando"]
    assert progresso == sorted(progresso) and progresso[-1] == 100


def test_cancelar_deixa_o_parcial_e_baixar_de_novo_continua(criar, tmp_path):
    m, _ = criar()
    Servidor.segurar = Event()
    assert m.baixar() is None
    fim = time.monotonic() + 5
    while not list((tmp_path / "modelos").glob("*.part")):
        assert time.monotonic() < fim
        time.sleep(0.01)
    m.cancelar()
    Servidor.segurar.set()
    assert terminar(m)["estado"] == "nao_baixado"
    [parcial] = (tmp_path / "modelos").glob("*.part")
    tem = parcial.stat().st_size
    Servidor.segurar = None
    Servidor.pedidos.clear()
    m.baixar()
    assert terminar(m)["estado"] == "pronto"
    if tem:
        assert Servidor.pedidos[0][1] == f"bytes={tem}-"


def test_a_internet_cair_deixa_o_parcial_e_o_erro_some_ao_continuar(criar, tmp_path):
    m, _ = criar()
    Servidor.cortar["modelo.gguf"] = 1000
    m.baixar()
    estado = terminar(m)
    assert estado["estado"] == "erro" and "continuar" in estado["erro"]
    assert (tmp_path / "modelos" / "modelo.gguf.part").stat().st_size == 1000
    m.baixar()
    assert terminar(m)["estado"] == "pronto"
    assert ("modelo.gguf", "bytes=1000-") in Servidor.pedidos


def test_recomeca_se_o_servidor_nao_aceita_continuar(criar, tmp_path):
    m, _ = criar()
    (tmp_path / "modelos").mkdir()
    (tmp_path / "modelos" / "modelo.gguf.part").write_bytes(b"lixo")
    Servidor.sem_range = True
    m.baixar()
    assert terminar(m)["estado"] == "pronto"


def test_parcial_ja_completo_so_e_conferido(criar, tmp_path):
    m, _ = criar()
    (tmp_path / "modelos").mkdir()
    (tmp_path / "modelos" / "mmproj.gguf.part").write_bytes(Servidor.arquivos["mmproj.gguf"])
    m.baixar()
    assert terminar(m)["estado"] == "pronto" and "mmproj.gguf" not in [n for n, _ in Servidor.pedidos]


def test_arquivo_corrompido_e_apagado_com_o_motivo_e_nunca_fica_pronto(criar, tmp_path):
    m, _ = criar(modelo={"sha256": "0" * 64})
    m.baixar()
    estado = terminar(m)
    assert estado["estado"] == "erro" and "modelo.gguf" in estado["erro"]
    assert not list((tmp_path / "modelos").glob("modelo.gguf*"))


def test_entrada_que_sai_da_pasta_e_recusada(criar, tmp_path):
    Servidor.arquivos["motor.zip"] = zipado("llama-server.exe", "../fora.txt")
    m, _ = criar()
    m.baixar()
    assert terminar(m)["estado"] == "erro"
    assert not (tmp_path / "modelos" / "fora.txt").exists() and not m.motor.exists()


def test_o_antivirus_segurando_o_motor_so_atrasa_a_troca_de_nome(tmp_path):
    pasta = tmp_path / "motor.part"
    pasta.mkdir()
    preso = open(pasta / "llama-server.exe", "wb")  # um arquivo aberto lá dentro: o Windows recusa renomear a pasta
    with pytest.raises(PermissionError):
        pasta.replace(tmp_path / "motor")
    Timer(0.5, preso.close).start()
    modelos.trocar_nome(pasta, tmp_path / "motor")
    assert (tmp_path / "motor" / "llama-server.exe").is_file()


def test_o_disco_recusar_nao_culpa_a_internet(criar, monkeypatch):
    def recusar(*a):
        raise PermissionError(13, "acesso negado")

    monkeypatch.setattr(modelos, "trocar_nome", recusar)
    m, _ = criar()
    assert m.baixar() is None
    assert "pasta dos modelos" in terminar(m)["erro"]


def test_falta_de_espaco_e_avisada_antes_de_comecar(criar, monkeypatch):
    m, _ = criar()
    monkeypatch.setattr(modelos.shutil, "disk_usage", lambda p: type("D", (), {"free": 10}))
    assert "espaço" in m.baixar()
    assert not Servidor.pedidos and m.estado()["estado"] == "nao_baixado"


def test_apagar_diz_o_espaco_liberado_e_volta_ao_comeco(criar):
    m, _ = criar()
    m.baixar()
    ocupa = terminar(m)["ocupa"]
    assert ocupa > 500_000
    assert m.apagar() is None
    assert m.estado()["estado"] == "nao_baixado" and m.estado()["ocupa"] == 0


# ---- pelo App ----


def test_apagar_inclui_os_arquivos_somente_leitura(criar):
    m, _ = criar()
    m.baixar()
    terminar(m)
    for arquivo in m.motor.rglob("*"):
        arquivo.chmod(stat.S_IREAD)
    assert m.apagar() is None and m.estado()["ocupa"] == 0


def test_apagar_e_recusado_durante_uma_execucao(app):
    app._execucao = object()
    assert "execução" in app.apagar_transcritor()


def test_o_app_diz_o_estado_do_transcritor(app):
    estado = app.inteligencia_artificial()
    assert estado["estado"] == "nao_baixado" and estado["tamanho"] == sum(a["tamanho"] for a in CATALOGO)
