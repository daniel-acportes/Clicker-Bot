"""App de verdade, v5.1: o bloco AI com o motor e os modelos de verdade, os da pasta modelos/ (baixe-os antes na aba Inteligência artificial).
- uma janela-alvo mostra uma questão com três botões: um fluxo faz Transcrever → AI (Múltipla escolha) → Clicar em {opção}, e o clique precisa cair no botão certo;
- na janela do editor, o painel do bloco abre, testa um texto colado, salva um modo e o mostra na lista;
- nenhum llama-server sobra depois de sair no meio de uma pergunta à AI, nem depois de encerrar o app à força.
O acerto de cada modelo, com as imagens e os outros modos, é do v51_modelos.py. Mexe no mouse e no teclado: a janela-alvo fica por cima das outras."""
import os, subprocess, sys, tempfile, threading, time, traceback, tkinter as tk
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
from clicker_bot.dispositivo import user32
from clicker_bot.modelos import Modelos
from clicker_bot.motor import Motor

RAIZ = Path(__file__).parent.parent
VITIMA = '--vitima' in sys.argv  # esta cópia só começa uma pergunta e espera ser encerrada à força
OPCOES = ('Oslo', 'Paris', 'Roma')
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

alvo, clicados, pronto = {}, [], threading.Event()
def janela():
    """A janela-alvo, na própria thread: tk só aceita ser usado pela thread que o criou."""
    user32.SetThreadDpiAwarenessContext(-4)  # coordenadas em pixels da tela, como as do App
    raiz = tk.Tk(); raiz.title('ALVO-V51'); raiz.geometry('900x420+100+100'); raiz.attributes('-topmost', True); raiz.configure(bg='white')
    tk.Label(raiz, text='Qual destas cidades é a capital da França?', font=('Segoe UI', 24), bg='white', fg='black').pack(pady=20)
    for o in OPCOES: tk.Button(raiz, text=o, font=('Segoe UI', 22), bg='white', fg='black', width=20, command=lambda o=o: clicados.append(o)).pack(pady=6)
    raiz.update()
    alvo.update(raiz=raiz, area={'x': raiz.winfo_rootx(), 'y': raiz.winfo_rooty(), 'largura': raiz.winfo_width(), 'altura': raiz.winfo_height()})
    pronto.set(); raiz.mainloop()

VARIAVEIS = [{'nome': n, 'tipo': 'string', 'regra': 'fixo', 'valor': x} for n, x in (('lido', 'Qual é a capital da França?\na) Oslo\nb) Paris\nc) Roma'), ('certa', ''))]
def bloco_ai(respondeu=()):
    contexto = (RAIZ / 'clicker_bot/ui/editor_ai.js').read_text(encoding='utf-8').split('  escolha: {')[1].split('contexto: `')[1].split('`')[0]
    return {'tipo': 'ai', 'modo': 'escolha', 'ler': 'lido', 'contexto': contexto, 'resposta': [{'variavel': 'certa', 'recebe': 'texto'}], 'opcoes': None, 'prazo': 600, 'raciocinio': False,
            'conferir': True, 'na_duvida': 'mais_votada', 'abreviacoes': False, 'respondeu': list(respondeu), 'duvida': []}
def comecar(app, *blocos):
    nome = f'f{len(app.historico())}'  # salvar recusa um nome repetido
    motivo = app.salvar_fluxo(nome, list(blocos), resolucao=app._dispositivo.resolucao(), variaveis=VARIAVEIS)
    if motivo: raise RuntimeError(motivo)
    app.selecionar_fluxo(nome); app.executar()

def conferir_o_clique(app):
    clicar = {'tipo': 'clicar_em', 'modo': 'texto', 'texto': '{certa}', 'botao': 'left', 'duplo': False, 'prazo': 5, 'onde': 'area'} | alvo['area']
    t = time.time(); comecar(app, {'tipo': 'transcrever', 'onde': 'area', 'variavel': 'lido', 'prazo': 300} | alvo['area'], bloco_ai([clicar])); esperar(lambda: not app._execucao, 900); time.sleep(.5)
    feito = app.historico()[0]; linhas = [l['texto'] for l in app.linhas_do_historico(feito['id'])] if hasattr(app, 'linhas_do_historico') else ''
    confere('Transcrever → AI → Clicar em {certa}: terminou e clicou em Paris', feito['resultado'] == 'terminou' and clicados == ['Paris'], clicados, feito['motivo'], linhas, f'{time.time() - t:.1f} s')
    confere('o motor fechou ao fim da execução', esperar(lambda: not sobraram(), 15))

def conferir_o_editor(app):
    app.salvar_fluxo('editor', [bloco_ai()], variaveis=VARIAVEIS); app.abrir_editor('editor')
    confere('o editor abriu', esperar(lambda: len(webview.windows) == 2)); ed = webview.windows[-1]
    confere('o bloco AI está no fluxo', esperar(lambda: ed.evaluate_js("document.querySelector('#fila .cartao .titulo-bloco')?.textContent") == 'AI')); time.sleep(.5)
    ed.evaluate_js("document.querySelector('#fila .selecionar-bloco').click(); textoDoTeste.value = 'Qual é a capital da França?\\na) Oslo\\nb) Paris\\nc) Roma'; botaoTestar.click(); 1")
    confere('o Testar mostra o que a AI respondeu', esperar(lambda: ed.evaluate_js("!resultadoDoTeste.hidden && resultadoDoTeste.textContent.includes('Motivo')"), 300), ed.evaluate_js("resultadoDoTeste.innerText.slice(0, 160)"))
    ed.evaluate_js("document.querySelector('#salvar-modo').click(); 1"); time.sleep(.5)
    ed.evaluate_js("const m = document.querySelector('#nomear-modo'); m.querySelector('input').value = 'Capitais'; m.querySelector('.principal').click(); 1")
    confere('o modo salvo entra na lista', esperar(lambda: ed.evaluate_js("modosSalvos.map((m) => m.nome).join()") == 'Capitais', 5))
    app.fechar_editor(); time.sleep(1)

def conferir_a_forca():
    vitima = subprocess.Popen([sys._base_executable, __file__, '--vitima'], cwd=RAIZ, env=os.environ | {'PYTHONPATH': os.pathsep.join(sys.path)})
    abriu = esperar(sobraram, 60)
    time.sleep(3)  # no meio da pergunta
    vitima.kill(); vitima.wait(10)
    confere('encerrar o app à força encerra o motor', abriu and esperar(lambda: not sobraram(), 15), 'abriu:', abriu)

def teste():
    jan = webview.windows[0]
    try:
        jan.events.loaded.wait(20); time.sleep(2); app = ref[0]; app.salvar_pausa(0)
        if VITIMA: comecar(app, bloco_ai()); return time.sleep(120)
        if not app._modelos.pronto('transcritor') or not app._ai_em_uso(): raise RuntimeError('faltam o transcritor ou um modelo em modelos/: baixe-os na aba Inteligência artificial')
        threading.Thread(target=janela, daemon=True).start(); pronto.wait(10); time.sleep(1)
        conferir_o_clique(app)
        alvo['raiz'].after(0, alvo['raiz'].withdraw); conferir_o_editor(app)
        comecar(app, bloco_ai()); confere('uma pergunta à AI começou', esperar(sobraram, 30))
        confere('e ainda está em curso ao sair', bool(app._execucao))
    except BaseException: traceback.print_exc(); confere('sem erro', False)
    finally:
        if 'raiz' in alvo: alvo['raiz'].after(0, alvo['raiz'].destroy)
        lib.sair()
webview.start = lambda: (threading.Thread(target=teste, daemon=True).start(), start())
import runpy; runpy.run_module('clicker_bot', run_name='__main__', alter_sys=True)
confere('sair no meio da pergunta encerra o motor', esperar(lambda: not sobraram(), 15))
conferir_a_forca()
print('FALHAS:', falhas, flush=True)
