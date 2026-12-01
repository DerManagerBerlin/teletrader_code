#!/usr/bin/env python3
"""Setzt [Experts] Enabled=1 in der MT5-common.ini. Linux-Seite.
Kodierung, Zeilenenden und Rechte bleiben wie vorgefunden. Der Inhalt
wird nie ausgegeben, die Datei enthaelt Kontodaten."""
import os, re, sys

INI = os.path.join(os.path.expanduser("~"), ".wine", "drive_c",
                   "Program Files", "PU Prime MT5 Terminal",
                   "Config", "common.ini")

def kodierung(b):
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return "utf-16"
    if b[:3] == b"\xef\xbb\xbf":
        return "utf-8-sig"
    if b.count(b"\x00") > len(b) // 4:
        return "utf-16-le"
    return "utf-8"

def main():
    if not os.path.exists(INI):
        print("common.ini fehlt:", INI); return 1
    with open(INI, "rb") as f:
        roh = f.read()
    kod = kodierung(roh)
    text = roh.decode(kod, errors="strict")
    crlf = "\r\n" in text
    zeilen = text.split("\r\n") if crlf else text.split("\n")
    drin = False
    gesetzt = False
    for i, z in enumerate(zeilen):
        s = z.strip()
        if s.startswith("[") and s.endswith("]"):
            drin = (s.lower() == "[experts]")
            continue
        if drin and re.match(r"^\s*Enabled\s*=", z, re.I):
            if s.split("=", 1)[1].strip() == "1":
                print("stand bereits auf 1"); return 0
            zeilen[i] = "Enabled=1"; gesetzt = True
            break
    if not gesetzt:
        for i, z in enumerate(zeilen):
            if z.strip().lower() == "[experts]":
                zeilen.insert(i + 1, "Enabled=1"); gesetzt = True
                break
    if not gesetzt:
        print("kein [Experts] gefunden"); return 1
    neu = ("\r\n" if crlf else "\n").join(zeilen)
    st = os.stat(INI)
    tmp = INI + ".neu"
    with open(tmp, "wb") as f:
        f.write(neu.encode(kod)); f.flush(); os.fsync(f.fileno())
    os.chmod(tmp, st.st_mode & 0o7777)
    os.replace(tmp, INI)
    print("Enabled auf 1 gesetzt (" + kod + ")")
    return 0

if __name__ == "__main__":
    sys.exit(main())
