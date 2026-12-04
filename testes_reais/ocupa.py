import ctypes,time
print(ctypes.windll.user32.RegisterHotKey(None,1,2,0x76),flush=True); time.sleep(60)
