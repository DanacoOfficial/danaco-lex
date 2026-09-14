"""Etap 2 — skan świeżego indeksu Portalu Orzeczeń Sądów Powszechnych.

Indeks ma inny kształt niż baza zastana: sygnatura w polu `signature`, data w polu
`date` z godziną i strefą, sąd i wydział wyłącznie jako identyfikatory liczbowe
(`courtId`, `departmentId`), a nazwa sądu tylko w wyciągu treści (`excerpt`).
Nazwę sądu odczytujemy z wyciągu, bo bez niej nie da się przypiąć pozycji do jednostki
rejestru ani porównać jej z bazą zastaną przy spornej sygnaturze.
"""

import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import normalizuj_sygnature, rdzen_sygnatury  # noqa: E402

KATALOG_ZRODLA = "/danaco/projekty/danaco-lex/zrodla/orzeczenia/portal-ms-indeks"
KATALOG_WYNIKU = sys.argv[1] if len(sys.argv) > 1 else "/tmp/etap2"

# Nazwa sądu z wyciągu treści. Sądy powszechne piszą ją w nagłówku sentencji w pełnym
# brzmieniu urzędowym, razem z miejscowością, co wystarcza do dopasowania do rejestru.
RE_SAD_W_TRESCI = re.compile(
    r"(S[ąa]d\s+(?:Rejonowy|Okr[ęe]gowy|Apelacyjny)"
    r"(?:\s+(?:w|we|dla)\s+[A-ZŁŚŻŹĆŃÓĘĄ][\w\-\s]{2,60}?)?)"
    r"(?=\s+(?:[IVXLC]+\s+)?Wydzia[łl]|\s+w\s+sk[łl]adzie|,|\n|$)"
)
RE_WYDZIAL_W_TRESCI = re.compile(r"((?:[IVXLC]+)\s+Wydzia[łl]\s+[A-ZŁŚŻŹĆŃÓĘĄ][\w\-\s]{2,50}?)(?=\s+w\s+sk[łl]adzie|,|\n|$)")

# Rodzaj orzeczenia z pola `type` Portalu. „SENTENCE" to sentencja, „REASON" uzasadnienie.
RODZAJ_Z_TYPU = {
    "SENTENCE": "sentencja", "REASON": "uzasadnienie",
    "SENTENCE, REASON": "sentencja z uzasadnieniem",
}


def przetworz_plik(sciezka):
    nazwa = os.path.basename(sciezka)
    wyjscie = os.path.join(KATALOG_WYNIKU, nazwa)
    licznik = {"rekordow": 0, "uszkodzonych_json": 0, "z_teza": 0, "bez_sygnatury": 0,
               "bez_daty": 0, "sad_odczytany": 0, "wydzial_odczytany": 0}
    with open(sciezka, "rb") as we, open(wyjscie, "w", encoding="utf-8") as wy:
        for wiersz in we.read().split(b"\n"):
            if not wiersz.strip():
                continue
            try:
                rek = json.loads(wiersz.decode("utf-8", "replace"))
            except Exception:
                licznik["uszkodzonych_json"] += 1
                continue
            licznik["rekordow"] += 1

            syg = rek.get("signature") or ""
            syg_norm = normalizuj_sygnature(syg)
            if not syg_norm:
                licznik["bez_sygnatury"] += 1
            data = (rek.get("date") or "")[:10]
            if not re.fullmatch(r"(?:19|20)\d{2}-\d{2}-\d{2}", data):
                data = None
                licznik["bez_daty"] += 1

            wyciag = rek.get("excerpt") or ""
            m = RE_SAD_W_TRESCI.search(wyciag[:1500])
            sad = re.sub(r"\s+", " ", m.group(1)).strip() if m else None
            if sad:
                licznik["sad_odczytany"] += 1
            m = RE_WYDZIAL_W_TRESCI.search(wyciag[:1500])
            wydzial = re.sub(r"\s+", " ", m.group(1)).strip() if m else None
            if wydzial:
                licznik["wydzial_odczytany"] += 1

            teza = rek.get("thesis")
            if teza:
                licznik["z_teza"] += 1

            wy.write(json.dumps({
                "portal_id": rek.get("id"),
                "sygnatura": syg,
                "sygnatura_norm": syg_norm,
                "rdzen": rdzen_sygnatury(syg_norm),
                "data": data,
                "court_id": rek.get("courtId"),
                "department_id": rek.get("departmentId"),
                "sad": sad,
                "wydzial": wydzial,
                "rodzaj": RODZAJ_Z_TYPU.get(rek.get("type"), rek.get("type")),
                "ma_teze": bool(teza),
                "znakow_wyciagu": len(wyciag),
                "plik": f"portal-ms-indeks/{nazwa}",
            }, ensure_ascii=False) + "\n")
    return nazwa, licznik


def main():
    os.makedirs(KATALOG_WYNIKU, exist_ok=True)
    pliki = sorted(
        os.path.join(KATALOG_ZRODLA, n)
        for n in os.listdir(KATALOG_ZRODLA) if n.endswith(".jsonl")
    )
    sumy = {}
    with ProcessPoolExecutor(max_workers=16) as pula:
        for fut in as_completed([pula.submit(przetworz_plik, p) for p in pliki]):
            _nazwa, licznik = fut.result()
            for k, v in licznik.items():
                sumy[k] = sumy.get(k, 0) + v
    with open(os.path.join(KATALOG_WYNIKU, "_podsumowanie-etap2.json"), "w", encoding="utf-8") as f:
        json.dump(sumy, f, ensure_ascii=False, indent=1)
    print("PODSUMOWANIE", json.dumps(sumy, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
