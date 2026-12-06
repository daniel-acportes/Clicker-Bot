"""Marcar na tela e as ações do ticket 05/04 de verdade: abre o editor, marca com cliques e arrasto reais, confere o Esc e executa um fluxo
(clique + texto 'ação ç' + teclas + roda) numa janela-alvo. Mexe no mouse e no teclado: o PC precisa estar livre."""
import ctypes, json, tempfile, threading, time, traceback
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
from clicker_bot.dispositivo import pixels_fisicos
pasta=Path(tempfile.mkdtemp()); (pasta/'gravacoes').mkdir(); orig=ap.App.__init__; ref=[]
def init(self,d,p,*n,**k): ref.append(self); orig(self,d,pasta,*n,**k)
ap.App.__init__=init; start=webview.start; F9,F8,ESC=0x78,0x77,0x1B; falhas=0
P=(450,350)  # dentro da janela-alvo (500x300 em 200,200), com ou sem escala do Windows
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra,flush=True)
def esperar(cond,limite=15):
    fim=time.time()+limite
    while time.time()<fim:
        try:
            if cond(): return True
        except Exception: pass
        time.sleep(.1)
    return False
def mouse(f): lib.mandar(lib.INPUT(type=0,value=lib.INPUT_union(mi=lib.MOUSEINPUT(dwFlags=f)))); time.sleep(.05)
def cursor(x,y):
    with pixels_fisicos(): lib.u.SetCursorPos(int(x),int(y))
def posicao():
    p=lib.w.POINT()
    with pixels_fisicos(): lib.u.GetCursorPos(ctypes.byref(p))
    return p.x,p.y
def clicar_em(x,y): cursor(x,y); time.sleep(.15); mouse(2); mouse(4); time.sleep(.3)
def arrastar(a,b,passos=12):
    cursor(*a); time.sleep(.2); mouse(2)
    for i in range(1,passos+1): cursor(a[0]+(b[0]-a[0])*i/passos,a[1]+(b[1]-a[1])*i/passos); time.sleep(.03)
    time.sleep(.1); mouse(4); time.sleep(.3)
def alca(j): return j.native.Handle.ToInt32()
def visivel(j): return bool(lib.u.IsWindowVisible(alca(j)))
def perto(a,b,t=2): return all(abs(x-y)<=t for x,y in zip(a,b))
def ponto(j,sel):
    x,y=j.evaluate_js(f"(()=>{{const c=document.querySelector({json.dumps(sel)}).getBoundingClientRect();return [(c.x+c.width/2)*devicePixelRatio,(c.y+c.height/2)*devicePixelRatio]}})()")
    p=lib.w.POINT(round(x),round(y)); lib.u.ClientToScreen(alca(j),ctypes.byref(p)); return p.x,p.y
def clicar(j,sel,pausa=.8):
    clicar_em(*ponto(j,sel)); time.sleep(pausa)
def janela_de_marcar():
    return webview.windows[-1] if len(webview.windows)==3 else None
def esperar_marcador():
    ok=esperar(lambda:(m:=janela_de_marcar()) and m.evaluate_js("document.documentElement.hasAttribute('data-pronto')"))
    time.sleep(.5); return ok
def teste():
    jan=webview.windows[0]; alvo=None
    try:
        jan.events.loaded.wait(20); time.sleep(2); app=ref[0]; tela=list(app._dispositivo.resolucao())
        app.abrir_editor(); esperar(lambda:len(webview.windows)==2,10); time.sleep(4); ed=webview.windows[-1]
        for z in (-1,-2): lib.u.SetWindowPos(lib.w.HWND(alca(ed)),lib.w.HWND(z),0,0,0,0,3)
        clicar_em(*ponto(ed,'#nome-fluxo')); confere('o editor está em foco',lib.titulo()=='Editor de fluxos',lib.titulo())
        # adicionar a ação de clique pela torre, com o mouse
        clicar(ed,'#novo-bloco'); clicar(ed,'[data-categoria=acoes]'); clicar(ed,'#lista-acoes .opcao')
        confere('o clique entrou no fluxo',ed.evaluate_js("estado.blocos.map(b=>b.tipo).join()")=='clique')
        # marcar um ponto: o editor some, o print ocupa a tela toda e o clique real devolve as coordenadas
        clicar(ed,'#marcar-na-tela',.3)
        confere('a janela de marcar abriu',esperar_marcador())
        mk=janela_de_marcar()
        if mk:
            confere('o editor ficou escondido',not visivel(ed))
            confere('o print ocupa a tela toda',perto(mk.evaluate_js("[innerWidth*devicePixelRatio,innerHeight*devicePixelRatio]"),tela,3),tela)
            confere('a janela de marcar está em foco (o Esc chega a ela)',lib.titulo()=='Marcar na tela',lib.titulo())
            cursor(*P); time.sleep(.4)
            confere('a lupa mostra a coordenada do cursor',perto([int(n) for n in mk.evaluate_js("document.querySelector('#lupa output').textContent").split(',')],P,1),mk.evaluate_js("document.querySelector('#lupa output').textContent"))
            mouse(2); mouse(4)
        confere('a janela de marcar fechou e o editor voltou',esperar(lambda:len(webview.windows)==2 and visivel(ed)))
        time.sleep(1)
        x,y=ed.evaluate_js("[estado.blocos[0].x,estado.blocos[0].y]")
        confere('o clique devolveu o ponto, em pixels da tela',perto((x,y),P,1),(x,y))
        confere('a resolução do fluxo é a da tela',ed.evaluate_js("estado.resolucao")==tela,ed.evaluate_js("estado.resolucao"))
        # Esc cancela sem mudar nada
        for z in (-1,-2): lib.u.SetWindowPos(lib.w.HWND(alca(ed)),lib.w.HWND(z),0,0,0,0,3)
        clicar(ed,'#marcar-na-tela',.3); esperar_marcador(); lib.toque(ESC)
        confere('Esc fecha a janela de marcar e o editor volta',esperar(lambda:len(webview.windows)==2 and visivel(ed)))
        time.sleep(1)
        confere('Esc não mudou o ponto',perto(tuple(ed.evaluate_js("[estado.blocos[0].x,estado.blocos[0].y]")),P,1))
        # marcar uma área arrastando (pedida direto ao App, sem passar pelo painel)
        confere('o App aceita marcar',app.iniciar_marcacao(tela) is None)
        esperar_marcador(); arrastar((500,300),(800,500))
        achado=[None]
        esperar(lambda:achado.__setitem__(0,app.marcacao()) or achado[0],5); r=achado[0] or {}
        confere('arrastar devolve uma área',perto(r.get('area',[0]*4),[500,300,300,200],3) and r.get('resolucao')==tela,r)
        confere('depois da área o editor volta',esperar(lambda:len(webview.windows)==2 and visivel(ed)))
        # o resto do fluxo: texto com acento, teclas escolhidas apertando e a roda
        ed.evaluate_js("adicionar({tipo:'texto',texto:'ação ç'}); adicionar({tipo:'teclas',atalho:null}); 0"); time.sleep(1.2)
        clicar(ed,'#escolher-teclas',.5); lib.toque(F8,lib.CTRL)
        confere('as teclas foram escolhidas apertando',esperar(lambda:(ed.evaluate_js("estado.blocos[2].atalho&&estado.blocos[2].atalho.nome")=='Ctrl+F8'),5),ed.evaluate_js("estado.blocos[2].atalho"))
        ed.evaluate_js("adicionar({tipo:'rolar',direcao:'baixo',cliques:2}); campoNome.value='f'; salvar(); 0")
        confere('o fluxo foi salvo',esperar(lambda:(pasta/'fluxos'/'f.json').exists(),8))
        d=json.loads((pasta/'fluxos'/'f.json').read_text(encoding='utf8')) if (pasta/'fluxos'/'f.json').exists() else {}
        confere('o arquivo tem os quatro blocos e a resolução',[b['tipo'] for b in d.get('blocos',[])]==['clique','texto','teclas','rolar'] and d.get('resolucao')==tela,d)
        app.fechar_editor(); esperar(lambda:len(webview.windows)==1,8)
        # executar com F9 numa janela-alvo e conferir o que ela recebeu
        app.selecionar_fluxo('f'); arq=lib.SAIDA+'/alvo.txt'; alvo=lib.abrir_alvo(arq)
        lib.toque(F9); time.sleep(5); texto,teclas=lib.ler(arq)[:2]; fim=posicao(); alvo.kill(); alvo=None
        confere('o texto com acento e cedilha chegou inteiro',texto=='ação ç',repr(texto))
        confere('as teclas chegaram (Ctrl e F8)','Control_L F8' in teclas,teclas)
        confere('o cursor ficou no ponto marcado',perto(fim,P,2),fim)
        confere('a execução terminou sem erro',[i['resultado'] for i in app.historico()][:1]==['terminou'],[i['resultado'] for i in app.historico()])
    except BaseException: traceback.print_exc(); confere('sem erro',False)
    finally:
        mouse(4)
        if alvo: alvo.kill()
        print('FALHAS:',falhas,flush=True); lib.sair()
webview.start=lambda:(threading.Thread(target=teste,daemon=True).start(),start())
import runpy; runpy.run_module('clicker_bot',run_name='__main__',alter_sys=True)
