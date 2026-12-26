"""Base dos testes reais: importar este módulo já espera o PC ficar livre."""
import ctypes, json, subprocess, sys, tempfile, time, os
from ctypes import wintypes as w
from pynput._util.win32 import INPUT, INPUT_union, KEYBDINPUT, MOUSEINPUT
u=ctypes.windll.user32
S=os.path.dirname(os.path.abspath(__file__))
SAIDA=tempfile.mkdtemp()
sys.path.insert(0,os.path.dirname(S))
sys.stdout.reconfigure(errors="replace"); sys.stderr.reconfigure(errors="replace")  # no terminal em cp1252, um "≥" derrubava o print
class LII(ctypes.Structure): _fields_=[('cb',w.UINT),('t',w.DWORD)]
def ocioso():
    l=LII(8); u.GetLastInputInfo(ctypes.byref(l)); return ((ctypes.windll.kernel32.GetTickCount()-l.t)&0xFFFFFFFF)/1000
def exigir_pc_livre(parado=15,limite=300):
    """Só deixa começar depois de `parado` segundos sem mouse nem teclado; desiste após `limite`."""
    print(f'Esperando {parado} s sem ninguém usar o mouse e o teclado...',flush=True)
    fim=time.time()+limite
    while ocioso()<parado:
        if time.time()>fim: raise SystemExit('ABORTADO: alguém está usando o PC')
        time.sleep(.2)
exigir_pc_livre()
def titulo():
    b=ctypes.create_unicode_buffer(200); u.GetWindowTextW(u.GetForegroundWindow(),b,200); return b.value
NOSSAS={'Clicker-Bot','Editor de fluxos','Marcar na tela','ALVO-TESTE','OCR','ALVO-TEXTO','ALVO-V50','ALVO-V51'}
BANDEJA={'Shell_TrayWnd','NotifyIconOverflowWindow','TopLevelWindowForOverflowXamlIsland'}
u.WindowFromPoint.restype=u.GetAncestor.restype=w.HWND
def sob_o_mouse():
    """Título e classe da janela de cima sob o cursor."""
    p=w.POINT(); u.GetCursorPos(ctypes.byref(p)); h=u.GetAncestor(u.WindowFromPoint(p),2)
    t=ctypes.create_unicode_buffer(200); c=ctypes.create_unicode_buffer(200)
    u.GetWindowTextW(h,t,200); u.GetClassNameW(h,c,200); return t.value,c.value
def mandar(i):
    # trava: um clique de teste já caiu num jogo aberto na frente; só clica no app, no alvo ou na bandeja
    if i.type==0 and i.value.mi.dwFlags&0x82A:
        t,c=sob_o_mouse()
        if t not in NOSSAS and c not in BANDEJA: raise SystemExit(f'ABORTADO: o clique cairia em "{t or c}", fora do app e do alvo')
    u.SendInput(1,ctypes.byref(i),ctypes.sizeof(INPUT))
def tecla(vk,desce):
    ext = 1 if vk in (0xA3,0xA5,0x23,0x24) else 0
    mandar(INPUT(type=1,value=INPUT_union(ki=KEYBDINPUT(wVk=vk,wScan=u.MapVirtualKeyW(vk,0),dwFlags=ext|(0 if desce else 2)))))
    time.sleep(.02)
def toque(vk,*mods):
    for m in mods: tecla(m,True)
    tecla(vk,True); tecla(vk,False)
    for m in reversed(mods): tecla(m,False)
def clique(x,y):
    u.SetCursorPos(x,y); time.sleep(.05)
    for f in (2,4): mandar(INPUT(type=0,value=INPUT_union(mi=MOUSEINPUT(dwFlags=f)))); time.sleep(.05)
def abrir_alvo(arq,alvo="alvo.py"):
    if os.path.exists(arq): os.remove(arq)
    p=subprocess.Popen([sys.executable,os.path.join(S,alvo),arq]); time.sleep(1.5); clique(400,350); time.sleep(.3)
    if titulo()!="ALVO-TESTE": p.kill(); raise SystemExit("ABORTADO: alvo sem foco: "+titulo())
    return p
def ler(arq):
    time.sleep(.3)
    while "\n@@" not in (t:=open(arq,encoding="utf8").read()): time.sleep(.01)  # o alvo está reescrevendo
    return t.split("\n@@")
SHIFT,CTRL,ALTGR=0xA0,0xA2,0xA5
def digitar():
    for vk,*m in [(0x4F,SHIFT),(0x4C,),(0xDB,),(0x41,),(0x20,),(0xBA,),(0xDE,),(0x41,),(0x4F,),(0x20,),(0xDE,SHIFT),(0x45,),(0x51,ALTGR),(0x31,SHIFT)]:
        toque(vk,*m)
def ponto_na_tela(j,sel):
    """O centro do elemento `sel` da janela pywebview `j`, em pixels da tela. Rola o elemento até o meio da vista antes de medir: dentro de um
    popup que rola, o centro de um campo escondido cairia na janela de trás. Use com SetCursorPos dentro de `pixels_fisicos()`."""
    x,y=j.evaluate_js(f'(()=>{{const e=document.querySelector({json.dumps(sel)});e.scrollIntoView({{block:"center"}});const r=e.getBoundingClientRect();return [(r.left+r.width/2)*devicePixelRatio,(r.top+r.height/2)*devicePixelRatio]}})()')
    p=w.POINT(round(x),round(y)); u.ClientToScreen(j.native.Handle.ToInt32(),ctypes.byref(p)); return p.x,p.y
def sair():
    """O "Sair" do ícone: fechar a janela só a esconde. O app precisa rodar com alter_sys=True."""
    sys.modules['__main__'].sair()
def focar(h):
    """Põe a janela acima das outras e clica em um ponto vazio da página: aberta por um teste, ela pode nascer atrás."""
    for z in (-1,-2): u.SetWindowPos(w.HWND(h),w.HWND(z),0,0,0,0,3)
    r=w.RECT(); u.GetWindowRect(h,ctypes.byref(r)); clique(r.left+150,r.top+60); time.sleep(.4)
    assert titulo()=='Clicker-Bot',titulo()
