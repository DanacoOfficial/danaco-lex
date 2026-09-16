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
import glob
import json
import os
import re
import subprocess
import sys
import time

MODEL_DOMYSLNY = "/workspace/modele/pan-paragraf"
PARAMETRY = {"temperature": 0.3, "top_p": 0.9, "repetition_penalty": 1.07, "max_tokens": 700, "seed": 1}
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


ROZWAZANIA_START = re.compile(
    r"(Sąd\s+(Najwyższy|Apelacyjny|Okręgowy|Rejonowy|odwoławczy|Okręgowy\s+w\s+[A-ZŁŚŻ]\w+)?\s*(w\s+\w+\s+)?zważył[,:]?(\s+co\s+następuje)?"
    r"|Trybunał(\s+Konstytucyjny)?\s+zważył|Rozważania(\s+prawne)?|Ocena\s+prawna|Sąd\s+Najwyższy\s+stwierdził,?\s+co\s+następuje"
    r"|Krajowa\s+Izba\s+Odwoławcza\s+(zważyła|ustaliła\s+i\s+zważyła)|Izba\s+zważyła)", re.I)
UZASADNIENIE = re.compile(r"\bU\s*Z\s*A\s*S\s*A\s*D\s*N\s*I\s*E\s*N\s*I\s*E\b")
ROZSTRZYGNIECIE = re.compile(r"(postanowił|orzeka|orzekł|wyrokiem|postanawia)\s*:?\s*(.{10,400}?)(\.|\n\n|$)", re.I | re.S)
KOSZTY = re.compile(r"^.*\b(o kosztach|kosztów postępowania|kosztach procesu|art\.\s*98\b|art\.\s*102\b|koszty (zastępstwa|procesu|postępowania))\b.*$", re.I)
PRZYTOCZENIE = re.compile(r"^\s*(Zgodnie z|Stosownie do|W myśl|Według)\s+art\.\s*[\d\^¹²³]+[^,]{0,60},\s*[„\"]", re.I)
PRZYTOCZENIE2 = re.compile(r"^\s*(Art\.\s*[\d\^¹²³]+[a-z]?\.?\s*(§\s*\d+\.)?\s+[A-ZŁŚŻ]|„[^”]{80,}”\.?\s*$)")
WYKLADNIA = re.compile(r"(oznacza|należy rozumieć|przesłank|skutkuje|nie sposób przyjąć|należy uznać|wymaga|wyklucza|wynika z|nie może|stanowi)", re.I)


FAKTY = re.compile(r"(stan faktyczny|ustalił(a|o)? następując|W odpowiedzi na (pozew|apelację|skargę)|(Powód|Powódka|Pozwan\w*|Wnioskodawc\w*|Skarżąc\w*|Oskarżon\w*|Prokurator|Obrońca)\s+(wniósł|wniosła|wnieśli|domagał|domagała|zarzucił|zarzuciła|zaskarżył)|Apelację (wniósł|wniosła|wnieśli)|W apelacji|W skardze kasacyjnej zarzucono)", re.I)
DECYZJA = re.compile(r"(postanowił|postanawia|uchwalił|orzeka|orzekł|oddala|uwzględnia)\s*:", re.I)


def przygotuj_wejscie(tekst):
    """Wejscie do modelu wg Operatora (14.09 22:40): rozstrzygniecie jednym zdaniem + rozwazania prawne.

    Odcina czesc wstepna, ustalenia faktyczne i stanowiska stron, akapity kosztowe i dosłowne
    przytoczenia przepisow. Teksty bez akapitow dzielone na zdania, zeby filtr nie zjadal calosci.
    Zwraca (tekst, sposob), sposob zapisywany przy tezie.
    """
    m_uz = UZASADNIENIE.search(tekst)
    wstep = tekst[: m_uz.start()] if m_uz else tekst[:2500]
    m_r = ROZSTRZYGNIECIE.search(wstep)
    rozstrz = ("ROZSTRZYGNIĘCIE: " + re.sub(r"\s+", " ", m_r.group(2)).strip().rstrip(".") + ".") if m_r else ""
    m_roz = ROZWAZANIA_START.search(tekst, m_uz.end() if m_uz else 0)
    if m_roz:
        cialo, sposob = tekst[m_roz.end():], "rozwazania"
    elif m_uz:
        cialo, sposob = tekst[m_uz.end():], "uzasadnienie"
    else:
        m_d = DECYZJA.search(tekst)
        cialo, sposob = (tekst[m_d.end():], "od-rozstrzygniecia") if m_d else (tekst, "pelny-tekst")
    cialo = cialo.lstrip(" ,.:;\n")
    akapity = [a.strip() for a in re.split(r"\n\s*\n|\n(?=[A-ZŁŚŻ„(])", cialo) if a.strip()]
    czesci = []
    for a in akapity:
        # Akapit-olbrzym (tekst bez podzialu) rozbijamy na zdania.
        czesci += re.split(r"(?<=[.;])\s+(?=[A-ZŁŚŻ„])", a) if len(a) > 1500 else [a]
    zostaw = [c for c in czesci if not FAKTY.search(c) and not PRZYTOCZENIE.match(c) and not PRZYTOCZENIE2.match(c)
              and not (len(c) < 600 and KOSZTY.match(c))]
    wynik = "\n\n".join(zostaw)
    if len(wynik) < 400:
        wynik, sposob = cialo, sposob + "-filtr-za-mocny"
    return (rozstrz + "\n\n" + wynik).strip(), sposob


def dopasuj_do_okna(rekord, tokenizer, prompt_tokenow, okno):
    """Wejscie przygotowane; gdy nadal za dlugie — priorytet akapitow z czasownikami wykladniczymi."""
    budzet = okno - prompt_tokenow - PARAMETRY["max_tokens"] - ZAPAS_TOKENOW
    tekst, sposob = przygotuj_wejscie(rekord["tekst"])
    if len(tokenizer.encode(wejscie_uzytkownika(rekord, tekst))) <= budzet:
        return tekst, sposob
    akapity = tekst.split("\n\n")
    ranking = sorted(range(len(akapity)), key=lambda i: -len(WYKLADNIA.findall(akapity[i])))
    wybrane = set()
    for i in ranking:
        proba = "\n\n".join(akapity[j] for j in sorted(wybrane | {i}))
        if len(tokenizer.encode(wejscie_uzytkownika(rekord, proba))) > budzet:
            continue
        wybrane.add(i)
    return "\n\n".join(akapity[j] for j in sorted(wybrane)), sposob + "+skrocone-wykladnia"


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
    return odzyskaj_pola(odpowiedz)


def odzyskaj_pola(odpowiedz):
    """Odpowiedz ucieta albo z niezescapowanym cudzyslowem: pola wyciagane wprost z tekstu.

    Teza pisana jest przez model poprawnie, psuje sie tylko opakowanie JSON (limit tokenow,
    cudzyslow „[k]” w srodku). Przy scisle ucietej tezie flaga `teza-ucieta` informuje o tym.
    """
    import re
    m_j = re.search(r'"jednostka_redakcyjna"\s*:\s*"([^"]*)"', odpowiedz)
    m_a = re.search(r'"akt_prawny"\s*:\s*"([^"]*)"', odpowiedz)
    m_t = re.search(r'"teza"\s*:\s*"(.*?)(?:"\s*,\s*"liczba_znakow_tezy"|"\s*}|$)', odpowiedz, re.S)
    if not (m_j and m_t):
        return None
    teza = m_t.group(1).strip()
    dane = {"jednostka_redakcyjna": m_j.group(1), "akt_prawny": m_a.group(1) if m_a else "", "teza": teza,
            "_odzyskane": True, "_teza_ucieta": not re.search(r'"teza"\s*:\s*".*?"\s*,\s*"liczba_znakow_tezy"', odpowiedz, re.S)}
    return dane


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
    ap.add_argument("--paczka", required=True, nargs="+", help="jedna albo kilka paczek — model wczytywany raz")
    ap.add_argument("--porcje", default="1-10")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default=MODEL_DOMYSLNY)
    ap.add_argument("--prompt", default="/workspace/autotezy/prompt_systemowy.txt")
    ap.add_argument("--wyniki", default="/workspace/autotezy/wyniki")
    ap.add_argument("--okno", type=int, default=16384)
    ap.add_argument("--bez-myslenia", action="store_true", help="szablon rozmowy z enable_thinking=False (Qwen3.5)")
    ap.add_argument("--bez-obrazow", action="store_true", help="model wielomodalny bez wejścia obrazowego")
    ap.add_argument("--czuwaj", action="store_true", help="po paczkach czekaj na nowe pliki w katalogu paczek; koniec po pliku STOP")
    a = ap.parse_args()
    opcje_modelu = {"limit_mm_per_prompt": {"image": 0, "video": 0}} if a.bez_obrazow else {}
    opcje_rozmowy = {"chat_template_kwargs": {"enable_thinking": False}} if a.bez_myslenia else {}

    from vllm import LLM, SamplingParams

    prompt = open(a.prompt, encoding="utf-8").read()
    cfg = json.load(open(os.path.join(a.model, "config.json")))
    okno = min(a.okno, cfg.get("max_position_embeddings") or a.okno)
    print(f"paczek {len(a.paczka)}, okno {okno}, czuwanie {a.czuwaj}", flush=True)

    t0 = time.time()
    # Karty, na których przechwytywanie grafów CUDA nie mieści się w pamięci, dostają tryb eager
    # i mniejszy udział pamięci — ustawia to start_bieg.sh zmiennymi środowiska.
    llm = LLM(model=a.model, dtype="bfloat16", max_model_len=okno,
              gpu_memory_utilization=float(os.environ.get("DANACO_GPU_MEM", "0.92")),
              enforce_eager=os.environ.get("DANACO_EAGER") == "1",
              enable_prefix_caching=True, seed=PARAMETRY["seed"], **opcje_modelu)
    print(f"MODEL-ZALADOWANY w {time.time() - t0:.0f} s", flush=True)
    tok = llm.get_tokenizer()
    prompt_tokenow = len(tok.encode(prompt))
    sp = SamplingParams(**PARAMETRY)

    os.makedirs(a.wyniki, exist_ok=True)
    katalog_paczek = os.path.dirname(a.paczka[0]) or "."
    znacznik_czuwania = "CZUWA"
    zrobione, kolejka = set(), list(a.paczka)
    # Tryb czuwania trzyma model w pamięci karty: nowe paczki dogrywane do katalogu
    # (plik tymczasowy, potem przemianowanie) są przerabiane bez ponownego wczytania.
    while True:
        for sciezka in kolejka:
            if sciezka in zrobione:
                continue
            zrobione.add(sciezka)
            if os.path.exists(znacznik_czuwania):
                os.remove(znacznik_czuwania)
            wszystkie = [r for r in wczytaj_paczke(sciezka) if r["porcja"] in zakres_porcji(a.porcje)]
            if a.limit:
                wszystkie = wszystkie[: a.limit]
            # Zapis po kazdej porcji 100 orzeczen: awaria poda nie traci calej paczki, a porcja
            # juz zapisana jest pomijana przy wznowieniu.
            for nr_paczki, porcja_nr in sorted({(r["paczka"], r["porcja"]) for r in wszystkie}):
                plik_porcji = os.path.join(a.wyniki, f"tezy-{nr_paczki:04d}-{porcja_nr:02d}{'-test' if a.limit else ''}.jsonl")
                if os.path.exists(plik_porcji):
                    print(f"porcja {porcja_nr} juz zapisana — pomijam", flush=True)
                    continue
                rekordy = [r for r in wszystkie if (r["paczka"], r["porcja"]) == (nr_paczki, porcja_nr)]
                rozmowy, skrocone = [], []
                for r in rekordy:
                    tekst, skr = dopasuj_do_okna(r, tok, prompt_tokenow, okno)
                    skrocone.append(skr)
                    rozmowy.append([{"role": "system", "content": prompt},
                                    {"role": "user", "content": wejscie_uzytkownika(r, tekst)}])

                t1 = time.time()
                odp = [o.outputs[0].text for o in llm.chat(rozmowy, sp, use_tqdm=True, **opcje_rozmowy)]
                proby = [1] * len(rekordy)

                # Jedna ponowna generacja: wylacznie przy braku JSON albo dlugosci poza limitem.
                ponow, komunikaty = [], []
                for i, tekst in enumerate(odp):
                    dane = wytnij_json(tekst)
                    if dane is None:
                        ponow.append(i); komunikaty.append("Odpowiedź nie była poprawnym obiektem JSON. Zwróć wyłącznie jeden obiekt JSON zgodny ze schematem.")
                    # Decyzja Operatora 32: teza poza limitem dlugosci jest akceptowalna — bez ponownej generacji,
                    # tylko flaga. Ponowna proba zostaje wylacznie dla odpowiedzi, ktora nie jest JSON-em.
                    elif False and dane.get("status") != "BRAK_PODSTAWY" and not (LIMIT_MIN <= len(dane.get("teza") or "") <= LIMIT_MAX):
                        ponow.append(i); komunikaty.append(f"Pole „teza” ma {len(dane.get('teza') or '')} znaków, a wymagane jest 500–1100 znaków. Popraw tezę zgodnie z rozdziałem VI i zwróć wyłącznie obiekt JSON.")
                if ponow:
                    drugie = [rozmowy[i] + [{"role": "assistant", "content": odp[i]}, {"role": "user", "content": k}] for i, k in zip(ponow, komunikaty)]
                    for i, o in zip(ponow, llm.chat(drugie, sp, use_tqdm=True, **opcje_rozmowy)):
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
                              "proby": pr, "wejscie": skr, "model": os.path.basename(a.model.rstrip("/")),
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
                            if dane.get("_odzyskane"):
                                flagi.append("json-odzyskany")
                            if dane.get("_teza_ucieta"):
                                flagi.append("teza-ucieta")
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
                print(json.dumps({"paczka": nr_paczki, "porcja": porcja_nr, "rekordow": len(rekordy), "ponowionych": len(ponow), "czas_generacji_s": round(czas),
                                  "na_orzeczenie_s": round(czas / max(len(rekordy), 1), 2), **licz}, ensure_ascii=False), flush=True)
            print(f"PACZKA-GOTOWA {os.path.basename(sciezka)}", flush=True)
        if not a.czuwaj or os.path.exists(os.path.join(katalog_paczek, "STOP")):
            break
        kolejka = sorted(glob.glob(os.path.join(katalog_paczek, "paczka-*.jsonl.zst")))
        if not set(kolejka) - zrobione:
            if not os.path.exists(znacznik_czuwania):
                open(znacznik_czuwania, "w").write(dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
                print("CZUWA", flush=True)
            time.sleep(15)


if __name__ == "__main__":
    main()
