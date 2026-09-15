#!/usr/bin/env python3
"""Generowanie autotez na podzie vGPU — vLLM offline, bez serwera HTTP.

Model ladowany raz, porcje po 100 orzeczen. Jedyna podstawa ponownej generacji to
dlugosc tezy poza 500-1100 znakow albo odpowiedz, ktora nie jest obiektem JSON
(decyzja Operatora z 14.09.2026: mamy za malo tez, zeby odrzucac). Pozostale
kontrole tylko oznaczaja teze flaga; nic nie jest wyrzucane.

Uzycie:
  python generuj_autotezy.py --paczka paczki/paczka-0001.jsonl.zst --porcje 1 --limit 1
  python generuj_autotezy.py --paczka paczki/paczka-0001.jsonl.zst --porcje 1-10
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time

MODEL_DOMYSLNY = "/workspace/modele/pan-paragraf"
PARAMETRY = {"temperature": 0.25, "top_p": 0.9, "repetition_penalty": 1.07, "max_tokens": 700, "seed": 1}
LIMIT_MIN, LIMIT_MAX = 500, 1100
ZAPAS_TOKENOW = 64

# Filtr depersonalizacji w brzmieniu podanym przez Operatora.
WZORCE_DEPERSONALIZACJI = {
    "oznaczenie-strony": re.compile(r"\b(powod(?:a|owi|em|zie)?|powód|pozwan\w*|oskarżon\w*|skarżąc\w*|wnioskodawc\w*|uczestni\w*)\b", re.I),
    "nazwa-sadu": re.compile(r"\bSąd(?:u|owi|em|zie)?\s+(Okręgow|Rejonow|Apelacyjn)\w*", re.I),
    "meta-tekst": re.compile(r"w niniejszej sprawie|zdaniem sądu", re.I),
    "sygnatura": re.compile(r"\b[IVXLC]+\s+[A-Za-z]+\s+\d+/\d+"),
    "kwota": re.compile(r"\d+[ ,.]\d*\s*zł"),
    "data": re.compile(r"\b\d{1,2}\s+(stycznia|lutego|marca|kwietnia|maja|czerwca|lipca|sierpnia|września|października|listopada|grudnia)\s+\d{4}|\b\d{1,2}\.\d{1,2}\.\d{2,4}\b", re.I),
}

# Poczatek czesci rozwazan prawnych — do skracania orzeczen dluzszych niz okno.
ROZWAZANIA = re.compile(r"(Sąd\s+(Najwyższy|Apelacyjny|Okręgowy|Rejonowy|Okręgowy\s+w\s+\w+)?\s*zważył|Trybunał\s+(Konstytucyjny\s+)?zważył|Rozważania|Ocena\s+prawna|Sąd\s+odwoławczy\s+zważył)", re.I)
UZASADNIENIE = re.compile(r"\bU\s*Z\s*A\s*S\s*A\s*D\s*N\s*I\s*E\s*N\s*I\s*E\b")


def wczytaj_paczke(sciezka):
    tekst = subprocess.run(["zstd", "-dc", sciezka], capture_output=True, check=True).stdout.decode("utf-8")
    return [json.loads(w) for w in tekst.split("\n") if w]


def zakres_porcji(tekst):
    if "-" in tekst:
        a, b = tekst.split("-")
        return set(range(int(a), int(b) + 1))
    return {int(x) for x in tekst.split(",")}


def wejscie_uzytkownika(rekord, tekst):
    return (f"METRYKA\norgan: {rekord['organ']}\nsąd: {rekord['sad']}\nsygnatura: {rekord['sygnatura']}\n"
            f"data: {rekord['data_wyroku']}\nrodzaj: {rekord['rodzaj']}\n\nTREŚĆ ORZECZENIA\n<<<\n{tekst}\n>>>")


def dopasuj_do_okna(rekord, tokenizer, prompt_tokenow, okno):
    """Orzeczenie za dlugie: sentencja w calosci + rozwazania prawne (wskazanie Operatora)."""
    budzet = okno - prompt_tokenow - PARAMETRY["max_tokens"] - ZAPAS_TOKENOW
    tekst = rekord["tekst"]
    if len(tokenizer.encode(wejscie_uzytkownika(rekord, tekst))) <= budzet:
        return tekst, False
    m_uz = UZASADNIENIE.search(tekst)
    sentencja = tekst[: m_uz.start()] if m_uz else tekst[:3000]
    m_roz = ROZWAZANIA.search(tekst, m_uz.end() if m_uz else 0)
    reszta = tekst[m_roz.start():] if m_roz else tekst[len(sentencja):]
    wynik = sentencja + "\n[… pominięto ustalenia faktyczne i stanowiska stron …]\n" + reszta
    # Przycinanie od konca rozwazan, az zmiesci sie w oknie.
    while len(tokenizer.encode(wejscie_uzytkownika(rekord, wynik))) > budzet and len(wynik) > 2000:
        wynik = wynik[: int(len(wynik) * 0.9)]
    return wynik, True


def wytnij_json(odpowiedz):
    """Pierwszy domkniety obiekt {...}; odporne na tekst przed i po obiekcie."""
    start = odpowiedz.find("{")
    while start != -1:
        glebokosc, w_ciagu, ucieczka = 0, False, False
        for i in range(start, len(odpowiedz)):
            z = odpowiedz[i]
            if w_ciagu:
                if ucieczka:
                    ucieczka = False
                elif z == "\\":
                    ucieczka = True
                elif z == '"':
                    w_ciagu = False
            elif z == '"':
                w_ciagu = True
            elif z == "{":
                glebokosc += 1
            elif z == "}":
                glebokosc -= 1
                if glebokosc == 0:
                    try:
                        return json.loads(odpowiedz[start:i + 1])
                    except json.JSONDecodeError:
                        break
        start = odpowiedz.find("{", start + 1)
    return None


def slowa(tekst):
    return re.findall(r"\w+", tekst.lower())


def ngramy(lista, n=8):
    return {tuple(lista[i:i + n]) for i in range(len(lista) - n + 1)}


def warianty_jednostki(jednostka):
    """art. 385^1 w tekscie bywa jako 385¹, 3851 albo 385(1); porownanie bez spacji i wielkosci liter."""
    rdzen = re.split(r"\s+w\s+zw\.", jednostka)[0].strip()
    podstawowy = rdzen.lower().replace(" ", "")
    indeksy = {"^1": "¹", "^2": "²", "^3": "³", "^4": "⁴", "^5": "⁵", "^6": "⁶", "^7": "⁷", "^8": "⁸", "^9": "⁹"}
    warianty = {podstawowy}
    for k, v in indeksy.items():
        if k in podstawowy:
            warianty |= {podstawowy.replace(k, v), podstawowy.replace(k, k[1]), podstawowy.replace(k, f"({k[1]})")}
    return warianty


def ocen(dane, rekord):
    flagi = []
    if dane.get("status") == "BRAK_PODSTAWY":
        return "BRAK_PODSTAWY", flagi
    teza = dane.get("teza") or ""
    for nazwa, wzorzec in WZORCE_DEPERSONALIZACJI.items():
        if wzorzec.search(teza):
            flagi.append("depersonalizacja:" + nazwa)
    if ngramy(slowa(teza)) & ngramy(slowa(rekord["tekst"])):
        flagi.append("cytat-8-wyrazow")
    jednostka = dane.get("jednostka_redakcyjna") or ""
    tekst_bez_spacji = rekord["tekst"].lower().replace(" ", "")
    if not jednostka or not any(w in tekst_bez_spacji for w in warianty_jednostki(jednostka)):
        flagi.append("jednostka-niezakotwiczona")
    for pole in ("jednostka_redakcyjna", "akt_prawny", "teza"):
        if not dane.get(pole):
            flagi.append("brak-pola:" + pole)
    return "gotowa", flagi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paczka", required=True)
    ap.add_argument("--porcje", default="1-10")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default=MODEL_DOMYSLNY)
    ap.add_argument("--prompt", default="/workspace/autotezy/prompt_systemowy.txt")
    ap.add_argument("--wyniki", default="/workspace/autotezy/wyniki")
    ap.add_argument("--okno", type=int, default=16384)
    a = ap.parse_args()

    from vllm import LLM, SamplingParams

    prompt = open(a.prompt, encoding="utf-8").read()
    rekordy = [r for r in wczytaj_paczke(a.paczka) if r["porcja"] in zakres_porcji(a.porcje)]
    if a.limit:
        rekordy = rekordy[: a.limit]
    cfg = json.load(open(os.path.join(a.model, "config.json")))
    okno = min(a.okno, cfg.get("max_position_embeddings") or a.okno)
    print(f"rekordow {len(rekordy)}, okno {okno}", flush=True)

    t0 = time.time()
    llm = LLM(model=a.model, dtype="bfloat16", max_model_len=okno, gpu_memory_utilization=0.92,
              enable_prefix_caching=True, seed=PARAMETRY["seed"])
    print(f"MODEL-ZALADOWANY w {time.time() - t0:.0f} s", flush=True)
    tok = llm.get_tokenizer()
    prompt_tokenow = len(tok.encode(prompt))
    sp = SamplingParams(**PARAMETRY)

    os.makedirs(a.wyniki, exist_ok=True)
    nr_paczki = rekordy[0]["paczka"] if rekordy else 0
    rozmowy, skrocone = [], []
    for r in rekordy:
        tekst, skr = dopasuj_do_okna(r, tok, prompt_tokenow, okno)
        skrocone.append(skr)
        rozmowy.append([{"role": "system", "content": prompt},
                        {"role": "user", "content": wejscie_uzytkownika(r, tekst)}])

    t1 = time.time()
    odp = [o.outputs[0].text for o in llm.chat(rozmowy, sp, use_tqdm=True)]
    proby = [1] * len(rekordy)

    # Jedna ponowna generacja: wylacznie przy braku JSON albo dlugosci poza limitem.
    ponow, komunikaty = [], []
    for i, tekst in enumerate(odp):
        dane = wytnij_json(tekst)
        if dane is None:
            ponow.append(i); komunikaty.append("Odpowiedź nie była poprawnym obiektem JSON. Zwróć wyłącznie jeden obiekt JSON zgodny ze schematem.")
        elif dane.get("status") != "BRAK_PODSTAWY" and not (LIMIT_MIN <= len(dane.get("teza") or "") <= LIMIT_MAX):
            ponow.append(i); komunikaty.append(f"Pole „teza” ma {len(dane.get('teza') or '')} znaków, a wymagane jest 500–1100 znaków. Popraw tezę zgodnie z rozdziałem VI i zwróć wyłącznie obiekt JSON.")
    if ponow:
        drugie = [rozmowy[i] + [{"role": "assistant", "content": odp[i]}, {"role": "user", "content": k}] for i, k in zip(ponow, komunikaty)]
        for i, o in zip(ponow, llm.chat(drugie, sp, use_tqdm=True)):
            odp[i] = o.outputs[0].text
            proby[i] = 2
    czas = time.time() - t1

    teraz = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    pliki = {}
    licz = {"gotowa": 0, "BRAK_PODSTAWY": 0, "blad-formatu": 0, "poza-limitem": 0, "z-flagami": 0}
    for r, tekst, pr, skr in zip(rekordy, odp, proby, skrocone):
        dane = wytnij_json(tekst)
        wiersz = {"danaco_id": r["danaco_id"], "paczka": r["paczka"], "porcja": r["porcja"], "pozycja": r["pozycja"],
                  "organ": r["organ"], "sygnatura": r["sygnatura"], "data_wyroku": r["data_wyroku"],
                  "proby": pr, "wejscie_skrocone": skr, "model": os.path.basename(a.model.rstrip("/")),
                  "parametry": PARAMETRY, "wygenerowano": teraz, "surowa_odpowiedz": tekst}
        if dane is None:
            wiersz.update(status="blad-formatu", flagi=["do-przegladu-recznego"])
            licz["blad-formatu"] += 1
        else:
            status, flagi = ocen(dane, r)
            if status == "gotowa":
                dl = len(dane.get("teza") or "")
                if dane.get("liczba_znakow_tezy") != dl:
                    flagi.append("liczba-znakow-nadpisana")
                if not (LIMIT_MIN <= dl <= LIMIT_MAX):
                    flagi += ["poza-limitem", "do-przegladu-recznego"]
                    licz["poza-limitem"] += 1
                wiersz.update(jednostka_redakcyjna=dane.get("jednostka_redakcyjna"), akt_prawny=dane.get("akt_prawny"),
                              teza=dane.get("teza"), liczba_znakow_tezy=dl, liczba_znakow_modelu=dane.get("liczba_znakow_tezy"))
            else:
                wiersz.update(powod=dane.get("powod"))
            wiersz.update(status=status, flagi=flagi)
            licz[status] += 1
            licz["z-flagami"] += 1 if [f for f in flagi if f != "liczba-znakow-nadpisana"] else 0
        pliki.setdefault(r["porcja"], []).append(wiersz)

    for porcja, wiersze in sorted(pliki.items()):
        nazwa = os.path.join(a.wyniki, f"tezy-{nr_paczki:04d}-{porcja:02d}{'-test' if a.limit else ''}.jsonl")
        with open(nazwa + ".part", "w", encoding="utf-8") as f:
            for w in sorted(wiersze, key=lambda x: x["pozycja"]):
                f.write(json.dumps(w, ensure_ascii=False) + "\n")
        os.replace(nazwa + ".part", nazwa)
    print(json.dumps({"rekordow": len(rekordy), "ponowionych": len(ponow), "czas_generacji_s": round(czas),
                      "na_orzeczenie_s": round(czas / max(len(rekordy), 1), 2), **licz}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
