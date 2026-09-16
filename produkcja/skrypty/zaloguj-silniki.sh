#!/usr/bin/env bash
# Logowanie kont Claude dla silników Claude Code na danaco-server.
# Każdy profil to osobny katalog CLAUDE_CONFIG_DIR z własnym kontem (cztery konta Operatora,
# używane wymiennie). Uruchamiać interaktywnie jako danaco-root; skrypt przechodzi po profilach
# i dla każdego uruchamia logowanie CLI (otwiera adres OAuth do wklejenia w przeglądarce).
#
#   ./zaloguj-silniki.sh                 — wszystkie profile obu silników
#   ./zaloguj-silniki.sh lex core        — jeden profil (silnik: lex | ek; profil: core|group|dnaharnowicz|dnacompl)
#
# Zamiast kont OAuth można podać klucz API: dopisać ANTHROPIC_API_KEY=… do
# /etc/danaco/lex-silnik.env i /etc/danaco/ekancelaria-silnik.env i zrestartować jednostki.
set -euo pipefail
CLAUDE=/danaco/programy/node/bin/claude
PROFILE=(core group dnaharnowicz dnacompl)
declare -A UZYTKOWNIK=([lex]=danaco-lex-silnik [ek]=ekancelaria-silnik)

zaloguj() {
  local silnik="$1" profil="$2"
  local u="${UZYTKOWNIK[$silnik]}"
  local dom="/var/lib/$u"
  echo "=== $silnik / $profil (użytkownik $u, katalog $dom/profil-$profil)"
  if sudo -u "$u" env HOME="$dom" CLAUDE_CONFIG_DIR="$dom/profil-$profil" PATH=/danaco/programy/node/bin:/usr/bin:/bin \
       "$CLAUDE" auth status >/dev/null 2>&1; then
    echo "    już zalogowany"; return 0
  fi
  sudo -u "$u" env HOME="$dom" CLAUDE_CONFIG_DIR="$dom/profil-$profil" PATH=/danaco/programy/node/bin:/usr/bin:/bin \
       "$CLAUDE" auth login 2>/dev/null \
  || sudo -u "$u" env HOME="$dom" CLAUDE_CONFIG_DIR="$dom/profil-$profil" PATH=/danaco/programy/node/bin:/usr/bin:/bin \
       "$CLAUDE" login
}

if [ $# -ge 2 ]; then
  zaloguj "$1" "$2"
else
  for s in lex ek; do for p in "${PROFILE[@]}"; do zaloguj "$s" "$p"; done; done
fi
echo "Po zalogowaniu: sudo systemctl restart danaco-lex-silnik ekancelaria-silnik"
