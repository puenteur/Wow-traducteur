import faulthandler,sys; faulthandler.dump_traceback_later(20, exit=True)
import sys, os
sys.argv=['translator.py']; sys.path.insert(0,'/tmp/tt')
import translator as m
m.App.check_update=lambda self: None
app=m.App()
print("APP CREATED", flush=True)
def feed():
    for i in range(15):
        app.show("20:%02d"%i,"channel","Commerce","Bob","LF rogue with 275 lockpick in sw","cherche un voleur","en",False,False)
app.root.after(1500, feed)
def done():
    print("items", len(app.chat.find_all()), "bg", app.chat.cget("bg"), flush=True)
    print("chat", type(app.chat).__name__, "clear", getattr(app.chat,"clear",None), flush=True)
    print("errlog", open(m.ERROR_LOG).read()[-1500:] if os.path.exists(m.ERROR_LOG) else "aucune", flush=True)
    os._exit(0)
app.root.after(4000, done)
app.root.mainloop()
