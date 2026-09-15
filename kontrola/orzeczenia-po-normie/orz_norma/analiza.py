import json, re, collections, sys
import psycopg
from psycopg.rows import dict_row

CEL = [  # (zapytanie, plik, akt, numer, jednostka_id)
 ("art. 415 kc","art_415_kc","KC","415",36632),
 ("art. 233 kpc","art_233_kpc","KPC","233",34106),
 ("art. 58 kc","art_58_kc","KC","58",36881),
 ("art. 471 kc","art_471_kc","KC","471",36726),
 ("art. 7 kpk","art_7_kpk","KPK","7",84040),
 ("art. 178a kk","art_178a_kk","KK","178a",82684),
 ("art. 138 kpa","art_138_kpa","KPA","138",30620),
 ("art. 30 kp","art_30_kp","KP","30",43667),
 ("art. 5 kc","art_5_kc","KC","5",36758),
 ("art. 361 kc","art_361_kc","KC","361",36563),
]

L = "a-ząćęłńóśźżA-ZĄĆĘŁŃÓŚŹŻ"
AKTY = [
 ("KPC", rf"kodeks\w*\s+postępowania\s+cywiln\w*|(?<![{L}.])k\.?\s?p\.?\s?c\.?(?![{L}])"),
 ("KPK", rf"kodeks\w*\s+postępowania\s+karn\w*|(?<![{L}.])k\.?\s?p\.?\s?k\.?(?![{L}])"),
 ("KPA", rf"kodeks\w*\s+postępowania\s+administr\w*|(?<![{L}.])k\.?\s?p\.?\s?a\.?(?![{L}])"),
 ("KPW", rf"kodeks\w*\s+postępowania\s+w\s+spraw\w*\s+o\s+wykrocz\w*|(?<![{L}.])k\.?p\.?(?:w|o\.?w)\.?(?![{L}])"),
 ("KKW", rf"kodeks\w*\s+karn\w*\s+wykonawcz\w*|(?<![{L}.])k\.?k\.?w\.?(?![{L}])"),
 ("KKS", rf"kodeks\w*\s+karn\w*\s+skarbow\w*|(?<![{L}.])k\.?k\.?s\.?(?![{L}])"),
 ("KRO", rf"kodeks\w*\s+rodzinn\w*|(?<![{L}.])k\.?r\.?(?:i\.?)?o\.?(?![{L}])"),
 ("KSH", rf"kodeks\w*\s+spółek|(?<![{L}.])k\.?s\.?h\.?(?![{L}])"),
 ("KC",  rf"kodeks\w*\s+cywiln\w*|(?<![{L}.])k\.?\s?c\.?(?![{L}])"),
 ("KK",  rf"kodeks\w*\s+karn\w*|(?<![{L}.])k\.?\s?k\.?(?![{L}])"),
 ("KP",  rf"kodeks\w*\s+pracy|(?<![{L}.])k\.?\s?p\.?(?![{L}])"),
 ("KW",  rf"kodeks\w*\s+wykrocz\w*|(?<![{L}.])k\.?\s?w\.?(?![{L}])"),
]
RX_AKTY = [(k, re.compile(p, re.I)) for k, p in AKTY]
STOP = {"i","oraz","w","zw","z","lit","pkt","zd","ust","in","fine","principio","pricipio","lub","albo","a","zdanie","par","art","ze","do","na","tj","tzw","nr","poz","dz","u","r","zm","pr","ww","jak","tak","także","też","w.zw","związku","zwiazku","się","dalej"}
RX_ART = re.compile(r"\bart(?:ykuł\w*|s?\.|\b)\s*", re.I)
RX_NUM = re.compile(rf"(\d+)((?:[a-z](?![{L}.]))?)(?:\s*(?:\^|¹|²|³)\s*\d*)?")

def wzmianki_aktow(s):
    """[(pozycja, kod)] — kod z listy AKTY albo 'INNY'."""
    zajete = []
    wynik = []
    for kod, rx in RX_AKTY:
        for m in rx.finditer(s):
            if any(a < m.end() and m.start() < b for a, b in zajete):
                continue
            zajete.append((m.start(), m.end()))
            wynik.append((m.start(), kod))
    # inne akty: ustawa/rozporządzenie/konstytucja/skróty z kropkami/wielkie litery/nieznane małe słowa
    for m in re.finditer(rf"(ustaw\w*|rozporządz\w*|rozp\.|konstytuc\w*|dyrektyw\w*|traktat\w*|konwencj\w*|(?<![{L}.])(?:[{L}]{{1,6}}\.\s?){{2,}}|\b[{L}]{{2,12}}\b)", s):
        if any(a < m.end() and m.start() < b for a, b in zajete):
            continue
        slowo = m.group(0).lower().strip()
        if slowo.rstrip(".") in STOP or slowo.startswith("art") or slowo in ("ust.", "pkt.", "lit.", "zd.", "zw.", "w zw. z", "dz.", "poz.", "nr."):
            continue
        if re.fullmatch(rf"(?:[{L}]{{1,6}}\.\s?){{2,}}", m.group(0)) and slowo.replace(" ", "") in ("zw.z.", "w.zw.", "tj.", "tzw."):
            continue
        zajete.append((m.start(), m.end()))
        wynik.append((m.start(), "INNY"))
    return sorted(wynik)

def pary(norma):
    """norma → [(numer_artykulu, kod_aktu | None)]"""
    s = norma or ""
    akty = wzmianki_aktow(s)
    wynik = []
    for m in RX_ART.finditer(s):
        poz = m.end()
        n = RX_NUM.match(s, poz)
        if not n:
            continue
        numery = [(n.group(1) + n.group(2)).lower()]
        poz = n.end()
        # wyliczenie gołych numerów artykułów zaraz po numerze: „art. 415 i 416"
        while True:
            e = re.match(r"\s*(?:,|i|oraz|lub|albo|–|-)\s*", s[poz:])
            if not e:
                break
            n2 = RX_NUM.match(s, poz + e.end())
            if not n2 or s[poz + e.end():].lstrip().startswith(("§",)):
                break
            numery.append((n2.group(1) + n2.group(2)).lower())
            poz = n2.end()
        akt = next((kod for p, kod in akty if p >= poz), None)
        # akt musi stać przed kolejnym „art.", chyba że między nimi nie ma żadnego aktu (wtedy wspólny)
        for x in numery:
            wynik.append((x, akt))
    return wynik

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "test":
    for t in ["art. 233 KPC","art. 3989 § 1 k.p.c.","art. 481 § 1 i 2 KC oraz art. 482 § 1 KC","art. 451 § 2 KC w zw. z art. 503 KC","art. 299 k.k.; art. 300 k.k..","art. 83 § 2 w zw. z art. 193 p.p.s.a.","art. 8 ust. 3 uwl","art. 30 § 4 k.p.","art. 138 § 2 k.p.a.","art. 178a § 4 kk","art. 415 i 416 k.c.","art. 233 § 1","art. 5 ustawy o ochronie konkurencji oraz art. 415 k.c.","art. 7 kpk w zw. z art. 410 kpk", "art. 58 § 2 Kodeksu cywilnego", "art. 30 ust. 1 pkt 2 KP"]:
        print(t, "→", pary(t))
    sys.exit()

def kod_z_aktu_prawnego(akt):
    if not akt:
        return None
    najlepszy = None
    for kod, rx in RX_AKTY:
        m = rx.search(akt)
        if m and "kodeks" in m.group(0).lower():
            if najlepszy is None or m.start() < najlepszy[0]:
                najlepszy = (m.start(), kod)
    return najlepszy[1] if najlepszy else "INNY"

def main():
    con = psycopg.connect("host=127.0.0.1 dbname=lex user=lex_budowa", row_factory=dict_row)
    cur = con.cursor()
    cur.execute("SET statement_timeout='120s'")
    cur.execute("SET default_transaction_read_only = on")
    cur.execute("SELECT id, orzeczenie_nr, pochodzenie, bramka, norma FROM pismiennictwo.teza WHERE norma IS NOT NULL AND norma <> ''")
    tezy = cur.fetchall()
    cur.execute("SELECT id, orzeczenie_nr, norma, akt_prawny, status, do_publikacji FROM pismiennictwo.autoteza WHERE norma IS NOT NULL")
    autotezy = cur.fetchall()
    # indeksy
    teza_para = collections.defaultdict(set)   # (num, akt) -> orzeczenia (wszystkie)
    teza_para_bramka = collections.defaultdict(set)
    teza_para_liczba = collections.Counter()
    teza_para_bez_aktu = collections.defaultdict(set)
    teza_para_pochodzenie = collections.defaultdict(lambda: collections.defaultdict(set))
    pary_tezy = {}
    for t in tezy:
        p = pary(t["norma"])
        pary_tezy[t["id"]] = p
        for num, akt in set(p):
            if akt is None:
                teza_para_bez_aktu[num].add(t["orzeczenie_nr"])
                continue
            teza_para[(num, akt)].add(t["orzeczenie_nr"])
            teza_para_liczba[(num, akt)] += 1
            teza_para_pochodzenie[(num, akt)][t["pochodzenie"]].add(t["orzeczenie_nr"])
            if t["bramka"] == "przeszla":
                teza_para_bramka[(num, akt)].add(t["orzeczenie_nr"])
    auto_para = collections.defaultdict(set)
    auto_para_pub = collections.defaultdict(set)
    for a in autotezy:
        p = pary(a["norma"])
        kod_ap = kod_z_aktu_prawnego(a["akt_prawny"])
        for num, akt in set(p):
            akt = akt or kod_ap
            auto_para[(num, akt)].add(a["orzeczenie_nr"])
            if a["do_publikacji"]:
                auto_para_pub[(num, akt)].add(a["orzeczenie_nr"])
    wynik = {}
    for zap, plik, akt, num, jid in CEL:
        d = json.load(open(f"/tmp/orz_norma/{plik.replace("art_", "art__", 1)}.json"))
        w = d["wyniki"][0]
        orz = w.get("orzeczenia", [])
        nry = [int(o["adres"].rsplit("/", 1)[1]) for o in orz]
        N = teza_para[(num, akt)]
        NB = teza_para_bramka[(num, akt)]
        NA = auto_para[(num, akt)]
        NAP = auto_para_pub[(num, akt)]
        suma = N | NA
        # orzeczenia z normą: przepis główny, stan tezy, duplikat, powołanie
        cur.execute("""SELECT o.nr, o.przepis_glowny_id, o.przepis_glowny_zrodlo, o.stan_tezy, o.duplikat_do,
                              EXISTS (SELECT 1 FROM orzecznictwo.powolanie p WHERE p.orzeczenie_nr=o.nr AND p.jednostka_id=%(j)s) AS powoluje
                       FROM orzecznictwo.orzeczenie o WHERE o.nr = ANY(%(n)s)""", {"j": jid, "n": list(suma)})
        info = {x["nr"]: x for x in cur.fetchall()}
        def rozklad(zbior):
            c = collections.Counter()
            for nr in zbior:
                x = info.get(nr)
                if x is None:
                    c["brak-w-orzeczeniu"] += 1; continue
                if x["przepis_glowny_id"] == jid:
                    c["pg=ten"] += 1
                elif x["przepis_glowny_id"] is None:
                    c["pg=brak"] += 1
                else:
                    c["pg=inny"] += 1
                if x["powoluje"]:
                    c["powolanie_ten"] += 1
                if x["duplikat_do"] is not None:
                    c["duplikat"] += 1
            return dict(c)
        # pozycje w porządku 13.2 pod przepisem głównym
        cur.execute(f"""SELECT nr, pozycja FROM (
                          SELECT o.nr, row_number() OVER (ORDER BY
                            CASE o.stan_tezy WHEN 'z-teza' THEN 0 WHEN 'z-autoteza' THEN 1 ELSE 2 END,
                            CASE o.organ WHEN 'TK' THEN 1 WHEN 'SN' THEN 2 WHEN 'NSA' THEN 3 WHEN 'TSUE' THEN 4 WHEN 'ETPCz' THEN 5 WHEN 'SA' THEN 6 WHEN 'WSA' THEN 7 WHEN 'SO' THEN 8 WHEN 'SR' THEN 9 WHEN 'KIO' THEN 10 WHEN 'inny' THEN 11 WHEN 'powszechny' THEN 12 ELSE 99 END,
                            o.cytowan DESC, o.data_orzeczenia DESC, o.nr) AS pozycja
                          FROM orzecznictwo.orzeczenie o WHERE o.przepis_glowny_id=%(j)s) q
                        WHERE nr = ANY(%(n)s) ORDER BY pozycja""", {"j": jid, "n": list(N)})
        pozycje = [x["pozycja"] for x in cur.fetchall()]
        cur.execute("""SELECT stan_tezy, przepis_glowny_zrodlo, count(*) ile FROM orzecznictwo.orzeczenie WHERE przepis_glowny_id=%(j)s GROUP BY 1,2 ORDER BY 1,2""", {"j": jid})
        pg_rozklad = [(x["stan_tezy"], x["przepis_glowny_zrodlo"], x["ile"]) for x in cur.fetchall()]
        cur.execute("""SELECT count(DISTINCT orzeczenie_nr) ile FROM orzecznictwo.powolanie WHERE jednostka_id=%(j)s""", {"j": jid})
        powolan = cur.fetchone()["ile"]
        # złożone orzeczenia — tezy z bazy
        cur.execute("""SELECT t.orzeczenie_nr, t.pochodzenie, t.postac, t.bramka, t.norma, t.duplikat_do, left(t.teza, 60) AS poczatek
                       FROM pismiennictwo.teza t WHERE t.orzeczenie_nr = ANY(%(n)s) ORDER BY t.orzeczenie_nr, t.postac, t.id""", {"n": nry})
        tz = collections.defaultdict(list)
        for x in cur.fetchall():
            tz[x["orzeczenie_nr"]].append(x)
        cur.execute("""SELECT o.nr, o.stan_tezy, o.przepis_glowny_zrodlo, o.organ, o.cytowan, o.duplikat_do,
                              EXISTS (SELECT 1 FROM pismiennictwo.autoteza a WHERE a.orzeczenie_nr=o.nr) AS ma_autoteze_tab
                       FROM orzecznictwo.orzeczenie o WHERE o.nr = ANY(%(n)s)""", {"n": nry})
        oi = {x["nr"]: x for x in cur.fetchall()}
        strona = []
        for o, nr in zip(orz, nry):
            rows = tz[nr]
            postaci = collections.Counter(r["postac"] for r in rows)
            poch = collections.Counter(r["pochodzenie"] for r in rows)
            norma_ten = any((num, akt) in set(pary(r["norma"] or "")) for r in rows)
            strona.append({
                "nr": nr, "sygn": o["sygnatura"], "organ": o["organ"], "stan_tezy": o["stan_tezy"],
                "pg_zrodlo": oi[nr]["przepis_glowny_zrodlo"], "cytowan": o["cytowan"],
                "tez_w_odp": len(o["tezy"]), "postaci": dict(postaci), "pochodzenie": dict(poch),
                "pierwsza_postac": rows[0]["postac"] if rows else None,
                "normy": sorted({r["norma"] for r in rows if r["norma"]})[:4],
                "norma_ten": norma_ten, "w_zbiorze_N": nr in N, "ma_autoteze_tab": oi[nr]["ma_autoteze_tab"],
                "duplikat_do": oi[nr]["duplikat_do"],
            })
        wynik[zap] = {
            "jednostka_id": jid, "orzeczen_razem_pg": w["orzeczen_razem"], "powolujacych_orzeczen": powolan,
            "pg_rozklad": pg_rozklad,
            "orz_w_odpowiedzi": len(orz),
            "z_teza_w_odpowiedzi": sum(1 for s in strona if s["tez_w_odp"] > 0),
            "z_teza_postac_teza": sum(1 for s in strona if s["postaci"].get("teza")),
            "tylko_fragment": sum(1 for s in strona if s["postaci"] and not s["postaci"].get("teza")),
            "pierwsza_fragment": sum(1 for s in strona if s["pierwsza_postac"] == "fragment-uzasadnienia"),
            "z_norma_ten_w_odpowiedzi": sum(1 for s in strona if s["norma_ten"]),
            "tez_z_norma_ten": teza_para_liczba[(num, akt)],
            "orzeczen_z_norma_ten_teza": len(N),
            "orzeczen_z_norma_ten_teza_bramka": len(NB),
            "wg_pochodzenia": {k: len(v) for k, v in teza_para_pochodzenie[(num, akt)].items()},
            "orzeczen_z_norma_ten_autoteza_tab": len(NA), "autoteza_tab_do_publikacji": len(NAP),
            "autoteza_tab_poza_teza": len(NA - N),
            "orzeczen_suma_teza_lub_autoteza": len(suma),
            "orzeczen_bez_aktu_ten_numer": len(teza_para_bez_aktu[num]),
            "rozklad_N": rozklad(N), "rozklad_NA_minus_N": rozklad(NA - N),
            "pozycje_N_pod_pg": {"ile": len(pozycje), "na_str1": sum(1 for p in pozycje if p <= 20),
                                 "pierwsze": pozycje[:10], "mediana": pozycje[len(pozycje)//2] if pozycje else None},
            "strona": strona,
        }
    json.dump(wynik, open("/tmp/orz_norma/wynik.json", "w"), ensure_ascii=False, indent=1, default=str)
    for zap, r in wynik.items():
        print(zap, {k: v for k, v in r.items() if k != "strona"})
    con.rollback()

if __name__ == "__main__" and (len(sys.argv) == 1):
    main()
