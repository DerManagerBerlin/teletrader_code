#!/bin/bash
# Von patch_120_ultima.py geschrieben. Installiert das Terminal von Ultima
# Markets im vorhandenen Wine-Prefix, beendet es danach wieder.
exec >> "$HOME/teletrader/ultima_install.log" 2>&1
set -u
PUB="$HOME/ttpub"
melde() { echo "$(date -u '+%Y-%m-%d %H:%M:%S') INSTALL120 $*" >> "$PUB/status.txt"; echo "$*"; }

echo "===== $(date -u) Start ====="
mkdir -p "$HOME/mt5inst" "$PUB"
cd "$HOME/mt5inst" || { melde "Verzeichnis nicht anlegbar"; exit 1; }

VORHER=$(ls -d "$HOME/.wine/drive_c/Program Files/"*/ 2>/dev/null | wc -l)

if ! curl -fsSL --max-time 300 -o ultimamarkets5setup.exe "https://download.mql5.com/cdn/web/ultima.markets.ltd/mt5/ultimamarkets5setup.exe"; then
    melde "Download fehlgeschlagen"
    exit 1
fi
SZ=$(stat -c %s ultimamarkets5setup.exe 2>/dev/null || echo 0)
melde "Installer geladen, $SZ Bytes"
if [ "$SZ" -lt 100000 ]; then
    melde "Datei zu klein, vermutlich kein Installer"
    exit 1
fi

export WINEDEBUG=-all
export DISPLAY=:99
timeout 900 wine ultimamarkets5setup.exe /auto
RC=$?
melde "Installer beendet, rc=$RC"

sleep 20
FUND=$(find "$HOME/.wine/drive_c/Program Files" -maxdepth 2 -name terminal64.exe 2>/dev/null)
NACHHER=$(ls -d "$HOME/.wine/drive_c/Program Files/"*/ 2>/dev/null | wc -l)
melde "Programmverzeichnisse $VORHER -> $NACHHER"
echo "$FUND" | while IFS= read -r t; do
    [ -z "$t" ] && continue
    melde "Terminal: $(basename "$(dirname "$t")")"
done

# Frisch gestartetes Ultima-Terminal wieder beenden: zwei Terminals teilen
# sich sonst die Python-IPC und der Bot verliert seine Verbindung.
for p in $(pgrep -f "terminal64.exe" 2>/dev/null); do
    c=$(tr '\0' ' ' < "/proc/$p/cmdline" 2>/dev/null) || continue
    case "$c" in
        *[Uu]ltima*) kill "$p" 2>/dev/null; melde "Ultima-Terminal PID $p beendet" ;;
    esac
done

# Serverliste des neuen Terminals sichtbar machen
for d in "$HOME/.wine/drive_c/Program Files/"*[Uu]ltima*/; do
    [ -d "$d" ] || continue
    N=$(find "$d" -maxdepth 2 -iname "*.srv" 2>/dev/null | wc -l)
    melde "srv-Dateien in $(basename "$d"): $N"
    find "$d" -maxdepth 2 -iname "*.srv" 2>/dev/null | head -5 | while IFS= read -r s; do
        melde "  $(basename "$s")"
    done
done
melde "Installation abgeschlossen"
echo "===== $(date -u) Ende ====="
