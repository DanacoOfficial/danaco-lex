#!/bin/bash
# Nadzor kujawsko-pomorskiego pobiera danaco-system (jedyny adres, spod ktorego
# edzienniki.bydgoszcz.uw.gov.pl odpowiada). Tu tylko przyjmowanie i wczytanie.
CEL=/danaco/projekty/danaco-lex/zrodla/01-akty-prawne
for i in $(seq 1 12); do
  echo "=== PRZYJECIE $i $(date +%F\ %T)"
  for d in nadzorcze rio; do
    mkdir -p "$CEL/$d/kujawsko-pomorskie"
    rsync -a --exclude '*.part' \
      danaco-system:/danaco-root/nadzor-zrodla/$d/kujawsko-pomorskie/ \
      "$CEL/$d/kujawsko-pomorskie/"
    echo "$d: $(find "$CEL/$d/kujawsko-pomorskie" -name '*.html' -o -name '*.pdf' | wc -l) plikow"
  done
  /danaco/programy/srodowiska/lex/bin/python \
    /danaco/projekty/danaco-lex/baza/ladowanie/nadzor_wczytaj.py --wykonaj
  sleep 60
done
echo "=== KONIEC"
