#!/usr/bin/env python3
# NO_RESTART
# PATCH154 - reiner Befund vor der Neuaufsetzung auf das neue Demokonto.
# Liest nur, aendert nichts. Gibt ausschliesslich unkritische Schluessel aus;
# Logins werden maskiert, Passwoerter/Tokens/Hashes niemals beruehrt.
import os, json, re, subprocess, time

HOME = os.path.expanduser("~")
TT   = os.path.join(HOME, "teletrader")
PUB  = os.path.join(HOME, "ttpub")
ENVF = os.path.join(TT, ".env")
OUT  = []


def sag(zeile):
    OUT.append("BEFUND154 " + zeile)


# ---- .env einlesen, nur erlaubte Schluessel ------------------------------
ERLAUBT = [
    "DEMO_MODE", "DEMO_MT5_SERVER", "DEMO_GOLD_SYMBOL", "DEMO_FX_SUFFIX",
    "LIVE_MT5_SERVER", "LIVE_GOLD_SYMBOL", "LIVE_FX_SUFFIX",
    "MT5_TERMINAL_PATH", "MT5_TERMINAL_PATH_DEMO",
    "TG_CHANNEL_1", "TG_CHANNEL_2", "TG_CHANNEL_3", "TG_CHANNEL_4", "TG_CHANNEL_5",
    "REGEX_ONLY_CHANNELS", "NO_RUNNER_CHANNELS", "URGENT_NOW_CHANNELS",
    "HOLD_LOWEST_SKIP_CHANNELS", "LLM_AKTIV",
    "LOT_PER_100", "PARTIAL_GEWICHTE", "RUNNER_ONLY", "RUNNER_FREI",
    "RUNNER_LEINE_AB_PIPS", "NUR_SYMBOLE", "MAX_SPREAD_PIPS",
    "TAGESSTOP_PCT", "WOCHENSTOP_PCT", "EQUITY_GUARD_PCT", "LOSE_STREAK_LIMIT",
    "TRAILING_STOP_ENABLED", "TRAILING_STOP_PIPS", "TRAILING_STOP_MIN_PROFIT_PIPS",
]
PRAEFIX = ("MAX_LAYERS", "MAX_RISK_PCT", "MAX_POS_PER_SYMBOL", "SCALP_SL_MAX_PCT")
MASKIEREN = ("LOGIN",)

werte = {}
try:
    with open(ENVF, "r", encoding="utf-8", errors="replace") as f:
        for roh in f:
            roh = roh.strip()
            if not roh or roh.startswith("#") or "=" not in roh:
                continue
            k, v = roh.split("=", 1)
            k = k.replace("export ", "").strip()
            werte[k] = v.strip()
except Exception as e:
    sag("FEHLER .env: %s" % e)

sag("--- Kanaele ---")
for i in range(1, 6):
    k = "TG_CHANNEL_%d" % i
    sag("%s = %s" % (k, werte.get(k, "(nicht gesetzt)") or "(leer)"))

sag("--- Konto ---")
for k in ("DEMO_MODE", "DEMO_MT5_SERVER", "DEMO_GOLD_SYMBOL", "DEMO_FX_SUFFIX",
          "LIVE_MT5_SERVER", "LIVE_GOLD_SYMBOL", "MT5_TERMINAL_PATH",
          "MT5_TERMINAL_PATH_DEMO"):
    sag("%s = %s" % (k, werte.get(k, "(nicht gesetzt)")))
for k in ("DEMO_MT5_LOGIN", "LIVE_MT5_LOGIN"):
    v = werte.get(k, "")
    sag("%s = %s" % (k, ("***" + v[-3:]) if v else "(nicht gesetzt)"))

sag("--- Strategie ---")
rest = [k for k in werte if k.startswith(PRAEFIX)]
for k in sorted(set(ERLAUBT[8:] + rest)):
    if k.startswith("TG_CHANNEL"):
        continue
    if k in werte:
        sag("%s = %s" % (k, werte[k]))

fehlt = [k for k in ERLAUBT if k not in werte and not k.startswith("TG_CHANNEL")]
if fehlt:
    sag("nicht gesetzt (Standard greift): " + " ".join(fehlt))

# ---- Laufzeit ------------------------------------------------------------
sag("--- Laufzeit ---")
try:
    r = subprocess.run(["systemctl", "is-active", "teletrader.service"],
                       capture_output=True, text=True, timeout=20)
    sag("Dienst: %s" % r.stdout.strip())
except Exception as e:
    sag("Dienst: unbekannt (%s)" % e)

for name, pfad in (("bremse.json", os.path.join(TT, "bremse.json")),
                   ("runners.json", os.path.join(TT, "runners.json"))):
    try:
        with open(pfad, "r", encoding="utf-8") as f:
            inhalt = f.read().strip()
        sag("%s = %s" % (name, inhalt[:300]))
    except Exception:
        sag("%s = (nicht vorhanden)" % name)

for flag in ("TRADING_PAUSED", "NO_AUTOPATCH"):
    sag("%s: %s" % (flag, "JA" if os.path.exists(os.path.join(TT, flag)) else "nein"))

# ---- letzter Kontocheck aus dem Log -------------------------------------
sag("--- letzter LIVECHECK ---")
try:
    log = os.path.join(TT, "bot.log")
    tail = subprocess.run(["tail", "-n", "4000", log], capture_output=True,
                          text=True, timeout=60).stdout
    treffer = [z for z in tail.splitlines() if "LIVECHECK" in z]
    if treffer:
        z = treffer[-1]
        z = re.sub(r"(Konto=)(\d+)", lambda m: m.group(1) + "***" + m.group(2)[-3:], z)
        sag(z.strip()[:300])
    else:
        sag("keine LIVECHECK-Zeile in den letzten 4000 Zeilen")
except Exception as e:
    sag("Log: %s" % e)

# ---- Kanalaktivitaet der letzten Tage ------------------------------------
sag("--- Kanalaktivitaet (channel_msgs.log) ---")
try:
    cm = os.path.join(TT, "channel_msgs.log")
    tail = subprocess.run(["tail", "-n", "3000", cm], capture_output=True,
                          text=True, timeout=60).stdout
    zaehler = {}
    for z in tail.splitlines():
        m = re.search(r"\[([^\]]{2,40})\]", z)
        if m:
            zaehler[m.group(1)] = zaehler.get(m.group(1), 0) + 1
    if zaehler:
        for k, v in sorted(zaehler.items(), key=lambda x: -x[1])[:12]:
            sag("  %-30s %d" % (k, v))
    else:
        sag("  keine Kanalnamen erkannt")
    letzte = tail.strip().splitlines()[-1:] if tail.strip() else []
    for z in letzte:
        sag("  letzte Zeile: " + z.strip()[:200])
except Exception as e:
    sag("channel_msgs: %s" % e)

# ---- schreiben -----------------------------------------------------------
stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
sag("fertig")
try:
    with open(os.path.join(PUB, "status.txt"), "a", encoding="utf-8") as f:
        f.write("\n".join(OUT) + "\n")
except Exception:
    pass
print("\n".join(OUT))
print("PATCH154 Befund geschrieben %s UTC" % stamp)
