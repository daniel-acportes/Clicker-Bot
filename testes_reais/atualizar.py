"""Atualizar pelo botão, com um servidor local no lugar do GitHub. Rode o empacotar.py antes. No fim, desinstala o app."""
import hashlib, json, os, subprocess, sys, tempfile, threading, time, traceback
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import lib
if len(sys.argv)<2:  # o app antigo precisa fechar de verdade: ele roda em outro processo
    APP=Path(os.environ['LOCALAPPDATA'],'Programs','Clicker-Bot')
    abertos=lambda: 'Clicker-Bot.exe' in subprocess.run(['tasklist','/fi','imagename eq Clicker-Bot.exe'],capture_output=True,text=True,errors='replace').stdout
    antigo=subprocess.Popen([sys.executable,__file__,'app']); fim=time.time()+120
    while not abertos() and time.time()<fim: time.sleep(.5)
    time.sleep(5); falhas=0
    for nome,ok in (('instalou e abriu a versao nova',abertos() and (APP/'Clicker-Bot.exe').exists()),('a antiga fechou',antigo.poll() is not None)): falhas+=not ok; print('ok   ' if ok else 'FALHA',nome)
    antigo.kill(); subprocess.run([APP/'unins000.exe','/VERYSILENT','/SUPPRESSMSGBOXES'],timeout=120); print('FALHAS:',falhas); sys.exit(falhas)
import webview
from clicker_bot import VERSAO, atualizacao
RAIZ=Path(lib.S).parent; EXE=RAIZ/'dist'/f'Clicker-Bot-{VERSAO}.exe'
site=Path(tempfile.mkdtemp()); (site/'novo.exe').write_bytes(EXE.read_bytes()); dados=EXE.read_bytes()
servidor=HTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(site))); base=f'http://127.0.0.1:{servidor.server_port}/'
(site/'latest').write_text(json.dumps(dict(tag_name='v99.0.0',assets=[dict(name='novo.exe',browser_download_url=base+'novo.exe',size=len(dados),digest='sha256:'+hashlib.sha256(dados).hexdigest())])))
threading.Thread(target=servidor.serve_forever,daemon=True).start(); atualizacao.ULTIMA=base+'latest'
os.environ['LOCALAPPDATA']=tempfile.mkdtemp(); sys.frozen=True; start=webview.start; falhas=0
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra,flush=True)
def teste():
    jan=webview.windows[0]
    try:
        jan.events.loaded.wait(20); time.sleep(3); h=jan.native.Handle.ToInt32(); js=jan.evaluate_js
        confere('o botao aparece',not js("document.querySelector('#abrir-atualizacao').hidden"))
        js("document.querySelector('#abrir-atualizacao').click()"); time.sleep(.6); js("document.querySelector('#atualizacao form').requestSubmit()")
    except BaseException: traceback.print_exc(); confere('sem erro',False)
webview.start=lambda:(threading.Thread(target=teste).start(),start())
import runpy; runpy.run_module('clicker_bot',run_name='__main__',alter_sys=True)
