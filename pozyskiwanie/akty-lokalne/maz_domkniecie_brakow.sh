#!/bin/bash
# Dozbieranie pozycji mazowieckich pominietych przez bieg glowny.
#
# Bieg pobierania przesuwa sie o cala partie takze wtedy, gdy partia w calosci
# padnie na blokadzie adresu (`i += paczka.length` idzie bez wzgledu na wynik).
# Kazde przestrzelenie rownoleglosci kosztuje 120 pozycji, ktore w tym przebiegu
# juz nie wroca. Ten skrypt przechodzi roczniki ponownie: pozycje lezace
# w skladzie albo w przechowalni sa pomijane, wiec zbiera wylacznie te dziury.
#
# Startuje dopiero, gdy bieg glowny skonczy — dwa fleety na jednym adresie
# wychodzacym odbieraja sobie przepustowosc zamiast ja sumowac (sprawdzone
# 17.09: przy dwoch fleetach oba schodzily do zera, przy jednym ~50 aktow/min).
cd /danaco/projekty/danaco-lex || exit 1

while pgrep -f "maz_tekst.js 2026" > /dev/null || pgrep -f "maz_pobierz.js" > /dev/null; do
  sleep 600
done
echo "=== biegi glowne skonczone, dozbieram dziury · $(date '+%F %T') ==="

for i in $(seq 1 30); do
  START=3 MAX=15 PARTIA=120 \
    node pozyskiwanie/akty-lokalne/maz_tekst.js \
      2026 2025 2024 2023 2022 2021 2020 2019 2018 2017 2016 2015 2014 2013 2012 2011 2010 2009 \
    && break
  echo "=== wznowienie $i · $(date '+%F %T') ==="
  sleep 300
done
echo "=== DOZBIERANIE-ZAKONCZONE $(date '+%F %T') ==="
