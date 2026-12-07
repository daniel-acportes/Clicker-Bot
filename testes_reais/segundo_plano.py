"""App de verdade: × esconde, o ícone reabre e sai, e as execuções e gravações com a janela escondida."""
import ctypes, json, subprocess, sys, tempfile, threading, time, traceback
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
pasta=Path(tempfile.mkdtemp()); (pasta/'gravacoes').mkdir(); orig=ap.App.__init__; ref=[]
def init(self,d,p,*n,**k): ref.append(self); orig(self,d,pasta,*n,**k)
ap.App.__init__=init; start=webview.start; F9=0x78; falhas=0
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra,flush=True)
def letra(vk,t): return [dict(tempo=t+d,tipo='tecla',vk=vk,scan=lib.u.MapVirtualKeyW(vk,0),estendida=False,pressionar=p) for d,p in ((0,True),(.02,False))]
def foto(nome,x,y,larg,alt):
    """Salva a região da tela e diz quantas cores ela tem: uma janela em branco tem só uma."""
    from System.Drawing import Bitmap,Graphics,Size
    b=Bitmap(larg,alt); g=Graphics.FromImage(b); g.CopyFromScreen(x,y,0,0,Size(larg,alt)); b.Save(str(Path(lib.SAIDA)/nome))
    return len({b.GetPixel(i,j).ToArgb() for i in range(0,larg,9) for j in range(0,alt,9)})
def teste():
    jan=webview.windows[0]; alvo=None
    try:
        jan.events.loaded.wait(20); time.sleep(2); app=ref[0]; m=sys.modules['__main__']; h=jan.native.Handle.ToInt32()
        dados=dict(resolucao=app._dispositivo.resolucao(),duracao=.5,ajustes=dict(velocidade=1,ciclos=1),etapas=letra(0x41,.2))
        (pasta/'gravacoes'/'um.json').write_text(json.dumps(dados),encoding='utf8'); jan.evaluate_js('carregar()'); app.selecionar('um')
        visivel=lambda: bool(lib.u.IsWindowVisible(h)); fim=lambda: [time.sleep(.01) for _ in range(800) if app._execucao]
        def fechar(): lib.u.PostMessageW(h,0x0112,0xF060,0); time.sleep(1)  # o mesmo que clicar no ×
        def icone():  # clique de verdade: só ele deixa a janela vir para a frente
            from System.Reflection import BindingFlags as B
            campo=lambda n: m.icone.GetType().GetField(n,B.NonPublic|B.Instance).GetValue(m.icone)
            class Id(ctypes.Structure): _fields_=[('cb',lib.w.DWORD),('h',lib.w.HWND),('id',lib.w.UINT),('guid',ctypes.c_byte*16)]
            i=Id(ctypes.sizeof(Id),campo('window').Handle.ToInt64(),campo('id')); r=lib.w.RECT()
            for _ in range(2):  # escondido atrás da setinha, o Windows dá o lugar dela: o primeiro clique a abre
                atras=ctypes.windll.shell32.Shell_NotifyIconGetRect(ctypes.byref(i),ctypes.byref(r)); lib.clique((r.left+r.right)//2,(r.top+r.bottom)//2); time.sleep(1)
                if not atras: break
        def pintada(nome):
            r=lib.w.RECT(); lib.u.GetWindowRect(h,ctypes.byref(r)); n=foto(nome,r.left+20,r.top+50,r.right-r.left-40,r.bottom-r.top-80); return n>10,n
        fechar(); confere('× esconde',not visivel())
        icone(); confere('o icone mostra, na frente',visivel() and lib.titulo()=='Clicker-Bot',lib.titulo()); confere('sem ficar em branco',*pintada('reaberta.png'))
        r=lib.w.RECT(); lib.u.GetWindowRect(h,ctypes.byref(r)); x,y=jan.evaluate_js("(()=>{const c=document.querySelector('#botao-fluxos').getBoundingClientRect();return [(c.x+c.width/2)*devicePixelRatio,(c.y+c.height/2)*devicePixelRatio]})()")
        p=lib.w.POINT(round(x),round(y)); lib.u.ClientToScreen(h,ctypes.byref(p)); assert lib.titulo()=='Clicker-Bot',lib.titulo(); lib.clique(p.x,p.y); time.sleep(.7)
        confere('e recebe cliques',jan.evaluate_js("document.querySelector('#botao-fluxos').getAttribute('aria-selected')")=='true')
        lib.u.ShowWindow(h,6); time.sleep(.5); icone(); confere('minimizada, o icone restaura',not lib.u.IsIconic(h),*pintada('restaurada.png'))
        fechar(); outra=subprocess.run([sys.executable,'-m','clicker_bot'],cwd=lib.os.path.dirname(lib.S),timeout=30); time.sleep(1)
        confere('abrir de novo mostra a que ja existe',visivel() and outra.returncode==0,outra.returncode)
        fechar(); arq=lib.SAIDA+'/alvo.txt'; alvo=lib.abrir_alvo(arq); lib.toque(F9); time.sleep(.3); fim(); time.sleep(1); t=lib.ler(arq)[0]
        confere('F9 executa escondida e ela continua escondida',t=='a' and not visivel(),repr(t))
        dados['resolucao']=[1,1]; (pasta/'gravacoes'/'um.json').write_text(json.dumps(dados),encoding='utf8'); lib.toque(F9); time.sleep(2.5)
        l,a=lib.u.GetSystemMetrics(0),lib.u.GetSystemMetrics(1); foto('notificacao.png',l-500,a-400,500,400); confere('erro nao mostra a janela (ver notificacao.png)',not visivel())
        lib.toque(F9,lib.CTRL); time.sleep(.5); confere('grava escondida',app._etapas is not None and not visivel())
        lib.clique(400,350); lib.toque(0x42); time.sleep(.3); lib.toque(F9,lib.CTRL); time.sleep(1.5); alvo.kill()
        confere('terminar a gravacao mostra a janela e pede o nome',visivel() and jan.evaluate_js("document.querySelector('#nomear').open"))
        lib.toque(0x58); time.sleep(.3); confere('da para digitar o nome direto',jan.evaluate_js("document.querySelector('#nomear input').value")=='x',lib.titulo())
        fechar(); m.icone.ContextMenuStrip.Items[1].PerformClick(); time.sleep(2); confere('Sair com gravacao sem nome mostra a janela',visivel() and lib.u.IsWindow(h))
        jan.evaluate_js("document.querySelector('#nomear').close('ok')"); app.descartar(); fechar()
        dados.update(resolucao=app._dispositivo.resolucao(),duracao=30,etapas=[dict(tempo=.1,tipo='tecla',vk=0xA2,scan=0x1D,estendida=False,pressionar=True)]); (pasta/'gravacoes'/'um.json').write_text(json.dumps(dados),encoding='utf8')
        lib.toque(F9); time.sleep(1); confere('Ctrl preso pela execucao',bool(lib.u.GetAsyncKeyState(lib.CTRL)&0x8000))
        subprocess.run([sys.executable,'-m','clicker_bot','--sair'],cwd=lib.os.path.dirname(lib.S),timeout=30); [time.sleep(.1) for _ in range(100) if lib.u.IsWindow(h)]; confere('--sair para a execucao, solta o Ctrl e fecha',not lib.u.GetAsyncKeyState(lib.CTRL)&0x8000 and not lib.u.IsWindow(h),'Ctrl',bool(lib.u.GetAsyncKeyState(lib.CTRL)&0x8000),'janela',bool(lib.u.IsWindow(h)))
    except BaseException: traceback.print_exc(); confere('sem erro',False)
    finally:
        if alvo: alvo.kill()
        print('FALHAS:',falhas,lib.SAIDA,flush=True)
        if lib.u.IsWindow(h): ref[0].descartar(); lib.sair()
webview.start=lambda:(threading.Thread(target=teste).start(),start())
import runpy; runpy.run_module('clicker_bot',run_name='__main__',alter_sys=True)
