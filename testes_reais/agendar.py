"""Um agendamento para o minuto seguinte avisa duas vezes e digita em outra janela; a do app sai da frente e não volta."""
import ctypes, json, sys, tempfile, threading, time, traceback
from datetime import datetime, timedelta
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
pasta=Path(tempfile.mkdtemp()); (pasta/'gravacoes').mkdir(); orig=ap.App.__init__; ref=[]
def init(self,d,p,*n,**k): ref.append(self); orig(self,d,pasta,*n,**k)
ap.App.__init__=init; start=webview.start; falhas=0
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra,flush=True)
def teste():
    jan=webview.windows[0]; alvo=None
    try:
        jan.events.loaded.wait(20); time.sleep(2); app=ref[0]; h=jan.native.Handle.ToInt32(); m=sys.modules['__main__']
        avisos=[]; mostrados=[]; notificar=m.notificar; m.icone.BalloonTipShown+=lambda *_: mostrados.append(1)
        def anotar(texto,ag=None): avisos.append((datetime.now(),texto)); notificar(texto,ag)
        m.notificar=anotar
        etapas=[dict(tempo=t,tipo='tecla',vk=0x41,scan=30,estendida=False,pressionar=p) for t,p in ((.5,True),(.52,False))]
        (pasta/'gravacoes'/'um.json').write_text(json.dumps(dict(resolucao=app._dispositivo.resolucao(),duracao=1,ajustes=dict(velocidade=1,ciclos=None),etapas=etapas)),encoding='utf8')
        quando=datetime.now()+timedelta(minutes=2 if datetime.now().second>15 else 1)
        def agendar(**m): return app.salvar_agendamento(dict(hora=f'{quando:%H:%M}',dias=None,data=f'{quando:%Y-%m-%d}',tipo='gravacao',nome='um',repeticoes=2,antecedencia=2)|m)
        confere('agendou',agendar() is None); lib.focar(h); arq=lib.SAIDA+'/alvo.txt'; alvo=lib.abrir_alvo(arq); time.sleep(1); m.ao_clicar_no_balao(); time.sleep(1.5)
        confere('clicar no aviso oferece nao rodar',jan.evaluate_js("document.querySelector('#aviso-agendamento').open")); jan.evaluate_js("document.querySelector('#aviso-agendamento').close('')"); lib.clique(400,350)
        while datetime.now()<quando.replace(second=0): time.sleep(.2)
        time.sleep(6); texto=lib.ler(arq)[0]; confere('digitou no horario, com as repeticoes',texto=='aa',repr(texto))
        falta=[round((quando.replace(second=0,microsecond=0)-a).total_seconds()) for a,_ in avisos]; print(avisos); confere('dois avisos, o segundo a 30 s e em maiusculas',len(avisos)==2 and 28<=falta[1]<=30 and avisos[1][1].isupper(),falta); confere('o Windows recebeu os avisos',len(mostrados)>=1,len(mostrados))
        confere('a janela saiu da frente e nao voltou',bool(lib.u.IsIconic(h)) and lib.titulo()=='ALVO-TESTE',lib.titulo())
        confere('ficou desligado, sem rodar de novo',[a['ligado'] for a in app.agendamentos()]==[False])
    except BaseException: traceback.print_exc(); confere('sem erro',False)
    finally:
        if alvo: alvo.kill()
        print('FALHAS:',falhas,flush=True); lib.sair()
webview.start=lambda:(threading.Thread(target=teste,daemon=True).start(),start())
import runpy; runpy.run_module('clicker_bot',run_name='__main__',alter_sys=True)
