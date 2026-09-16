#!/usr/bin/env python3
"""Przełącza w OVH rekordy A i AAAA na danaco-server (193.70.46.37 / 2001:41d0:303:c25::):
danaco-lex.pl, www.danaco-lex.pl oraz mcp.danaco-core.pl.

Wymaga ważnego consumer key OVH: /danaco/bazy-danych/sekrety/produkcja/OVH_F_CONSUMER_KEY_NOWY
(wydany 15.09.2026; staje się ważny, gdy Operator otworzy adres z pliku OVH_F_VALIDATION_URL
i zaloguje się w OVH). Klucz aplikacji i sekret: DANACO_OVH_F_* z ~/.sekrety/srodowisko.

Bieg bez argumentów tylko pokazuje rekordy. Z argumentem --wykonaj zmienia je i odświeża strefy.
Po zmianie danaco-lex.pl witrynę w Caddy włączy sam timer danaco-lex-po-dns (do 5 minut);
mcp.danaco-core.pl włącza się ręcznie: mv /etc/caddy/witryny/mcp-danaco-core.caddy.wylaczone …caddy && systemctl reload danaco-caddy.
"""
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "https://eu.api.ovh.com/1.0"
S = "/danaco/bazy-danych/sekrety/produkcja"
A4, A6 = "193.70.46.37", "2001:41d0:303:c25::"
CELE = [("danaco-lex.pl", ""), ("danaco-lex.pl", "www"), ("danaco-core.pl", "mcp")]


def sekrety() -> dict:
    env = {}
    for linia in open(os.path.expanduser("~/.sekrety/srodowisko"), encoding="utf-8"):
        linia = linia.strip()
        if "=" in linia and not linia.startswith("#"):
            k, v = linia.split("=", 1)
            env[k.replace("export ", "").strip()] = v.strip().strip('"')
    return env


def klient():
    plik = os.path.join(S, "OVH_API.env")          # komplet kluczy od Operatora (15.09.2026)
    if os.path.exists(plik):
        env = {}
        for linia in open(plik, encoding="utf-8"):
            if "=" in linia:
                k, v = linia.strip().split("=", 1); env[k] = v
        ak, as_, ck = env["OVH_AK"], env["OVH_AS"], env["OVH_CK"]
    else:
        env = sekrety()
        ak, as_ = env["DANACO_OVH_F_APPLICATION_KEY"], env["DANACO_OVH_F_APPLICATION_SECRET"]
        ck = open(os.path.join(S, "OVH_F_CONSUMER_KEY_NOWY"), encoding="utf-8").read().strip()
    with urllib.request.urlopen(BASE + "/auth/time", timeout=15) as r:
        delta = int(r.read()) - int(time.time())

    def wywolaj(metoda: str, sciezka: str, dane=None):
        body = json.dumps(dane) if dane is not None else ""
        url = BASE + sciezka
        ts = str(int(time.time()) + delta)
        sig = "$1$" + hashlib.sha1("+".join([as_, ck, metoda, url, body, ts]).encode()).hexdigest()
        req = urllib.request.Request(url, data=body.encode() if body else None, method=metoda,
                                     headers={"X-Ovh-Application": ak, "X-Ovh-Consumer": ck, "X-Ovh-Timestamp": ts,
                                              "X-Ovh-Signature": sig, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                tresc = r.read()
                return json.loads(tresc) if tresc else None
        except urllib.error.HTTPError as e:
            raise SystemExit(f"OVH {metoda} {sciezka} → {e.code}: {e.read().decode()[:200]}") from None
    return wywolaj


def main() -> int:
    wykonaj = "--wykonaj" in sys.argv
    w = klient()
    print("konto OVH:", w("GET", "/me").get("nichandle"))
    for strefa, sub in CELE:
        for typ, cel in (("A", A4), ("AAAA", A6)):
            ids = w("GET", f"/domain/zone/{strefa}/record?fieldType={typ}&subDomain={sub}")
            rekordy = [w("GET", f"/domain/zone/{strefa}/record/{i}") for i in ids]
            for r in rekordy:
                print(f"{strefa} {sub or '@'} {typ} id={r['id']} target={r['target']} ttl={r['ttl']}")
            if not wykonaj:
                continue
            if rekordy:
                for r in rekordy:
                    if r["target"] != cel:
                        w("PUT", f"/domain/zone/{strefa}/record/{r['id']}", {"target": cel, "ttl": 300})
                        print(f"  → zmieniono na {cel}")
            else:
                w("POST", f"/domain/zone/{strefa}/record", {"fieldType": typ, "subDomain": sub, "target": cel, "ttl": 300})
                print(f"  → dodano {typ} {cel}")
        if wykonaj:
            w("POST", f"/domain/zone/{strefa}/refresh")
            print(f"strefa {strefa} odświeżona")
    if not wykonaj:
        print("\nTo był tylko podgląd. Zmiana: python3 przelacz-dns-ovh.py --wykonaj")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
