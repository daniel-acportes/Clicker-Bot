"""App de verdade: exporta pela janela de salvar do Windows, apaga, e importa pela janela de abrir. Não executa nada."""
import ctypes, json, tempfile, threading, time, traceback, zipfile
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
pasta=Path(tempfile.mkdtemp()); (pasta/'gravacoes').mkdir(); orig=ap.App.__init__; ref=[]
def init(self,d,p,*n,**k): ref.append(self); orig(self,d,pasta,*n,**k)
ap.App.__init__=init; start=webview.start; falhas=0
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra)
def letra(vk,t): return [dict(tempo=t+d,tipo='tecla',vk=vk,scan=lib.u.MapVirtualKeyW(vk,0),estendida=False,pressionar=p) for d,p in ((0,True),(.02,False))]
def escrever(texto):
    """Digita o texto como caracteres Unicode (KEYEVENTF_UNICODE), sem depender do layout."""
    for c in texto:
        for f in (4,6): lib.mandar(lib.INPUT(type=1,value=lib.INPUT_union(ki=lib.KEYBDINPUT(wVk=0,wScan=ord(c),dwFlags=f)))); time.sleep(.01)
def teste():
    jan=webview.windows[0]
    try:
        jan.events.loaded.wait(20); time.sleep(2); app=ref[0]; h=jan.native.Handle.ToInt32(); js=jan.evaluate_js
        for n,vk in (('um',0x41),('dois',0x42)):
            dados=dict(resolucao=app._dispositivo.resolucao(),duracao=.3,ajustes=dict(velocidade=1,ciclos=1),etapas=letra(vk,.1))
            (pasta/'gravacoes'/f'{n}.json').write_text(json.dumps(dados),encoding='utf8')
        (pasta/'fluxos').mkdir(); (pasta/'fluxos'/'f.json').write_text(json.dumps(dict(repeticao=1,gravacoes=[dict(nome='um',velocidade=1,ciclos=1)])),encoding='utf8')
        js('carregar(); carregarFluxos()'); time.sleep(1)
        lib.focar(h)
        def ponto(sel,i=0):
            x,y=js(f"(()=>{{const c=document.querySelectorAll({json.dumps(sel)})[{i}].getBoundingClientRect();return [(c.x+c.width/2)*devicePixelRatio,(c.y+c.height/2)*devicePixelRatio]}})()")
            p=lib.w.POINT(round(x),round(y)); lib.u.ClientToScreen(h,ctypes.byref(p)); return p.x,p.y
        def clicar(sel,i=0): lib.clique(*ponto(sel,i)); time.sleep(.7)
        arquivo=Path(lib.SAIDA)/'levar.clicker'
        clicar('#abrir-exportar'); clicar('#exportar .opcao',0); clicar('#exportar .opcao',2); clicar('#exportar input[name=nome]'); escrever('Teste real')
        clicar('#exportar .principal'); time.sleep(2.5); escrever(str(arquivo)); lib.toque(0x0D); time.sleep(1.5)
        confere('salvou o .clicker',arquivo.exists())
        with zipfile.ZipFile(arquivo) as z: nomes=set(z.namelist())
        confere('com as gravações e o fluxo',nomes=={'exportacao.json','gravacoes/um.json','gravacoes/dois.json','fluxos/f.json'},nomes)
        lib.focar(h)
        for n in ('um','dois'): app.excluir(n)
        app.excluir_fluxo('f'); js('carregar(); carregarFluxos()'); time.sleep(1)
        clicar('#abrir-importar'); time.sleep(2.5); escrever(str(arquivo)); lib.toque(0x0D); time.sleep(2)
        confere('partição das gravações',app.listar()['particoes']==['Teste real'],app.listar()['particoes'])
        confere('gravações importadas',sorted(g['nome'] for g in app.listar()['gravacoes'])==['dois','um'])
        confere('partição e fluxo importados',app.listar_fluxos()['particoes']==['Teste real'] and [f['nome'] for f in app.listar_fluxos()['fluxos']]==['f'])
        confere('a página mostra a partição',js("!!document.querySelector('#lista .particao[data-particao=\"Teste real\"]')"))
    except BaseException: traceback.print_exc(); confere('sem erro',False)
    finally:
        print('FALHAS:',falhas,flush=True); lib.sair()
webview.start=lambda:(threading.Thread(target=teste,daemon=True).start(),start())
import runpy; runpy.run_module('clicker_bot',run_name='__main__',alter_sys=True)
