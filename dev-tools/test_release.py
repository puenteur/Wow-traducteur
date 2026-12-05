# Teste un translator.py dans 4 cas : 1er lancement FR, mise a jour FR, mise a jour EN, ouverture forcee des nouveautes.
import sys, os, shutil, subprocess, json, tempfile
src = sys.argv[1]
CASES = [("1er lancement", {"ui_lang":"fr"}),
         ("mise a jour FR", {"ui_lang":"fr","last_version":"2.0.0"}),
         ("mise a jour EN", {"ui_lang":"en","last_version":"2.0.0"}),
         ("nouveautes forcees", {"ui_lang":"fr","last_version":"2.0.0","_force":1})]
RUN = r'''
import faulthandler,sys,os; faulthandler.dump_traceback_later(25, exit=True)
sys.argv=['translator.py']; sys.path.insert(0, os.getcwd())
import translator as m
m.App.check_update=lambda self: None
errs=[]
import tkinter
tkinter.Tk.report_callback_exception=lambda self,*a: errs.append(a)
app=m.App()
print("APP CREATED", flush=True)
FORCE=%d
def step():
    if FORCE: app.show_news(force=True)
    for i in range(10):
        app.show("20:%%02d"%%i,"channel","Commerce","Bob","LF rogue","cherche un voleur","en",False,False)
def done():
    log=open(m.ERROR_LOG).read() if os.path.exists(m.ERROR_LOG) else ""
    print("CALLBACK_ERRS", len(errs), [str(e[1]) for e in errs], flush=True)
    print("ERRLOG", repr(log[-800:]), flush=True)
    os._exit(0)
app.root.after(1500, step); app.root.after(4500, done)
app.root.mainloop()
'''
ok = True
for name, cfg in CASES:
    d = tempfile.mkdtemp()
    shutil.copy(src, os.path.join(d, "translator.py"))
    force = cfg.pop("_force", 0)
    json.dump(cfg, open(os.path.join(d, "translator_config.json"), "w"))
    open(os.path.join(d, "run.py"), "w").write(RUN % force)
    r = subprocess.run(["timeout","60","xvfb-run","-a","python3.12","run.py"], cwd=d, capture_output=True, text=True)
    out = r.stdout + r.stderr
    good = "APP CREATED" in out and "CALLBACK_ERRS 0" in out and "ERRLOG ''" in out and "Traceback" not in out
    ok &= good
    print(("OK    " if good else "ECHEC ") + name)
    if not good: print(out[-2000:])
print("RESULTAT:", "TOUT OK" if ok else "NE PAS PUBLIER")
