#!/usr/bin/env python3
"""Pliki dzienników wojewódzkich urwane na nagłówku — dociąg u wydawcy.

Kontrola składu wskazuje 261 plików DzUrzWoj krótszych niż 200 B. Plik jest,
więc `domknij_braki.py` ich nie widzi: on szuka pozycji nieobecnych. PDF-y,
z których te pliki powstały, po weryfikacji usunięto z dysku, więc materiał
bierzemy u wydawcy ponownie tymi samymi trzema drogami co tam.

Podmiana wyłącznie na tekst dłuższy od obecnego.

    python3 pozyskiwanie/akty-lokalne/dociag_krotkie_woj.py <wykaz-plikow.txt>
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import domknij_braki as db  # noqa: E402

R = re.compile(r"^DzUrzWoj-(?P<woj>[a-z-]+)_(?P<rok>\d{4})_(?P<klucz>[\d-]+)\.txt$")


def main() -> int:
    pliki = [Path(w.strip()) for w in Path(sys.argv[1]).read_text().splitlines() if w.strip()]
    licz = {"wydluzony": 0, "nie-dluzszy": 0, "bez-pliku-u-wydawcy": 0, "nazwa-obca": 0}
    kody: dict[tuple[str, str], str] = {}
    for wzgledna in pliki:
        plik = db.SKLAD.parent / wzgledna
        m = R.match(plik.name)
        if not m or not plik.exists():
            licz["nazwa-obca"] += 1
            continue
        woj, rok, klucz = m["woj"], m["rok"], m["klucz"]
        if woj not in db.DOMENY:
            licz["nazwa-obca"] += 1
            continue
        vol, pos = (klucz.split("-") + [None])[:2]
        if pos is None:
            vol, pos = "0", klucz
        vol, pos = int(vol), int(pos)
        if (woj, rok) not in kody:
            try:
                wykaz = json.loads((db.WYKAZY / woj / rok / "_wykaz.json").read_text())
                kody[(woj, rok)] = db.norm(wykaz)["items"][0]["publisher"]
            except Exception:
                kody[(woj, rok)] = ""
        kod = kody[(woj, rok)]
        base = f"https://{db.DOMENY[woj]}/"
        dane = b""
        if kod:
            dane, _ = db.pobierz(f"{base}api/eli/acts/{kod}/{rok}/{pos}/text.pdf")
        if dane[:4] != b"%PDF":
            dane, _ = db.pobierz(f"{base}GetActPdf.ashx?year={rok}&book={vol}&position={pos}")
        if dane[:4] != b"%PDF":
            licz["bez-pliku-u-wydawcy"] += 1
            print(f"BEZ-PLIKU {plik.name}", flush=True)
            continue
        tekst = db.tekst_z_pdf(dane)
        if db.niebiale(tekst) < db.PROG:
            tekst = db.ocr(dane)
        bylo = plik.stat().st_size
        if len(tekst.encode()) <= bylo:
            licz["nie-dluzszy"] += 1
            print(f"NIE-DLUZSZY {plik.name} {bylo}", flush=True)
            continue
        plik.write_text(tekst + "\n", encoding="utf-8")
        licz["wydluzony"] += 1
        print(f"WYDLUZONY {plik.name} {bylo} -> {plik.stat().st_size} B", flush=True)
    print("koniec ·", licz, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
