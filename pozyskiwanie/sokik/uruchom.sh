#!/bin/bash
# Uruchamia pobieranie wyrokow SOKiK w tle, nisko na CPU, z logiem. Wznawialne.
K=/danaco/projekty/danaco-lex/katalogowanie/pobieranie-sokik
cd /danaco/projekty/danaco-lex || exit 1
nohup nice -n 19 python3 "$K/02_pobierz_sokik.py" >>"$K/pobieranie.log" 2>&1 &
echo $! >"$K/pid"
echo "pobieranie SOKiK PID=$(cat "$K/pid")  log=$K/pobieranie.log"
