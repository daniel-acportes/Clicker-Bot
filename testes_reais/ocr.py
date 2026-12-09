"""A condição de texto do ticket 09 de verdade: abre uma janela com um texto conhecido e confere que o OCR do Windows o acha na tela inteira e
numa área, e não acha um texto que não está lá. Não mexe no mouse nem no teclado, mas a janela precisa ficar à vista."""
import sys, threading, time, tkinter as tk
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from clicker_bot.execucao import sem_espacos_extras
from clicker_bot.dispositivo import Dispositivo, pixels_fisicos

falhas = 0
def confere(nome, ok, *extra):
    global falhas; falhas += not ok; print('ok   ' if ok else 'FALHA', nome, *extra, flush=True)

raiz = tk.Tk(); raiz.title('OCR'); raiz.geometry('900x220+100+100'); raiz.attributes('-topmost', True); raiz.configure(bg='white')
tk.Label(raiz, text='Pedido Enviado 4729 ação', font=('Segoe UI', 40), bg='white', fg='black').pack(expand=True)
resultado = {}
def ler():
    time.sleep(1.5)
    d = Dispositivo.__new__(Dispositivo)  # só a leitura da tela; sem hooks
    try:
        with pixels_fisicos():
            x, y, l, a = raiz.winfo_rootx(), raiz.winfo_rooty(), raiz.winfo_width(), raiz.winfo_height()
        resultado['tela'] = d.ler_texto(None)
        resultado['area'] = d.ler_texto([x, y, l, a])
    except Exception as erro:
        resultado['erro'] = repr(erro)
    raiz.after(0, raiz.destroy)
threading.Thread(target=ler, daemon=True).start()
raiz.mainloop()

if 'erro' in resultado:
    confere('o OCR leu a tela', False, resultado['erro'])
else:
    tela, area = (sem_espacos_extras(resultado[k]) for k in ('tela', 'area'))
    # na tela inteira o OCR pode juntar as palavras de outras janelas em outra ordem: basta achar o número
    confere('acha o texto na tela inteira', '4729' in tela and 'enviado' in tela, repr(resultado['tela'][:120]))
    confere('acha o texto na área da janela', 'pedido enviado 4729' in area, repr(resultado['area']))
    confere('lê acentos', 'ação' in area, repr(resultado['area']))
    confere('não acha o que não está lá', 'pedido cancelado 9999' not in tela)
print('FALHAS:', falhas)
