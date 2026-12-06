"""Gravar em outra resolução (ticket 06 da v3.1): troca de verdade ao começar a gravar e volta ao terminar e ao sair.
A gravação só aperta o Shift. Ao fim, a resolução sempre volta à original."""
import sys, time, tempfile, traceback, json
from pathlib import Path
import lib
from clicker_bot.app import App
from clicker_bot import dispositivo as d
pasta=Path(tempfile.mkdtemp()); (pasta/'gravacoes').mkdir()
disp=d.Dispositivo(); app=App(disp,pasta,lambda e,dd=None:print('  evento',e,dd))
time.sleep(.5); falhas=0
ORIGINAL=disp.resolucao(); ALVO=[1920,1080]
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra,flush=True)
def ate(cond,limite=15):
    t=time.time()
    while not cond() and time.time()-t<limite: time.sleep(.05)
    return cond()
def shift():
    lib.tecla(0xA0,True); lib.tecla(0xA0,False)
print('original',ORIGINAL,'monitores',disp.monitores())
try:
    if disp.monitores()!=1: raise SystemExit('PULADO: o teste precisa de um monitor só')
    if ALVO not in disp.modos(): raise SystemExit('PULADO: o monitor não aceita 1920×1080')
    if ORIGINAL==ALVO: raise SystemExit('PULADO: a tela já está em 1920×1080; mude antes para outra resolução')
    confere('escolha salva',app.salvar_gravar_em(ALVO) is None)
    print('gravar até o fim')
    app.gravar(); confere('trocou para 1920×1080',ate(lambda: disp.resolucao()==ALVO),disp.resolucao())
    time.sleep(.5); shift(); time.sleep(.5); app.gravar()
    confere('restaurou ao terminar',ate(lambda: disp.resolucao()==ORIGINAL,5),disp.resolucao())
    confere('salvou',app.salvar('g') is None)
    confere('a gravação guarda 1920×1080',json.loads((pasta/'gravacoes'/'g.json').read_text(encoding='utf8'))['resolucao']==ALVO)
    print('sair do app no meio da gravação')
    app.gravar(); confere('trocou',ate(lambda: disp.resolucao()==ALVO)); time.sleep(.5); shift(); time.sleep(.5)
    app.fechar(); confere('restaurou ao sair',ate(lambda: disp.resolucao()==ORIGINAL,5),disp.resolucao())
    app.descartar()
except BaseException: traceback.print_exc(); falhas+=1
finally:
    if app._etapas is not None: app.gravar()
    if disp.resolucao()!=ORIGINAL: d.user32.ChangeDisplaySettingsExW(None,None,None,0,None); time.sleep(3)
    confere('resolução final igual à original',disp.resolucao()==ORIGINAL,disp.resolucao())
print('FALHAS:',falhas)
