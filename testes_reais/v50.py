"""App de verdade, v5.0: o Transcrever com o motor e o transcritor de verdade, os da pasta modelos/ (baixe-os antes na aba Inteligência artificial).
- uma janela-alvo mostra potências, R$ 24,00, 2B e 1.33M: um fluxo transcreve a área dela, e o texto precisa sair exato;
- outro faz Print temporário → Transcrever → Calcular → Digitar texto, com o texto trocado depois do print, e o que chega ao campo é conferido;
- o progresso do download não mostra a janela escondida, e "Ir para o download" a mostra na aba certa, com o editor aberto;
- nenhum llama-server sobra depois de sair no meio de uma leitura, nem depois de encerrar o app à força;
- com o motor preso ao processador, a mesma imagem é lida dentro do prazo.
Mexe no mouse e no teclado: a janela-alvo fica por cima das outras."""
import os, subprocess, sys, tempfile, threading, time, traceback, tkinter as tk
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
from clicker_bot.dispositivo import pixels_fisicos, user32
from clicker_bot.modelos import Modelos
from clicker_bot.motor import Motor
from clicker_bot.transcricao import PERGUNTA, sem_latex

RAIZ = Path(__file__).parent.parent
VITIMA = '--vitima' in sys.argv  # esta cópia só começa uma leitura e espera ser encerrada à força
LINHAS = ['a) 5² + 4', 'b) (3 + 7) × 2³ - 15', 'Preço: R$ 24,00', 'Receita: US$ 2B', 'Lucro: 1.33M']
pasta = Path(tempfile.mkdtemp()); orig = ap.App.__init__; ref = []; falhas = 0
def init(self, d, p, notificar, *n, **k):
    ref.append(self); orig(self, d, pasta, notificar, *n, **k)
    self._modelos = Modelos(RAIZ / 'modelos', ao_mudar=lambda: notificar('modelos', self.inteligencia_artificial()))
    self._motor = Motor([self._modelos.motor / 'llama-server.exe'])
ap.App.__init__ = init; start = webview.start
def confere(nome, ok, *extra):
    global falhas; falhas += not ok; print('ok   ' if ok else 'FALHA', nome, *extra, flush=True)
def esperar(cond, limite=15):
    fim = time.time() + limite
    while time.time() < fim:
        try:
            if cond(): return True
        except Exception: pass
        time.sleep(.1)
    return False
def motores():
    """Os PIDs dos llama-server abertos agora."""
    saida = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq llama-server.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True, errors='replace').stdout
    return {linha.split('","')[1] for linha in saida.splitlines() if linha.startswith('"llama')}
ANTES = motores()  # os de outro programa não contam
sobraram = lambda: motores() - ANTES
def visivel(j): return bool(lib.u.IsWindowVisible(j.native.Handle.ToInt32()))

alvo, pronto = {}, threading.Event()
def janela():
    """A janela-alvo, na própria thread: tk só aceita ser usado pela thread que o criou."""
    user32.SetThreadDpiAwarenessContext(-4)  # coordenadas em pixels da tela, como as do App
    raiz = tk.Tk(); raiz.title('ALVO-V50'); raiz.geometry('900x480+100+100'); raiz.attributes('-topmost', True); raiz.configure(bg='white')
    texto = tk.Label(raiz, text='\n'.join(LINHAS), font=('Segoe UI', 20), bg='white', fg='black', justify='left'); texto.place(x=20, y=20)
    campo = tk.Text(raiz, font=('Segoe UI', 18), height=2); campo.place(x=440, y=340, width=430)
    raiz.update()
    def no_tk(f):
        feito, saida = threading.Event(), []
        raiz.after(0, lambda: (saida.append(f()), feito.set())); feito.wait(5); return saida[0]
    alvo.update(raiz=raiz, area=[texto.winfo_rootx(), texto.winfo_rooty(), texto.winfo_width(), texto.winfo_height()],
                campo=(campo.winfo_rootx() + 200, campo.winfo_rooty() + campo.winfo_height() // 2),
                trocar=lambda t: no_tk(lambda: texto.configure(text=t)), texto=lambda: no_tk(lambda: campo.get('1.0', 'end-1c')))
    pronto.set(); raiz.mainloop()

def transcrever(**campos): return {'tipo': 'transcrever', 'onde': 'tela', 'variavel': 'lido', 'prazo': 300} | campos
VARIAVEIS = [{'nome': 'lido', 'tipo': 'string', 'regra': 'fixo', 'valor': 'nada'}, {'nome': 'n', 'tipo': 'int', 'regra': 'fixo', 'valor': 3}, {'nome': 'total', 'tipo': 'int', 'regra': 'fixo', 'valor': 0}]

def comecar(app, *blocos):
    nome = f'f{len(app.historico())}'  # salvar recusa um nome repetido
    motivo = app.salvar_fluxo(nome, list(blocos), resolucao=app._dispositivo.resolucao(), variaveis=VARIAVEIS)
    if motivo: raise RuntimeError(motivo)
    app.selecionar_fluxo(nome); app.executar()

def ler(app, *blocos, quando_ler=None):
    """Roda os blocos e devolve (a execução do histórico, o que o transcritor devolveu, os segundos)."""
    lidos, perguntar = [], app._motor.perguntar
    def ouvir(*a):
        if quando_ler: quando_ler()
        lidos.append((a[2], sem_latex((r := perguntar(*a))[0]).strip())); return r
    app._motor.perguntar = ouvir
    t = time.time(); comecar(app, *blocos); esperar(lambda: not app._execucao, 320)
    app._motor.perguntar = perguntar
    return app.historico()[0], lidos, time.time() - t

def conferir_textos(app):
    x, y, largura, altura = alvo['area']; area = {'x': x, 'y': y, 'largura': largura, 'altura': altura}
    feito, lidos, s = ler(app, transcrever(onde='area', **area))
    linhas = [l for l in lidos[0][1].split('\n') if l] if lidos else []
    confere('transcreve potências, dinheiro e letras com o texto exato', feito['resultado'] == 'terminou' and linhas == LINHAS, repr(linhas), feito['motivo'], f'{s:.1f} s')
    confere('o motor fechou ao fim da execução', esperar(lambda: not sobraram(), 5))
    clique = {'tipo': 'clique', 'botao': 'left', 'duplo': False, 'x': alvo['campo'][0], 'y': alvo['campo'][1]}
    feito, _, s = ler(app, {'tipo': 'print', 'temporario': 'questão'}, {'tipo': 'esperar', 'segundos': .5}, transcrever(onde='print', temporario='questão', x=x, y=y, largura=largura, altura=altura // len(LINHAS)),
                      {'tipo': 'calcular', 'conta': '({n} + 7) × 2³ − 15', 'variavel': 'total'}, clique, {'tipo': 'esperar', 'segundos': .3}, {'tipo': 'texto', 'texto': '{lido} = {total}\nfim'},
                      quando_ler=lambda: alvo['trocar']('OUTRO TEXTO'))
    time.sleep(.5)  # sem os espaços: numa conta curta sozinha, o transcritor às vezes os perde
    confere('Print temporário → Transcrever → Calcular → Digitar texto, com a quebra de linha', feito['resultado'] == 'terminou' and alvo['texto']().replace(' ', '') == 'a)5²+4=65\nfim', repr(alvo['texto']()), feito['motivo'], f'{s:.1f} s')
    alvo['trocar']('\n'.join(LINHAS))
    return lidos[0][0] if lidos else None

def conferir_janelas(app, jan):
    jan.hide(); time.sleep(.5)
    for _ in range(3): app._notificar('modelos', app.inteligencia_artificial()); time.sleep(.3)
    confere('o progresso do download não mostra a janela escondida', not visivel(jan))
    app.abrir_editor(); confere('o editor abriu', esperar(lambda: len(webview.windows) == 2)); time.sleep(2)
    webview.windows[-1].evaluate_js('api().abrir_inteligencia_artificial(); 1')
    confere('"Ir para o download" mostra a janela na aba certa', esperar(lambda: visivel(jan) and not jan.evaluate_js("document.querySelector('#aba-ia').hidden"), 5))
    confere('o editor continua aberto', app.editor_aberto() and len(webview.windows) == 2)
    app.fechar_editor(); time.sleep(1)

def conferir_a_forca():
    vitima = subprocess.Popen([sys._base_executable, __file__, '--vitima'], cwd=RAIZ, env=os.environ | {'PYTHONPATH': os.pathsep.join(sys.path)})
    abriu = esperar(sobraram, 60)
    time.sleep(3)  # no meio da leitura
    vitima.kill(); vitima.wait(10)
    confere('encerrar o app à força encerra o motor', abriu and esperar(lambda: not sobraram(), 5), 'abriu:', abriu)

def conferir_no_processador(imagem):
    os.environ['LLAMA_ARG_DEVICE'] = 'none'
    m, motor = Modelos(RAIZ / 'modelos'), None
    try:
        motor = Motor([m.motor / 'llama-server.exe']); t = time.time()
        lido = sem_latex(motor.perguntar(m.arquivos('transcritor'), PERGUNTA, imagem, 300, threading.Event())[0]).strip()
        confere('no processador, lê a mesma imagem dentro do prazo', [l for l in lido.split('\n') if l] == LINHAS, repr(lido), f'{time.time() - t:.1f} s')
    except Exception as erro: confere('no processador, lê a mesma imagem dentro do prazo', False, repr(erro))
    finally: motor and motor.fechar()

imagem = None
def teste():
    global imagem
    jan = webview.windows[0]
    try:
        jan.events.loaded.wait(20); time.sleep(2); app = ref[0]; app.salvar_pausa(0)
        if VITIMA: comecar(app, transcrever()); return time.sleep(120)
        if not app._modelos.pronto('transcritor'): raise RuntimeError('o transcritor não está em modelos/: baixe-o na aba Inteligência artificial')
        threading.Thread(target=janela, daemon=True).start(); pronto.wait(10); time.sleep(1)
        imagem = conferir_textos(app)
        conferir_janelas(app, jan)
        comecar(app, transcrever()); confere('uma leitura da tela inteira começou', esperar(sobraram, 20)); time.sleep(3)
        confere('e ainda está em curso ao sair', bool(app._execucao))
    except BaseException: traceback.print_exc(); confere('sem erro', False)
    finally:
        if 'raiz' in alvo: alvo['raiz'].after(0, alvo['raiz'].destroy)
        lib.sair()
webview.start = lambda: (threading.Thread(target=teste, daemon=True).start(), start())
import runpy; runpy.run_module('clicker_bot', run_name='__main__', alter_sys=True)
confere('sair no meio da leitura encerra o motor', esperar(lambda: not sobraram(), 5))
conferir_a_forca()
if imagem: conferir_no_processador(imagem)
print('FALHAS:', falhas, flush=True)
