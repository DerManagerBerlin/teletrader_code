#!/usr/bin/env python3
# patch_153_paket.py
# NO_RESTART - packt nur.
#
# Die Dateien mit Zugangsdaten duerfen nicht ins Repo. Damit Alex sie nicht
# einzeln aus der Browser-SSH ziehen muss, kommen sie in EIN Archiv.
#
# Das Archiv liegt bewusst direkt im Home, NICHT in ttpub. sync.sh macht
# "git add -A" ausschliesslich in ttpub, ausserhalb davon erreicht nichts
# das oeffentliche Repo. Rechte 0600.
import io, os, glob, subprocess, hashlib

HOME = os.path.expanduser("~")
TT = os.path.join(HOME, "teletrader")
PUB = os.path.join(HOME, "ttpub")
ARCHIV = os.path.join(HOME, "rettung_geheim.tar.gz")
_z = []


def sag(t):
    t = str(t)
    print("PATCH153 " + t)
    _z.append(t)


# Sicherung gegen den schlimmsten Fehler: niemals in ttpub schreiben
if os.path.realpath(ARCHIV).startswith(os.path.realpath(PUB) + os.sep):
    sag("ABBRUCH: Ziel laege im oeffentlichen Verzeichnis")
    raise SystemExit(1)

DRIN = [os.path.join(TT, ".env")]
DRIN += sorted(glob.glob(os.path.join(TT, "*.session")))
DRIN = [p for p in DRIN if os.path.exists(p)]
if not DRIN:
    sag("ABBRUCH: nichts zu packen gefunden")
    raise SystemExit(1)

try:
    os.remove(ARCHIV)
except Exception:
    pass

_args = ["tar", "-czf", ARCHIV, "-C", TT] + [os.path.basename(p) for p in DRIN]
_r = subprocess.run(_args, capture_output=True, text=True, timeout=180)
if _r.returncode != 0 or not os.path.exists(ARCHIV):
    sag("FEHLER beim Packen: " + ((_r.stderr or "")[:160]))
    raise SystemExit(1)
os.chmod(ARCHIV, 0o600)

_h = hashlib.sha256(open(ARCHIV, "rb").read()).hexdigest()[:16]
sag("Archiv: " + ARCHIV)
sag("Groesse: " + str(os.path.getsize(ARCHIV)) + " Bytes, Rechte 0600")
sag("Pruefsumme (sha256, erste 16): " + _h)
sag("Inhalt: " + " ".join(os.path.basename(p) for p in DRIN))

# Gegenprobe: liegt wirklich nichts Geheimes in ttpub
_leck = []
for _w, _d, _f in os.walk(PUB):
    if ".git" in _w:
        continue
    for _n in _f:
        if _n.startswith(".env") or _n.endswith((".session", ".tar.gz")):
            _leck.append(os.path.join(_w, _n).replace(HOME, "~"))
sag("Gegenprobe ttpub: " + (" ".join(_leck) if _leck else "sauber, nichts Geheimes drin"))
sag("fertig")
try:
    with io.open(os.path.join(PUB, "status.txt"), "a", encoding="utf-8") as f:
        for x in _z:
            f.write("PAKET153 " + x + "\n")
except Exception:
    pass
