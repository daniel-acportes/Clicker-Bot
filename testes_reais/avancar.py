"""Fluxo de duas gravações: Ctrl+Shift+F9 avança, e a segunda sai sem Ctrl nem Shift."""
import sys, time, tempfile, traceback, json
from pathlib import Path
import lib
from clicker_bot.app import App
from clicker_bot.dispositivo import Dispositivo
pasta=Path(tempfile.mkdtemp()); (pasta/'gravacoes').mkdir()
app=App(Dispositivo(),pasta,lambda e,d=None:print('  evento',e,d))
time.sleep(.5); arq=lib.SAIDA+'/alvo.txt'; F9=0x78; falhas=0
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra)
def letra(vk,t): return [dict(tempo=t+d,tipo='tecla',vk=vk,scan=lib.u.MapVirtualKeyW(vk,0),estendida=False,pressionar=p) for d,p in ((0,True),(.02,False))]
def gravacao(nome,duracao,etapas):
    dados=dict(resolucao=app._dispositivo.resolucao(),duracao=duracao,ajustes=dict(velocidade=1,ciclos=None),etapas=etapas)
    (pasta/'gravacoes'/f'{nome}.json').write_text(json.dumps(dados),encoding='utf8')
gravacao('um',.2,letra(0x41,.1)); gravacao('dois',.5,letra(0x42,0)+letra(0x42,.2))
ctrl=dict(tipo='tecla',vk=lib.CTRL,scan=0x1D,estendida=False)
gravacao('presa',30,[dict(ctrl,tempo=.1,pressionar=True),dict(ctrl,tempo=30,pressionar=False)])
def fluxo(*nomes):
    app.salvar_fluxo('f',[dict(tipo='gravacao',nome=n,velocidade=1,ciclos=c) for n,c in nomes],'f' if (pasta/'fluxos'/'f.json').exists() else None); app.selecionar_fluxo('f')
def fim(limite=5):
    t=time.time()
    while app._execucao and time.time()-t<limite: time.sleep(.005)
    return not app._execucao
def segurar_avancar(segundos):
    for vk in (lib.CTRL,lib.SHIFT,F9): lib.tecla(vk,True)
    time.sleep(segundos); antes=lib.ler(arq)[0]
    for vk in (F9,lib.SHIFT,lib.CTRL): lib.tecla(vk,False)
    return antes
alvo=None
try:
    print('avancar de "ate avancar", segurando as teclas 1 s')
    alvo=lib.abrir_alvo(arq); fluxo(('um',None),('dois',1)); lib.toque(F9); time.sleep(1)
    durante=segurar_avancar(1); confere('terminou',fim()); texto,teclas=lib.ler(arq); alvo.kill()
    confere('a primeira repetiu',texto.count('a')>=2,repr(texto)); confere('nada da segunda com as teclas apertadas','b' not in durante.lower(),repr(durante))
    confere('segunda sem Ctrl nem Shift',texto.endswith('bb') and 'B' not in teclas.split(),teclas)
    print('gravacao que segura Ctrl')
    alvo=lib.abrir_alvo(arq); fluxo(('presa',3),('dois',1)); lib.toque(F9); time.sleep(.8)
    confere('Ctrl preso pela execucao',bool(lib.u.GetAsyncKeyState(lib.CTRL)&0x8000))
    segurar_avancar(.3); confere('terminou',fim()); texto,_=lib.ler(arq); alvo.kill(); confere('texto',texto=='bb',repr(texto))
    confere('Ctrl e Shift soltos',not any(lib.u.GetAsyncKeyState(v)&0x8000 for v in (lib.CTRL,lib.SHIFT)))
    print('parar o fluxo inteiro')
    alvo=lib.abrir_alvo(arq); fluxo(('um',None),('dois',1)); lib.toque(F9); time.sleep(.7); lib.toque(F9)
    confere('F9 para o fluxo',fim(1)); time.sleep(.6); texto,_=lib.ler(arq); confere('a segunda nao rodou','b' not in texto,repr(texto))
except BaseException: traceback.print_exc(); falhas+=1
finally:
    if app._execucao: app.executar()
    for vk in (F9,lib.SHIFT,lib.CTRL): lib.tecla(vk,False)
    if alvo: alvo.kill()
print('FALHAS:',falhas)
