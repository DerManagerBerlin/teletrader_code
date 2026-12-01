#!/bin/bash
# ================================================================
# TeleTrader Watchdog + Self-Healer
# Bei Absturz: Fehler analysieren → Claude fixt → Neustart
# ================================================================

BOTDIR="$HOME/teletrader"
BOTLOG="$BOTDIR/bot.log"
WATCHLOG="$BOTDIR/watchdog.log"
PYTHON="$HOME/.wine/drive_c/Program Files/Python311/python.exe"
MT5="/home/alexander_lacher/.wine/drive_c/Program Files/Ultima Markets MT5 Terminal/terminal64.exe"
BOT_START="WINEDEBUG=-all DISPLAY=:99 PYTHONIOENCODING=utf-8 PYTHONUTF8=1 TELETRADER_LOG=/home/alexander_lacher/teletrader/bot.log TELETRADER_DIR=/home/alexander_lacher/teletrader wine \"$PYTHON\" -X utf8 teletrader_v2.py"

MAX_HEALS=10   # Max Auto-Fixes pro Stunde bevor aufgegeben wird
SELF_HEAL_ENABLED="${SELF_HEAL_ENABLED:-false}"   # Auto-Code-Editing: default AUS (vorhersehbar)
heal_count=0
last_heal_hour=$(date +%H)

wlog() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') [WATCHDOG] $1" | tee -a "$WATCHLOG"
}

# Nur eine Watchdog-Instanz erlauben
LOCKFILE="/tmp/teletrader_watchdog.lock"
if [ -f "$LOCKFILE" ]; then
    OLD_PID=$(cat "$LOCKFILE")
    if kill -0 "$OLD_PID" 2>/dev/null; then
        echo "Watchdog läuft bereits (PID $OLD_PID) - beende"
        exit 1
    fi
fi
echo $$ > "$LOCKFILE"
trap "rm -f $LOCKFILE" EXIT

wlog "Watchdog gestartet (PID $$)"
LAST_AUDIT=0

while true; do
    # Stunde zurücksetzen
    current_hour=$(date +%H)
    if [ "$current_hour" != "$last_heal_hour" ]; then
        heal_count=0
        last_heal_hour=$current_hour
    fi

    # Status-Server prüfen und ggf. neu starten
    if ! pgrep -f "status_server.py" > /dev/null; then
        wlog "Status-Server nicht aktiv - starte neu..."
        nohup python3 /home/alexander_lacher/teletrader/status_server.py >> /home/alexander_lacher/teletrader/status.log 2>&1 &
    fi

    # Bot läuft → alles gut, aber periodisch Logik prüfen
    if pgrep -f "teletrader_v2" > /dev/null; then
        NOW=$(date +%s)
        if [ $((NOW - LAST_AUDIT)) -gt 1800 ]; then
            LAST_AUDIT=$NOW
            if [ "$SELF_HEAL_ENABLED" = "true" ]; then
                python3 /home/alexander_lacher/teletrader/self_healer.py logic >> "$WATCHLOG" 2>&1
            fi
            # Self-Learner: neue Beispiele aus Fehlern lernen
            python3 /home/alexander_lacher/teletrader/self_learner.py >> "$WATCHLOG" 2>&1
        fi

        # Self-Learner: alle 2 Stunden neue Signale auswerten
        if [ ! -f /tmp/last_learner ]; then echo 0 > /tmp/last_learner; fi
        LAST_LEARN=$(cat /tmp/last_learner)
        if [ $((NOW - LAST_LEARN)) -gt 7200 ]; then
            echo $NOW > /tmp/last_learner
            python3 /home/alexander_lacher/teletrader/self_learner.py >> "$WATCHLOG" 2>&1
        fi
        sleep 30
        continue
    fi

    wlog "Bot nicht aktiv!"

    # Zu viele Heals → aufgeben
    if [ $heal_count -ge $MAX_HEALS ]; then
        wlog "Max $MAX_HEALS Heals diese Stunde erreicht – warte auf nächste Stunde"
        sleep 300
        continue
    fi

    # Xvfb sicherstellen
    if ! pgrep -f "Xvfb :99" > /dev/null; then
        wlog "Xvfb neu starten..."
        rm -f /tmp/.X99-lock
        Xvfb :99 -screen 0 1024x768x24 &
        sleep 3
    fi

    # MT5 sicherstellen
    if ! pgrep -f "terminal64.exe" > /dev/null; then
        wlog "MT5 neu starten..."
        # Einmalstart mit Konfiguration (Patch 104). Liegt die Datei
        # vor, meldet MT5 sich beim Start selbst am dort genannten
        # Konto an. Danach wird sie geloescht, der naechste Start
        # laeuft wieder ohne.
        _MT5CFG="$HOME/teletrader/.mt5_start_cfg"
        if [ -s "$_MT5CFG" ]; then
            _CFGARG=$(head -1 "$_MT5CFG")
            rm -f "$_MT5CFG"
            wlog "MT5 Start mit Konfiguration"
            WINEDEBUG=-all DISPLAY=:99 wine "$MT5" /portable "$_CFGARG" &
        else
            WINEDEBUG=-all DISPLAY=:99 wine "$MT5" /portable &
        fi
        sleep 15
    fi

    # Self-Healer nur wenn aktiviert - sonst Bot unveraendert neu starten
    if [ "$SELF_HEAL_ENABLED" = "true" ]; then
        wlog "Starte Self-Healer..."
        cd "$BOTDIR"
        python3 self_healer.py
        heal_result=$?
    else
        heal_result=1
    fi

    heal_count=$((heal_count + 1))

    if [ $heal_result -eq 0 ]; then
        wlog "Fix angewendet – starte Bot mit gepatchtem Code"
    else
        wlog "Kein Fix – starte Bot wie er ist (Versuch $heal_count)"
    fi

    # Update-Befehl prüfen
    if [ -f "/tmp/teletrader_do_update" ]; then
        wlog "Update-Befehl erkannt - führe git pull aus..."
        rm -f /tmp/teletrader_do_update
        cd /home/alexander_lacher/teletrader && git pull
        wlog "Git pull abgeschlossen"
    fi

    # Alle alten Instanzen beenden
    pkill -9 -f "teletrader_v2.py" 2>/dev/null
    sleep 3
    # Bot neu starten
    cd "$BOTDIR"
    nohup bash -c "$BOT_START" >> "$BOTLOG" 2>&1 &
    sleep 10

    if pgrep -f "teletrader_v2" > /dev/null; then
        wlog "Bot läuft wieder ✅"
    else
        wlog "Neustart fehlgeschlagen ❌"
    fi

    sleep 60
done
