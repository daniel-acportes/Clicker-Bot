import ctypes, subprocess, sys, time, os
from ctypes import wintypes as w
from pynput._util.win32 import INPUT, INPUT_union, KEYBDINPUT, MOUSEINPUT
u=ctypes.windll.user32
S=os.path.dirname(os.path.abspath(__file__))
def titulo():
    b=ctypes.create_unicode_buffer(200); u.GetWindowTextW(u.GetForegroundWindow(),b,200); return b.value
def mandar(i): u.SendInput(1,ctypes.byref(i),ctypes.sizeof(INPUT))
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
def ler(arq): time.sleep(.3); return open(arq,encoding="utf8").read().split("\n@@")
SHIFT,CTRL,ALTGR=0xA0,0xA2,0xA5
def digitar():
    for vk,*m in [(0x4F,SHIFT),(0x4C,),(0xDB,),(0x41,),(0x20,),(0xBA,),(0xDE,),(0x41,),(0x4F,),(0x20,),(0xDE,SHIFT),(0x45,),(0x51,ALTGR),(0x31,SHIFT)]:
        toque(vk,*m)
