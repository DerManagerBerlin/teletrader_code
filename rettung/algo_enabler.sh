#!/usr/bin/env bash
# TeleTrader AutoTrading Enabler.
#   Zweig 1 (alt, Patch 64): Ctrl+E an das MT5-Fenster. Erreicht Wine in
#     dieser Umgebung nicht, bleibt aber drin, weil es nicht schadet.
#   Zweig 2 (Patch 77): TERMINAL_RESTART_REQUEST -> [Experts] Enabled=1
#     setzen und teletrader.service neu starten. Das ist der Weg, der
#     nachweislich wirkt. Noetig nach jedem Kontowechsel, weil MT5
#     AutoTrading dabei selbst abschaltet.
set -u
export DISPLAY="${MT5_DISPLAY:-:99}"
[ -f "$HOME/.Xauthority" ] && export XAUTHORITY="$HOME/.Xauthority"
MATCH="${MT5_WINDOW_MATCH:-PUPrime}"
TT="$HOME/teletrader"
FLAG="$TT/ENABLE_ALGO_REQUEST"
REQ="$TT/TERMINAL_RESTART_REQUEST"
STAMP="$TT/.letzter_neustart"
WLOG="$TT/algo_set.log"
logger -t algo_enabler "Watcher gestartet (DISPLAY=$DISPLAY MATCH=$MATCH, Patch 77)"
while true; do
  # --- Zweig 2: Neustart auf Zuruf ---------------------------------------
  if [ -f "$REQ" ]; then
    rm -f "$REQ"                       # zuerst weg, sonst Endlosschleife
    JETZT=$(date +%s)
    LETZT=$(cat "$STAMP" 2>/dev/null || echo 0)
    case "$LETZT" in ''|*[!0-9]*) LETZT=0 ;; esac
    if [ $((JETZT - LETZT)) -lt 120 ]; then
      logger -t algo_enabler "Neustart abgelehnt, letzter ist $((JETZT - LETZT))s her"
    else
      echo "$JETZT" > "$STAMP"
      {
        echo "=== $(date -u '+%Y-%m-%d %H:%M:%S') Neustart angefordert ==="
        python3 "$TT/algo_set.py" 2>&1
      } >> "$WLOG"
      logger -t algo_enabler "Konfiguration gesetzt, starte teletrader.service neu"
      if sudo -n systemctl restart teletrader.service >> "$WLOG" 2>&1; then
        logger -t algo_enabler "Neustart ok"
      else
        logger -t algo_enabler "Neustart FEHLGESCHLAGEN (sudo?)"
        echo "systemctl restart fehlgeschlagen" >> "$WLOG"
      fi
    fi
  fi
  # --- Zweig 1: alter Tastenweg ------------------------------------------
  if [ -f "$FLAG" ]; then
    for D in $(xdotool search --name "^Login$" 2>/dev/null); do
      xdotool windowclose "$D" 2>/dev/null
    done
    WID=$(xdotool search --name "$MATCH" 2>/dev/null | head -1)
    if [ -n "${WID:-}" ]; then
      if xdotool windowactivate --sync "$WID" 2>/dev/null \
         && xdotool windowfocus --sync "$WID" 2>/dev/null; then
        xdotool key --clearmodifiers ctrl+e
      else
        xdotool key --window "$WID" --clearmodifiers ctrl+e 2>/dev/null
      fi
    fi
    rm -f "$FLAG"
  fi
  sleep 1
done
