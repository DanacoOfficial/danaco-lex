#!/usr/bin/env bash
# Test od konca do konca: rejestracja przez witryne -> list w Stalwart -> link -> sesja -> panel -> bramka wyszukiwarki.
# Uruchamiany na danaco-server (IMAP skrzynki testowej 127.0.0.1:2143). Adres testowy: test@danaco-group.pl.
set -u
K=/danaco-server/danaco-config/secrets/danaco-mail/hotmail; TP=$(sudo cat $K/test.haslo); DO=test@danaco-group.pl; W=https://danaco-lex.pl
if [ "${POMIN_LIST:-0}" != "1" ]; then
echo "--- 1. prosba o link rejestracyjny"
curl -s -X POST $W/api/konto/link -H 'Content-Type: application/json' -H "Origin: $W" -d "{\"email\":\"$DO\",\"cel\":\"rejestracja\",\"zgoda_regulamin\":true,\"powrot\":\"/szukaj\"}"; echo
echo "--- 2. czekam na list"; sleep 25
fi
NR=$(curl -s "imap://127.0.0.1:2143/INBOX" -u "$DO:$TP" -X 'UID SEARCH FROM "noreply@danaco-lex.pl"' | grep -o '[0-9]*' | tail -1)
echo "uid=$NR"
curl -s "imap://127.0.0.1:2143/INBOX;UID=$NR;SECTION=HEADER" -u "$DO:$TP" | grep -iE '^(DKIM-Signature|From|Subject|Content-Type)' | cut -c1-120
LINK=$(curl -s "imap://127.0.0.1:2143/INBOX;UID=$NR;SECTION=TEXT" -u "$DO:$TP" | python3 -c "
import sys,re,quopri
t=quopri.decodestring(sys.stdin.buffer.read()).decode('utf-8','replace')
m=re.search(r'https://danaco-lex\.pl/potwierdz-email\?token=[A-Za-z0-9_\-]+&(?:amp;)?cel=[a-z]+', t)
print(m.group(0).replace('&amp;','&') if m else '')")
echo "link: ${LINK:0:60}…"
echo "--- 3. potwierdzenie -> ciasteczko"
curl -s -o /dev/null -c /tmp/lex-cookie-root.txt -w 'potwierdz: %{http_code} -> %{redirect_url}\n' "$LINK"
curl -s -o /dev/null -c /tmp/lex-cookie-root.txt -b /tmp/lex-cookie-root.txt -w 'drugi raz: %{http_code} -> %{redirect_url}\n' "$LINK"
echo "--- 4. panel i sesja"
curl -s -b /tmp/lex-cookie-root.txt -o /dev/null -w 'panel: %{http_code}\n' $W/panel
curl -s -b /tmp/lex-cookie-root.txt $W/api/konto/sesja; echo
curl -s -o /dev/null -w 'panel bez ciasteczka: %{http_code} -> %{redirect_url}\n' $W/panel
echo "--- 5. szukaj: bez sesji vs z sesja"
curl -s $W/szukaj | grep -o 'Wyszukiwarka działa po zalogowaniu' | head -1
curl -s -b /tmp/lex-cookie-root.txt $W/szukaj | grep -o 'Pytania: <strong>[0-9]*<!-- --> z <!-- -->[0-9]*' | sed 's/<!-- -->//g' | head -1
curl -s -o /dev/null -w 'api/szukaj bez sesji: %{http_code}\n' -X POST $W/api/szukaj -H 'Content-Type: application/json' -H "Origin: $W" -d '{"pytanie":"x"}'
echo "--- 6. bieg wyszukiwarki z sesja (do 3 min)"
T0=$(date +%s)
curl -s -b /tmp/lex-cookie-root.txt -X POST $W/api/szukaj -H 'Content-Type: application/json' -H "Origin: $W" -d '{"pytanie":"po jakim czasie przedawnia się roszczenie o zapłatę faktury między firmami","zakres":"wszystko"}' -m 300 > /tmp/lex-wynik-root.json
echo "czas: $(( $(date +%s) - T0 )) s"; python3 -c "
import json; d=json.load(open('/tmp/lex-wynik-root.json'))
if 'wynik' in d:
    w=d['wynik']; print('zdania:', len(w.get('odpowiedz',[])), 'zapytan:', len(w.get('zapytania',[])), 'kredyty:', d.get('kredyty'), 'bieg:', bool(d.get('bieg_id')))
    print('pierwsze zdanie:', (w.get('odpowiedz') or [{}])[0].get('zdanie','')[:140]); print('kotwica:', (w.get('odpowiedz') or [{}])[0].get('kotwica'))
else: print('blad:', d)"
echo "--- 7. historia i wylogowanie"
curl -s -b /tmp/lex-cookie-root.txt $W/panel/historia | grep -o 'udany[^<]*' | head -1
curl -s -b /tmp/lex-cookie-root.txt -c /tmp/lex-cookie-root.txt -o /dev/null -w 'wyloguj: %{http_code}\n' -X POST $W/api/konto/wyloguj
curl -s -b /tmp/lex-cookie-root.txt -o /dev/null -w 'panel po wylogowaniu: %{http_code}\n' $W/panel
rm -f /tmp/lex-cookie-root.txt /tmp/lex-wynik-root.json
