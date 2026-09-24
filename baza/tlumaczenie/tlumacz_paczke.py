#!/usr/bin/env python3
"""Tłumaczy jedną paczkę na serwerze modelu (vLLM, API zgodne z OpenAI) — z wznowieniem po przerwie.

Każdy fragment każdego dokumentu idzie jednym zapytaniem ze strumieniem odpowiedzi: pośrednik
RunPod zrywa zapytanie, w którym przez 100 s nic nie płynie, a strumień płynie cały czas.
Wynik dokumentu zapisuje się dopiero, gdy przetłumaczone są wszystkie jego fragmenty — przerwany
bieg wznawia się od dokumentów bez wyniku, niczego nie tłumacząc drugi raz.

Przekład, który model uciął na limicie długości, jest ponawiany na połówkach fragmentu; przekład
zapętlony (ten sam kawałek tekstu powtarzany) — ponawiany z karą za powtórzenia. Dokument, którego
nie udało się przetłumaczyć, idzie do pliku błędów z powodem, a nie do wyniku.

    python-lex baza/tlumaczenie/tlumacz_paczke.py --paczka 1 [--rownolegle 48] [--zamknij-po]
    python-lex baza/tlumaczenie/tlumacz_paczke.py --paczka 1 --adres URL --klucz KLUCZ   # np. atrapa
"""
from __future__ import annotations

import argparse
import http.client
import json
import re
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pody

JEZYKI = {"en": "English", "fr": "French", "de": "German", "uk-ru": "Ukrainian or Russian",
          "az": "Azerbaijani", "ro": "Romanian", "hy": "Armenian", "ka": "Georgian"}
# Przekład z języka, którego model polski nie zna (ukraiński, azerski, ormiański…), idzie przez
# angielski: najpierw model wielojęzyczny na angielski, potem przekład na polski jak zwykle.
ZASADY_EN = """You are a professional legal translator. Translate the user's text from {jezyk} into English.
Rules:
- Translate everything, completely and faithfully. Do not summarize, shorten, omit, explain or add anything.
- Output ONLY the English translation — no comments, notes or headings of your own.
- Keep the structure exactly: paragraph numbers, headings, lists, line breaks between paragraphs.
- Keep names of persons and places, case and application numbers, dates, amounts and citations exact;
  write names of Polish persons, courts and places in their original Polish spelling.
- The text is a judgment or decision of the European Court of Human Rights: use the Court's official
  English terminology (applicant, Government, the Court, the Convention, just satisfaction).
- Plain text only: no Markdown."""
ZASADY = """You are a professional legal translator. Translate the user's text from {jezyk} into Polish.
Rules:
- Translate everything, completely and faithfully. Do not summarize, shorten, omit, explain or add anything.
- Every sentence of the output must be Polish. Passages that are already in Polish stay as they are;
  every passage in another language is translated — never copy a foreign sentence into the output.
- Output ONLY the Polish translation — no comments, notes, headings or quotation marks of your own.
- Keep the structure exactly: paragraph numbers, headings, lists, line breaks between paragraphs, footnote markers.
- Keep names of persons and places, case and application numbers, dates, amounts and citations of provisions exact.
- Do not translate bibliographic references (authors, titles of cited works, journals, pages) — copy them unchanged.
- Use established Polish legal terminology and natural, grammatical Polish sentences.
- Write every Polish letter with its diacritic (ą, ć, ę, ł, ń, ó, ś, ź, ż) — e.g. Rząd, Rządowi, Trybunał.
- Plain text only: no Markdown, no bold or italics, no trailing spaces."""
SLOWNIK = {
    "etpcz": """Terminology (European Court of Human Rights): European Court of Human Rights / Cour européenne des droits
de l'homme → Europejski Trybunał Praw Człowieka; applicant / requérant(e) → skarżący (skarżąca);
respondent Government / Gouvernement défendeur → pozwany Rząd; sitting as a Committee composed of → zasiadając jako Komitet
w składzie; sitting as a Chamber composed of → zasiadając jako Izba w składzie; Having regard to → uwzględniając;
Having deliberated, decides as follows → po naradzie postanawia, co następuje; was represented by → był reprezentowany przez;
was communicated to the Government → została zakomunikowana Rządowi; judges → sędziowie;
Government / Gouvernement → Rząd; the Court / la Cour → Trybunał; Grand Chamber → Wielka Izba; Chamber → Izba;
Section → Sekcja; Committee → Komitet; Registrar → Kanclerz; Section Registrar → Kanclerz Sekcji;
Deputy Section Registrar → Zastępca Kanclerza Sekcji; President → Przewodniczący; the Convention → Konwencja;
Article 6 § 1 of the Convention → art. 6 ust. 1 Konwencji; Protocol No. 1 → Protokół nr 1;
just satisfaction → słuszne zadośćuczynienie; non-pecuniary damage → szkoda niemajątkowa;
pecuniary damage → szkoda majątkowa; costs and expenses → koszty i wydatki; friendly settlement → ugoda;
unilateral declaration → jednostronna deklaracja; struck out of the list → skreślona z listy spraw;
inadmissible → niedopuszczalna; manifestly ill-founded → w sposób oczywisty nieuzasadniona;
exhaustion of domestic remedies → wyczerpanie krajowych środków odwoławczych;
THE FACTS / EN FAIT → FAKTY; THE LAW / EN DROIT → PRAWO; COMPLAINT(S) / GRIEF(S) → ZARZUT(Y);
FOR THESE REASONS, THE COURT UNANIMOUSLY / PAR CES MOTIFS, LA COUR, À L'UNANIMITÉ → Z TYCH PRZYCZYN TRYBUNAŁ JEDNOGŁOŚNIE;
Done in English, and notified in writing on → Sporządzono w języku angielskim i obwieszczono na piśmie dnia;
DECISION → DECYZJA; JUDGMENT → WYROK; three months → trzy miesiące (within three months → w terminie trzech miesięcy);
simple interest → odsetki zwykłe; marginal lending rate of the European Central Bank → stopa kredytu marginalnego
Europejskiego Banku Centralnego; default period → okres zwłoki; percentage points → punkty procentowe;
The Government respectfully suggest → Rząd z szacunkiem sugeruje; guarded centre for aliens → strzeżony ośrodek dla
cudzoziemców; length of proceedings → przewlekłość postępowania; detention on remand → tymczasowe aresztowanie;
[GC] → [WI]; ECHR (in citations) → ETPCz.""",
    "tsue": """Terminology (EU law): Court of Justice → Trybunał Sprawiedliwości; General Court → Sąd;
Advocate General → rzecznik generalny; preliminary ruling → orzeczenie w trybie prejudycjalnym;
Member State → państwo członkowskie; Commission → Komisja; Council → Rada; European Parliament → Parlament Europejski;
Regulation → rozporządzenie; Directive → dyrektywa; Decision → decyzja; Official Journal → Dziennik Urzędowy.""",
}
W_POWTORZENIE = re.compile(r"(.{30,200}?)\1{5,}", re.DOTALL)
# Qwen wtrąca czasem wyraz chiński („W见证 tego”) — taki przekład idzie do ponowienia.
W_CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")


def kategoria(dok_id: str) -> str:
    if "europejski-trybunal-praw-czlowieka" in dok_id:
        return "etpcz"
    if "trybunal-sprawiedliwosci-ue" in dok_id or "unii-europejskiej" in dok_id:
        return "tsue"
    return "ogolna"


def zasady(dok: dict, na_jezyk: str = "pl") -> str:
    if na_jezyk == "en":
        return ZASADY_EN.format(jezyk=JEZYKI.get(dok["jezyk"], dok["jezyk"]))
    tekst = ZASADY.format(jezyk=JEZYKI.get(dok["jezyk"], "English"))
    slownik = SLOWNIK.get(kategoria(dok["id"]))
    return tekst + ("\n" + slownik if slownik else "")


class Serwer:
    def __init__(self, adres: str, klucz: str) -> None:
        u = urllib.parse.urlparse(adres)
        self.https = u.scheme == "https"
        self.host = u.netloc
        self.klucz = klucz

    def tlumacz(self, system: str, tekst: str, kara: float, temperatura: float = 0.1) -> tuple[str, str]:
        """Jedno zapytanie ze strumieniem. Zwraca (przekład, finish_reason)."""
        cialo = {
            "model": pody.NAZWA_MODELU,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": tekst}],
            "temperature": temperatura,
            "top_p": 0.9,
            "repetition_penalty": kara,
            "max_tokens": min(8192, int(len(tekst) * 0.6) + 400),
            "stream": True,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        klasa = http.client.HTTPSConnection if self.https else http.client.HTTPConnection
        pol = klasa(self.host, timeout=180)
        try:
            pol.request("POST", "/v1/chat/completions", body=json.dumps(cialo).encode("utf-8"),
                        headers={"Content-Type": "application/json",
                                 "Authorization": f"Bearer {self.klucz}",
                                 "User-Agent": pody.PODPIS})
            odp = pol.getresponse()
            if odp.status != 200:
                raise RuntimeError(f"HTTP {odp.status}: {odp.read()[:300]!r}")
            czesci, powod = [], ""
            for surowy in odp:
                wiersz = surowy.decode("utf-8", errors="replace").strip()
                if not wiersz.startswith("data:"):
                    continue
                dane = wiersz[5:].strip()
                if dane == "[DONE]":
                    break
                wybor = json.loads(dane)["choices"][0]
                czesci.append(wybor.get("delta", {}).get("content") or "")
                powod = wybor.get("finish_reason") or powod
            return "".join(czesci), powod
        finally:
            pol.close()


def polowki(tekst: str) -> tuple[str, str]:
    """Dzieli fragment na dwie części na granicy akapitu, wiersza albo zdania najbliżej środka."""
    srodek = len(tekst) // 2
    for wzor in (r"\n\s*\n", r"\n", r"(?<=[.!?;])\s+"):
        granice = [m.end() for m in re.finditer(wzor, tekst)]
        if granice:
            g = min(granice, key=lambda x: abs(x - srodek))
            if 0 < g < len(tekst):
                return tekst[:g].rstrip(), tekst[g:].lstrip()
    return tekst[:srodek], tekst[srodek:]


def przetlumacz(serwer: Serwer, system: str, tekst: str, glebokosc: int = 0) -> str:
    kara, temperatura, ostatni = 1.03, 0.1, ""
    for proba in range(8):
        try:
            wynik, powod = serwer.tlumacz(system, tekst, kara, temperatura)
        except (OSError, http.client.HTTPException, RuntimeError, ValueError, KeyError) as blad:
            ostatni = str(blad)
            print(f"ponowienie {proba + 1}: {ostatni[:160]}", file=sys.stderr, flush=True)
            time.sleep(min(60, 2 ** proba))
            continue
        if powod == "length":
            if glebokosc >= 4 or len(tekst) < 400:
                raise RuntimeError("przekład ucięty na limicie długości nawet po podziale")
            a, b = polowki(tekst)
            return przetlumacz(serwer, system, a, glebokosc + 1) + "\n\n" + \
                przetlumacz(serwer, system, b, glebokosc + 1)
        if W_POWTORZENIE.search(wynik):
            kara, ostatni = 1.12, "przekład zapętlony"
            continue
        if not wynik.strip():
            ostatni = "pusty przekład"
            continue
        if W_CJK.search(wynik) and not W_CJK.search(tekst):
            temperatura, ostatni = 0.4, "pismo chińskie w przekładzie"
            continue
        return wynik.strip()
    raise RuntimeError(f"nieudane po 8 próbach: {ostatni}")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--paczka", type=int, required=True)
    a.add_argument("--katalog", type=Path, default=pody.KATALOG)
    a.add_argument("--adres")
    a.add_argument("--klucz")
    a.add_argument("--rownolegle", type=int, default=48)
    a.add_argument("--limit-dokumentow", type=int, default=0, help="tylko pierwsze N (próba)")
    a.add_argument("--zamknij-po", action="store_true", help="zamknij pod po przetłumaczeniu paczki")
    a.add_argument("--gotowosc", type=int, default=1500, help="ile sekund czekać na serwer poda")
    a.add_argument("--pod", type=int, default=0, help="pod założony dla innej paczki (numer z PODY.json)")
    a.add_argument("--proba", action="store_true", help="wyniki do katalogu prób, nie do wyników")
    a.add_argument("--na-jezyk", default="pl", choices=["pl", "en"], help="język przekładu")
    arg = a.parse_args()
    model = pody.MODEL
    if arg.adres:
        serwer = Serwer(arg.adres, arg.klucz or "")
    else:
        wpis = pody.wczytaj_stan()[str(arg.pod or arg.paczka)]
        model = wpis.get("model", pody.MODEL)
        serwer = Serwer(pody.adres(wpis["id"]), wpis["klucz"])
        # Świeżo założony pod pobiera obraz i model; praca rusza, gdy serwer modelu odpowie.
        poczatek = time.time()
        while not pody.gotowy(wpis["id"], wpis["klucz"]):
            if time.time() - poczatek > arg.gotowosc:
                print(f"paczka {arg.paczka:02d}: pod {wpis['id']} niegotowy po {arg.gotowosc} s",
                      flush=True)
                return 2
            time.sleep(10)
        print(f"paczka {arg.paczka:02d}: serwer gotowy po {time.time() - wpis['zalozony']:.0f} s "
              f"od założenia poda", flush=True)
    wejscie = arg.katalog / "paczki" / f"paczka-{arg.paczka:02d}.jsonl"
    # Bieg na wskazanym adresie (atrapa, pod próbny) pisze obok wyników, żeby wznowienie
    # prawdziwego biegu nie wzięło jego przekładów za gotowe.
    katalog_wynikow = arg.katalog / ("proby" if arg.adres or arg.proba else "wyniki")
    wyjscie = katalog_wynikow / f"wynik-{arg.paczka:02d}.jsonl"
    bledy = katalog_wynikow / f"bledy-{arg.paczka:02d}.jsonl"
    wyjscie.parent.mkdir(parents=True, exist_ok=True)
    gotowe = set()
    if wyjscie.exists():
        for w in wyjscie.read_text(encoding="utf-8").splitlines():
            if w.strip():
                gotowe.add(json.loads(w)["id"])
    dokumenty = [json.loads(w) for w in wejscie.read_text(encoding="utf-8").splitlines() if w.strip()]
    if arg.limit_dokumentow:
        dokumenty = dokumenty[:arg.limit_dokumentow]
    do_zrobienia = [d for d in dokumenty if d["id"] not in gotowe]
    print(f"paczka {arg.paczka:02d}: dokumentów {len(dokumenty)}, gotowych {len(gotowe)}, "
          f"do tłumaczenia {len(do_zrobienia)}", flush=True)
    zamek = threading.Lock()
    wyniki: dict[str, list[str | None]] = {d["id"]: [None] * len(d["fragmenty"]) for d in do_zrobienia}
    zepsute: set[str] = set()
    start = time.time()
    licznik = {"dok": 0, "znaki": 0}

    def zadanie(dok: dict, i: int) -> None:
        if dok["id"] in zepsute:
            return
        try:
            przeklad = przetlumacz(serwer, zasady(dok, arg.na_jezyk), dok["fragmenty"][i])
        except RuntimeError as blad:
            with zamek:
                if dok["id"] not in zepsute:
                    zepsute.add(dok["id"])
                    with open(bledy, "a", encoding="utf-8") as f:
                        f.write(json.dumps({"id": dok["id"], "fragment": i, "powod": str(blad)},
                                           ensure_ascii=False) + "\n")
            return
        with zamek:
            wyniki[dok["id"]][i] = przeklad
            if all(x is not None for x in wyniki[dok["id"]]):
                zapis = {"id": dok["id"], "jezyk": dok["jezyk"], "model": model,
                         "fragmenty_pl": wyniki.pop(dok["id"]), "znakow_we": dok["znakow"]}
                with open(wyjscie, "a", encoding="utf-8") as f:
                    f.write(json.dumps(zapis, ensure_ascii=False) + "\n")
                licznik["dok"] += 1
                licznik["znaki"] += dok["znakow"]
                if licznik["dok"] % 20 == 0:
                    czas = time.time() - start
                    print(f"paczka {arg.paczka:02d}: {licznik['dok']}/{len(do_zrobienia)} dokumentów, "
                          f"{licznik['znaki'] / max(czas, 1):.0f} znaków/s", flush=True)

    with ThreadPoolExecutor(arg.rownolegle) as pula:
        # Fragmenty krótkich dokumentów najpierw przeplatane z długimi — wszystkie wątki pracują.
        zadania = [pula.submit(zadanie, d, i) for d in do_zrobienia for i in range(len(d["fragmenty"]))]
        for z in as_completed(zadania):
            z.result()
    print(f"paczka {arg.paczka:02d}: koniec — przetłumaczonych {licznik['dok']}, błędów {len(zepsute)}, "
          f"czas {time.time() - start:.0f} s", flush=True)
    if arg.zamknij_po and not arg.adres:
        pody.zamknij([arg.pod or arg.paczka])
    return 0 if not zepsute else 1


if __name__ == "__main__":
    raise SystemExit(main())
