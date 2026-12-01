#!/bin/bash
# Traegt die Zugangsdaten des Demokontos in die .env ein.
# Zeigt nichts an, protokolliert nichts, schreibt mit 0600.
set -u
ENV="$HOME/teletrader/.env"
[ -f "$ENV" ] || { echo "FEHLER: .env nicht gefunden unter $ENV"; exit 1; }

echo "============================================="
echo " Demokonto eintragen (Ultima Markets)"
echo "============================================="
echo "Die Eingaben landen direkt in der .env."
echo "Das Passwort wird beim Tippen nicht angezeigt."
echo

read -r -p "Kontonummer: " LOGIN
case "$LOGIN" in
    ''|*[!0-9]*) echo "FEHLER: Kontonummer muss eine Zahl sein."; exit 1 ;;
esac
read -r -s -p "Passwort   : " PASS; echo
[ -n "$PASS" ] || { echo "FEHLER: Passwort ist leer."; exit 1; }
read -r -p "Server [UltimaMarkets-Demo]: " SERVER
SERVER="${SERVER:-UltimaMarkets-Demo}"

TMP=$(mktemp) || exit 1
chmod 600 "$TMP"
cp -p "$ENV" "$ENV.bak_demo"
chmod 600 "$ENV.bak_demo" 2>/dev/null

# Alle drei Schluessel entfernen, danach frisch anhaengen.
grep -v -E '^[[:space:]]*(export[[:space:]]+)?DEMO_MT5_(LOGIN|PASSWORD|SERVER)[[:space:]]*=' \
    "$ENV" > "$TMP"
{
    echo ""
    echo "# Demokonto, gesetzt am $(date -u '+%Y-%m-%d %H:%M UTC')"
    echo "DEMO_MT5_LOGIN=$LOGIN"
    echo "DEMO_MT5_PASSWORD=$PASS"
    echo "DEMO_MT5_SERVER=$SERVER"
} >> "$TMP"

ALT=$(grep -c '=' "$ENV"); NEU=$(grep -c '=' "$TMP")
if [ "$NEU" -lt "$ALT" ]; then
    echo "FEHLER: Es waeren Zeilen verloren gegangen ($ALT -> $NEU). Nichts geaendert."
    rm -f "$TMP"; exit 1
fi
mv "$TMP" "$ENV"
chmod 600 "$ENV"
unset PASS

echo
echo "Eingetragen: Konto ***${LOGIN: -3}, Server $SERVER."
echo "Das Passwort steht in der .env und wurde nirgends angezeigt."
echo "Sicherung der alten Datei: $ENV.bak_demo"
echo
echo "$(date -u '+%Y-%m-%d %H:%M:%S') DEMOSETUP Konto ***${LOGIN: -3} Server $SERVER eingetragen" \
    >> "$HOME/ttpub/status.txt"
echo "Fertig. Sag Claude im Chat Bescheid, er schaltet dann um."
