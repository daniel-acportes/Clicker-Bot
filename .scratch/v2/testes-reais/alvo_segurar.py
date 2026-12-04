import sys, time, tkinter as tk
r=tk.Tk(); r.title("ALVO-TESTE"); r.geometry("500x300+200+200"); r.attributes("-topmost",True)
def log(n): open(sys.argv[1],"a").write(f"{time.time()} {n}\n")
r.bind("<KeyPress-w>",lambda e:log("W-desce")); r.bind("<KeyRelease-w>",lambda e:log("W-sobe"))
r.bind("<ButtonPress-1>",lambda e:log("M-desce")); r.bind("<ButtonRelease-1>",lambda e:log("M-sobe"))
r.focus_force(); r.mainloop()
