# Janela que recebe a digitação e registra texto e teclas.
import sys, tkinter as tk
saida=sys.argv[1]
r=tk.Tk(); r.title("ALVO-TESTE"); r.geometry("500x300+200+200"); r.attributes("-topmost",True)
t=tk.Text(r); t.pack(fill="both",expand=True); t.focus_force()
teclas=[]
r.bind_all("<KeyPress>",lambda e:teclas.append(e.keysym),add="+")
def gravar():
    open(saida,"w",encoding="utf8").write(t.get("1.0","end-1c")+"\n@@"+" ".join(teclas)); r.after(50,gravar)
gravar(); r.mainloop()
