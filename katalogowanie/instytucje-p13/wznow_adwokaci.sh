#!/bin/bash
# Wznowienie kart adwokatów po blokadzie 403: 30 min przerwy, potem 1 wątek i 2 s odstępu.
cd /danaco/projekty/danaco-lex/katalogowanie/instytucje-p13
sleep 1800
P13_BEZ_LISTY=1 P13_WATKI=1 P13_PRZERWA=2 exec python3 adwokaci.py
