"""App de verdade: executa um fluxo com F9 e regrava pelo menu."""
import ctypes, json, tempfile, threading, time, traceback
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
pasta=Path(tempfile.mkdtemp()); (pasta/'gravacoes').mkdir(); orig=ap.App.__init__; ref=[]
def init(self,d,p,*n,**k): ref.append(self); orig(self,d,pasta,*n,**k)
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
        lib.focar(h)
        def ponto(sel,i=0):
            x,y=js(f"(()=>{{const c=document.querySelectorAll({json.dumps(sel)})[{i}].getBoundingClientRect();return [(c.x+c.width/2)*devicePixelRatio,(c.y+c.height/2)*devicePixelRatio]}})()")
            p=lib.w.POINT(round(x),round(y)); lib.u.ClientToScreen(h,ctypes.byref(p)); return p.x,p.y
        def clicar(sel,i=0): lib.clique(*ponto(sel,i)); time.sleep(.7)
        # o fluxo nasce do editor (janela própria; montar e arrastar nele é testado na suíte); aqui o que vale é executar e regravar
        app.salvar_fluxo('f',[dict(tipo='gravacao',nome=n,velocidade=1,ciclos=1) for n in ('um','dois')]); js('carregarFluxos()'); time.sleep(.5)
        clicar('[data-aba=fluxos][role=tab]')
        confere('salvou',[g['nome'] for g in json.loads((pasta/'fluxos'/'f.json').read_text(encoding='utf8'))['blocos']]==['um','dois'])
        clicar('#lista-fluxos .selecionar'); confere('selecionou',app.listar_fluxos()['selecionado']=='f')
        app.abrir_editor('f'); time.sleep(4); ed=webview.windows[-1] if len(webview.windows)>1 else None
        confere('o editor abre numa segunda janela maximizada',ed is not None and bool(lib.u.IsZoomed(ed.native.Handle.ToInt32())))
        confere('o editor mostra os blocos do fluxo',ed is not None and ed.evaluate_js("document.querySelectorAll('.cartao').length")==2)
        app.abrir_editor(); time.sleep(1); confere('pedir outro editor não abre outra janela',len(webview.windows)==2)
        if ed:
            r=lib.w.RECT(); lib.u.GetWindowRect(ed.native.Handle.ToInt32(),ctypes.byref(r)); lib.clique(r.right-25,r.top+22); time.sleep(2)
        confere('o × fecha o editor sem alterações',len(webview.windows)==1 and not app.editor_aberto())
        lib.focar(h)
        arq=lib.SAIDA+'/alvo.txt'; alvo=lib.abrir_alvo(arq); lib.toque(F9); time.sleep(2.5); t=lib.ler(arq)[0]; alvo.kill(); confere('F9 executa o fluxo em ordem',t=='ab',repr(t))
        time.sleep(1); clicar('[data-aba=gravacoes][role=tab]'); x,y=ponto('#lista .selecionar',1); lib.u.SetCursorPos(x,y); time.sleep(.1); mouse(8); mouse(16); time.sleep(1)
        clicar('[data-acao=editar]'); clicar('#editar .regravar'); time.sleep(.7); confere('regravar minimiza e grava',bool(lib.u.IsIconic(h)) and app._etapas is not None)
        alvo=lib.abrir_alvo(arq); lib.toque(0x43); time.sleep(.3); lib.toque(F9,lib.CTRL); time.sleep(1.2); alvo.kill()
        confere('pergunta se substitui "um"',js("document.querySelector('#substituir').open && document.querySelector('#substituir .alvo').textContent")=='um')
        clicar('#substituir .principal'); d=json.loads((pasta/'gravacoes'/'um.json').read_text(encoding='utf8'))
        confere('trocou as etapas e manteve os ajustes',any(e.get('vk')==0x43 for e in d['etapas']) and d['ajustes']==dict(velocidade=2,ciclos=3),d['ajustes'])
    except BaseException: traceback.print_exc(); confere('sem erro',False)
    finally:
        mouse(4)
        if alvo: alvo.kill()
        print('FALHAS:',falhas,flush=True); lib.sair()
webview.start=lambda:(threading.Thread(target=teste,daemon=True).start(),start())
import runpy; runpy.run_module('clicker_bot',run_name='__main__',alter_sys=True)
