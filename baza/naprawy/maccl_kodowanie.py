#!/usr/bin/env python-lex
"""Naprawa kodowania MacCE mis-decoded jako mac_roman w akty.akt_tekst i akty.brzmienie.

Model uszkodzenia: tekst pochodzi z bajtow MacCE (Mac Central European) blednie
zdekodowanych dekoderem mac_roman. Odwrocenie: tekst.encode('mac_roman').decode('mac_centeuro').

Rozroznienie:
 - odwracalne  -> cala tresc koduje sie w mac_roman i po dekodowaniu mac_centeuro
                  znikaja markery MacCE, a pojawiaja sie polskie znaki diakrytyczne;
 - nieodwracalne (MIESZANE/utracone) -> encode('mac_roman') zawodzi (w tekscie sa juz
                  poprawne polskie litery lub bajty zgubione przy ladowaniu) -> odlozyc.

Tryby: skan (tylko raport), kopia (zbuduj tabele cofniecia), napraw (UPDATE partiami).
"""
import sys, argparse, datetime, json

# Znaki bedace niepodwazalna sygnatura uszkodzenia MacCE w polskim tekscie prawnym.
# Ich obecnosc oznacza uszkodzenie (nie wystepuja w poprawnej polszczyznie).
STRONG = set("∏Ê˝")           # ∏(ł) Ê(ś) ˝(ż)
# Dodatkowe markery MacCE (wspomagajace, mniej jednoznaczne, ale w kontekscie polskim = uszkodzenie).
WEAK = set("´Ñ¸ê")        # ´(ę) Ñ(Ą) ¸ ê
MARKERS = STRONG | WEAK
POLISH = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")

def naprawa(t):
    """Zwraca (poprawiony_tekst | None, powod). None => nieodwracalne."""
    if not t:
        return None, "pusty"
    if not any(c in MARKERS for c in t):
        return None, "brak-markerow"
    ma_polskie = any(c in POLISH for c in t)
    ma_strong = any(c in STRONG for c in t)
    try:
        raw = t.encode("mac_roman")
    except UnicodeEncodeError:
        # Tekst zawiera znaki spoza mac_roman -> nie powstal przez mis-decode mac_roman.
        if ma_polskie and not ma_strong:
            return None, "nie-uszkodzony"          # poprawna polszczyzna + zabladzony marker
        return None, "nieodwracalny-utrata-bajtow"  # brak polskich liter, bajty zgubione
    fixed = raw.decode("mac_centeuro", errors="strict")
    if fixed == t:
        return None, "brak-zmiany"
    # walidacja: markery znikly i przybylo polskich diakrytykow
    if any(c in STRONG for c in fixed):
        return None, "markery-po-naprawie"
    if not any(c in POLISH for c in fixed):
        return None, "brak-polskich-po-naprawie"
    return fixed, "ok"

def pw(u):
    for l in open("/danaco/uzytkownik/danaco-root/.pgpass"):
        p = l.rstrip("\n").split(":")
        if len(p) == 5 and p[3] == u:
            return p[4]
    raise SystemExit("brak hasla w .pgpass dla "+u)

def polacz():
    import psycopg
    return psycopg.connect(host="127.0.0.1", port=5432, dbname="lex",
                           user="lex_budowa", password=pw("lex_budowa"))

LOG = "/danaco/projekty/danaco-lex/dzienniki/AGENT-maccl.log"
def log(msg):
    s = f"[{datetime.datetime.now():%F %T}] {msg}"
    with open(LOG, "a") as f:
        f.write(s+"\n")
    print(s, flush=True)

TABELE = {
    "akt_tekst": ("akty.akt_tekst", "akt_id"),
    "brzmienie": ("akty.brzmienie", "id"),
}

def skan(tabela):
    tab, pk = TABELE[tabela]
    conn = polacz(); cur = conn.cursor("kur_"+tabela)
    cur.itersize = 2000
    like = " or ".join("tekst like %s" for _ in MARKERS)
    cur.execute(f"select {pk}, tekst from {tab} where tekst is not null and ({like})",
                tuple("%"+m+"%" for m in MARKERS))
    stat = {"markerowe":0, "ok":0}
    powody = {}
    probki = []
    for rid, t in cur:
        stat["markerowe"] += 1
        fixed, powod = naprawa(t)
        powody[powod] = powody.get(powod, 0) + 1
        if fixed is not None:
            stat["ok"] += 1
            if len(probki) < 8:
                probki.append((rid, t[:80], fixed[:80]))
    conn.close()
    log(f"SKAN {tabela}: wierszy z markerami={stat['markerowe']} naprawialnych={stat['ok']}")
    for p, c in sorted(powody.items(), key=lambda x:-x[1]):
        log(f"    powod {p}: {c}")
    for rid, a, b in probki:
        log(f"    PROBKA {tabela}#{rid}\n       PRZED: {a!r}\n       PO   : {b!r}")
    return stat, powody

KOPIA = "naprawy.tekst_przed_maccl_20260915"
REJESTR = "naprawy.maccl_bieg_20260915"

def przygotuj():
    conn = polacz(); cur = conn.cursor()
    cur.execute(f"""
        create table if not exists {KOPIA} (
            tabela      text   not null,
            wiersz_id   bigint not null,
            akt_id      bigint,
            jednostka_id bigint,
            tekst_przed text   not null,
            dl_przed    int    not null,
            zapisano    timestamptz not null default now(),
            cofnieto    timestamptz,
            primary key (tabela, wiersz_id)
        )""")
    cur.execute(f"""
        create table if not exists {REJESTR} (
            id bigserial primary key,
            tabela text, partia int, wierszy int,
            od_id bigint, do_id bigint, ts timestamptz default now()
        )""")
    conn.commit(); conn.close()
    log(f"PRZYGOTUJ: tabele {KOPIA}, {REJESTR} gotowe")

def _ref_ids(tabela, rid, t):
    # zwraca (akt_id, jednostka_id) do celow referencyjnych w kopii
    if tabela == "akt_tekst":
        return rid, None
    return None, None  # brzmienie: jednostka_id dobierany w SQL zbiorczo

def napraw(tabela, limit_wierszy=None, partia=500):
    tab, pk = TABELE[tabela]
    czyt = polacz(); kur = czyt.cursor("czyt_"+tabela); kur.itersize = 1000
    zap = polacz(); zc = zap.cursor()
    like = " or ".join("tekst like %s" for _ in MARKERS)
    q = f"select {pk}, tekst from {tab} where tekst is not null and ({like}) order by {pk}"
    kur.execute(q, tuple("%"+m+"%" for m in MARKERS))
    bufor = []      # (rid, przed, po)
    npartii = 0; nwierszy = 0; ndefer = 0
    def flush():
        nonlocal npartii, nwierszy
        if not bufor: return
        npartii += 1
        # kopia cofniecia (idempotentnie: pomin juz zapisane)
        for rid, przed, po in bufor:
            aid = rid if tabela == "akt_tekst" else None
            zc.execute(
                f"insert into {KOPIA}(tabela,wiersz_id,akt_id,jednostka_id,tekst_przed,dl_przed) "
                f"values(%s,%s,%s,(select jednostka_id from akty.brzmienie where id=%s),%s,%s) "
                f"on conflict (tabela,wiersz_id) do nothing",
                (tabela, rid, aid, rid if tabela=="brzmienie" else None, przed, len(przed)))
            zc.execute(f"update {tab} set tekst=%s where {pk}=%s", (po, rid))
        zc.execute(f"insert into {REJESTR}(tabela,partia,wierszy,od_id,do_id) values(%s,%s,%s,%s,%s)",
                   (tabela, npartii, len(bufor), bufor[0][0], bufor[-1][0]))
        zap.commit()
        nwierszy += len(bufor)
        if npartii % 20 == 0:
            log(f"NAPRAW {tabela}: partia {npartii}, naprawiono {nwierszy} (ost. id {bufor[-1][0]})")
        bufor.clear()
    for rid, t in kur:
        fixed, powod = naprawa(t)
        if fixed is None:
            if powod == "nieodwracalny-utrata-bajtow":
                ndefer += 1
            continue
        bufor.append((rid, t, fixed))
        if len(bufor) >= partia:
            flush()
            if limit_wierszy and nwierszy >= limit_wierszy:
                break
    flush()
    czyt.close(); zap.close()
    log(f"NAPRAW {tabela}: KONIEC partii={npartii} naprawiono={nwierszy} nieodwracalnych(utrata)={ndefer}")
    return nwierszy, ndefer

def cofnij(tabela, limit=None):
    tab, pk = TABELE[tabela]
    conn = polacz(); cur = conn.cursor(); wr = conn.cursor()
    lim = f"limit {int(limit)}" if limit else ""
    cur.execute(f"select wiersz_id, tekst_przed from {KOPIA} where tabela=%s and cofnieto is null order by wiersz_id {lim}", (tabela,))
    rows = cur.fetchall(); n = 0
    for rid, przed in rows:
        wr.execute(f"update {tab} set tekst=%s where {pk}=%s", (przed, rid))
        wr.execute(f"update {KOPIA} set cofnieto=now() where tabela=%s and wiersz_id=%s", (tabela, rid))
        n += 1
    conn.commit(); conn.close()
    log(f"COFNIJ {tabela}: przywrocono {n} wierszy z kopii")
    return n

def odloz_nieodwracalne():
    """Zapis wykazu aktow z nieodwracalna utrata bajtow do JSON (do ponownego pobrania)."""
    wyk = {"opis": "MacCE nieodwracalne (utrata bajtow przy ladowaniu) - do ponownego pobrania ze zrodla",
           "data": "2026-09-15", "akt_tekst": [], "brzmienie": []}
    for tabela in TABELE:
        tab, pk = TABELE[tabela]
        conn = polacz(); cur = conn.cursor(name="kn_"+tabela); cur.itersize=1000
        like = " or ".join("tekst like %s" for _ in MARKERS)
        cur.execute(f"select {pk},tekst from {tab} where tekst is not null and ({like})",
                    tuple("%"+m+"%" for m in MARKERS))
        for rid, t in cur:
            _, powod = naprawa(t)
            if powod == "nieodwracalny-utrata-bajtow":
                wyk[tabela].append(rid)
        conn.close()
    path = "/danaco/projekty/danaco-lex/dzienniki/MACCL-nieodwracalne-do-pobrania.json"
    with open(path, "w") as f:
        json.dump(wyk, f, ensure_ascii=False, indent=1)
    log(f"ODLOZ: nieodwracalne akt_tekst={len(wyk['akt_tekst'])} brzmienie={len(wyk['brzmienie'])} -> {path}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("tryb", choices=["skan","przygotuj","napraw","cofnij","odloz"])
    ap.add_argument("--tabela", choices=list(TABELE)+["obie"], default="obie")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()
    tabele = list(TABELE) if a.tabela == "obie" else [a.tabela]
    if a.tryb == "skan":
        for t in tabele: skan(t)
    elif a.tryb == "przygotuj":
        przygotuj()
    elif a.tryb == "napraw":
        for t in tabele: napraw(t, limit_wierszy=a.limit)
    elif a.tryb == "cofnij":
        for t in tabele: cofnij(t, limit=a.limit)
    elif a.tryb == "odloz":
        odloz_nieodwracalne()
