#!/usr/bin/env bash
# Włącza witrynę danaco-lex.pl w Caddy, gdy DNS domeny wskaże już ten serwer.
# Uruchamiany co 5 minut przez danaco-lex-po-dns.timer; po włączeniu wyłącza timer.
set -u
ADRES_V4="193.70.46.37"
PLIK_WYL=/etc/caddy/witryny/danaco-lex.caddy.wylaczone
PLIK_WL=/etc/caddy/witryny/danaco-lex.caddy
LOG=/var/log/caddy/danaco-lex-po-dns.log
[ -f "$PLIK_WL" ] && { systemctl disable --now danaco-lex-po-dns.timer >/dev/null 2>&1; exit 0; }
A=$(dig +short +time=5 +tries=1 @1.1.1.1 A danaco-lex.pl | tail -1)
WWW=$(dig +short +time=5 +tries=1 @1.1.1.1 A www.danaco-lex.pl | tail -1)
echo "$(date -Is) danaco-lex.pl=$A www=$WWW" >> "$LOG"
if [ "$A" = "$ADRES_V4" ] && [ "$WWW" = "$ADRES_V4" ]; then
  mv "$PLIK_WYL" "$PLIK_WL" && /danaco/programy/caddy/caddy reload --config /etc/caddy/Caddyfile --force >> "$LOG" 2>&1
  echo "$(date -Is) WŁĄCZONO witrynę danaco-lex.pl w Caddy" >> "$LOG"
  systemctl disable --now danaco-lex-po-dns.timer >> "$LOG" 2>&1
fi
