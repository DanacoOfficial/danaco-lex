#!/usr/bin/env bash
# Wgrywa długotrwałe tokeny kont Claude (z `claude setup-token`) do profili obu silników.
# Wejście: /danaco/bazy-danych/sekrety/produkcja/tokeny-kont.env z wierszami
#   core=sk-ant-oat01-...
#   group=sk-ant-oat01-...
#   dnaharnowicz=sk-ant-oat01-...
#   dnacompl=sk-ant-oat01-...
# Każdy token trafia do /var/lib/danaco-lex-silnik/profil-<nazwa>/oauth-token
# i /var/lib/ekancelaria-silnik/profil-<nazwa>/oauth-token (prawa 600, właściciel usługi),
# skąd silniki czytają go do CLAUDE_CODE_OAUTH_TOKEN. Na końcu restart obu silników i próba biegu.
set -euo pipefail
PLIK=/danaco/bazy-danych/sekrety/produkcja/tokeny-kont.env
[ -r "$PLIK" ] || { echo "brak $PLIK"; exit 1; }
ile=0
while IFS='=' read -r nazwa token; do
  nazwa="${nazwa// /}"; token="${token// /}"
  [ -z "$nazwa" ] || [ -z "$token" ] || [[ "$nazwa" == \#* ]] && continue
  for u in danaco-lex-silnik ekancelaria-silnik; do
    kat="/var/lib/$u/profil-$nazwa"
    sudo mkdir -p "$kat"; sudo chown "$u:danaco-user" "$kat"; sudo chmod 700 "$kat"
    printf '%s\n' "$token" | sudo tee "$kat/oauth-token" > /dev/null
    sudo chown "$u:$u" "$kat/oauth-token"; sudo chmod 600 "$kat/oauth-token"
  done
  echo "profil $nazwa: token wgrany do obu silników"; ile=$((ile+1))
done < "$PLIK"
[ "$ile" -gt 0 ] || { echo "w $PLIK nie ma żadnego wiersza nazwa=token"; exit 1; }
sudo systemctl restart danaco-lex-silnik ekancelaria-silnik
echo "próba biegu profilem z pierwszego wiersza:"
pierwszy=$(grep -vE '^\s*#|^\s*$' "$PLIK" | head -1 | cut -d= -f1 | tr -d ' ')
sudo -u danaco-lex-silnik env -i HOME=/var/lib/danaco-lex-silnik CLAUDE_CONFIG_DIR="/var/lib/danaco-lex-silnik/profil-$pierwszy" \
  CLAUDE_CODE_OAUTH_TOKEN="$(sudo cat "/var/lib/danaco-lex-silnik/profil-$pierwszy/oauth-token")" \
  PATH=/danaco/programy/node/bin:/usr/bin:/bin LANG=C.UTF-8 \
  timeout 90 /danaco/programy/node/bin/claude -p "odpowiedz jednym slowem: ok" --model claude-haiku-4-5-20251001 --output-format json --no-session-persistence \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); print("is_error:", d.get("is_error"), "| wynik:", str(d.get("result"))[:120])'
