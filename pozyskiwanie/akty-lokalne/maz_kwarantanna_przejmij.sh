#!/bin/bash
# Czeka, az skonczy sie trwajace przejscie kwarantanny, i uruchamia petle
# w poprawionej postaci — tej, ktora ponawia pozycje odrzucone przez serwis
# pod obciazeniem. Potrzebne tylko raz, przy podmianie petli w locie.
cd /danaco/projekty/danaco-lex || exit 1
while pgrep -f maz_kwarantanna_bieg.sh >/dev/null || pgrep -f maz_kwarantanna_v2.js >/dev/null; do
  sleep 30
done
echo "$(date -Is) poprzednie przejscie zakonczone, uruchamiam poprawiona petle"
exec bash pozyskiwanie/akty-lokalne/maz_kwarantanna_bieg.sh
