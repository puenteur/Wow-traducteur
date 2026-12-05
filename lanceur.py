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
import base64
import base64

LANCEUR_VER = 9
HERE = os.path.dirname(os.path.abspath(__file__))
TR = os.path.join(HERE, "translator.py")
BAT = "Lancer le traducteur.bat"
VERSION_URL = "https://raw.githubusercontent.com/puenteur/Wow-traducteur/main/version.txt"
UPDATE_ZIP = "https://github.com/puenteur/Wow-traducteur/releases/download/v%s/WoW-Traducteur-%s.zip"
DOWNLOAD_URL = "github.com/puenteur/Wow-traducteur/releases/latest/download/WoW-Traducteur.zip"
START_WATCH = 12      # secondes de surveillance du demarrage du traducteur
MIN_CHECK = 1.5       # la fenetre reste lisible : duree mini de "Recherche de mise a jour"
SHOW_INFO = 1.5       # duree du message "Tu as la derniere version" / "Pas de connexion"
STEP = 1.3            # duree mini de chaque etape (Telechargement, Verification, Installation...)
READ = 3.5            # duree des messages importants (mise a jour cassee, repare...) : le temps de lire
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
STATE_FILE = "lanceur_etat.json"
ICON = os.path.join(HERE, "icone.ico")
LNK = "WoW Traducteur.lnk"

# Icone originale (deux bulles FR / Aa, pas de logo Blizzard) : .ico pour Windows, petit PNG pour la fenetre
ICON_ICO = (
    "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"
    "2An77KeI1M1HpG4B2l5++qL8n5DTBfyCiHZYZIvT5AKNrV6PIGNRBKrbu/MCrdtTPtBwAV/4oHtRPkFRpbsSKDdQ2iWcptNo"
    "e3EtZEcziqfM0elvwR3bXAqgZ9Ds0SCPnpIwDZZxufy8z+dQ5YW8QCCFUsHkk2NXkGVRnXGyUeJUo9R/Z+xtkEtQyFNKu4TT"
    "2gCj3xAoJ5PWMiOvBVCOv2mng6B5nouuOGjmi0MML73j6DoiU8l8HjrT45obUkf2Q7Y3ey5SYCjMqQAiuWgxw+92OFoJVMHR"
    "4PJtl9PEfQkvui+RZP9yhp0HXTy12dYFVP5CKe0SZsCb/YtAXhIkkJkuW5OE7QQxfwYVF9C5vM7hLyAHEoJMljZUFjgJnkvQ"
    "ErfwWu1/3OfoMpv8P0SWV2heQw8soA3WFXkV4HMBDeY7P03hxbcd/OUUQ6e6A/p4FuE/k/4uizCca5U43aQ+b5sXABLy+FmJ"
    "V/e6eGGno59LW1/zz37PkFcBBL8zTKT4yi4HL77hYMOqMKoGGLof4C8NVJYy/GGPgx88k8KZZk8BhViB7j4DOiegZ1GI1Fnj"
    "5eoR5IBWgIi7TBm5F1G0dXEybWpqcEwfJ3TcpwEXBbx21xPrU/jJ76gPl569Ag8V+AqkJgqB3Khgs79EMOEtO2kSTF3ft50x"
    "1UrBibaca9PL4Hd0cTKlcGetgbCu4rym6akmhW8+kcSP/tdCOAj90gq7yMGR4Fdib6LOSIVCZdSzVqXQmXACLVoBdARm9uzt"
    "DmPqCHXtaL89bTmn4qYrn9DfKQcYWMFx62RDk2C/MqZd4s5HEti630GfqFfUXA3TvRiQUkuLgar+1FhkZMmffeWBA+e0Avau"
    "9bbKcsbfojkrjyhF++0TKc8PfVC9TiY/a6LADUO5Jjzy9fufTOhMj8iP/tfbQDkEVabjh0l8qZIyJ07r1LtpHwUdBOOTT+1N"
    "75tnGzsTUtku4wtmOKok7LWyfSvwiJDhgXmmzgzveSyha/pIyNtV2huF90FNma/X6TMSzKHeOlPr6c2shu1K7xSnAwQ1Sw4d"
    "kFK+JAzBbxgiXTpsQPvt9bpAutV9yziBY6clvrI8rru6fUq99PhKE9algnKRlnaG+TMcTB/ruhJCJBLuuzVH61+lMxJsEVxN"
    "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"
    "L0BK97q2ZtOQ6LsxqPQ7h9dpf/Z9trLYTNbVstGkJ36nIZt6Pn9ZCP96Ux6f/3EOqaxu59U0NiEL6OgSapqWX501eMucVg+Z"
    "htmVdrix4zou8KzH+iv5rPdtYzlwzZqVxom57dEC8ncn4saS7pTjCKPyvgCW59jPvP5pE1/9RQSmKZUnQBenVvy+6HEtAnOn"
    "GfjzJludwaeyplXTpBpNMGEOq/2QJ/zf/XQetuOVzqtt1eKMUDxqmN0Z9/2LP7799tWrYTIBWM+rrMsD8L0ANhicduXTaUfK"
    "f3RcmTIs5h8qVyoo7NRq55/m4HufyasKAZVCPZ4A3xTGRwe7JO593FZn8FHutfBrGhVafl/4KRfsm+H9XE34pSudSNgwurLO"
    "7f0VflK3AlBKYNUa1hlDiz+2Y2NXxv3ehLZQqFooQKgEmNU8//S3lQD3nNXTI6A2oxhQJT7uHtRoGhEKOO/jgyXLf4RRrOKX"
    "Swk3EjHNfNHNhtu6P8yVX889V71VoDfqDgF8GAqsX7/UbCt0RAr7cv8ZDpmX5HKOWy0UIMwBjGuRuPcJE1ffEEYqV4rhtUBr"
    "RgEUfE6gcrPPeac5+NdPepa/Fo9YZf1N2KYlCpm8/aGzr9x155o1MOp1/X365QH4ocD69Rvc097zdPqtTPcHC9RGYVUVqBrV"
    "K7enW+Dc+S5u+z85LDnJRftBb895Pd6ARtNo8N7vzvIEaYHvfzaP73/Gi/m5wr7GcLgwrtUKZXPud8/52K47tv5ygdVf4Vdy"
    "PNA3UK5eaV7z3Bp54fSZFyfC1i2OozaWcgqp6mP7O/lyReD391m48V5LlQyZLNQLOjQjCRo2xvbs8GOTD+v8i+Y46Ex7hq9a"
    "zE9cVzotTZaZSjt3hhH5oJ0NFUpt+v1OgVcV0lqQq2GKVXAe/PXMS9uaQrens24RQKiW31UJD3ghwQPPmLj+LgubnzWRTEqV"
    "8OO/6338mkbFt+ps503GpOru++gFNpJRqYS/1p4YKdntZ1rZvPvgS+Hty2n1GYbX0u9fiX6HAOVQ+JkUXPLJXWu7087atmYr"
    "5EpJJVAVX/u91S7U8ND//W8F/N3lRdVC3JHy4iJqz1o0pEYTFCj4/OI8P5t7zpnv4IefK+ArVxSVQTtUR0Mcw2rLFIbjSMd2"
    "5D9S+NetW1pXw09fDIoHQFRS8JqlJpZtQNPrs29tSpiXtHfZRUOImjwBwpCAws69gq8fEPivTRZu2WThjYMC8YhU8ZOfQNFe"
    "gSZoUOApUDRaXONFo8WOvo+cZ6v9GPzHroyo6+wMJfyWgGVAHko771961c47GXazEjcYr3/QFICvBK65BmL+fIjphdm3UQl0"
    "dDl5CERqfSJV13egRnrZC/1Gu8DND1pY+7CJg10CmaxAIuY1EbFN0j++24+C+h0MaTQ1ojZdSW+6VR2bJz2hzxa8Cdi2Jol5"
    "01zl6lMB8OfoCZAaE30leZI2Lb9lCpkqOJed+7Gdd9HT5rKPGi+1KrXKZc2wJnkNAF8JjG21LtnXbrNRiPFKzc/nCzaXi0ZD"
    "UmnOJ1408Mh2A+ufMrGv01MGDGISkVIiAVB70/xVZDU/mUZTBb8zj4Lul+t4GE6xIGCYntfKo/EWznbVVuyJrRLhkFSzL/UK"
    "PmHCrylhmrYj3VTGufTcTw6+8JMhkRF1Ftm1cNddDatp9pyvu7b8hmEKy7ZdWwhR9bSScnxFQIvPgzvZQsypwq27DDyz21Aa"
    "de3D1uGmoL0dQ7yIUDN6cYFEQqItKVW1igd18Kw+trNfvNBRiWwm+mjt2evCBHa9ZW11OLUrCy1NZthxcU9nl/1vSz61897B"
    "tvw+Q6IACC0+roGgItj0m1mXJKPmbaYlzFTGqVsJ+PCN5hvE6kAk7HkGzBsooWeDkQPcucU6vHxEhwOawcJbzw1l5Sn4VABU"
    "BLT89AjY1MP7jwd49DdpzcN3DAE5YYxlHOy071y7c/tl114L16+yDdZrKWfIFIDPs6vnhU9ata3w4K9mXdDabH3NMsSKzpTt"
    "MkVST0jQE2pXf1aabr/vz7C84u1G12gGF/8U7HzBi+X9cIDfr7WW3zfSjoRMq1B0bdPEP3ft2P6t5dfCZrZ/+fINfa7iHyhD"
    "rgCUN1DqE1i5Eub/ev+cWyJhcWm+yGYf16l26nAtHBb20mm+Kl7TSkAziPj3U3nibzBK0/4QXSxiCAnZns46V57ziZ13MozG"
    "NZADrfNXY1gUgKcEVppYuYYvyH3ypjnvg5C/FTDGZvNqlo9nD1RbfaDRjBiU4Atm+Y0QN21n8s7a1zuNT1zxxRcODlW83xvD"
    "pgB8/O6le66bM7a52f1NIm5eSoudyrhKOWhFoBnJeBZfOpZlWImogXzROeg4+MSCj2xfy9fdn5n+gTDsCsB7kSvNVaVGhif/"
    "c/Z7TEN8xZW4iAcblCkCdikelevTaAabcsFPxgxwpZ6UuK6jYP74ok9v49/VvT7ULn9PjpqA9XzBVASGIb4iS4ogm3dV/7OU"
    "oqbBIo0mgEgpJdd6GiFLCO7uo+AD4sd21Lju7FXb2o+G1S/nqCkAH7o8K1cq11/l8nyPwHFxdsgSzbk8T0RlVk8WeS4hTz8s"
    "XfRRv3aNppzDW7GEtAUb3wyh3PxcgaVCecAQ+GkxZ6rV3fw9ZviXLdvgDLfVD5QC6EsRvL7uxHF79uDzBsQXDFOMa0mayOZc"
    "5Ite44UEFQL438PJw4GUFTWaWvEFXVUBJFwppMsbkc1uDGN5cI7jShSKssswsDmblT+UhrN50Ud3dQVF8H0CZ0V7egTrfjIv"
    "mWi1lzTHrYWd3c6iaEScXSjK5jHNFrUq0lkVKqjgibsIqBhq/SA1mnpRFsc0LEoO77to2EAkzHsP6E47KVciZxq43pFu97Rx"
    "8t+PuXjXfv851l291Fp2zdG1+D0JnALw8acLl197ZBPEgbtmNu86iEWtifDizpQdghSfNQwZoQ42TTS3NllK+2o0g41/Zt+h"
    "lJ3i/E8sbBjZgrvZMozNjiNt05K/6A5ZueWrtqXKLez/Y5i7Cm4Qm9QDqwDKFQF3nk3vWGD0NgVFD6E1EbLyVtoFrEWtCWPx"
    "obQaPhqUXQcajY9lGAw/C4bpXp/LivyckxwxbpHn1pfD2L5pR0rt6D+a8f1IRNAzYJjAZgm+0SPxRWoaC/9e5L3pV7cahcB7"
    "ANUof8N9T6Ha72g0A6H89B1t4TUajUaj0Wg0Go1Go9FoNBpNoPn/vbGIt+MfiQsAAAAASUVORK5CYII="
)
LOGO_PNG = (
    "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"
)


def load_state():
    try:
        with open(os.path.join(data_dir(), STATE_FILE), encoding="utf-8") as f:
            return dict(json.load(f))
    except Exception:  # noqa
        return {}


def save_state(st):
    try:
        with open(os.path.join(data_dir(), STATE_FILE), "w", encoding="utf-8") as f:
            json.dump(st, f)
    except Exception:  # noqa
        pass


def ensure_icon():
    """Ecrit icone.ico a cote du traducteur (s'il manque ou a change)."""
    try:
        data = base64.b64decode("".join(ICON_ICO))
        if read(ICON) != data:
            with open(ICON + ".new", "wb") as f:
                f.write(data)
            os.replace(ICON + ".new", ICON)
        return True
    except Exception as e:  # noqa
        log("icone impossible : %r" % (e,))
        return False


_PS_LNK = r"""
$ErrorActionPreference = 'Stop'
$sh = New-Object -ComObject WScript.Shell
$dirs = @($env:WT_HERE)
if ($env:WT_DESK -eq '1') { $dirs += [Environment]::GetFolderPath('Desktop') }
foreach ($d in $dirs) {
  $l = $sh.CreateShortcut((Join-Path $d $env:WT_NAME))
  $l.TargetPath = $env:WT_BAT
  $l.WorkingDirectory = $env:WT_HERE
  $l.IconLocation = $env:WT_ICO + ',0'
  $l.Description = 'WoW Traducteur'
  $l.Save()
}
"""


def ensure_shortcuts():
    """Windows : raccourci "WoW Traducteur" avec l'icone (un .bat ne peut pas en avoir), dans le dossier
    du traducteur, et une seule fois sur le Bureau (s'il est supprime, on ne le remet pas ; refait si
    le dossier du traducteur a ete deplace). Jamais bloquant."""
    if os.name != "nt" or not ensure_icon():
        return
    try:
        st = load_state()
        moved = st.get("dir") != HERE
        desk = (not st.get("bureau")) or (moved and bool(st.get("dir")))
        if not moved and not desk and os.path.exists(os.path.join(HERE, LNK)) is True:
            return
        env = dict(os.environ, WT_HERE=HERE, WT_NAME=LNK, WT_ICO=ICON,
                   WT_BAT=os.path.join(HERE, BAT), WT_DESK="1" if desk else "0")
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                            "-Command", _PS_LNK], env=env, timeout=30, capture_output=True,
                           stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-300:].decode("utf-8", "replace"))
        st["dir"], st["bureau"] = HERE, True
        save_state(st)
        log("raccourci WoW Traducteur cree" + (" (dossier + Bureau)" if desk else " (dossier)"))
    except Exception as e:  # noqa
        log("raccourci impossible : %r" % (e,))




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
        log("ce fichier (version %s) note comme casse : il ne sera plus installe (sa correction le sera)"
            % (version_of(code) or "?"))
    except Exception:  # noqa
        pass


WOW_CODE = "WoWF"      # code Battle.net de WoW Forever (--exec="launch WoWF") ; "wow_code" dans les reglages pour changer


def wow_open():
    """True si la fenetre de WoW existe deja (meme reduite)."""
    try:
        import ctypes
        u = ctypes.windll.user32
        return bool(u.FindWindowW("GxWindowClass", None) or u.FindWindowW(None, "World of Warcraft"))
    except Exception:  # noqa
        return False


def battlenet_exe():
    """Chemin de Battle.net.exe : dossiers habituels, sinon le registre de Windows."""
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), r"C:\Program Files (x86)"):
        if base and os.path.exists(os.path.join(base, "Battle.net", "Battle.net.exe")):
            return os.path.join(base, "Battle.net", "Battle.net.exe")
    try:
        import winreg
        for root, key in ((winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Battle.net"),
                          (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Battle.net"),
                          (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Battle.net")):
            try:
                with winreg.OpenKey(root, key) as k:
                    loc = winreg.QueryValueEx(k, "InstallLocation")[0]
                exe = os.path.join(loc, "Battle.net.exe")
                if os.path.exists(exe):
                    return exe
            except OSError:
                pass
    except Exception:  # noqa
        pass
    return None


def launch_wow():
    """Option "Lancer WoW Forever en meme temps" (Reglages du traducteur) : demande a Battle.net d'ouvrir
    WoW Forever. On ne touche pas au jeu. Jamais bloquant ; rien si WoW est deja ouvert."""
    if os.name != "nt" or not CFG.get("launch_wow"):
        return
    try:
        if wow_open():
            return
        exe = battlenet_exe()
        if not exe:
            log("WoW Forever non lance : Battle.net introuvable")
            return
        code = str(CFG.get("wow_code") or WOW_CODE)
        subprocess.Popen([exe, "--exec=launch %s" % code], cwd=os.path.dirname(exe))
        log("WoW Forever demande a Battle.net (%s)" % code)
    except Exception as e:  # noqa
        log("WoW Forever non lance : %r" % (e,))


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


TEST_DIR = os.path.join(HERE, "test_maj")


def test_get(url):
    """MODE TEST : un dossier "test_maj" a cote du lanceur remplace GitHub (version.txt + le zip de la
    release). Pour essayer une mise a jour (cassee ou non) avant de la publier. Sans ce dossier : rien."""
    if not os.path.isdir(TEST_DIR):
        return None
    if url == VERSION_URL:
        name = "version.txt"
    elif "/releases/download/" in url:
        name = url.rsplit("/", 1)[-1]
        if not os.path.exists(os.path.join(TEST_DIR, name)):
            name = "WoW-Traducteur.zip"
    else:
        return None
    data = read(os.path.join(TEST_DIR, name))
    if data:
        log("MODE TEST : %s lu dans le dossier test_maj (pas GitHub)" % name)
        return data
    return None


def http_get(url, timeout=20, progress=None):
    data = test_get(url)
    if data is not None:
        if progress:
            progress(1.0)
        return data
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
    """Python sans fenetre noire : pythonw.exe du meme dossier, quel que soit le nom de l'exe
    (python.exe, python3.exe, python3.12.exe...)."""
    exe = sys.executable
    if os.name == "nt" and not os.path.basename(exe).lower().startswith("pythonw"):
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(w):
            exe = w
    return exe


NO_WINDOW = 0x08000000 if os.name == "nt" else 0      # CREATE_NO_WINDOW : jamais de console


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
        try:
            if os.name == "nt" and ensure_icon():
                r.iconbitmap(default=ICON)
        except Exception:  # noqa
            pass
        W, H = 380, 118
        r.geometry("%dx%d+%d+%d" % (W, H, (r.winfo_screenwidth() - W) // 2, (r.winfo_screenheight() - H) // 2))
        box = tk.Frame(r, bg=bg)
        box.pack(fill="both", expand=True, padx=2, pady=2)
        top = tk.Frame(box, bg=bg)
        top.pack(fill="x", padx=(14, 16), pady=(12, 0))
        try:                                                  # image du lanceur (icone)
            self.logo = tk.PhotoImage(data="".join(LOGO_PNG), format="png")
            tk.Label(top, image=self.logo, bg=bg, bd=0).pack(side="left", padx=(0, 12))
        except Exception:  # noqa
            self.logo = None
        col = tk.Frame(top, bg=bg)
        col.pack(side="left", fill="x", expand=True)
        self.title = tk.Label(col, text="WoW Traducteur", bg=bg, fg=fg, font=("Segoe UI", 12, "bold"), anchor="w")
        self.title.pack(fill="x", pady=(0, 2))
        self.status = tk.Label(col, text=T("Recherche de mise à jour…", "Checking for updates…"),
                               bg=bg, fg=muted, font=("Segoe UI", 10), anchor="w", justify="left", wraplength=290)
        self.status.pack(fill="x")
        self.bar = tk.Canvas(box, height=5, bg=_mix(bg, fg), highlightthickness=0, bd=0)
        self.bar.pack(fill="x", padx=16, pady=(10, 0))
        self.fill = self.bar.create_rectangle(0, 0, 0, 5, fill=acc, width=0)
        self.pos, self.frac, self.busy, self.fading = 0.0, None, True, False
        self.box = box
        self.btns = tk.Frame(box, bg=bg)
        self.msgs = []
        self.lock = threading.Lock()
        r.after(30, self.animate)
        r.after(50, self.poll)
        threading.Thread(target=self.run, daemon=True).start()
        threading.Thread(target=ensure_shortcuts, daemon=True).start()
        threading.Thread(target=launch_wow, daemon=True).start()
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
        e = tk.Entry(self.box, bg=_mix(c["bg"], c["fg"]), fg=c["fg"], relief="flat", readonlybackground=_mix(c["bg"], c["fg"]))
        e.insert(0, "https://" + DOWNLOAD_URL)
        e.config(state="readonly")
        e.pack(fill="x", padx=16, pady=(10, 0), ipady=3)
        b = tk.Button(self.box, text=T("Copier le lien et fermer", "Copy the link and close"), bg=c["acc"],
                      fg=c["bg"], relief="flat", bd=0, padx=12, pady=4, cursor="hand2",
                      command=lambda: (self.root.clipboard_clear(), self.root.clipboard_append("https://" + DOWNLOAD_URL),
                                       self.root.update(), self.root.destroy()))
        b.pack(pady=(10, 14))
        r = self.root                                   # la fenetre s'agrandit pour tout montrer
        r.update_idletasks()
        W, H = 380, self.box.winfo_reqheight() + 4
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
        if os.path.isdir(TEST_DIR):                         # bien visible : ce n'est pas GitHub
            self.say("title", T("WoW Traducteur (mode test)", "WoW Traducteur (test mode)"))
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
            t0 = time.time()
            got = download(ver, lambda f: self.say("frac", f))
            time.sleep(max(0.0, STEP - (time.time() - t0)))
            self.say("frac", None)
            if sig(got["translator.py"]) in bad_list():          # deja essayee : elle plantait
                log("mise a jour %s ignoree : cette version plantait, en attente de sa correction" % ver)
                self.say("title", "WoW Traducteur")
                self.say("status", T("La version %s a un problème : on garde ta version en attendant sa correction.",
                                     "Version %s has a problem: keeping your version until it's fixed.") % ver)
                time.sleep(READ)
                return False
            self.say("status", T("Vérification…", "Checking…"))
            time.sleep(STEP)
            try:
                check_code(got["translator.py"], ver)
            except Exception:  # noqa
                if version_of(got["translator.py"]) == ver:      # bon fichier mais il ne se charge pas
                    mark_bad(got["translator.py"])
                raise
            self.say("status", T("Installation…", "Installing…"))
            install(got["translator.py"], got.get(BAT))
            time.sleep(STEP)
            log("mise a jour vers %s faite" % ver)
            return True
        except Exception as e:  # noqa
            self.say("frac", None)
            log("mise a jour %s impossible : %r" % (ver, e))
            self.say("status", T("Mise à jour impossible pour l'instant, on garde ta version.",
                                 "Update not possible right now, keeping your version."))
            time.sleep(READ)
            return False

    def start(self, updated_from):
        env = dict(os.environ)
        env.pop("WOWTRAD_UPDATED", None)
        if updated_from:
            env["WOWTRAD_UPDATED"] = updated_from      # le traducteur affiche "mise a jour terminee"
        err = open(os.path.join(data_dir(), "lanceur_demarrage.txt"), "wb")
        return subprocess.Popen([pythonw(), TR], cwd=HERE, env=env, stderr=err, creationflags=NO_WINDOW), err

    def started_ok(self, p, keep=False):
        """Le traducteur tourne encore apres START_WATCH s, ou s'est ferme normalement (code 0 :
        deja ouvert, ou ferme par le joueur). keep : la fenetre reste (verification apres reparation)."""
        t0, hidden = time.time(), keep
        while time.time() - t0 < START_WATCH:
            rc = p.poll()
            if rc is not None:
                return rc == 0
            if keep:                                               # verification : la barre avance
                self.say("frac", min(1.0, (time.time() - t0) / START_WATCH))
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
        if allow_repair and self.repair(latest, version_of(crashed) if updated_from else None):
            self.say("title", T("Réparation terminée", "Repair done"))
            self.say("status", T("On vérifie que le traducteur démarre bien…", "Checking that the translator starts…"))
            p, err = self.start(updated_from)
            ok = self.started_ok(p, keep=True)
            self.say("frac", None)
            err.close()
            if ok:
                if crashed and read(TR) != crashed:    # une autre version marche : celle-ci etait cassee
                    mark_bad(crashed)
                self.say("show")
                self.say("title", T("Réparé \u2714", "Repaired \u2714"))
                self.say("status", T("WoW Traducteur %s démarre normalement.", "WoW Traducteur %s starts normally.")
                         % (version_of(read(TR)) or ""))
                time.sleep(READ)
                self.say("close")
                return
        self.say("show")
        self.say("title", T("WoW Traducteur ne démarre pas", "WoW Traducteur doesn't start"))
        self.say("fail", T("La réparation automatique n'a pas marché. Retélécharge le traducteur avec ce lien, "
                           "puis remplace ton dossier Traducteur (tes réglages sont gardés).",
                           "Automatic repair didn't work. Download the translator again with this link, "
                           "then replace your Traducteur folder (your settings are kept)."))

    def repair(self, latest, broken_update=None):
        """1) derniere version de GitHub (meme numero que la tienne) ; 2) sinon translator.py.old.
        broken_update : numero de la mise a jour qui vient d'etre installee et qui plante."""
        if broken_update:
            self.say("title", T("Mise à jour %s cassée", "Update %s is broken") % broken_update)
            self.say("status", T("Elle ne démarre pas : retour à une version qui marche…",
                                 "It doesn't start: going back to a working version…"))
            time.sleep(READ)
        else:
            self.say("title", T("Réparation automatique", "Automatic repair"))
            self.say("status", T("Le traducteur n'a pas démarré. Téléchargement de la dernière version…",
                                 "The translator didn't start. Downloading the latest version…"))
            time.sleep(READ)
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
            time.sleep(STEP)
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
