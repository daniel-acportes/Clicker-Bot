"""O "Clicar em" texto do ticket 05 de verdade: abre uma janela com três botões, executa um fluxo que procura o texto de um deles (com
maiúsculas e espaços diferentes) e confere que o OCR do Windows o achou e o clique caiu nele, na área da janela e na tela inteira.
Mexe no mouse: a janela precisa ficar à vista."""
import random, threading, time, tempfile, traceback, tkinter as tk
from pathlib import Path
import lib
from clicker_bot.app import App
from clicker_bot.dispositivo import Dispositivo, pixels_fisicos
import clr  # no app o pywebview já carregou o pythonnet; aqui, carregado antes, a foto do histórico e a leitura não o importam ao mesmo tempo

falhas = 0
def confere(nome, ok, *extra):
    global falhas; falhas += not ok; print('ok   ' if ok else 'FALHA', nome, *extra, flush=True)

numero = random.randint(10000, 99999)  # o texto não pode estar em outro lugar da tela (por exemplo, no código deste teste aberto num editor)
raiz = tk.Tk(); raiz.title('ALVO-TEXTO'); raiz.geometry('900x260+100+100'); raiz.attributes('-topmost', True); raiz.configure(bg='white')
clicados = []
for rotulo in ('Voltar', f'Pedido {numero}', 'Ajuda'):
    tk.Button(raiz, text=rotulo, font=('Segoe UI', 28), bg='white', fg='black', command=lambda r=rotulo: clicados.append(r)).pack(side='left', expand=True)

def rodar(dispositivo, app, nome, bloco):
    clicados.clear()
    app.abrir_editor()
    motivo = app.salvar_fluxo(nome, [bloco], None, None, dispositivo.resolucao() if bloco['onde'] == 'area' else None)
    app.fechar_editor()
    if motivo: return motivo
    app.selecionar_fluxo(nome); app.executar(); time.sleep(.3); t = time.time()
    while app._execucao and time.time() - t < 30: time.sleep(.05)
    time.sleep(.5)
    return app.historico()[0]

def teste():
    try:
        time.sleep(1.5)
        dispositivo = Dispositivo()
        app = App(dispositivo, Path(tempfile.mkdtemp()), lambda e, d=None: None)
        with pixels_fisicos():
            area = dict(x=raiz.winfo_rootx(), y=raiz.winfo_rooty(), largura=raiz.winfo_width(), altura=raiz.winfo_height())
        base = {'tipo': 'clicar_em', 'modo': 'texto', 'texto': f'  pedido   {numero} ', 'botao': 'left', 'duplo': False, 'prazo': 5}
        feito = rodar(dispositivo, app, 'na area', base | {'onde': 'area'} | area)
        confere('na área: a execução terminou', feito.get('resultado') == 'terminou', feito)
        confere('na área: o clique caiu no botão do texto', clicados == [f'Pedido {numero}'], clicados)
        feito = rodar(dispositivo, app, 'na tela', base | {'onde': 'tela'})
        confere('na tela inteira: o clique caiu no botão do texto', clicados == [f'Pedido {numero}'], clicados, feito.get('resultado'))
        feito = rodar(dispositivo, app, 'sem achar', base | {'onde': 'area', 'texto': f'Cancelado {numero}', 'prazo': 1} | area)
        confere('sem achar: para com o motivo', feito.get('resultado') == 'erro' and 'não achou o texto' in feito.get('motivo', '') and not clicados, feito)
    except Exception:
        traceback.print_exc(); confere('rodou sem exceção', False)
    raiz.after(0, raiz.destroy)

threading.Thread(target=teste, daemon=True).start()
raiz.mainloop()
print('FALHAS:', falhas)
