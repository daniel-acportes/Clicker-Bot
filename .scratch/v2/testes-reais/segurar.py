import sys, time, tempfile, traceback, ctypes
from ctypes import wintypes as w
from pathlib import Path
S=sys.argv[1]; sys.path[:0]=['.',S]
import lib
class LII(ctypes.Structure): _fields_=[('cb',w.UINT),('t',w.DWORD)]
def ocioso():
    l=LII(8); lib.u.GetLastInputInfo(ctypes.byref(l)); return (ctypes.windll.kernel32.GetTickCount()-l.t)/1000
t=time.time()
while ocioso()<8:
    if time.time()-t>400: raise SystemExit('ABORTADO: PC em uso')
    time.sleep(.5)
from clicker_bot.app import App
from clicker_bot.dispositivo import Dispositivo
app=App(Dispositivo(),Path(tempfile.mkdtemp()),lambda e,d=None:print('  evento',e,d))
time.sleep(.5); arq=S+'/log.txt'
def resumo():
    ev=[(float(a),b) for a,b in (l.split() for l in open(arq))]
    for k in 'WM':
        d=[a for a,b in ev if b==k+'-desce']; s=[a for a,b in ev if b==k+'-sobe']
        print(' ',k,'apertar:',len(d),'soltar:',len(s),'segurado:',round(s[-1]-d[0],2) if d and s else None)
alvo=None
try:
    alvo=lib.abrir_alvo(arq,"alvo_segurar.py"); Path(arq).write_text('')
    app.gravar(); time.sleep(.3)
    fim=time.time()+2; lib.tecla(0x57,True); time.sleep(.4)
    while time.time()<fim: lib.tecla(0x57,True); time.sleep(.013)
    lib.tecla(0x57,False); time.sleep(.3)
    def bot(f): lib.mandar(lib.INPUT(type=0,value=lib.INPUT_union(mi=lib.MOUSEINPUT(dwFlags=f))))
    bot(2); time.sleep(1.5); bot(4); time.sleep(.2)
    app.gravar(); time.sleep(.3); print('ORIGINAL'); resumo()
    print('salvar',app.salvar('r'),app.salvar_ajustes(1,1)); Path(arq).write_text('')
    assert lib.titulo()=='ALVO-TESTE'
    app.executar(); t=time.time()
    while app._execucao and time.time()-t<15: time.sleep(.02)
    time.sleep(.3); print('EXECUTADO'); resumo()
except BaseException: traceback.print_exc()
finally:
    app._execucao and app.executar()
    lib.tecla(0x57,False); lib.mandar(lib.INPUT(type=0,value=lib.INPUT_union(mi=lib.MOUSEINPUT(dwFlags=4))))
    if alvo: alvo.kill()
