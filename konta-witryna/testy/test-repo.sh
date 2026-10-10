#!/usr/bin/env bash
# Logowanie kontem testowym (link z listu) i kontrola stron repozytorium z sesja.
set -u
K=/danaco-server/danaco-config/secrets/danaco-mail/hotmail; TP=$(sudo cat $K/test.haslo); DO=test@danaco-group.pl; W=https://danaco-lex.pl
curl -s -X POST $W/api/konto/link -H 'Content-Type: application/json' -H "Origin: $W" -d "{\"email\":\"$DO\",\"cel\":\"logowanie\",\"powrot\":\"/repo\"}"; echo; sleep 22
NR=$(curl -s "imap://127.0.0.1:2143/INBOX" -u "$DO:$TP" -X 'UID SEARCH FROM "noreply@danaco-lex.pl" SUBJECT "logowania"' | grep -o '[0-9]*' | tail -1)
LINK=$(curl -s "imap://127.0.0.1:2143/INBOX;UID=$NR;SECTION=TEXT" -u "$DO:$TP" | python3 -c "
import sys,re,quopri
t=quopri.decodestring(sys.stdin.buffer.read()).decode('utf-8','replace')
m=re.search(r'https://danaco-lex\.pl/potwierdz-email\?token=[A-Za-z0-9_\-]+&(?:amp;)?cel=[a-z]+', t); print(m.group(0).replace('&amp;','&') if m else '')")
curl -s -o /dev/null -c /tmp/lex-c-root.txt -w "logowanie: %{http_code} -> %{redirect_url}\n" "$LINK"
for p in /repo /repo/akty?q=kodeks /repo/akty/KC /repo/akty/KC/118 "/repo/orzeczenia?q=III%20CZP%2042/04" "/repo/orzeczenia?q=zachowek&sad=SN" /repo/orzeczenia/815618 "/repo/komentarze?kodeks=KC&numer=118" /repo/linie /repo/linie/1121 /repo/orzeczenia/166860/pdf "/repo/klauzule?branza=TURYSTYKA" /repo/akty/NIEMA; do
  H=$(curl -s -b /tmp/lex-c-root.txt -o /tmp/lex-c-root.html -w '%{http_code} %{time_total}s' "$W$p")
  T=$(grep -o '<h1[^>]*>.*</h1>' /tmp/lex-c-root.html | head -1 | sed 's/<[^>]*>//g' | cut -c1-70)
  N=$(grep -ao 'lx-lista__sygnatura"\|repo-spis__poz"\|repo-orz"\|tabela__data"\|repo-klauzula"' /tmp/lex-c-root.html | wc -l)
  printf '%-44s %s | h1: %s | pozycji: %s\n' "$p" "$H" "$T" "$N"
done
# klauzule niedozwolone nie weszly do nowej bazy (repo_prawa_v2: kontrola S5) - 0 pozycji to stan oczekiwany; /repo/akty/NIEMA ma dac 404
echo "sesja w /tmp/lex-c-root.txt"
rm -f /tmp/lex-c-root.html
