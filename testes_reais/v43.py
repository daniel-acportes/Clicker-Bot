"""App de verdade, v4.3:
- na aba de fluxos, a caixa do botão direito seleciona dois fluxos, a barra diz quantos e o "Excluir" dela (com a confirmação) os exclui;
- no editor, a caixa do botão direito seleciona dois blocos, arrastar um deles leva os dois, Ctrl+Z desfaz, Delete apaga a seleção e Ctrl+Z a traz de volta;
- numa janela-alvo com dois quadros coloridos e um campo de texto, um fluxo de fora roda um de dentro com valor próprio de laço (o número de
  vezes) e de condição de imagem (outra área e outra imagem, da pasta do de fora); sozinho, o de dentro usa os dele.
Mexe no mouse e no teclado: a janela-alvo fica por cima das outras."""
import ctypes, json, sys, tempfile, threading, time, traceback, tkinter as tk
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
from clicker_bot.dispositivo import user32

sys.stdout.reconfigure(encoding='utf-8')
pasta = Path(tempfile.mkdtemp()); orig = ap.App.__init__; ref = []
def init(self, d, p, *n, **k): ref.append(self); orig(self, d, pasta, *n, **k)
ap.App.__init__ = init; start = webview.start; falhas = 0
DIREITO_DESCE, DIREITO_SOBE, ESQUERDO_DESCE, ESQUERDO_SOBE = 8, 0x10, 2, 4
DELETE, Z = 0x2E, 0x5A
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
def cursor(x, y): lib.u.SetCursorPos(int(x), int(y))
def arrastar(a, b, desce, sobe, passos=15):
    cursor(*a); time.sleep(.2); mouse(desce)
    for i in range(1, passos + 1): cursor(a[0] + (b[0] - a[0]) * i / passos, a[1] + (b[1] - a[1]) * i / passos); time.sleep(.03)
    time.sleep(.15); mouse(sobe); time.sleep(.6)
def alca(j): return j.native.Handle.ToInt32()
def frente(j):
    for z in (-1, -2): lib.u.SetWindowPos(lib.w.HWND(alca(j)), lib.w.HWND(z), 0, 0, 0, 0, 3)
    time.sleep(.4)
def tela(j, x, y):
    """Um ponto da página (px CSS) na tela."""
    escala = j.evaluate_js('devicePixelRatio'); p = lib.w.POINT(round(x * escala), round(y * escala))
    lib.u.ClientToScreen(alca(j), ctypes.byref(p)); return p.x, p.y
def caixa_de(j, js):
    """O retângulo (esquerda, topo, direita, baixo, na tela) do elemento que a expressão `js` dá."""
    r = j.evaluate_js(f'(()=>{{const r=({js}).getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]}})()')
    return (*tela(j, r[0], r[1]), *tela(j, r[2], r[3]))
def centro(c): return (c[0] + c[2]) // 2, (c[1] + c[3]) // 2
def clicar(j, sel, pausa=.8): lib.clique(*centro(caixa_de(j, f'document.querySelector({json.dumps(sel)})'))); time.sleep(pausa)
def texto(t): return {'tipo': 'texto', 'texto': t}
def clique(ponto): return {'tipo': 'clique', 'botao': 'left', 'duplo': False, 'x': ponto[0], 'y': ponto[1]}

def na_lista(app, jan):
    for n in ('um', 'dois', 'tres'):
        confere(f'salvou o fluxo "{n}"', app.salvar_fluxo(n, [texto(n)]) is None)
    frente(jan); lib.focar(alca(jan)); jan.evaluate_js("trocarAba('fluxos')"); time.sleep(1.5)
    itens = "[...document.querySelectorAll('#lista-fluxos .gravacao')]"
    primeiros = jan.evaluate_js(f"{itens}.slice(0,2).map(i=>i.dataset.nome)")  # os dois primeiros da lista, lado a lado
    tile = lambda i: caixa_de(jan, f"{itens}[{i}].querySelector('.tile')")  # noqa: E731
    um, dois = tile(0), tile(1)
    arrastar((um[0] - 25, um[1] - 25), centro(dois), DIREITO_DESCE, DIREITO_SOBE)
    contagem = jan.evaluate_js("document.querySelector('#barra-selecao .contagem').textContent")
    marcados = jan.evaluate_js("[...document.querySelectorAll('#lista-fluxos .gravacao.marcado')].map(i=>i.dataset.nome)")
    confere('a caixa na lista marcou os dois primeiros, e a barra diz 2', sorted(marcados or []) == sorted(primeiros) and contagem == '2 selecionados', marcados, contagem)
    confere('soltar a caixa não abriu o menu do botão direito', not jan.evaluate_js("document.querySelector('#menu').matches(':popover-open')"))
    clicar(jan, '#barra-selecao .excluir-selecao', 1.2)
    confere('o "Excluir" da barra pede confirmação', jan.evaluate_js("document.querySelector('#excluir').open"))
    clicar(jan, '#excluir .principal', 1.5)
    nomes = sorted(f['nome'] for f in app.listar_fluxos()['fluxos'])
    confere('confirmar exclui os dois e só eles', nomes == sorted({'um', 'dois', 'tres'} - set(primeiros)), nomes)

def no_editor(app):
    confere('salvou o fluxo "blocos"', app.salvar_fluxo('blocos', [texto(t) for t in 'abcd']) is None)
    app.abrir_editor('blocos'); esperar(lambda: len(webview.windows) == 2, 10); time.sleep(4); ed = webview.windows[-1]; frente(ed)
    ordem = lambda: ''.join(b['texto'] for b in ed.evaluate_js('estado.blocos'))  # noqa: E731
    cartao = lambda i: caixa_de(ed, f"cartaoDe(estado.blocos[{i}].id).querySelector('.cartao')")  # noqa: E731
    lib.clique(*centro(cartao(0))); time.sleep(.6)  # o foco na página do editor, para as teclas
    ed.evaluate_js('selecionar(null)'); time.sleep(.4)
    a, b, c, d = (cartao(i) for i in range(4))
    vao = lambda de, ate: (de[3] + ate[1]) // 2  # noqa: E731
    arrastar((a[0] - 60, vao(a, b)), (b[0] + 30, vao(c, d)), DIREITO_DESCE, DIREITO_SOBE)
    selecao = ed.evaluate_js('[...selecao].map(id=>bloco(id).texto).sort().join("")')
    confere('a caixa no editor selecionou "b" e "c"', selecao == 'bc', selecao)
    confere('soltar a caixa não abriu o menu do botão direito', not ed.evaluate_js("document.querySelector('#menu').matches(':popover-open')"))
    b = cartao(1); d = cartao(3)
    arrastar(centro(b), (centro(b)[0], d[3] + 60), ESQUERDO_DESCE, ESQUERDO_SOBE)
    confere('arrastar um dos selecionados leva os dois para o fim', ordem() == 'adbc', ordem())
    lib.toque(Z, lib.CTRL); time.sleep(.8)
    confere('Ctrl+Z desfaz o arrasto', ordem() == 'abcd', ordem())
    a, b, c, d = (cartao(i) for i in range(4))
    arrastar((a[0] - 60, vao(a, b)), (b[0] + 30, vao(c, d)), DIREITO_DESCE, DIREITO_SOBE)
    lib.toque(DELETE); time.sleep(1)
    confere('Delete apaga a seleção', ordem() == 'ad', ordem())
    lib.toque(Z, lib.CTRL); time.sleep(.8)
    confere('Ctrl+Z traz os dois de volta', ordem() == 'abcd', ordem())
    app.fechar_editor(); esperar(lambda: len(webview.windows) == 1, 10); time.sleep(1)

alvo, pronto = {}, threading.Event()
def janela():
    """A janela-alvo, na própria thread: tk só aceita ser usado pela thread que o criou."""
    user32.SetThreadDpiAwarenessContext(-4)  # coordenadas em pixels da tela, como as do App
    raiz = tk.Tk(); raiz.title('ALVO-V43'); raiz.geometry('900x360+100+100'); raiz.attributes('-topmost', True)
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
                limpar=lambda: no_tk(lambda: campo.delete(0, 'end')), texto=lambda: no_tk(campo.get))
    pronto.set(); raiz.mainloop()

def rodar(app, nome):
    alvo['limpar'](); time.sleep(.4)
    app.selecionar_fluxo(nome); app.executar(); time.sleep(.3)
    esperar(lambda: not app._execucao, 40); time.sleep(.5)
    return app.historico()[0], alvo['texto']()

def com_valor_proprio(app):
    d = app._dispositivo
    threading.Thread(target=janela, daemon=True).start(); pronto.wait(10); time.sleep(1)
    app._rascunho.mkdir(exist_ok=True)
    roxo_de_dentro, roxo_de_fora = '0' * 15 + '1.png', '0' * 15 + '2.png'
    for nome in (roxo_de_dentro, roxo_de_fora):
        d.recortar_tela(app._rascunho / nome, alvo['roxo'])
    def area(a): return dict(zip(('x', 'y', 'largura', 'altura'), a))
    # o de dentro compara a área verde com o print do roxo: falso, e digita "n"; o valor próprio olha a área roxa com o print do roxo: verdadeiro, "S"
    condicao = {'tipo': 'imagem', **area(alvo['verde']), 'referencia': roxo_de_dentro, 'semelhanca': 90, 'negar': False, 'editavel': 'quadro'}
    dentro = [clique(alvo['campo']), {'tipo': 'esperar', 'segundos': 0.3},
              {'tipo': 'repetir', 'vezes': 1, 'editavel': 'voltas', 'blocos': [texto('x')]},
              {'tipo': 'decisao', 'juncao': 'e', 'condicoes': [condicao], 'entao': [texto('S')], 'senao': [texto('n')]}]
    motivo = app.salvar_fluxo('dentro', dentro, resolucao=d.resolucao())
    confere('salvou o de dentro, com o laço e a condição editáveis', motivo is None, motivo)
    proprio = {'tipo': 'fluxo', 'nome': 'dentro', 'lacos': {'voltas': {'vezes': 3}}, 'imagens': {'quadro': area(alvo['roxo']) | {'referencia': roxo_de_fora}}}
    motivo = app.salvar_fluxo('fora', [proprio])
    confere('salvou o de fora, com os valores próprios', motivo is None, motivo)
    confere('a imagem própria ficou na pasta do de fora', (pasta / 'fluxos' / 'fora' / roxo_de_fora).is_file() and not (pasta / 'fluxos' / 'dentro' / roxo_de_fora).exists())
    feito, digitado = rodar(app, 'fora')
    confere('o de fora roda o de dentro 3 vezes e com a área e a imagem próprias', feito.get('resultado') == 'terminou' and digitado == 'xxxS', repr(digitado), feito.get('motivo'))
    feito, digitado = rodar(app, 'dentro')
    confere('sozinho, o de dentro usa os dele', feito.get('resultado') == 'terminou' and digitado == 'xn', repr(digitado), feito.get('motivo'))

def teste():
    jan = webview.windows[0]; app = None
    try:
        jan.events.loaded.wait(20); time.sleep(2); app = ref[0]
        na_lista(app, jan)
        no_editor(app)
        com_valor_proprio(app)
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
