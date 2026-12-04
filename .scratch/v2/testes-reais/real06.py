import sys, threading, time, json, tempfile, traceback, subprocess, ctypes
from ctypes import wintypes as w
from pathlib import Path
S=sys.argv[1]; sys.path[:0]=['.',S]
import lib
class LII(ctypes.Structure): _fields_=[('cb',w.UINT),('t',w.DWORD)]
l=LII(8); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(l)); ocioso=(ctypes.windll.kernel32.GetTickCount()-l.t)/1000
print('ocioso ha',round(ocioso),'s; janela na frente:',repr(lib.titulo()))
if ocioso<60: raise SystemExit('ABORTADO: alguem esta usando o PC')
import webview, clicker_bot.app as ap
pasta=Path(tempfile.mkdtemp()); orig=ap.App.__init__; ref=[]
def init(self,d,p,n): ref.append(self); orig(self,d,pasta,n)
ap.App.__init__=init; start=webview.start
ALT,CTRL,G,F8,F9,F7=0xA4,0xA2,0x47,0x77,0x78,0x76
def teste():
    jan=webview.windows[0]; alvo=oc=None
    try:
        jan.events.loaded.wait(20); time.sleep(1.5); app=ref[0]; h=jan.native.Handle.ToInt32()
        r=w.RECT(); lib.u.GetWindowRect(h,ctypes.byref(r)); lib.clique(r.left+300,r.top+12); time.sleep(.4)
        assert lib.titulo()=='Clicker-Bot',lib.titulo()
        def js(x): return jan.evaluate_js(x)
        js("document.querySelector('#abrir-atalhos').click()"); time.sleep(.7)
        def trocar(qual,*teclas):
            js(f"document.querySelector('.escolha[data-qual={qual}]').click()"); time.sleep(.4)
            assert lib.titulo()=='Clicker-Bot',lib.titulo()
            lib.toque(*teclas); time.sleep(.6)
            return {k:v['nome'] for k,v in app.atalhos().items()}, js("(e=>e.hidden?'':e.textContent)(document.querySelector('#atalhos .erro'))")
        print('Alt+G ',trocar('gravar',G,ALT)); print('F8    ',trocar('executar',F8))
        print('igual ',trocar('gravar',F8)); print('letra ',trocar('gravar',0x41))
        oc=subprocess.Popen([sys.executable,S+'/ocupa.py'],stdout=subprocess.PIPE,text=True); print('outro programa registrou Ctrl+F7:',oc.stdout.readline().strip())
        print('ocupado',trocar('gravar',F7,CTRL)); oc.kill()
        js("document.querySelector('.escolha[data-qual=gravar]').click()"); time.sleep(.3); lib.toque(0x1B); time.sleep(.6)
        print('Esc fechou o modal:',not js("document.querySelector('#atalhos').open"),'| config:',json.loads((pasta/'config.json').read_text(encoding='utf8'))['atalhos']['gravar'])
        arq=S+'/alvo.txt'; alvo=lib.abrir_alvo(arq)
        lib.toque(F9,CTRL); time.sleep(.5); print('Ctrl+F9 antigo ignorado:',app._etapas is None)
        lib.toque(G,ALT); time.sleep(.8); print('gravando com Alt+G:',app._etapas is not None)
        assert lib.titulo()=='ALVO-TESTE',lib.titulo()
        lib.toque(0x41); lib.toque(0x51,lib.ALTGR); lib.toque(0x42); time.sleep(.3)
        lib.toque(G,ALT); time.sleep(1); texto=lib.ler(arq); alvo.kill(); print('texto gravado:',texto,'| parou:',app._etapas is None)
        print('salvar',app.salvar('r')); js("document.querySelector('#nomear').close('ok')")
        print('ajustes',app.salvar_ajustes(1,1)); alvo=lib.abrir_alvo(arq)
        lib.toque(F8); time.sleep(.2); t=time.time()
        while app._execucao and time.time()-t<10: time.sleep(.01)
        time.sleep(.5); print('executado com F8:',lib.ler(arq)); alvo.kill()
        p=pasta/'gravacoes'/'r.json'; d=json.loads(p.read_text(encoding='utf8')); d|=dict(duracao=30,etapas=[]); p.write_text(json.dumps(d),encoding='utf8')
        lib.toque(F8); time.sleep(.6); a=bool(app._execucao); lib.toque(F8); time.sleep(.3); print('F8 inicia e para:',a,not app._execucao)
    except BaseException: traceback.print_exc()
    finally:
        for p in (alvo,oc):
            if p: p.kill()
        jan.destroy()
webview.start=lambda:(threading.Thread(target=teste,daemon=True).start(),start())
import runpy; runpy.run_module('clicker_bot',run_name='__main__')
