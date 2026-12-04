# -*- coding: utf-8 -*-
"""Lanceur de WoW Traducteur (2.0.8).

Lance par "Lancer le traducteur.bat". Avant d'ouvrir le traducteur :
  1. regarde s'il y a une nouvelle version sur GitHub (version.txt) ;
  2. si oui : telecharge le zip de la release, verifie le nouveau translator.py, le remplace
     (l'ancien est garde en translator.py.old) ;
  3. lance le traducteur et surveille son demarrage ;
  4. s'il plante au demarrage : retelecharge la derniere version, sinon remet translator.py.old.
     Une version qui a plante (et dont la precedente marche) est notee comme cassee : elle n'est plus
     reinstallee tant que le fichier publie n'a pas change (correction).
Volontairement petit et simple : il ne doit jamais casser. En cas de souci (pas d'Internet,
GitHub en panne...), il lance simplement le traducteur.
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
import io
import hashlib

LANCEUR_VER = 3
HERE = os.path.dirname(os.path.abspath(__file__))
TR = os.path.join(HERE, "translator.py")
BAT = "Lancer le traducteur.bat"
VERSION_URL = "https://raw.githubusercontent.com/puenteur/Wow-traducteur/main/version.txt"
UPDATE_ZIP = "https://github.com/puenteur/Wow-traducteur/releases/download/v%s/WoW-Traducteur-%s.zip"
DOWNLOAD_URL = "github.com/puenteur/Wow-traducteur/releases/latest/download/WoW-Traducteur.zip"
START_WATCH = 12      # secondes de surveillance du demarrage du traducteur
MIN_CHECK = 1.5       # la fenetre reste lisible : duree mini de "Recherche de mise a jour"
SHOW_INFO = 1.5       # duree du message "Tu as la derniere version" / "Pas de connexion"
HIDE_AFTER = 4        # le traducteur tourne depuis ce nombre de secondes : fondu puis on se cache

# couleurs des themes du traducteur : fond, texte, accent, texte discret, bordure
THEMES = {"Sombre": ("#101418", "#e6e6e6", "#1f6f9f", "#8a97a6", "#2a343f"),
          "Alliance": ("#0e1a2f", "#e8eef8", "#c9a227", "#8fa3c4", "#c9a227"),
          "Horde": ("#170505", "#f5e3dc", "#b01e16", "#b08478", "#b01e16"),
          "Ombre": ("#050505", "#f2f2f2", "#f2f2f2", "#9a9a9a", "#3a3a3a"),
          "Druide": ("#0f1a10", "#e8f2dc", "#3f6b1c", "#86a06e", "#5c8a2e"),
          "Arcane": ("#22092a", "#f8e6ff", "#b03ad0", "#b08cc0", "#d060f0"),
          "Sables": ("#3a2c14", "#fff4d8", "#d9a530", "#cdb383", "#e8bd55"),
          "Clair de lune": ("#1a1b26", "#eceef8", "#7a7fb8", "#9a9db8", "#c0c4dc"),
          "Aurora": ("#0d1127", "#f2f6ff", "#45f2c7", "#99a4c8", "#26766f"),
          "Beacon": ("#000000", "#ffffff", "#ffd400", "#c9c9c9", "#808080"),
          "Vellum": ("#efe5cf", "#2a1d12", "#7b241a", "#513f30", "#5a3d22"),
          "Waymark": ("#1a150f", "#f5f0e5", "#e6ba66", "#a59a83", "#c9a66a")}
OLD_THEMES = {"Givre": "Sombre", "Forge": "Horde", "Marais": "Druide", "Atlas": "Waymark", "Hairline": "Sombre",
              "Lanterns": "Waymark", "Lumen": "Sombre", "Sheen": "Sombre", "Umbra": "Ombre",
              "Aube dorée": "Vellum", "Parchemin": "Waymark"}


def data_dir():
    base = os.environ.get("APPDATA")
    if os.name == "nt" and base and os.path.isdir(os.path.join(base, "WoW-Traducteur")):
        return os.path.join(base, "WoW-Traducteur")
    return HERE


def load_cfg():
    try:
        with open(os.path.join(data_dir(), "translator_config.json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa
        return {}


CFG = load_cfg()
EN = CFG.get("ui_lang") == "en"


def T(fr, en):
    return en if EN else fr


def log(msg):
    """Note dans erreurs.txt (comme le traducteur), pour comprendre un souci apres coup."""
    try:
        with open(os.path.join(data_dir(), "erreurs.txt"), "a", encoding="utf-8") as f:
            f.write("%s  lanceur : %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
    except Exception:  # noqa
        pass


BAD_FILE = "lanceur_versions_cassees.json"


def sig(code):
    return hashlib.sha256(code).hexdigest()


def bad_list():
    try:
        with open(os.path.join(data_dir(), BAD_FILE), encoding="utf-8") as f:
            return list(json.load(f))
    except Exception:  # noqa
        return []


def mark_bad(code):
    """Retient ce translator.py comme casse (10 derniers gardes)."""
    try:
        lst = [h for h in bad_list() if h != sig(code)] + [sig(code)]
        with open(os.path.join(data_dir(), BAD_FILE), "w", encoding="utf-8") as f:
            json.dump(lst[-10:], f)
        log("version %s notee comme cassee : elle ne sera plus installee tant qu'elle n'est pas corrigee"
            % (version_of(code) or "?"))
    except Exception:  # noqa
        pass


def num(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or ""))


def version_of(code):
    m = re.search(rb'^VERSION = "([^"]+)"', code or b"", re.M)
    return m.group(1).decode("ascii", "replace") if m else ""


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return b""


def http_get(url, timeout=20, progress=None):
    req = urllib.request.Request(url, headers={"User-Agent": "WoW-Traducteur"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        total = int(r.headers.get("Content-Length") or 0)
        out = io.BytesIO()
        while True:
            chunk = r.read(32768)
            if not chunk:
                break
            out.write(chunk)
            if progress and total:
                progress(min(1.0, out.tell() / float(total)))
        return out.getvalue()


def pythonw():
    exe = sys.executable
    if exe.lower().endswith("python.exe") and os.path.exists(exe[:-10] + "pythonw.exe"):
        exe = exe[:-10] + "pythonw.exe"
    return exe


def check_code(code, ver):
    """Le nouveau translator.py doit avoir le bon numero, etre du Python valide et (2.0.8 ou plus)
    se charger sans erreur (--selftest)."""
    if version_of(code) != ver:
        raise ValueError("fichier inattendu (%s au lieu de %s)" % (version_of(code), ver))
    compile(code, "translator.py", "exec")
    if num(ver) >= (2, 0, 8):
        tmp = os.path.join(HERE, "translator_test.py")
        try:
            with open(tmp, "wb") as f:
                f.write(code)
            flags = 0x08000000 if os.name == "nt" else 0          # pas de fenetre noire
            r = subprocess.run([sys.executable, tmp, "--selftest"], cwd=HERE, timeout=60, capture_output=True,
                               creationflags=flags)
            if r.returncode != 0 or b"SELFTEST OK" not in r.stdout:
                raise ValueError("le nouveau traducteur ne se charge pas : %s" % r.stderr[-300:].decode("utf-8", "replace"))
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass


def install(code, bat):
    """Remplace translator.py (copie .old gardee). Le .bat n'est remplace que s'il passe par le lanceur."""
    if os.path.exists(TR):
        with open(TR + ".old", "wb") as f:
            f.write(read(TR))
    with open(TR + ".new", "wb") as f:
        f.write(code)
    os.replace(TR + ".new", TR)
    if bat and b"lanceur.py" in bat:
        p = os.path.join(HERE, BAT)
        with open(p + ".new", "wb") as f:
            f.write(bat)
        os.replace(p + ".new", p)


def download(ver, progress):
    z = zipfile.ZipFile(io.BytesIO(http_get(UPDATE_ZIP % (ver, ver), timeout=30, progress=progress)))
    got = {}
    for name in ("translator.py", BAT):
        m = next((n for n in z.namelist() if n.replace("\\", "/").endswith("/Traducteur/" + name)), None)
        if m:
            got[name] = z.read(m)
    if "translator.py" not in got:
        raise ValueError("translator.py absent du zip")
    return got


class Launcher:
    def __init__(self):
        import tkinter as tk
        self.tk = tk
        name = CFG.get("theme", "Sombre")
        bg, fg, acc, muted, border = THEMES.get(OLD_THEMES.get(name, name), THEMES["Sombre"])
        self.c = dict(bg=bg, fg=fg, acc=acc, muted=muted, border=border)
        r = self.root = tk.Tk()
        r.title("WoW Traducteur")
        r.overrideredirect(True)
        r.attributes("-topmost", True)
        r.configure(bg=border)
        W, H = 380, 118
        r.geometry("%dx%d+%d+%d" % (W, H, (r.winfo_screenwidth() - W) // 2, (r.winfo_screenheight() - H) // 2))
        box = tk.Frame(r, bg=bg)
        box.pack(fill="both", expand=True, padx=2, pady=2)
        self.title = tk.Label(box, text="WoW Traducteur", bg=bg, fg=fg, font=("Segoe UI", 12, "bold"), anchor="w")
        self.title.pack(fill="x", padx=16, pady=(14, 2))
        self.status = tk.Label(box, text=T("Recherche de mise à jour…", "Checking for updates…"),
                               bg=bg, fg=muted, font=("Segoe UI", 10), anchor="w", justify="left", wraplength=340)
        self.status.pack(fill="x", padx=16)
        self.bar = tk.Canvas(box, height=5, bg=_mix(bg, fg), highlightthickness=0, bd=0)
        self.bar.pack(fill="x", padx=16, pady=(10, 0))
        self.fill = self.bar.create_rectangle(0, 0, 0, 5, fill=acc, width=0)
        self.pos, self.frac, self.busy, self.fading = 0.0, None, True, False
        self.btns = tk.Frame(box, bg=bg)
        self.msgs = []
        self.lock = threading.Lock()
        r.after(30, self.animate)
        r.after(50, self.poll)
        threading.Thread(target=self.run, daemon=True).start()
        r.mainloop()

    # ---- affichage (appele depuis le fil principal) ----
    def animate(self):
        try:
            w = max(1, self.bar.winfo_width())
            if self.frac is not None:                     # avancement connu (telechargement)
                self.bar.coords(self.fill, 0, 0, int(w * self.frac), 5)
            elif self.busy:                               # barre qui va et vient
                self.pos = (self.pos + 0.025) % 1.6
                x = (self.pos - 0.3) * w
                self.bar.coords(self.fill, max(0, x), 0, min(w, x + w * 0.3), 5)
            else:
                self.bar.coords(self.fill, 0, 0, w, 5)
            self.root.after(30, self.animate)
        except self.tk.TclError:
            pass

    def poll(self):
        with self.lock:
            msgs, self.msgs = self.msgs, []
        for kind, a in msgs:
            if kind == "title":
                self.title.config(text=a)
            elif kind == "status":
                self.status.config(text=a)
            elif kind == "frac":
                self.frac = a
            elif kind == "hide":                         # le traducteur s'ouvre : fondu (surveillance continue)
                self.fade(1.0)
            elif kind == "show":
                self.fading = False
                try:
                    self.root.attributes("-alpha", 1.0)
                except self.tk.TclError:
                    pass
                self.root.deiconify()
                self.root.attributes("-topmost", True)
            elif kind == "close":
                self.root.destroy()
                return
            elif kind == "fail":
                self.fail_box(a)
        self.root.after(50, self.poll)

    def fail_box(self, text):
        tk, c = self.tk, self.c
        self.busy, self.frac = False, None
        self.bar.itemconfig(self.fill, fill="#c0392b")
        self.status.config(text=text, fg=c["fg"])
        e = tk.Entry(self.status.master, bg=_mix(c["bg"], c["fg"]), fg=c["fg"], relief="flat", readonlybackground=_mix(c["bg"], c["fg"]))
        e.insert(0, "https://" + DOWNLOAD_URL)
        e.config(state="readonly")
        e.pack(fill="x", padx=16, pady=(10, 0), ipady=3)
        b = tk.Button(self.status.master, text=T("Copier le lien et fermer", "Copy the link and close"), bg=c["acc"],
                      fg=c["bg"], relief="flat", bd=0, padx=12, pady=4, cursor="hand2",
                      command=lambda: (self.root.clipboard_clear(), self.root.clipboard_append("https://" + DOWNLOAD_URL),
                                       self.root.update(), self.root.destroy()))
        b.pack(pady=(10, 14))
        r = self.root                                   # la fenetre s'agrandit pour tout montrer
        r.update_idletasks()
        W, H = 380, self.status.master.winfo_reqheight() + 4
        r.geometry("%dx%d+%d+%d" % (W, H, (r.winfo_screenwidth() - W) // 2, (r.winfo_screenheight() - H) // 2))

    # ---- travail (fil a part) ----
    def fade(self, a):
        """Disparition douce (~0,5 s) au lieu de disparaitre d'un coup."""
        if a == 1.0:
            self.fading = True
        if not self.fading:
            return
        try:
            if a <= 0.05:
                self.root.withdraw()
                self.root.attributes("-alpha", 1.0)
                self.fading = False
                return
            self.root.attributes("-alpha", a)
            self.root.after(40, lambda: self.fade(a - 0.08))
        except self.tk.TclError:
            self.root.withdraw()

    def say(self, kind, a=None):
        with self.lock:
            self.msgs.append((kind, a))

    def run(self):
        try:
            self.work()
        except Exception as e:  # noqa  (jamais bloquant : on lance le traducteur quand meme)
            log("erreur inattendue : %r" % (e,))
            self.launch_and_watch(None, allow_repair=False)

    def work(self):
        t0 = time.time()
        local = version_of(read(TR))
        latest = None
        try:
            latest = http_get(VERSION_URL, timeout=6).decode("utf-8", "replace").strip()
            if not num(latest):
                latest = None
        except Exception as e:  # noqa
            log("pas de verification de mise a jour : %r" % (e,))
        time.sleep(max(0.0, MIN_CHECK - (time.time() - t0)))   # sinon la fenetre passe trop vite
        updated_from = None
        if latest and num(latest) > num(local):
            if self.update_to(latest):
                updated_from = local or "?"
        elif latest:
            self.busy = False
            self.say("status", T("Tu as la dernière version (%s).", "You have the latest version (%s).")
                     % (local or latest))
            time.sleep(SHOW_INFO)
            self.busy = True
        else:
            self.say("status", T("Pas de connexion : on lance ta version.", "No connection: starting your version."))
            time.sleep(SHOW_INFO)
        self.launch_and_watch(updated_from, allow_repair=True, latest=latest)

    def update_to(self, ver):
        self.say("title", T("Mise à jour %s", "Update %s") % ver)
        self.say("status", T("Téléchargement…", "Downloading…"))
        try:
            got = download(ver, lambda f: self.say("frac", f))
            self.say("frac", None)
            if sig(got["translator.py"]) in bad_list():          # deja essayee : elle plantait
                log("mise a jour %s ignoree : cette version plantait, en attente de sa correction" % ver)
                self.say("title", "WoW Traducteur")
                self.say("status", T("La version %s a un problème : on garde ta version en attendant sa correction.",
                                     "Version %s has a problem: keeping your version until it's fixed.") % ver)
                time.sleep(SHOW_INFO)
                return False
            self.say("status", T("Vérification…", "Checking…"))
            try:
                check_code(got["translator.py"], ver)
            except Exception:  # noqa
                if version_of(got["translator.py"]) == ver:      # bon fichier mais il ne se charge pas
                    mark_bad(got["translator.py"])
                raise
            self.say("status", T("Installation…", "Installing…"))
            install(got["translator.py"], got.get(BAT))
            log("mise a jour vers %s faite" % ver)
            return True
        except Exception as e:  # noqa
            self.say("frac", None)
            log("mise a jour %s impossible : %r" % (ver, e))
            self.say("status", T("Mise à jour impossible pour l'instant, on garde ta version.",
                                 "Update not possible right now, keeping your version."))
            time.sleep(1.5)
            return False

    def start(self, updated_from):
        env = dict(os.environ)
        env.pop("WOWTRAD_UPDATED", None)
        if updated_from:
            env["WOWTRAD_UPDATED"] = updated_from      # le traducteur affiche "mise a jour terminee"
        err = open(os.path.join(data_dir(), "lanceur_demarrage.txt"), "wb")
        return subprocess.Popen([pythonw(), TR], cwd=HERE, env=env, stderr=err), err

    def started_ok(self, p):
        """Le traducteur tourne encore apres START_WATCH s, ou s'est ferme normalement (code 0 :
        deja ouvert, ou ferme par le joueur)."""
        t0, hidden = time.time(), False
        while time.time() - t0 < START_WATCH:
            rc = p.poll()
            if rc is not None:
                return rc == 0
            if time.time() - t0 > HIDE_AFTER and not hidden:      # il tourne : on laisse la place a sa fenetre
                self.say("hide")
                hidden = True
            time.sleep(0.2)
        return True

    def launch_and_watch(self, updated_from, allow_repair, latest=None):
        self.say("title", "WoW Traducteur")
        self.say("status", T("Démarrage de WoW Traducteur…", "Starting WoW Traducteur…"))
        p, err = self.start(updated_from)
        ok = self.started_ok(p)
        err.close()
        if ok:
            self.say("close")
            return
        detail = read(os.path.join(data_dir(), "lanceur_demarrage.txt"))[-600:].decode("utf-8", "replace")
        log("le traducteur n'a pas demarre : %s" % detail.strip().replace("\n", " | "))
        self.say("show")
        crashed = read(TR)
        if allow_repair and self.repair(latest):
            p, err = self.start(updated_from)
            ok = self.started_ok(p)
            err.close()
            if ok:
                if crashed and read(TR) != crashed:    # une autre version marche : celle-ci etait cassee
                    mark_bad(crashed)
                self.say("close")
                return
        self.say("show")
        self.say("title", T("WoW Traducteur ne démarre pas", "WoW Traducteur doesn't start"))
        self.say("fail", T("La réparation automatique n'a pas marché. Retélécharge le traducteur avec ce lien, "
                           "puis remplace ton dossier Traducteur (tes réglages sont gardés).",
                           "Automatic repair didn't work. Download the translator again with this link, "
                           "then replace your Traducteur folder (your settings are kept)."))

    def repair(self, latest):
        """1) derniere version de GitHub (meme numero que la tienne) ; 2) sinon translator.py.old."""
        self.say("title", T("Réparation automatique", "Automatic repair"))
        self.say("status", T("Le traducteur n'a pas démarré. Téléchargement de la dernière version…",
                             "The translator didn't start. Downloading the latest version…"))
        if not latest:
            try:
                latest = http_get(VERSION_URL, timeout=6).decode("utf-8", "replace").strip()
            except Exception:  # noqa
                latest = None
        current = read(TR)
        if latest and num(latest):
            try:
                got = download(latest, lambda f: self.say("frac", f))
                self.say("frac", None)
                if got["translator.py"] != current and sig(got["translator.py"]) not in bad_list():
                    check_code(got["translator.py"], latest)
                    install(got["translator.py"], got.get(BAT))
                    log("reparation : version %s retelechargee" % latest)
                    return True
            except Exception as e:  # noqa
                self.say("frac", None)
                log("reparation par telechargement impossible : %r" % (e,))
        old = read(TR + ".old")
        if old and old != current:
            self.say("status", T("Retour à la version d'avant…", "Going back to the previous version…"))
            try:
                compile(old, "translator.py", "exec")
                with open(TR + ".new", "wb") as f:
                    f.write(old)
                os.replace(TR + ".new", TR)
                log("reparation : retour a translator.py.old (%s)" % version_of(old))
                return True
            except Exception as e:  # noqa
                log("retour a translator.py.old impossible : %r" % (e,))
        return False


def _mix(a, b, t=0.18):
    a, b = a.lstrip("#"), b.lstrip("#")
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(ca, cb))


def main():
    try:
        Launcher()
    except Exception as e:  # noqa  (tkinter absent ou autre : on lance le traducteur sans fenetre)
        log("fenetre du lanceur impossible : %r" % (e,))
        try:
            subprocess.Popen([pythonw(), TR], cwd=HERE)
        except Exception:  # noqa
            pass


if __name__ == "__main__":
    main()
