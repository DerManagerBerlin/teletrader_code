#!/usr/bin/env python3
# patch_152_rettung.py
# NO_RESTART - sichert nur, aendert nichts am Bot.
#
# Das Google-Rechnungskonto war geschlossen, damit stand das Projekt samt VM
# vor der Loeschung. Konto ist wieder offen, die VM laeuft. Dieser Patch
# bringt alles Rettbare in Sicherheit.
#
# WICHTIG: ttpub geht in ein OEFFENTLICHES Repo. Deshalb kommen hier
# ausschliesslich Dateien hinein, die keine Zugangsdaten enthalten. Die
# .env und die Telethon-Sitzung werden NICHT kopiert, nur ihre Pfade und
# Groessen gemeldet, damit Alex sie per Browser-SSH herunterladen kann.
import io, os, re, glob, shutil, subprocess, hashlib

HOME = os.path.expanduser("~")
TT = os.path.join(HOME, "teletrader")
PUB = os.path.join(HOME, "ttpub")
ZIEL = os.path.join(PUB, "rettung")
_z = []


def sag(t):
    t = str(t)
    print("PATCH152 " + t)
    _z.append(t)


GEHEIM = re.compile(r"(\.env|\.session|\.session-journal|credential|token|"
                    r"secret|passwor|\.pem|\.key|id_ed25519$|id_rsa)", re.I)

os.makedirs(ZIEL, exist_ok=True)

# ---------------------------------------------------- 1. Unbedenkliches kopieren
KOPIEREN = ["watchdog.sh", "applied_patches.txt", "demo_setup.sh",
            "ultima_install.sh", "ultima_erststart.sh", "algo_enabler.sh",
            "algo_set.py", "runners.json", "bremse.json", "mfe.csv",
            "deals.csv", "live_setup.sh", "vnc_login.sh"]
_ok = []
for _n in KOPIEREN:
    _q = os.path.join(TT, _n)
    if not os.path.exists(_q) or GEHEIM.search(_n):
        continue
    try:
        shutil.copy2(_q, os.path.join(ZIEL, _n))
        _ok.append(_n + "(" + str(os.path.getsize(_q)) + ")")
    except Exception as e:
        sag("Kopierfehler " + _n + ": " + str(e))
sag("kopiert: " + (" ".join(_ok) if _ok else "nichts"))

# bot.log ist gross, deshalb gepackt und nur die letzten 40 MB
_bl = os.path.join(TT, "bot.log")
if os.path.exists(_bl):
    try:
        _gr = os.path.getsize(_bl)
        subprocess.run("tail -c 40000000 '" + _bl + "' | gzip -9 > '" +
                       os.path.join(ZIEL, "bot_log_tail.gz") + "'",
                       shell=True, timeout=300)
        sag("bot.log " + str(round(_gr / 1048576, 1)) + " MB -> bot_log_tail.gz " +
            str(round(os.path.getsize(os.path.join(ZIEL, "bot_log_tail.gz"))
                      / 1048576, 1)) + " MB")
    except Exception as e:
        sag("bot.log: " + str(e))

for _n in ("channel_msgs.log", "watchdog.log", "learner.log"):
    _q = os.path.join(TT, _n)
    if not os.path.exists(_q):
        continue
    try:
        subprocess.run("gzip -9 -c '" + _q + "' > '" +
                       os.path.join(ZIEL, _n + ".gz") + "'",
                       shell=True, timeout=300)
        sag(_n + " -> " + _n + ".gz " +
            str(round(os.path.getsize(os.path.join(ZIEL, _n + ".gz")) / 1048576, 2)) + " MB")
    except Exception as e:
        sag(_n + ": " + str(e))

# ------------------------------------------- 2. Inventar, damit nichts untergeht
_inv = []
for _w, _ds, _fs in os.walk(TT):
    if ".git" in _w or "__pycache__" in _w:
        continue
    for _f in _fs:
        _p = os.path.join(_w, _f)
        try:
            _s = os.path.getsize(_p)
        except Exception:
            continue
        _inv.append((_p.replace(HOME, "~"), _s, bool(GEHEIM.search(_f))))
_inv.sort(key=lambda x: -x[1])
try:
    with io.open(os.path.join(ZIEL, "inventar.txt"), "w", encoding="utf-8") as f:
        f.write("pfad;bytes;geheim\n")
        for _p, _s, _g in _inv:
            f.write(_p + ";" + str(_s) + ";" + ("ja" if _g else "nein") + "\n")
    sag("Inventar: " + str(len(_inv)) + " Dateien erfasst")
except Exception as e:
    sag("Inventar: " + str(e))

# ----------------------------------- 3. Geheime Dateien nur benennen, nie kopieren
sag("--- diese per Browser-SSH herunterladen, NICHT ueber das Repo ---")
_kand = []
for _p, _s, _g in _inv:
    if _g:
        _kand.append((_p, _s))
for _p in glob.glob(os.path.join(TT, "*.session")) + \
        glob.glob(os.path.join(HOME, "*.session")):
    _e = (_p.replace(HOME, "~"), os.path.getsize(_p))
    if _e not in _kand:
        _kand.append(_e)
for _p, _s in _kand[:12]:
    sag("  " + _p + "  " + str(_s) + " Bytes")
if not _kand:
    sag("  keine gefunden - bitte melden, dann suche ich gezielt")

# ------------------------------------------------------------- 4. Systemzustand
def lauf(c, t=30):
    try:
        r = subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t)
        return ((r.stdout or "") + (r.stderr or "")).strip()
    except Exception as e:
        return str(e)


sag("Dienst: " + lauf("systemctl is-active teletrader.service"))
sag("Platte: " + lauf("df -h / | tail -1 | tr -s ' '"))
sag("Crontab: " + str(len([x for x in lauf("crontab -l").splitlines() if x.strip()])) + " Zeilen")
sag("rettung/ gesamt: " + lauf("du -sh '" + ZIEL + "' | cut -f1"))
sag("fertig")
try:
    with io.open(os.path.join(PUB, "status.txt"), "a", encoding="utf-8") as f:
        for x in _z:
            f.write("RETTUNG152 " + x + "\n")
except Exception:
    pass
