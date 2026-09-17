#!/bin/bash
# Doglad biegu pobierania Eureki na VPS-ie danaco-data.
#
# Serwis MF odcina adres wyjsciowy po zrywie zadan: przyjmuje polaczenie i nie
# odsyla nic (curl konczy sie kodem 000 po pelnym limicie czasu). Adres serwera
# wpadl tak o 5:00, adres VPS-a po okolo 7 tys. zadan przy 22 zadaniach na
# sekunde. Stad bieg chodzi teraz jednym watkiem z dwusekundowym odstepem.
#
# Petla niczego nie dubluje: gdy bieg zdalny stoi, tylko czeka. Uruchamia go
# dopiero, gdy go nie ma, i wylacznie wtedy, gdy sonda pokazuje, ze punkt
# odpowiada — dokladanie zadan w trakcie odciecia przedluza odciecie.
SONDA='https://eureka.mf.gov.pl/api/public/v1/informacje/691620'
zdalny_zyje() {
  [ "$(ssh -o BatchMode=yes -o ConnectTimeout=15 danaco-data \
      'ps -eo args --no-headers | grep -c "[p]obierz_eureka_vps.py"' 2>/dev/null)" -gt 0 ] 2>/dev/null
}
while true; do
  if zdalny_zyje; then
    sleep 300
    continue
  fi
  kod=$(ssh -o BatchMode=yes -o ConnectTimeout=15 danaco-data \
        "curl -s -o /dev/null -w '%{http_code}' -m 25 '$SONDA'" 2>/dev/null)
  if [ "$kod" = "200" ]; then
    echo "$(date -Is) punkt odpowiada, a biegu nie ma — uruchamiam lagodny"
    ssh -o BatchMode=yes danaco-data \
      'cd ~/eureka && WATKI=1 ODSTEP=2.0 setsid nohup python3 -u pobierz_eureka_vps.py zadania-vps.tsv /danaco-root/eureka/dokumenty >> dzienniki/bieg.log 2>&1 < /dev/null & sleep 2; echo uruchomiony'
    sleep 120
  else
    echo "$(date -Is) punkt milczy (kod ${kod:-brak}), czekam 15 min"
    sleep 900
  fi
done
