#!/usr/bin/env python3
"""Akty centralne, których plik w składzie urwał się na nagłówku.

Różnica wobec `dociag_29_bez_pliku.py`: tam plik był nieobecny, tu jest, ale
krótszy niż próg. PDF-y wydawcy, z których te pliki powstały, zostały po
weryfikacji usunięte z dysku, więc materiał trzeba wziąć u wydawcy ponownie.

Podmiana wyłącznie na tekst DŁUŻSZY od obecnego — krótszego nie przyjmujemy,
żeby dociąg nigdy nie zabrał treści.

    python3 pozyskiwanie/eli-sejm/dociag_krotkie.py <wykaz-eli.txt>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dociag_29_bez_pliku import PROG, SKLAD, pobierz, z_html, z_pdf  # noqa: E402

BAZA = "https://api.sejm.gov.pl/eli/acts"


def main() -> int:
    elis = [w.strip() for w in Path(sys.argv[1]).read_text().splitlines() if w.strip()]
    licz = {"wydluzony": 0, "nie-dluzszy": 0, "bez-tekstu": 0}
    for eli in elis:
        pub, rok, poz = eli.split("/")
        galaz = "DzU" if pub == "DU" else "MP"
        cel = SKLAD / galaz / rok / f"{galaz}_{rok}_{poz}.txt"
        bylo = cel.stat().st_size if cel.exists() else 0
        tekst = ""
        b = pobierz(f"{BAZA}/{pub}/{rok}/{poz}/text.html")
        if b:
            tekst = z_html(b)
        if len(tekst) < max(PROG, bylo):
            b = pobierz(f"{BAZA}/{pub}/{rok}/{poz}/text.pdf")
            if b and b[:4] == b"%PDF":
                kandydat = z_pdf(b)
                if len(kandydat) > len(tekst):
                    tekst = kandydat
        if not tekst:
            licz["bez-tekstu"] += 1
            print(f"BEZ-TEKSTU {eli}", flush=True)
            continue
        if len(tekst.encode()) <= bylo:
            licz["nie-dluzszy"] += 1
            print(f"NIE-DLUZSZY {eli} {bylo} -> {len(tekst.encode())}", flush=True)
            continue
        cel.parent.mkdir(parents=True, exist_ok=True)
        cel.write_text(tekst + "\n", encoding="utf-8")
        licz["wydluzony"] += 1
        print(f"WYDLUZONY {eli} {bylo} -> {cel.stat().st_size} B", flush=True)
    print("koniec ·", licz, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
