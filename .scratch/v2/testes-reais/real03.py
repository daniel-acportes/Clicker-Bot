import sys, threading, time, json, tempfile, traceback
from pathlib import Path
S=sys.argv[1]; sys.path[:0]=['.',S]
import lib, webview
import clicker_bot.app as ap
pasta=Path(tempfile.mkdtemp()); orig=ap.App.__init__; ref=[]
def init(self,d,p,n): ref.append(self); orig(self,d,pasta,n)
ap.App.__init__=init
start=webview.start
F9=0x78
def preparar(nome,d): (pasta/'gravacoes'/f'{nome}.json').write_text(json.dumps(d),encoding='utf8'); ref[0].selecionar(nome)
def parado(): 
    t=time.time()
    while ref[0]._execucao and time.time()-t<15: time.sleep(.005)
    return round(time.time()-t,3)
def teste():
    jan=webview.windows[0]; alvo=None
    try:
        jan.events.loaded.wait(20); time.sleep(1.5); app=ref[0]
        arq=S+"/alvo.txt"; alvo=lib.abrir_alvo(arq)
        lib.toque(F9,lib.CTRL); time.sleep(.6)
        assert lib.titulo()=="ALVO-TESTE", lib.titulo()
        lib.clique(400,350); lib.digitar(); lib.toque(0x24,lib.CTRL); lib.toque(0x5A); lib.toque(0x23,lib.CTRL); lib.toque(0x57); time.sleep(.3)
        lib.toque(F9,lib.CTRL); time.sleep(1); feito=lib.ler(arq); alvo.kill()
        print('salvar',app.salvar('r')); app_json=json.loads((pasta/'gravacoes'/'r.json').read_text(encoding='utf8'))
        jan.evaluate_js("document.querySelector('#nomear').close('ok')")
        # executar 1 ciclo, com um F9 no meio
        meio=len(app_json['etapas'])//2; t=app_json['etapas'][meio]['tempo']
        f9=dict(tempo=t,tipo='tecla',vk=F9,scan=0x43,estendida=False)
        app_json['etapas'].append(0); app_json['etapas'].pop()
        app_json['ajustes']['ciclos']=1; e=app_json['etapas']
        fim=e[-1]['tempo']; e+= [f9|dict(tempo=fim,pressionar=True), f9|dict(tempo=fim,pressionar=False)]
        e+= [dict(tempo=fim,tipo='tecla',vk=0x4B,scan=0x25,estendida=False,pressionar=p) for p in (True,False)]
        preparar('r1',app_json); alvo=lib.abrir_alvo(arq)
        t0=time.time(); lib.toque(F9); time.sleep(.1); parado(); dur=time.time()-t0; time.sleep(.5)
        rep=lib.ler(arq); alvo.kill()
        print('ORIGINAL ',feito); print('EXECUTADO',rep)
        print('texto reproduzido (mais o k do fim):',rep[0]==feito[0]+'k','| duracao',round(dur,2),'gravada',app_json['duracao'])
        print('frente apos terminar:',lib.titulo())
        # posicao exata do cursor
        import random; p=lib.w.POINT(); bons=0
        for _ in range(200):
            x,y=random.randrange(0,2560),random.randrange(0,1080)
            app._dispositivo.enviar(dict(tipo='rolagem',dx=0,dy=0,x=x,y=y)); lib.u.GetCursorPos(lib.ctypes.byref(p)); bons+=(p.x,p.y)==(x,y)
        print('posicoes exatas',bons,'/200')
        # parar em pausa longa, com Ctrl preso pela execucao
        longa=dict(app_json,duracao=30,etapas=[dict(tempo=.1,tipo='tecla',vk=0xA2,scan=0x1D,estendida=False,pressionar=True)])
        preparar('longa',longa); lib.toque(F9); time.sleep(1.2)
        print('ctrl preso:',bool(lib.u.GetAsyncKeyState(0xA2)&0x8000),'executando',bool(app._execucao))
        t0=time.time(); lib.tecla(F9,True); parado(); print('parou em',round(time.time()-t0,3),'s'); lib.tecla(F9,False)
        print('ctrl solto:',not lib.u.GetAsyncKeyState(0xA2)&0x8000)
        # fechar durante a execucao
        time.sleep(1); lib.toque(F9); time.sleep(1); print('executando',bool(app._execucao)); 
    except BaseException: traceback.print_exc()
    finally:
        if alvo: alvo.kill()
        jan.destroy(); time.sleep(.5)
        print('ctrl solto ao fechar:',not lib.u.GetAsyncKeyState(0xA2)&0x8000, flush=True)
webview.start=lambda:(threading.Thread(target=teste,daemon=False).start(),start())
import runpy; runpy.run_module('clicker_bot',run_name='__main__')
