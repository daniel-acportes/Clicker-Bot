"""O catálogo e os downloads do transcritor e dos modelos do bloco AI, contra um servidor HTTP local de mentira."""

import hashlib
import io
import json
import os
import re
import stat
import subprocess
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread, Timer

import pytest

from clicker_bot import modelos
from clicker_bot.modelos import CATALOGO, MODELOS, MOTOR, Modelos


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
    Servidor.arquivos = {"motor.zip": zipado(), "modelo.gguf": bytes(range(256)) * 2000, "mmproj.gguf": b"m" * 300_000, "a.gguf": b"a" * 200_000, "b.gguf": b"b" * 100_000}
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
        arquivos = {
            nome: {"nome": nome, "url": base + nome, "tamanho": len(dados), "sha256": hashlib.sha256(dados).hexdigest()} | trocas.get(nome.split(".")[0], {})
            for nome, dados in Servidor.arquivos.items()
        }
        catalogo = {"t": [arquivos[n] for n in ("motor.zip", "modelo.gguf", "mmproj.gguf")], "a": [arquivos[n] for n in ("motor.zip", "a.gguf")], "b": [arquivos[n] for n in ("motor.zip", "b.gguf")]}
        estados = []
        m = Modelos(tmp_path / "modelos", ao_mudar=lambda: estados.append(m.estado("t")), catalogo=catalogo)
        return m, estados

    return criar


def terminar(m, item="t"):
    fim = time.monotonic() + 10
    while m.estado(item)["estado"] == "baixando":
        assert time.monotonic() < fim
        time.sleep(0.01)
    return m.estado(item)


def test_o_catalogo_usa_enderecos_com_revisao_fixa():
    assert set(CATALOGO) == {"transcritor", *MODELOS}
    for arquivos in CATALOGO.values():
        assert "b13714" in arquivos[0]["url"] and "win-vulkan-x64" in arquivos[0]["url"]  # todo item traz o motor
        assert all(re.search(r"huggingface\.co/[^/]+/[^/]+/resolve/[0-9a-f]{40}/", a["url"]) and a["url"].endswith("/" + a["nome"]) for a in arquivos[1:])
        assert all(len(a["sha256"]) == 64 and a["tamanho"] > 0 for a in arquivos)


def test_baixa_tudo_num_progresso_so_e_extrai_o_motor(criar, tmp_path):
    m, estados = criar()
    assert m.estado("t")["estado"] == "nao_baixado" and m.estado("t")["tamanho"] == sum(len(Servidor.arquivos[n]) for n in ("motor.zip", "modelo.gguf", "mmproj.gguf"))
    assert m.baixar("t") is None
    assert terminar(m)["estado"] == "pronto"
    pasta = tmp_path / "modelos"
    assert (pasta / "modelo.gguf").read_bytes() == Servidor.arquivos["modelo.gguf"]
    assert (m.motor / "llama-server.exe").is_file() and not list(pasta.glob("*.part")) and not (pasta / "motor.zip").exists()
    progresso = [e["progresso"] for e in estados if e["estado"] == "baixando"]
    assert progresso == sorted(progresso) and progresso[-1] == 100


def test_cancelar_deixa_o_parcial_e_baixar_de_novo_continua(criar, tmp_path):
    m, _ = criar()
    Servidor.segurar = Event()
    assert m.baixar("t") is None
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
    m.baixar("t")
    assert terminar(m)["estado"] == "pronto"
    if tem:
        assert Servidor.pedidos[0][1] == f"bytes={tem}-"


def test_a_internet_cair_deixa_o_parcial_e_o_erro_some_ao_continuar(criar, tmp_path):
    m, _ = criar()
    Servidor.cortar["modelo.gguf"] = 1000
    m.baixar("t")
    estado = terminar(m)
    assert estado["estado"] == "erro" and "continuar" in estado["erro"]
    assert (tmp_path / "modelos" / "modelo.gguf.part").stat().st_size == 1000
    m.baixar("t")
    assert terminar(m)["estado"] == "pronto"
    assert ("modelo.gguf", "bytes=1000-") in Servidor.pedidos


def test_recomeca_se_o_servidor_nao_aceita_continuar(criar, tmp_path):
    m, _ = criar()
    (tmp_path / "modelos").mkdir()
    (tmp_path / "modelos" / "modelo.gguf.part").write_bytes(b"lixo")
    Servidor.sem_range = True
    m.baixar("t")
    assert terminar(m)["estado"] == "pronto"


def test_parcial_ja_completo_so_e_conferido(criar, tmp_path):
    m, _ = criar()
    (tmp_path / "modelos").mkdir()
    (tmp_path / "modelos" / "mmproj.gguf.part").write_bytes(Servidor.arquivos["mmproj.gguf"])
    m.baixar("t")
    assert terminar(m)["estado"] == "pronto" and "mmproj.gguf" not in [n for n, _ in Servidor.pedidos]


def test_arquivo_corrompido_e_apagado_com_o_motivo_e_nunca_fica_pronto(criar, tmp_path):
    m, _ = criar(modelo={"sha256": "0" * 64})
    m.baixar("t")
    estado = terminar(m)
    assert estado["estado"] == "erro" and "modelo.gguf" in estado["erro"]
    assert not list((tmp_path / "modelos").glob("modelo.gguf*"))


def test_entrada_que_sai_da_pasta_e_recusada(criar, tmp_path):
    Servidor.arquivos["motor.zip"] = zipado("llama-server.exe", "../fora.txt")
    m, _ = criar()
    m.baixar("t")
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
    assert m.baixar("t") is None
    assert "pasta dos modelos" in terminar(m)["erro"]


def test_falta_de_espaco_e_avisada_antes_de_comecar(criar, monkeypatch):
    m, _ = criar()
    monkeypatch.setattr(modelos.shutil, "disk_usage", lambda p: type("D", (), {"free": 10}))
    assert "espaço" in m.baixar("t")
    assert not Servidor.pedidos and m.estado("t")["estado"] == "nao_baixado"


def test_apagar_diz_o_espaco_liberado_e_volta_ao_comeco(criar):
    m, _ = criar()
    m.baixar("t")
    ocupa = terminar(m)["ocupa"]
    assert ocupa > 500_000
    assert m.apagar("t") is None
    assert m.estado("t")["estado"] == "nao_baixado" and m.estado("t")["ocupa"] == 0


# ---- pelo App ----


def test_apagar_inclui_os_arquivos_somente_leitura(criar):
    m, _ = criar()
    m.baixar("t")
    terminar(m)
    for arquivo in m.motor.rglob("*"):
        arquivo.chmod(stat.S_IREAD)
    assert m.apagar("t") is None and m.estado("t")["ocupa"] == 0


def test_apagar_e_recusado_durante_uma_execucao(app):
    app._execucao = object()
    assert "execução" in app.apagar_modelo("transcritor")


def test_cada_item_se_baixa_e_apaga_sozinho_e_o_motor_vem_uma_vez(criar):
    m, _ = criar()
    m.baixar("a")
    assert terminar(m, "a")["estado"] == "pronto" and m.estado("b")["estado"] == m.estado("t")["estado"] == "nao_baixado"
    m.baixar("b")
    assert terminar(m, "b")["estado"] == "pronto"
    assert [n for n, _ in Servidor.pedidos] == ["motor.zip", "a.gguf", "b.gguf"]
    assert m.estado("a")["ocupa"] == 200_000  # o motor fica com o b
    assert m.apagar("a") is None
    assert m.estado("a")["estado"] == "nao_baixado" and m.pronto("b") and m.motor.exists()
    assert m.estado("b")["ocupa"] > 100_000
    assert m.apagar("b") is None and not m.motor.exists()


def test_um_download_por_vez(criar):
    m, _ = criar()
    Servidor.segurar = Event()
    assert m.baixar("a") is None
    assert "em andamento" in m.baixar("b")
    assert "Cancele" in m.apagar("b")
    Servidor.segurar.set()
    assert terminar(m, "a")["estado"] == "pronto" and m.estado("b")["erro"] == ""


def test_o_erro_e_so_do_item_que_falhou(criar):
    m, _ = criar(a={"sha256": "0" * 64})
    m.baixar("a")
    assert terminar(m, "a")["estado"] == "erro"
    assert m.estado("b")["estado"] == "nao_baixado"


def test_o_transcritor_da_v5_0_continua_pronto(tmp_path):
    (tmp_path / MOTOR).mkdir()
    (tmp_path / MOTOR / "llama-server.exe").write_bytes(b"x")
    for nome, tamanho in (("PaddleOCR-VL-1.8-GGUF.gguf", 935768736), ("PaddleOCR-VL-1.8-GGUF-mmproj.gguf", 881770560)):
        with open(tmp_path / nome, "wb") as arquivo:
            subprocess.run(["fsutil", "sparse", "setflag", str(tmp_path / nome)], capture_output=True)  # não grava os gigabytes
            arquivo.truncate(tamanho)
    assert Modelos(tmp_path).estado("transcritor")["estado"] == "pronto"


@pytest.fixture
def baixados(app, monkeypatch):
    """Põe e tira modelos do disco: `baixados("qwen3.5-4b", ...)` deixa só esses, baixados nessa ordem."""
    prontos = []
    monkeypatch.setattr(app._modelos, "pronto", lambda item: item in prontos)

    def baixados(*itens):
        prontos[:] = itens
        for i, item in enumerate(itens):
            [arquivo] = app._modelos.arquivos(item)
            arquivo.parent.mkdir(exist_ok=True)
            arquivo.write_bytes(b"x")
            os.utime(arquivo, (1000 + i, 1000 + i))

    return baixados


def modelo(app, id):
    return next(m for m in app.inteligencia_artificial()["modelos"] if m["id"] == id)


def em_uso(app):
    return [m["id"] for m in app.inteligencia_artificial()["modelos"] if m["em_uso"]]


def test_o_primeiro_baixado_fica_em_uso_ate_o_usuario_escolher_outro(app, baixados, tmp_path):
    assert em_uso(app) == [] and "Baixe" in app.usar_modelo("qwen3.5-9b") and "Baixe" in app.usar_modelo("transcritor")
    baixados("qwen3.5-4b", "qwen3.5-9b")
    assert em_uso(app) == ["qwen3.5-4b"]
    assert app.usar_modelo("qwen3.5-9b") is None and em_uso(app) == ["qwen3.5-9b"]
    assert json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))["ia"]["modelo"] == "qwen3.5-9b"
    baixados("qwen3.5-4b")  # apagou o que estava em uso
    assert em_uso(app) == ["qwen3.5-4b"]


def test_cada_modelo_guarda_o_seu_nivel_de_raciocinio(app, tmp_path):
    assert modelo(app, "qwen3.5-9b")["niveis"] == ["ligado"] and modelo(app, "gpt-oss-20b")["niveis"] == ["baixo", "medio", "alto"]
    assert modelo(app, "gpt-oss-20b")["nivel"] == "baixo"
    assert app.definir_raciocinio("gpt-oss-20b", "alto") is None
    assert "nível" in app.definir_raciocinio("qwen3.5-9b", "alto")
    assert modelo(app, "gpt-oss-20b")["nivel"] == "alto" and modelo(app, "qwen3.5-9b")["nivel"] == "ligado"
    assert json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))["ia"]["raciocinio"] == {"gpt-oss-20b": "alto"}


def test_avisa_o_modelo_grande_demais_para_a_memoria_sem_impedir(app, dispositivo):
    dispositivo.memoria_do_pc = 8_500_000_000  # um PC de 8 GB
    assert [m["grande"] for m in app.inteligencia_artificial()["modelos"]] == [True, False, True]
    dispositivo.memoria_do_pc = 34_000_000_000
    assert not any(m["grande"] for m in app.inteligencia_artificial()["modelos"])


def test_item_que_nao_existe_e_recusado(app):
    assert "não existe" in app.baixar_modelo("x") and "não existe" in app.apagar_modelo("x")


def test_o_app_diz_o_estado_do_transcritor(app):
    estado = app.inteligencia_artificial()["transcritor"]
    assert estado["estado"] == "nao_baixado" and estado["tamanho"] == sum(a["tamanho"] for a in CATALOGO["transcritor"])
