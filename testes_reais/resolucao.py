"""Executar em outra resolução (ADR 0003): troca de verdade e volta ao terminar, ao parar, ao sair e se o processo morrer.
A gravação de teste só move o mouse no meio da tela. Ao fim, a resolução sempre volta à do registro."""
import sys, time, tempfile, traceback, json, ctypes, subprocess
from pathlib import Path
import lib
from clicker_bot.app import App
from clicker_bot import dispositivo as d
pasta=Path(tempfile.mkdtemp()); (pasta/'gravacoes').mkdir()
disp=d.Dispositivo(); app=App(disp,pasta,lambda e,dd=None:print('  evento',e,dd))
time.sleep(.5); falhas=0
ORIGINAL=disp.resolucao()
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra,flush=True)
def do_registro():
    m=d.DEVMODEW(dmSize=ctypes.sizeof(d.DEVMODEW)); d.user32.EnumDisplaySettingsW(None,-2,ctypes.byref(m)); return [m.dmPelsWidth,m.dmPelsHeight]
def gravacao(nome,res,ciclos):
    x,y=res[0]//2,res[1]//2
    etapas=[dict(tempo=t/10,tipo='movimento',x=x+(t%5)*20,y=y) for t in range(1,20)]
    (pasta/'gravacoes'/f'{nome}.json').write_text(json.dumps(dict(resolucao=res,duracao=2,ajustes=dict(velocidade=1,ciclos=ciclos),etapas=etapas)),encoding='utf8')
    app.selecionar(nome)
def ate(cond,limite=15):
    t=time.time()
    while not cond() and time.time()-t<limite: time.sleep(.05)
    return cond()
def fim(limite=15): return ate(lambda: not app._execucao,limite)
modos=disp.modos(); print('original',ORIGINAL,'monitores',disp.monitores(),'escala',disp.escala())
ALVO=[1920,1080] if [1920,1080] in modos and ORIGINAL!=[1920,1080] else next(m for m in modos if m!=ORIGINAL)
print('alvo',ALVO)
try:
    if disp.monitores()!=1: raise SystemExit('ABORTADO: o teste precisa de um monitor só')
    print('executar até o fim')
    gravacao('uma',ALVO,1); app.executar()
    confere('trocou para o alvo',ate(lambda: disp.resolucao()==ALVO),disp.resolucao())
    confere('registro intocado durante a troca',do_registro()==ORIGINAL,do_registro())
    confere('terminou',fim()); confere('voltou ao terminar',ate(lambda: disp.resolucao()==ORIGINAL,5),disp.resolucao())
    confere('resultado terminou',app.historico()[0]['resultado']=='terminou')
    print('parar no meio')
    gravacao('sempre',ALVO,None); app.executar()
    confere('trocou',ate(lambda: disp.resolucao()==ALVO)); time.sleep(1); app.executar()
    confere('parou',fim()); confere('voltou ao parar',ate(lambda: disp.resolucao()==ORIGINAL,5),disp.resolucao())
    print('sair do app no meio')
    app.executar(); confere('trocou',ate(lambda: disp.resolucao()==ALVO)); time.sleep(1)
    confere('fechar deixa sair',app.fechar() is True); confere('voltou ao sair',disp.resolucao()==ORIGINAL,disp.resolucao())
    print('processo que morre no meio da troca')
    filho=subprocess.Popen([sys.executable,'-c',f'from clicker_bot import dispositivo as d; d.Dispositivo.trocar_resolucao(None,{ALVO[0]},{ALVO[1]}); import time; time.sleep(60)'],cwd=lib.os.path.dirname(lib.S))
    confere('o filho trocou',ate(lambda: disp.resolucao()==ALVO)); filho.kill(); filho.wait()
    confere('o Windows desfez sozinho',ate(lambda: disp.resolucao()==ORIGINAL,10),disp.resolucao())
except BaseException: traceback.print_exc(); falhas+=1
finally:
    if app._execucao: app.executar(); fim()
    if disp.resolucao()!=ORIGINAL: d.user32.ChangeDisplaySettingsExW(None,None,None,0,None); time.sleep(3)
    confere('resolução final igual à original',disp.resolucao()==ORIGINAL,disp.resolucao())
print('FALHAS:',falhas)
