#!/bin/bash
# Kolejnosc wynika z wartosci tresci, nie z wielkosci zbioru:
# U to tekst ujednolicony (stan biezacy), T tekst jednolity ogloszony,
# W ten sam tekst w RTF, O oryginal Dz.U. — dla starych rocznikow skan.
set -u
P=/danaco/projekty/danaco-lex/pozyskiwanie/eli-sejm
Z=/danaco/projekty/danaco-lex/zrodla/01-akty-prawne
for t in U W T O; do
  echo "########## typ $t  $(date -Is)"
  "$P/pobierz.sh" "$P/wykazy/urls_$t.txt" "$Z/eli-$t" 32
done
echo "########## wszystko zakonczone $(date -Is)"
