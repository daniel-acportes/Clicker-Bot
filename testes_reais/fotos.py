"""Execução real com e sem fotos: mede o atraso dos envios e confere as fotos."""
import json, tempfile, time, traceback
from pathlib import Path
import lib
from clicker_bot.app import App
from clicker_bot.dispositivo import Dispositivo
pasta=Path(tempfile.mkdtemp()); (pasta/'gravacoes').mkdir(); d=Dispositivo(); app=App(d,pasta,lambda e,x=None:None); falhas=0
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra,flush=True)
# 8 s: letras a cada 20 ms e cliques no alvo, com 10 cliques rápidos seguidos
etapas=[dict(tempo=i*.02,tipo='tecla',vk=0x41,scan=30,estendida=False,pressionar=i%2==0) for i in range(400)]
for t in [2.005,4.005,*(6.005+k*.06 for k in range(10))]:
    etapas+=[dict(tempo=t+x,tipo='botao',botao='left',x=400,y=350,pressionar=p) for x,p in ((0,True),(.01,False))]
etapas.sort(key=lambda e:e['tempo']); (pasta/'gravacoes'/'g.json').write_text(json.dumps(dict(resolucao=d.resolucao(),duracao=8,ajustes=dict(velocidade=1,ciclos=1),etapas=etapas)))
app.selecionar('g'); envios=[]; enviar=d.enviar
def medir(e): envios.append(d.agora()); enviar(e)
d.enviar=medir; alvo=None
def rodar():
    envios.clear(); app.executar(); t=d.agora()
    while app._execucao: time.sleep(.01)
    time.sleep(.5); atrasos=sorted((e-envios[0]-(x['tempo']-etapas[0]['tempo']))*1000 for e,x in zip(envios,etapas)); return atrasos[len(atrasos)//2],atrasos[int(len(atrasos)*.99)],atrasos[-1]
try:
    alvo=lib.abrir_alvo(lib.SAIDA+'/alvo.txt'); app.ligar_fotos(False); sem=rodar(); app.ligar_fotos(True); com=rodar(); com=rodar()
    print('atraso em ms (mediana, 99%, pior): sem fotos',[round(x,1) for x in sem],'com fotos',[round(x,1) for x in com]); confere('fotos nao atrasam',com[1]<sem[1]+5)
    h=app.historico(); f=app.fotos_da_execucao(h[0]['id']); t=[x['tempo'] for x in f]; print(h[0],t)
    confere('uma por segundo e uma por clique',8<=len(f)<=20); confere('no maximo 5 por segundo',all(b-a>=.19 for a,b in zip(t,t[1:])))
    confere('todos os cliques marcados',sum(len(x['cliques']) for x in f)==12,sum(len(x['cliques']) for x in f)); confere('sem fotos, entra sem elas',h[2]['fotos']==0 and h[2]['resultado']=='terminou')
    print(pasta/'historico'/h[0]['id']/f[3]['arquivo'])
except BaseException: traceback.print_exc(); falhas+=1
finally:
    if app._execucao: app.executar()
    if alvo: alvo.kill()
print('FALHAS:',falhas)
