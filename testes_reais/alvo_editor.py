# Janela-alvo do teste do editor: uma faixa verde com um texto conhecido (para cor, texto e imagem) e, abaixo, a caixa que recebe a digitação.
# Grava o texto digitado em argv[1] (como o alvo.py) e as posições, em pixels da tela, em argv[1] + ".json".
import ctypes, json, sys, tkinter as tk
ctypes.windll.shcore.SetProcessDpiAwareness(2)  # coordenadas em pixels físicos, como as do App
saida = sys.argv[1]
r = tk.Tk(); r.title("ALVO-TESTE"); r.geometry("800x500+200+200"); r.attributes("-topmost", True)
faixa = tk.Label(r, text="Pedido Enviado 4729", font=("Segoe UI", 40), bg="#1E9E50", fg="white", height=2)
faixa.pack(fill="x")
t = tk.Text(r, font=("Segoe UI", 20)); t.pack(fill="both", expand=True); t.focus_force()
def gravar():
    open(saida, "w", encoding="utf8").write(t.get("1.0", "end-1c") + "\n@@")
    fx, fy, fl, fa = faixa.winfo_rootx(), faixa.winfo_rooty(), faixa.winfo_width(), faixa.winfo_height()
    posicoes = {"cor": [fx + 8, fy + 8], "area": [fx + fl // 2 - 250, fy + 10, 500, fa - 20],
                "caixa": [t.winfo_rootx() + t.winfo_width() // 2, t.winfo_rooty() + t.winfo_height() // 2]}
    open(saida + ".json", "w", encoding="utf8").write(json.dumps(posicoes))
    r.after(100, gravar)
r.after(300, gravar); r.mainloop()
