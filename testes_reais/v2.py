"""App de verdade: monta um fluxo arrastando, executa com F9 e regrava pelo menu."""
import ctypes, json, tempfile, threading, time, traceback
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
pasta=Path(tempfile.mkdtemp()); (pasta/'gravacoes').mkdir(); orig=ap.App.__init__; ref=[]
def init(self,d,p,n): ref.append(self); orig(self,d,pasta,n)
ap.App.__init__=init; start=webview.start; F9=0x78; falhas=0
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra)
def letra(vk,t): return [dict(tempo=t+d,tipo='tecla',vk=vk,scan=lib.u.MapVirtualKeyW(vk,0),estendida=False,pressionar=p) for d,p in ((0,True),(.02,False))]
def mouse(f): lib.mandar(lib.INPUT(type=0,value=lib.INPUT_union(mi=lib.MOUSEINPUT(dwFlags=f)))); time.sleep(.05)
def teste():
    jan=webview.windows[0]; alvo=None
    try:
        jan.events.loaded.wait(20); time.sleep(2); app=ref[0]; h=jan.native.Handle.ToInt32(); js=jan.evaluate_js
        for n,vk in (('um',0x41),('dois',0x42)):
            dados=dict(resolucao=app._dispositivo.resolucao(),duracao=.3,ajustes=dict(velocidade=2,ciclos=3),etapas=letra(vk,.1))
            (pasta/'gravacoes'/f'{n}.json').write_text(json.dumps(dados),encoding='utf8')
        js('carregar()'); time.sleep(1)
        r=lib.w.RECT(); lib.u.GetWindowRect(h,ctypes.byref(r)); lib.clique(r.left+300,r.top+12); time.sleep(.4)
        assert lib.titulo()=='Clicker-Bot',lib.titulo()
        def ponto(sel,i=0):
            x,y=js(f"(()=>{{const c=document.querySelectorAll({json.dumps(sel)})[{i}].getBoundingClientRect();return [(c.x+c.width/2)*devicePixelRatio,(c.y+c.height/2)*devicePixelRatio]}})()")
            p=lib.w.POINT(round(x),round(y)); lib.u.ClientToScreen(h,ctypes.byref(p)); return p.x,p.y
        def clicar(sel,i=0): lib.clique(*ponto(sel,i)); time.sleep(.7)
        ordem=lambda: js("[...document.querySelectorAll('.nome-item')].map(e=>e.textContent).join()")
        clicar('[data-aba=fluxos][role=tab]'); clicar('#novo-fluxo'); lib.toque(0x46)
        clicar('.opcao',0); clicar('.opcao',1); confere('montou',ordem()=='dois,um',ordem())
        def arrastar():
            (x,y),(_,y2)=ponto('.alca',1),ponto('.alca',0); lib.u.SetCursorPos(x,y); time.sleep(.1); mouse(2)
            for k in range(1,11): lib.u.SetCursorPos(x,round(y+(y2-12-y)*k/10)); time.sleep(.03)
        arrastar(); confere('arrasta',ordem()=='um,dois',ordem()); lib.toque(0x1B); time.sleep(.4); mouse(4); time.sleep(.4)
        confere('Esc desfaz o arraste e a janela fica',ordem()=='dois,um' and js("document.querySelector('#fluxo').open"),ordem())
        arrastar(); mouse(4); time.sleep(.6); clicar('#fluxo .principal')
        confere('salvou',[g['nome'] for g in json.loads((pasta/'fluxos'/'f.json').read_text(encoding='utf8'))['gravacoes']]==['um','dois'])
        clicar('#lista-fluxos .selecionar'); confere('selecionou',app.listar_fluxos()['selecionado']=='f')
        arq=lib.SAIDA+'/alvo.txt'; alvo=lib.abrir_alvo(arq); lib.toque(F9); time.sleep(2.5); t=lib.ler(arq)[0]; alvo.kill(); confere('F9 executa o fluxo em ordem',t=='ab',repr(t))
        time.sleep(1); clicar('[data-aba=gravacoes][role=tab]'); x,y=ponto('#lista .selecionar',1); lib.u.SetCursorPos(x,y); time.sleep(.1); mouse(8); mouse(16); time.sleep(1)
        clicar('[data-acao=regravar]'); time.sleep(.7); confere('regravar minimiza e grava',bool(lib.u.IsIconic(h)) and app._etapas is not None)
        alvo=lib.abrir_alvo(arq); lib.toque(0x43); time.sleep(.3); lib.toque(F9,lib.CTRL); time.sleep(1.2); alvo.kill()
        confere('pergunta se substitui "um"',js("document.querySelector('#substituir').open && document.querySelector('#substituir .alvo').textContent")=='um')
        clicar('#substituir .principal'); d=json.loads((pasta/'gravacoes'/'um.json').read_text(encoding='utf8'))
        confere('trocou as etapas e manteve os ajustes',any(e.get('vk')==0x43 for e in d['etapas']) and d['ajustes']==dict(velocidade=2,ciclos=3),d['ajustes'])
    except BaseException: traceback.print_exc(); confere('sem erro',False)
    finally:
        mouse(4)
        if alvo: alvo.kill()
        print('FALHAS:',falhas,flush=True); jan.destroy()
webview.start=lambda:(threading.Thread(target=teste,daemon=True).start(),start())
import runpy; runpy.run_module('clicker_bot',run_name='__main__')
