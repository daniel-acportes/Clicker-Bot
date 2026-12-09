"""App de verdade, v4.4: o ajuste rápido na engrenagem do fluxo.
- numa janela-alvo com dois quadros coloridos e um campo de texto, um fluxo digita a variável editável, repete um laço editável e decide por uma
  condição de imagem editável (a área verde comparada ao print do roxo: falso, "n");
- o menu do botão direito no fluxo oferece "Ajuste rápido"; no popup, o teclado troca a variável (5 → 7) e o laço (1 → 3), e "Marcar outra área"
  esconde a janela principal, o arrasto real marca o quadro roxo e a janela volta;
- salvar muda o próprio fluxo, e executar digita "7xxxS".
Mexe no mouse e no teclado: a janela-alvo fica por cima das outras."""
import ctypes, json, sys, tempfile, threading, time, traceback, tkinter as tk
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
from clicker_bot.dispositivo import pixels_fisicos, user32

sys.stdout.reconfigure(encoding='utf-8')
pasta = Path(tempfile.mkdtemp()); orig = ap.App.__init__; ref = []
def init(self, d, p, *n, **k): ref.append(self); orig(self, d, pasta, *n, **k)
ap.App.__init__ = init; start = webview.start; falhas = 0
DIREITO_DESCE, DIREITO_SOBE, ESQUERDO_DESCE, ESQUERDO_SOBE = 8, 0x10, 2, 4
A, SETE, TRES = 0x41, 0x37, 0x33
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
def mouse(f): lib.mandar(lib.INPUT(type=0, value=lib.INPUT_union(mi=lib.MOUSEINPUT(dwFlags=f)))); time.sleep(.05)
def cursor(x, y):
    with pixels_fisicos(): lib.u.SetCursorPos(int(x), int(y))
def arrastar(a, b, passos=15):
    cursor(*a); time.sleep(.2); mouse(ESQUERDO_DESCE)
    for i in range(1, passos + 1): cursor(a[0] + (b[0] - a[0]) * i / passos, a[1] + (b[1] - a[1]) * i / passos); time.sleep(.03)
    time.sleep(.15); mouse(ESQUERDO_SOBE); time.sleep(.6)
def alca(j): return j.native.Handle.ToInt32()
def visivel(j): return bool(lib.u.IsWindowVisible(alca(j)))
def tela(j, x, y):
    """Um ponto da página (px CSS) na tela."""
    escala = j.evaluate_js('devicePixelRatio'); p = lib.w.POINT(round(x * escala), round(y * escala))
    lib.u.ClientToScreen(alca(j), ctypes.byref(p)); return p.x, p.y
def centro_de(j, sel):
    r = j.evaluate_js(f'(()=>{{const e=document.querySelector({json.dumps(sel)});e.scrollIntoView({{block:"center"}});const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}})()')
    return tela(j, *r)
def clicar(j, sel, pausa=.8, botao=(ESQUERDO_DESCE, ESQUERDO_SOBE)):
    cursor(*centro_de(j, sel)); time.sleep(.2); mouse(botao[0]); mouse(botao[1]); time.sleep(pausa)
def trocar(j, sel, vk):
    """Clica no campo, seleciona tudo e digita o algarismo."""
    clicar(j, sel, .3); lib.toque(A, lib.CTRL); lib.toque(vk); time.sleep(.3)
def texto(t): return {'tipo': 'texto', 'texto': t}

alvo, pronto = {}, threading.Event()
def janela():
    """A janela-alvo, na própria thread: tk só aceita ser usado pela thread que o criou."""
    user32.SetThreadDpiAwarenessContext(-4)  # coordenadas em pixels da tela, como as do App
    raiz = tk.Tk(); raiz.title('ALVO-V44'); raiz.geometry('900x360+100+100'); raiz.attributes('-topmost', True)
    tk.Frame(raiz, bg='white').place(x=0, y=0, relwidth=1, relheight=1)
    verde = tk.Frame(raiz, bg='#2a9d8f'); verde.place(x=500, y=30, width=300, height=120)
    roxo = tk.Frame(raiz, bg='#7b2cbf'); roxo.place(x=500, y=190, width=300, height=120)
    campo = tk.Entry(raiz, font=('Segoe UI', 18)); campo.place(x=40, y=40, width=400)
    raiz.update()
    area = lambda w: [w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()]  # noqa: E731
    def no_tk(f):
        feito, saida = threading.Event(), []
        raiz.after(0, lambda: (saida.append(f()), feito.set())); feito.wait(5); return saida[0]
    alvo.update(raiz=raiz, campo=(campo.winfo_rootx() + 200, campo.winfo_rooty() + campo.winfo_height() // 2), verde=area(verde), roxo=area(roxo),
                limpar=lambda: no_tk(lambda: campo.delete(0, 'end')), texto=lambda: no_tk(campo.get),
                esconder=lambda: no_tk(raiz.withdraw), mostrar=lambda: no_tk(lambda: (raiz.deiconify(), raiz.attributes('-topmost', True), raiz.lift())))
    pronto.set(); raiz.mainloop()

def criar(app):
    d = app._dispositivo
    threading.Thread(target=janela, daemon=True).start(); pronto.wait(10); time.sleep(1)
    app._rascunho.mkdir(exist_ok=True)
    roxo = '0' * 15 + '1.png'
    d.recortar_tela(app._rascunho / roxo, alvo['roxo'])
    condicao = {'tipo': 'imagem', **dict(zip(('x', 'y', 'largura', 'altura'), alvo['verde'])), 'referencia': roxo, 'semelhanca': 90, 'negar': False, 'editavel': 'quadro'}
    blocos = [{'tipo': 'clique', 'botao': 'left', 'duplo': False, 'x': alvo['campo'][0], 'y': alvo['campo'][1]}, {'tipo': 'esperar', 'segundos': 0.3}, texto('{n}'),
              {'tipo': 'repetir', 'vezes': 1, 'editavel': 'voltas', 'blocos': [texto('x')]},
              {'tipo': 'decisao', 'juncao': 'e', 'condicoes': [condicao], 'entao': [texto('S')], 'senao': [texto('n')]}]
    variaveis = [{'nome': 'n', 'tipo': 'int', 'regra': 'fixo', 'valor': 5, 'editavel': True}]
    motivo = app.salvar_fluxo('ajustado', blocos, resolucao=d.resolucao(), variaveis=variaveis)
    confere('salvou o fluxo com variável, laço e condição editáveis', motivo is None, motivo)
    return roxo

def rodar(app):
    alvo['limpar'](); time.sleep(.4)
    app.selecionar_fluxo('ajustado'); app.executar(); time.sleep(.3)
    esperar(lambda: not app._execucao, 40); time.sleep(.5)
    return app.historico()[0], alvo['texto']()

def ajustar(app, jan, antiga):
    feito, digitado = rodar(app)
    confere('antes do ajuste, o fluxo digita "5xn"', feito.get('resultado') == 'terminou' and digitado == '5xn', repr(digitado), feito.get('motivo'))
    alvo['esconder'](); time.sleep(.5)  # por cima de tudo, a janela-alvo receberia os cliques do popup
    lib.focar(alca(jan)); jan.evaluate_js("trocarAba('fluxos')"); time.sleep(1.5)
    clicar(jan, '#lista-fluxos .gravacao[data-nome="ajustado"] .selecionar', 1, (DIREITO_DESCE, DIREITO_SOBE))
    confere('o menu oferece "Ajuste rápido"', jan.evaluate_js("!document.querySelector('[data-acao=ajustar]').hidden"))
    clicar(jan, '[data-acao=ajustar]', 1.5)
    confere('o popup abriu, com as pílulas dos três editáveis', jan.evaluate_js("document.querySelector('#ajuste').open")
            and jan.evaluate_js("[...document.querySelectorAll('#ajuste .trilha-rolagem button')].map(b=>b.textContent).join()") == 'n,quadro,voltas')
    trocar(jan, '#ajuste .secao-ajuste:nth-child(1) input', SETE)
    trocar(jan, '#ajuste .secao-ajuste:nth-child(3) input', TRES)
    clicar(jan, '#ajuste .marcar-ajuste', 0)
    esperar(lambda: not visivel(jan), 3); alvo['mostrar']()  # a principal sai e espera 0,4 s pelo print: a janela-alvo precisa estar nele
    confere('a janela de marcar abriu', esperar(lambda: len(webview.windows) == 2 and webview.windows[-1].evaluate_js("document.documentElement.hasAttribute('data-pronto')")))
    time.sleep(.5)
    confere('a janela principal saiu da frente', not visivel(jan))
    x, y, largura, altura = alvo['roxo']
    arrastar((x + 4, y + 4), (x + largura - 4, y + altura - 4))
    confere('a janela de marcar fechou e a principal voltou', esperar(lambda: len(webview.windows) == 1 and visivel(jan)))
    alvo['esconder'](); time.sleep(.5)
    confere('a seção mostra a área nova', esperar(lambda: jan.evaluate_js("document.querySelector('#ajuste .texto-area').textContent").startswith(f'X {x + 4} ·'), 5),
            jan.evaluate_js("document.querySelector('#ajuste .texto-area').textContent"))
    clicar(jan, '#ajuste .principal', 1.5)
    confere('salvar fechou o popup', not jan.evaluate_js("document.querySelector('#ajuste').open"), jan.evaluate_js("document.querySelector('#ajuste .erro').textContent"))
    salvo = json.loads((pasta / 'fluxos' / 'ajustado.json').read_text(encoding='utf-8'))
    condicao = salvo['blocos'][4]['condicoes'][0]
    confere('o arquivo tem o valor 7, as 3 voltas e a imagem nova', salvo['variaveis'][0]['valor'] == 7 and salvo['blocos'][3]['vezes'] == 3 and condicao['referencia'] != antiga, salvo)
    confere('a imagem antiga foi apagada e a nova está na pasta do fluxo', not (pasta / 'fluxos' / 'ajustado' / antiga).exists() and (pasta / 'fluxos' / 'ajustado' / condicao['referencia']).is_file())
    alvo['mostrar'](); time.sleep(.5)
    feito, digitado = rodar(app)
    confere('depois do ajuste, o fluxo digita "7xxxS"', feito.get('resultado') == 'terminou' and digitado == '7xxxS', repr(digitado), feito.get('motivo'))

def teste():
    jan = webview.windows[0]; app = None
    try:
        jan.events.loaded.wait(20); time.sleep(2); app = ref[0]
        app.salvar_pausa(0)  # o teste conta só o que os blocos digitam
        ajustar(app, jan, criar(app))
    except BaseException: traceback.print_exc(); confere('sem erro', False)
    finally:
        mouse(DIREITO_SOBE); mouse(ESQUERDO_SOBE)
        if 'raiz' in alvo: alvo['raiz'].after(0, alvo['raiz'].destroy)
        try:
            if app and app._execucao: app.executar()
        except Exception: pass
        print('FALHAS:', falhas, flush=True); lib.sair()
webview.start = lambda: (threading.Thread(target=teste, daemon=True).start(), start())
import runpy; runpy.run_module('clicker_bot', run_name='__main__', alter_sys=True)
