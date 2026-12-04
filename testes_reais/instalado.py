"""Instala por cima, abre o .exe e desinstala, conferindo os dados. Rode o empacotar.py antes. No fim, o app fica desinstalado."""
import ctypes, json, os, subprocess, sys, tempfile, time, traceback, winreg
from pathlib import Path
import lib
from clicker_bot import VERSAO
APP=Path(os.environ['LOCALAPPDATA'],'Programs','Clicker-Bot'); EXE=APP/'Clicker-Bot.exe'; DADOS=Path(os.environ['LOCALAPPDATA'],'Clicker-Bot')
INSTALADOR=Path(lib.S).parent/'dist'/f'Clicker-Bot-{VERSAO}.exe'; RUN=r'Software\Microsoft\Windows\CurrentVersion\Run'; falhas=0
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra,flush=True)
def instalar(): subprocess.run([INSTALADOR,'/VERYSILENT','/SUPPRESSMSGBOXES'],timeout=180); time.sleep(5)
def inicio():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN) as k: return winreg.QueryValueEx(k,'Clicker-Bot')[0]
    except OSError: return None
def pids(): return [int(l.split('","')[1]) for l in subprocess.run(['tasklist','/fo','csv','/nh','/fi','imagename eq Clicker-Bot.exe'],capture_output=True,text=True).stdout.splitlines() if l.startswith('"')]
def janela():
    achadas=[]
    @ctypes.WINFUNCTYPE(ctypes.c_bool,ctypes.c_void_p,ctypes.c_void_p)
    def ver(h,_):
        p=lib.w.DWORD(); lib.u.GetWindowThreadProcessId(lib.w.HWND(h),ctypes.byref(p)); b=ctypes.create_unicode_buffer(50); lib.u.GetWindowTextW(lib.w.HWND(h),b,50)
        if p.value in pids_agora and b.value=='Clicker-Bot' and lib.u.IsWindowVisible(lib.w.HWND(h)): achadas.append(h)
        return True
    pids_agora=pids(); lib.u.EnumWindows(ver,None); return achadas[0] if achadas else None
def fechar(): subprocess.run(['taskkill','/f','/im','Clicker-Bot.exe'],capture_output=True); time.sleep(1.5)
def conteudo(): return {str(a.relative_to(DADOS)):a.read_bytes() for a in DADOS.rglob('*') if a.is_file()}
alvo=None
try:
    instalar(); confere('abre ao instalar, na tela',bool(janela())); antes=conteudo(); velho=pids()
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN,0,winreg.KEY_ALL_ACCESS) as k: winreg.DeleteValue(k,'Clicker-Bot')
    instalar(); confere('por cima: fecha o aberto e reabre',len(pids())==1 and pids()!=velho,velho,pids())
    confere('mantem os dados',conteudo()==antes,len(antes),'arquivos'); confere('nao religa o inicio com o Windows',inicio() is None)
    fechar(); pasta=Path(tempfile.mkdtemp()); (pasta/'Clicker-Bot'/'gravacoes').mkdir(parents=True); ambiente=os.environ|{'LOCALAPPDATA':str(pasta)}
    etapas=[dict(tempo=t,tipo='tecla',vk=0x41,scan=30,estendida=False,pressionar=p) for t,p in ((.2,True),(.22,False))]
    from clicker_bot.dispositivo import Dispositivo
    d=dict(resolucao=Dispositivo.resolucao(None),duracao=.5,ajustes=dict(velocidade=1,ciclos=1),etapas=etapas); (pasta/'Clicker-Bot'/'gravacoes'/'um.json').write_text(json.dumps(d))
    subprocess.Popen([EXE,'--escondido'],env=ambiente); time.sleep(5); confere('--escondido nao mostra a janela',bool(pids()) and not janela())
    subprocess.run([EXE],env=ambiente,timeout=30); time.sleep(2); h=janela(); confere('abrir de novo mostra a janela',bool(h))
    lib.focar(h); r=lib.w.RECT(); lib.u.GetWindowRect(lib.w.HWND(h),ctypes.byref(r)); lib.clique(r.left+180,r.top+270); time.sleep(.5)
    arq=lib.SAIDA+'/alvo.txt'; alvo=lib.abrir_alvo(arq); lib.toque(0x78); time.sleep(2); t=lib.ler(arq)[0]; alvo.kill(); confere('executa uma gravacao',t=='a',repr(t)); fechar()
    subprocess.Popen([EXE,'--escondido']); time.sleep(4)
    subprocess.run([APP/'unins000.exe','/VERYSILENT','/SUPPRESSMSGBOXES'],timeout=120); time.sleep(4)
    confere('desinstalar fecha o app e tira os arquivos',not pids() and not EXE.exists()); confere('tira o inicio com o Windows',inicio() is None); confere('e mantem os dados',conteudo()==antes)
except BaseException: traceback.print_exc(); falhas+=1
finally:
    if alvo: alvo.kill()
print('FALHAS:',falhas)
