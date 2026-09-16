#!/usr/bin/env bash
# OCR samorzadow zawodowych: najpierw NIA (powtorka po zmianie wariantu tesseracta
# z --psm 1 na --psm 3), potem NIL. Kolejno, nie rownolegle - budzet to 8 procesow
# lacznie na maszynie, a drugie 4 trzyma bieg pustych skorup prawa miejscowego.
set -u
KORZEN=/danaco/projekty/danaco-lex
export OMP_THREAD_LIMIT=1
cd "$KORZEN" || exit 1
python3 pozyskiwanie/korporacje/ocr_skanow.py --samorzad nia --rownolegle 4 --wymus
python3 pozyskiwanie/korporacje/ocr_skanow.py --samorzad nil --rownolegle 4
