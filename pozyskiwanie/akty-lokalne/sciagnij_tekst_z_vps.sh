#!/bin/bash
# Przenosi wynik biegow tekstowych z VPS-ow do skladu na serwerze glownym.
# Przyrostowo, mozna wywolywac wielokrotnie. Pliku juz obecnego w skladzie nie nadpisuje.
# Bufor na VPS-ie jest po przeniesieniu kasowany — tekst aktu ma lezec wylacznie w skladzie.
set -u
SKLAD=/danaco/projekty/danaco-lex/zrodla/00-tekst-jednolity
WYKAZY=/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne
mkdir -p "$SKLAD" "$WYKAZY"
for h in danaco-data danaco-web danaco-system; do
  echo "== $h"
  rsync -a --ignore-existing --remove-source-files --info=stats1 "$h:sklad/" "$SKLAD/" || echo "$h: sklad — przeniesienie nieudane"
  rsync -a --info=stats1 "$h:wykazy/" "$WYKAZY/" || echo "$h: wykazy — przeniesienie nieudane"
  ssh "$h" "find ~/sklad -type d -empty -delete 2>/dev/null; true"
done
echo -n "plikow w skladzie DzUrzWoj: "; find "$SKLAD/DzUrzWoj" -name '*.txt' | wc -l
