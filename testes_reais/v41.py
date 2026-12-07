"""App de verdade, v4.1: numa janela-alvo com um elemento desenhado e um botão de texto, executa
- um fluxo que usa outro pelo bloco Fluxo: o de dentro clica no elemento ("Clicar em" imagem, com o print tirado noutra posição) e o de fora
  segue e clica no botão ("Clicar em" texto). É a primeira execução do app: confere que a foto do histórico e o OCR não brigam pelo pythonnet;
- uma decisão "existe na área" com o elemento à vista (verdadeiro) e escondido (falso).
Mexe no mouse: a janela-alvo fica por cima das outras."""
import random, sys, tempfile, threading, time, traceback, tkinter as tk
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
from clicker_bot.dispositivo import user32

sys.stdout.reconfigure(encoding='utf-8')  # o histórico tem "≥"
pasta = Path(tempfile.mkdtemp()); orig = ap.App.__init__; ref = []
def init(self, d, p, *n, **k): ref.append(self); orig(self, d, pasta, *n, **k)
ap.App.__init__ = init; start = webview.start; falhas = 0
def confere(nome, ok, *extra):
    global falhas; falhas += not ok; print('ok   ' if ok else 'FALHA', nome, *extra, flush=True)

numero = random.randint(10000, 99999)  # o texto não pode estar em outro lugar da tela
clicados, alvo, pronto = [], {}, threading.Event()
A, B = (40, 40), (620, 150)  # onde o elemento está no print e onde ele está na execução

def janela():
    """A janela-alvo, na própria thread: tk só aceita ser usado pela thread que o criou."""
    user32.SetThreadDpiAwarenessContext(-4)  # coordenadas em pixels da tela, como as do App
    raiz = tk.Tk(); raiz.title('ALVO-IMAGEM'); raiz.geometry('900x300+100+100'); raiz.attributes('-topmost', True)
    fundo = tk.Frame(raiz, bg='white'); fundo.place(x=0, y=0, relwidth=1, relheight=1); fundo.bind('<Button-1>', lambda e: clicados.append('fundo'))
    elemento = tk.Canvas(raiz, width=140, height=90, bg='white', highlightthickness=0)
    for i, cor in enumerate(('#d62828', '#f77f00', '#2a9d8f', '#264653')):
        elemento.create_rectangle(i * 35, 0, i * 35 + 35, 90 - i * 18, fill=cor, outline='')
    elemento.create_oval(50, 30, 90, 70, fill='#ffd60a', outline='black', width=3)
    elemento.bind('<Button-1>', lambda e: clicados.append('elemento'))
    tk.Button(raiz, text=f'Pedido {numero}', font=('Segoe UI', 24), bg='white', command=lambda: clicados.append('texto')).place(x=40, y=200)
    def por(posicao):
        if posicao: elemento.place(x=posicao[0], y=posicao[1])
        else: elemento.place_forget()
        raiz.update()
    por(A)
    alvo.update(raiz=raiz, por=lambda p: raiz.after(0, por, p), area=dict(x=raiz.winfo_rootx(), y=raiz.winfo_rooty(), largura=raiz.winfo_width(), altura=raiz.winfo_height()))
    pronto.set(); raiz.mainloop()

def mover(posicao): alvo['por'](posicao); time.sleep(.6)

def rodar(app, nome):
    clicados.clear(); app.selecionar_fluxo(nome); app.executar(); time.sleep(.3); t = time.time()
    while app._execucao and time.time() - t < 30: time.sleep(.05)
    time.sleep(.5)
    feito = app.historico()[0]
    return feito, app.linhas_da_execucao(feito['id'])

def teste():
    jan = webview.windows[0]
    try:
        jan.events.loaded.wait(20); time.sleep(2); app = ref[0]; d = app._dispositivo
        threading.Thread(target=janela, daemon=True).start(); pronto.wait(10); time.sleep(1)
        area = alvo['area']
        print_ = '0123456789abcdef.png'
        app._rascunho.mkdir(exist_ok=True)
        d.recortar_tela(app._rascunho / print_, [area['x'] + A[0], area['y'] + A[1], 140, 90])  # o "Tirar o print do elemento" do editor
        mover(B)
        imagem = dict(area, referencia=print_, semelhanca=90)
        motivo = app.salvar_fluxo('dentro', [dict(imagem, tipo='clicar_em', modo='imagem', botao='left', duplo=False, prazo=5)], resolucao=d.resolucao())
        confere('salvou o de dentro', motivo is None, motivo)
        texto = dict(area, tipo='clicar_em', modo='texto', texto=f' pedido  {numero}', onde='area', botao='left', duplo=False, prazo=5)
        motivo = app.salvar_fluxo('fora', [{'tipo': 'fluxo', 'nome': 'dentro'}, texto], resolucao=d.resolucao())
        confere('salvou o de fora', motivo is None, motivo)

        feito, linhas = rodar(app, 'fora')  # a primeira execução do app
        confere('bloco Fluxo: a primeira execução terminou', feito.get('resultado') == 'terminou', feito.get('resultado'), feito.get('motivo'))
        confere('bloco Fluxo: o de dentro clicou no elemento noutra posição e o de fora seguiu e clicou no texto', clicados == ['elemento', 'texto'], clicados)
        confere('o histórico mostra o fluxo de dentro', any(l['texto'].startswith('Fluxo dentro') for l in linhas), [l['texto'] for l in linhas])

        print_existe = '89abcdef01234567.png'
        d.recortar_tela(app._rascunho / print_existe, [area['x'] + B[0], area['y'] + B[1], 140, 90])
        mover(A)  # de novo noutra posição: "existe" procura em toda a área
        condicao = dict(area, tipo='imagem', modo='existe', referencia=print_existe, semelhanca=90, negar=False)
        motivo = app.salvar_fluxo('existe', [{'tipo': 'decisao', 'juncao': 'e', 'condicoes': [condicao], 'entao': [], 'senao': []}], resolucao=d.resolucao())
        confere('salvou o da decisão', motivo is None, motivo)
        for posicao, esperado in ((A, True), (None, False)):
            mover(posicao)
            feito, linhas = rodar(app, 'existe')
            decisao = next((l for l in linhas if l['texto'].startswith('Decisão')), {})
            confere(f'existe na área: {"à vista" if posicao else "escondido"} dá {esperado}', feito.get('resultado') == 'terminou' and decisao.get('resultado') is esperado and not clicados, decisao.get('texto'), feito.get('motivo'))
    except BaseException: traceback.print_exc(); confere('sem erro', False)
    finally:
        if 'raiz' in alvo: alvo['raiz'].after(0, alvo['raiz'].destroy)
        print('FALHAS:', falhas, flush=True); lib.sair()
webview.start = lambda: (threading.Thread(target=teste, daemon=True).start(), start())
import runpy; runpy.run_module('clicker_bot', run_name='__main__', alter_sys=True)
