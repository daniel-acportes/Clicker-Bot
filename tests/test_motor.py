"""O módulo do motor de verdade, com um processo de mentira no lugar do llama-server (motor_de_mentira.py)."""

import base64
import ctypes
import http.client
import json
import subprocess
import sys
import time
from pathlib import Path
from threading import Event, Thread

import pytest

from clicker_bot.motor import ErroNoMotor, Interrompido, Motor, PrazoEsgotado, TextoLongo

# o Python de fora do venv: o do venv é um lançador, que abre outro processo
COMANDO = [sys._base_executable, str(Path(__file__).with_name("motor_de_mentira.py"))]
ARQUIVOS = ("modelo.gguf", "projetor.gguf")


@pytest.fixture
def motor():
    m = Motor(COMANDO)
    yield m
    m.fechar()


def perguntar(motor, arquivos=ARQUIVOS, prazo=20, interromper=None):
    return motor.perguntar(arquivos, "OCR:", b"png", prazo, interromper or Event())


def vivo(pid):
    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.OpenProcess.restype = ctypes.c_void_p
    alca = kernel32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not alca:
        return False
    try:
        return kernel32.WaitForSingleObject(ctypes.c_void_p(alca), 0) != 0
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(alca))


def ate_morrer(pid):
    fim = time.monotonic() + 5
    while vivo(pid) and time.monotonic() < fim:
        time.sleep(0.02)
    return not vivo(pid)


def test_abre_no_primeiro_uso_e_serve_as_seguintes(motor):
    primeira, inteiro = perguntar(motor)
    segunda, _ = perguntar(motor)
    primeira, segunda = json.loads(primeira), json.loads(segunda)
    assert inteiro and primeira["pid"] == segunda["pid"]
    [conteudo] = [m["content"] for m in primeira["pedido"]["messages"]]
    assert conteudo[0]["image_url"]["url"] == "data:image/png;base64," + base64.b64encode(b"png").decode()
    assert conteudo[1]["text"] == "OCR:"


def test_outro_modelo_fecha_o_anterior(motor):
    primeira = json.loads(perguntar(motor)[0])
    segunda = json.loads(perguntar(motor, ("outro.gguf", "projetor.gguf"))[0])
    assert "outro.gguf" in segunda["argumentos"] and ate_morrer(primeira["pid"])


def test_fechar_encerra_o_processo_e_vale_chamar_de_novo(motor):
    pid = json.loads(perguntar(motor)[0])["pid"]
    motor.fechar()
    motor.fechar()
    assert ate_morrer(pid)


def test_so_escuta_neste_pc_e_recusa_um_pedido_sem_a_chave(motor):
    argumentos = json.loads(perguntar(motor)[0])["argumentos"]
    par = dict(zip(argumentos, argumentos[1:]))
    assert par["--host"] == "127.0.0.1"
    assert not any("api" in a for a in argumentos)  # a linha de comando qualquer programa lê
    conexao = http.client.HTTPConnection("127.0.0.1", int(par["--port"]), timeout=5)
    conexao.request("POST", "/v1/chat/completions", b"{}", {"Content-Length": "2"})
    assert conexao.getresponse().status == 401


def test_resposta_cortada_pelo_limite_do_modelo(motor, monkeypatch):
    monkeypatch.setenv("MODO", "cortado")
    assert perguntar(motor)[1] is False


@pytest.mark.parametrize("modo", ["lento", "carregando"])
def test_interromper_para_em_menos_de_1_s_e_fecha(motor, monkeypatch, modo):
    monkeypatch.setenv("MODO", modo)
    interromper, quando = Event(), []

    def interromper_depois_de_abrir():
        while not motor._processo:  # criar o processo demora com o PC ocupado, e não é o que se mede aqui
            time.sleep(0.01)
        time.sleep(1)
        quando.append(time.monotonic())
        interromper.set()

    Thread(target=interromper_depois_de_abrir, daemon=True).start()
    with pytest.raises(Interrompido):
        perguntar(motor, interromper=interromper)
    assert time.monotonic() - quando[0] < 1
    assert motor._processo is None


@pytest.mark.parametrize("modo", ["lento", "carregando"])
def test_o_prazo_conta_o_carregamento_e_fecha(motor, monkeypatch, modo):
    monkeypatch.setenv("MODO", modo)
    inicio = time.monotonic()
    with pytest.raises(PrazoEsgotado):
        perguntar(motor, prazo=1.5)
    assert time.monotonic() - inicio < 5 and motor._processo is None


@pytest.mark.parametrize("modo, trecho", [("nao_abre", "não abriu"), ("morre", "fechou"), ("erro", "sem memória")])
def test_falhas_com_motivo_claro(motor, monkeypatch, modo, trecho):
    monkeypatch.setenv("MODO", modo)
    with pytest.raises(ErroNoMotor, match=trecho):
        perguntar(motor)
    monkeypatch.setenv("MODO", "")
    assert perguntar(motor)[1]  # a leitura seguinte abre outro


def test_sem_o_arquivo_do_motor():
    with pytest.raises(ErroNoMotor, match="não abriu"):
        perguntar(Motor(["nao-existe.exe"]))


def test_o_processo_nao_sobrevive_ao_app_encerrado_a_forca():
    codigo = (
        "import json, sys, time; from threading import Event; from clicker_bot.motor import Motor\n"
        f"m = Motor({COMANDO!r}); print(json.loads(m.perguntar({ARQUIVOS!r}, 'x', b'', 20, Event())[0])['pid'], flush=True); time.sleep(60)"
    )
    app = subprocess.Popen([sys.executable, "-c", codigo], stdout=subprocess.PIPE, text=True, cwd=Path(__file__).parent.parent)
    try:
        pid = int(app.stdout.readline())
        assert vivo(pid)
    finally:
        app.kill()
    assert ate_morrer(pid)


# ---- as perguntas do bloco AI ----

MODELO = ("ai.gguf",)
ESQUEMA = {"type": "object"}


def responder(motor, vezes=1, prazo=20, arquivos=MODELO):
    return motor.responder(arquivos, "instrução", "texto lido", ESQUEMA, {"enable_thinking": False}, vezes, prazo, Event())


def test_responder_manda_a_instrucao_o_texto_e_o_esquema_separados_e_sem_projetor(motor):
    [veio] = responder(motor)
    veio = json.loads(veio)
    assert veio["pedido"]["messages"] == [{"role": "system", "content": "instrução"}, {"role": "user", "content": "texto lido"}]
    assert veio["pedido"]["response_format"]["json_schema"]["schema"] == ESQUEMA
    assert veio["pedido"]["chat_template_kwargs"] == {"enable_thinking": False}
    assert "--mmproj" not in veio["argumentos"] and "ai.gguf" in veio["argumentos"]
    assert 0 < int(veio["argumentos"][veio["argumentos"].index("--reasoning-budget") + 1]) < 3000  # o raciocínio tem um teto


def test_tres_respostas_num_pedido_so(motor):
    vieram = [json.loads(r) for r in responder(motor, 3)]
    assert len(vieram) == 3 and vieram[0]["pedido"]["n"] == 3 and vieram[0]["pedido"]["temperature"] > 0


def test_ler_e_responder_trocam_de_modelo_sem_sobrar_processo(motor):
    leitor = json.loads(perguntar(motor)[0])["pid"]
    ai = json.loads(responder(motor)[0])["pid"]
    assert ate_morrer(leitor)
    assert json.loads(perguntar(motor)[0])["pid"] != ai and ate_morrer(ai)


def test_o_texto_que_nao_cabe_no_modelo_tem_erro_proprio(motor, monkeypatch):
    monkeypatch.setenv("MODO", "longo")
    with pytest.raises(TextoLongo):
        responder(motor)


@pytest.mark.parametrize("modo, trecho", [("nao_abre", "não abriu"), ("morre", "fechou"), ("erro", "sem memória")])
def test_responder_falha_com_motivo_claro(motor, monkeypatch, modo, trecho):
    monkeypatch.setenv("MODO", modo)
    with pytest.raises(ErroNoMotor, match=trecho):
        responder(motor)
