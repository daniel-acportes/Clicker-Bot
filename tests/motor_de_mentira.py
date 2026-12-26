"""O llama-server de mentira do test_motor.py: um processo que serve /health e /v1/chat/completions como o de verdade. A variável MODO diz como ele falha."""

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODO = os.environ.get("MODO", "")
args = dict(zip(sys.argv[1::1], sys.argv[2::1]))
if MODO == "nao_abre":
    sys.exit(3)
nascimento = time.monotonic()


class Servidor(BaseHTTPRequestHandler):
    def responder(self, codigo, dados):
        corpo = json.dumps(dados).encode()
        self.send_response(codigo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        pronto = MODO != "carregando" and time.monotonic() - nascimento > 0.2
        self.responder(200 if pronto else 503, {})

    def do_POST(self):
        pedido = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.headers.get("Authorization") != f"Bearer {os.environ['LLAMA_API_KEY']}":
            return self.responder(401, {})
        if MODO == "lento":
            time.sleep(30)
        if MODO == "morre":
            os._exit(9)
        if MODO == "erro":
            return self.responder(500, {"error": {"message": "sem memória"}})
        if MODO == "longo":
            return self.responder(400, {"error": {"message": "request exceeds the context", "type": "exceed_context_size_error"}})
        eco = {"pid": os.getpid(), "argumentos": sys.argv[1:], "pedido": pedido}
        escolha = {"finish_reason": "length" if MODO == "cortado" else "stop", "message": {"content": json.dumps(eco)}}
        self.responder(200, {"choices": [escolha] * pedido.get("n", 1)})

    def log_message(self, *a):
        pass


ThreadingHTTPServer((args["--host"], int(args["--port"])), Servidor).serve_forever()
