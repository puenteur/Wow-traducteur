"""Recopie lanceur.py (zlib + base64) dans translator.py (LANCEUR_CODE / LANCEUR_VER).
A lancer depuis la racine du depot apres chaque modification de lanceur.py."""
import base64, re, zlib
code = open("lanceur.py", "rb").read()
ver = int(re.search(rb"^LANCEUR_VER = (\d+)", code, re.M).group(1))
b64 = base64.b64encode(zlib.compress(code, 9)).decode()
lines = "\n".join('    "%s"' % b64[i:i + 100] for i in range(0, len(b64), 100))
s = open("translator.py", encoding="utf-8").read()
s, n1 = re.subn(r"^LANCEUR_VER = \d+$", "LANCEUR_VER = %d" % ver, s, flags=re.M)
s, n2 = re.subn(r"^LANCEUR_CODE = \(\n(?:    \"[^\"]*\"\n)+\)", lambda m: "LANCEUR_CODE = (\n%s\n)" % lines, s, flags=re.M)
assert n1 == 1 and n2 == 1, (n1, n2)
open("translator.py", "w", encoding="utf-8").write(s)
print("lanceur v%d recopie dans translator.py" % ver)
