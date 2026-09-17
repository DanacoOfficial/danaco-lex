#!/usr/bin/env python3
"""Inwentarz zrodla/06-komentarze/zrodlowe/** -> zrodla/06-komentarze/zrodlowe/INWENTARZ.md (tytuł, akt, format, rozmiar, pełna księga)."""
import hashlib
import os
import re
import subprocess
import time
from collections import defaultdict

P = "/danaco/projekty/danaco-lex"
K = f"{P}/zrodla/06-komentarze/zrodlowe"
# rdzeń nazwy pliku -> (akt komentowany, pełna księga?, uwaga)
KLASY = [
    (r"kodeks-cywilny-komentarz\.(epub|pdf)$", "k.c.", True, "Balwicka-Szczyrba, Sylwestrzak (red.), wyd. 2, WKP 2024, stan 1.07.2024"),
    (r"kodeks-cywilny-komentarz-aktualizowany", "k.c.", False, "fragment LEX (1 art.)"),
    (r"kodeks-karny-komentarz\.(epub|pdf)$", "k.k.", True, "Mozgawa (red.), wyd. 12, WKP"),
    (r"kodeks-karny-wykonawczy", "k.k.w.", True, "WKP 2017 (epub w dostawy-lex i import — identyczna treść)"),
    (r"kodeks-karny-czesc-szczegolna", "k.k.", False, "fragment LEX (Wróbel/Zoll)"),
    (r"kodeks-karny-skarbowy", "k.k.s.", False, "fragment LEX"),
    (r"kodeks-postepowania-karnego-(tom|komentarz-tom)", "k.p.k.", False, "fragment LEX (Świecki, 1 art.)"),
    (r"kodeks-postepowania-cywilnego-komentarz-art-730-1217", "k.p.c.", True, "art. 730–1217 (tom II), WKP"),
    (r"kodeks-postepowania-cywilnego-i-inne-ustawy", "k.p.c. (+ k.c., u.k.s.c.)", True, "komentarz do nowelizacji z 2025 r. — wybrane artykuły"),
    (r"kodeks-postepowania-cywilnego-komentarz\.txt", "k.p.c.", False, "fragment LEX (Dziurda/Ereciński, art. 758)"),
    (r"doreczenia-w-postepowaniu-cywilnym", "k.p.c.", False, "fragment LEX"),
    (r"doreczenia-elektroniczne", "u. o doręczeniach elektronicznych", False, "fragment LEX"),
    (r"apelacja-i-kasacja", "k.p.c.", False, "fragment (Dziurda/Ereciński/Wołodkiewicz)"),
    (r"apelacja-w-postepowaniu", "k.p.c.", False, "fragment (Manowska)"),
    (r"ochrona-sygnalistow", "u. o ochronie sygnalistów", True, "WKP"),
    (r"ordynacja-podatkowa", "Ordynacja podatkowa", True, "orzecznictwo i piśmiennictwo per artykuł, WKP"),
    (r"podatki-i-oplaty-lokalne", "u. o podatkach i opłatach lokalnych, podatek rolny, leśny", True, "WKP"),
    (r"prawo-o-prokuraturze", "Prawo o prokuraturze", True, "WKP, PDF 634 s."),
    (r"skarga-na-przewleklosc", "u. o skardze na przewlekłość", True, "WKP"),
    (r"ustawa-o-systemie-ubezpieczen", "u.s.u.s.", True, "WKP"),
    (r"warunki-techniczne", "rozp. warunki techniczne budynków (§)", True, "WKP"),
    (r"wyrok-karny-metodyka", "k.p.k. (metodyka)", True, "nie komentarz per artykuł — brak nagłówków Art."),
    (r"wzory-pism-procesowych", "k.p.k. (wzory pism)", True, "nie komentarz per artykuł — brak nagłówków Art."),
    (r"prawo-autorskie", "pr. aut.", False, "fragment LEX (Niewęgłowski)"),
    (r"komentarz-aktualizowany-do-art-1-300", "k.s.h.", False, "fragment LEX (Dumkiewicz/Kidyba)"),
    (r"komentarz-do-niektorych-przepisow-ustawy-kodeks", "k.c. (nowelizacja 2025)", False, "fragment LEX"),
    (r"komentarz-do-niektorych-przepisow-ustawy-o", "u.k.s.c. (nowelizacja 2025)", False, "fragment LEX"),
    (r"komentarz-do-ustawy-o-ochronie-danych", "u.o.d.o.", False, "fragment LEX"),
    (r"komentarz-do-ustawy-przepisy-wprowadzajace", "p.w.k.k.", False, "fragment LEX"),
    (r"postepowanie-odwolawcze", "k.p.k.", False, "fragment LEX (Świecki)"),
    (r"ustawa-o-kosztach-sadowych", "u.k.s.c.", False, "fragment LEX"),
    (r"przeciwdzialanie-nadmiernym", "u. o przeciwdziałaniu nadmiernym opóźnieniom", False, "fragment LEX (Dolniak) — nie na liście segmentacji"),
    (r"pojecie-istotnej-szkody|czyn-ciagly", "k.k. (linia orzecznicza)", False, "LINIA ORZECZNICZA — komponent linii, nie komentarz"),
    (r"post-A\.pdf", "k.c.", False, "Legalis: Wielgus [w:] Borysiak (red.), KC wyd. 35, art. 535 (251 s., jeden artykuł)"),
    (r"Ustawa o rachunkowości|rachunkowosc|RachunkU|Art-\d+-RachunkU", "u. o rachunkowości", False, "Legalis per artykuł — 51 rekordów JUŻ w starej bazie (USTAWA-O-RACHUNKOWOSCI)"),
    (r"kierunki", "różne", False, "Legalis „kierunki” = linie orzecznicze — komponent linii, nie komentarz"),
    (r"Komentarze\.zip", "—", False, "archiwum 10 plików — rozpakowane do rozpakowane/, wszystkie bajtowo identyczne z import-20260914/ i dostawy-lex/"),
    (r"METRYKA\.md|manifest|_ids\.json|_indeks", "—", False, "metadane"),
]


def klasa(sciezka):
    for wz, akt, pelna, uwaga in KLASY:
        if re.search(wz, sciezka):
            return akt, pelna, uwaga
    return "?", False, "nierozpoznany"


def main():
    wiersze, md5 = [], defaultdict(list)
    for root, _, pliki in os.walk(K):
        for f in pliki:
            p = os.path.join(root, f)
            rel = os.path.relpath(p, K)
            if rel == "INWENTARZ.md":
                continue
            roz = f.rsplit(".", 1)[-1].lower() if "." in f else "-"
            rozm = os.path.getsize(p)
            strony = ""
            if roz == "pdf" and rozm > 1_000_000:
                try:
                    strony = re.search(r"Pages:\s*(\d+)", subprocess.run(["pdfinfo", p], capture_output=True, text=True).stdout).group(1)
                except Exception:
                    strony = "?"
            if roz in ("pdf", "epub", "zip", "txt"):
                with open(p, "rb") as fh:
                    h = hashlib.md5(fh.read()).hexdigest()
                md5[h].append(rel)
            else:
                h = None
            wiersze.append((rel, roz, rozm, strony, h, *klasa(rel)))
    zbiorczo = defaultdict(lambda: [0, 0])
    for rel, roz, rozm, *_ in wiersze:
        k = rel.split("/")[0] if "/" in rel else "(katalog główny)"
        zbiorczo[k][0] += 1
        zbiorczo[k][1] += rozm
    out = [f"# Inwentarz źródeł komentarzy — `zrodla/06-komentarze/zrodlowe/`\n\nStan: {time.strftime('%Y-%m-%d %H:%M')} · plików: {len(wiersze)} · {sum(w[2] for w in wiersze)/1e6:.1f} MB · wygenerowano `katalogowanie/inwentarz_komentarzy.py`\n"]
    out.append("\n## Podkatalogi\n\n| Katalog | Plików | MB |\n|---|---:|---:|")
    for k, (n, b) in sorted(zbiorczo.items()):
        out.append(f"| `{k}` | {n} | {b/1e6:.1f} |")
    out.append("\n## Pełne księgi komentarzy (do segmentacji)\n\n| Plik | Akt | Format | MB | Stron | Uwaga |\n|---|---|---|---:|---:|---|")
    for rel, roz, rozm, strony, h, akt, pelna, uwaga in sorted(wiersze):
        if pelna:
            out.append(f"| `{rel}` | {akt} | {roz} | {rozm/1e6:.1f} | {strony} | {uwaga} |")
    out.append("\n## Fragmenty, linie i pozostałe (z pominięciem 1 148 plików Legalis per artykuł)\n\n| Plik | Akt | Format | KB | Uwaga |\n|---|---|---|---:|---|")
    for rel, roz, rozm, strony, h, akt, pelna, uwaga in sorted(wiersze):
        if not pelna and not rel.startswith("legalis/rozpakowane/") and not rel.startswith("z-bazy/"):
            out.append(f"| `{rel}` | {akt} | {roz} | {rozm/1e3:.0f} | {uwaga} |")
    out.append("\n## Duplikaty bajtowe (md5)\n")
    for h, lst in sorted(md5.items()):
        if len(lst) > 1:
            out.append(f"- `{h[:8]}`: " + ", ".join(f"`{x}`" for x in sorted(lst)))
    out.append("\n## Uwagi\n\n- `legalis/rozpakowane/Ustawa o rachunkowości. Komentarz/` — 92 PDF per artykuł (3 serie numeracji tego samego zbioru), `legalis/rachunkowosc-komentarz.jsonl` (51) już wciągnięte do starej bazy jako `USTAWA-O-RACHUNKOWOSCI`; `tekst-rachunkowosc/` ma 54 pliki — 3 artykuły ponad starą bazę do sprawdzenia.\n- `legalis/rozpakowane/kierunki/` (1 054 md) i `Uzupelnienie lex/linie orzecznicze.zip` — linie orzecznicze, nie komentarze.\n- `z-bazy/` — 3 378 plików md rozebranych ze starej bazy (komponent 6 przed zakupem).\n- Komentarze.zip rozpakowany do `rozpakowane/` (oryginał zachowany); każdy z 10 plików ma bajtowego bliźniaka w `import-20260914/` lub `dostawy-lex/`.\n- Tam, gdzie ta sama księga jest w epub i pdf, segmentowany był epub (czystszy tekst, jednokolumnowy); PDF k.k. i k.p.c. są dwukolumnowe.")
    with open(f"{K}/INWENTARZ.md", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(f"INWENTARZ: {len(wiersze)} plików")


if __name__ == "__main__":
    main()
