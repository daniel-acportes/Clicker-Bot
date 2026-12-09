"""App de verdade, v4.2: numa janela-alvo com um quadro colorido, um botão que troca a cor dele e um campo de texto, executa
- um fluxo que tira um print temporário e compara a área do quadro com ele ("A área é igual"): sem mudar a janela dá verdadeiro; com um clique
  no botão entre o print e a condição, falso. Confere o recorte do print com a tela de verdade;
- um fluxo de fora que clica no campo e roda um fluxo de dentro com valor próprio: o de dentro digita a variável e sai o valor do bloco, não o dele.
Mexe no mouse e no teclado: a janela-alvo fica por cima das outras."""
import random, sys, tempfile, threading, time, traceback, tkinter as tk
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
from clicker_bot.dispositivo import user32

sys.stdout.reconfigure(encoding='utf-8')
pasta = Path(tempfile.mkdtemp()); orig = ap.App.__init__; ref = []
def init(self, d, p, *n, **k): ref.append(self); orig(self, d, pasta, *n, **k)
ap.App.__init__ = init; start = webview.start; falhas = 0
def confere(nome, ok, *extra):
    global falhas; falhas += not ok; print('ok   ' if ok else 'FALHA', nome, *extra, flush=True)

valor = f'Loja {random.randint(10000, 99999)}'
alvo, pronto = {}, threading.Event()

def janela():
    """A janela-alvo, na própria thread: tk só aceita ser usado pela thread que o criou."""
    user32.SetThreadDpiAwarenessContext(-4)  # coordenadas em pixels da tela, como as do App
    raiz = tk.Tk(); raiz.title('ALVO-V42'); raiz.geometry('900x300+100+100'); raiz.attributes('-topmost', True)
    tk.Frame(raiz, bg='white').place(x=0, y=0, relwidth=1, relheight=1)
    quadro = tk.Frame(raiz, bg='#2a9d8f'); quadro.place(x=500, y=40, width=300, height=150)
    botao = tk.Button(raiz, text='Trocar a cor', font=('Segoe UI', 18), command=lambda: quadro.configure(bg='#d62828')); botao.place(x=40, y=40)
    campo = tk.Entry(raiz, font=('Segoe UI', 18)); campo.place(x=40, y=200, width=400)
    raiz.update()
    centro = lambda w: (w.winfo_rootx() + w.winfo_width() // 2, w.winfo_rooty() + w.winfo_height() // 2)  # noqa: E731
    def no_tk(f):
        feito, saida = threading.Event(), []
        raiz.after(0, lambda: (saida.append(f()), feito.set())); feito.wait(5); return saida[0]
    alvo.update(raiz=raiz, botao=centro(botao), campo=centro(campo), no_tk=no_tk,
                quadro=[quadro.winfo_rootx(), quadro.winfo_rooty(), quadro.winfo_width(), quadro.winfo_height()],
                reiniciar=lambda: no_tk(lambda: (quadro.configure(bg='#2a9d8f'), campo.delete(0, 'end'))),
                texto=lambda: no_tk(campo.get), cor=lambda: no_tk(lambda: quadro.cget('bg')))
    pronto.set(); raiz.mainloop()

def rodar(app, nome):
    alvo['reiniciar'](); time.sleep(.4)
    app.selecionar_fluxo(nome); app.executar(); time.sleep(.3); t = time.time()
    while app._execucao and time.time() - t < 30: time.sleep(.05)
    time.sleep(.5)
    feito = app.historico()[0]
    return feito, app.linhas_da_execucao(feito['id'])

def clique(ponto): return {'tipo': 'clique', 'botao': 'left', 'duplo': False, 'x': ponto[0], 'y': ponto[1]}

def teste():
    jan = webview.windows[0]
    try:
        jan.events.loaded.wait(20); time.sleep(2); app = ref[0]; d = app._dispositivo
        threading.Thread(target=janela, daemon=True).start(); pronto.wait(10); time.sleep(1)
        x, y, largura, altura = alvo['quadro']
        condicao = {'tipo': 'imagem', 'x': x, 'y': y, 'largura': largura, 'altura': altura, 'temporario': 'antes', 'semelhanca': 95, 'negar': False}
        decisao = {'tipo': 'decisao', 'juncao': 'e', 'condicoes': [condicao], 'entao': [], 'senao': []}
        foto = {'tipo': 'print', 'temporario': 'antes'}
        for nome, blocos in (('sem mudar', [foto, {'tipo': 'esperar', 'segundos': 0.5}, decisao]),
                             ('mudando', [foto, clique(alvo['botao']), {'tipo': 'esperar', 'segundos': 0.5}, decisao])):
            motivo = app.salvar_fluxo(nome, blocos, resolucao=d.resolucao())
            confere(f'salvou o fluxo "{nome}"', motivo is None, motivo)
        for nome, esperado in (('sem mudar', True), ('mudando', False)):
            feito, linhas = rodar(app, nome)
            linha = next((l for l in linhas if l['texto'].startswith('Decisão')), {})
            confere(f'print temporário: {nome} dá {esperado}', feito.get('resultado') == 'terminou' and linha.get('resultado') is esperado,
                    linha.get('texto'), feito.get('motivo'), alvo['cor']())
        confere('o print temporário sumiu no fim da execução', not any((pasta / 'prints_temporarios').glob('**/*.png')) if (pasta / 'prints_temporarios').exists() else True)

        variavel = {'nome': 'cliente', 'tipo': 'string', 'regra': 'fixo', 'valor': 'Maria', 'editavel': True}
        motivo = app.salvar_fluxo('dentro', [{'tipo': 'texto', 'texto': '{cliente}'}], variaveis=[variavel])
        confere('salvou o de dentro', motivo is None, motivo)
        motivo = app.salvar_fluxo('fora', [clique(alvo['campo']), {'tipo': 'esperar', 'segundos': 0.3},
                                           {'tipo': 'fluxo', 'nome': 'dentro', 'valores': {'cliente': {'valor': valor}}}], resolucao=d.resolucao())
        confere('salvou o de fora', motivo is None, motivo)
        feito, linhas = rodar(app, 'fora')
        confere('valor próprio: o de dentro digitou o valor do bloco', feito.get('resultado') == 'terminou' and alvo['texto']() == valor,
                repr(alvo['texto']()), feito.get('motivo'))
    except BaseException: traceback.print_exc(); confere('sem erro', False)
    finally:
        if 'raiz' in alvo: alvo['raiz'].after(0, alvo['raiz'].destroy)
        print('FALHAS:', falhas, flush=True); lib.sair()
webview.start = lambda: (threading.Thread(target=teste, daemon=True).start(), start())
import runpy; runpy.run_module('clicker_bot', run_name='__main__', alter_sys=True)
