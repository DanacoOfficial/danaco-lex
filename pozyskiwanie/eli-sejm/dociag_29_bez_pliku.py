#!/usr/bin/env python3
"""Dociagniecie tekstu aktow centralnych, ktore maja wiersz w bazie, a nie maja pliku w skladzie.

Wykaz ELI podaje sie plikiem (jeden identyfikator na wiersz, postac `DU/1975/228`).
Zrodlem tekstu jest rejestr ELI Sejmu: najpierw postac HTML (`/text.html`), a gdy
wydawca jej nie ma — PDF z warstwa tekstowa. Nazwa pliku w skladzie to oznaczenie
publikacyjne wydawcy, nigdy nasze.

    python3 pozyskiwanie/eli-sejm/dociag_29_bez_pliku.py /tmp/eli29.txt
"""
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

KORZEN = Path("/danaco/projekty/danaco-lex")
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
BAZA = "https://api.sejm.gov.pl/eli/acts"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
PROG = 200


def pobierz(url: str) -> bytes | None:
    z = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(z, timeout=60) as o:
            return o.read()
    except Exception:
        return None


def z_html(b: bytes) -> str:
    t = b.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = re.sub(r"(?i)<(br|/p|/div|/tr|/h\d)[^>]*>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = (t.replace("&nbsp;", " ").replace("&amp;", "&")
          .replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"'))
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def z_pdf(b: bytes) -> str:
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(b)
        f.flush()
        w = subprocess.run(["pdftotext", "-layout", f.name, "-"],
                           capture_output=True, timeout=300)
    return w.stdout.decode("utf-8", "replace").strip()


def main() -> int:
    elis = [w.strip() for w in Path(sys.argv[1]).read_text().splitlines() if w.strip()]
    liczniki = {"zapisane": 0, "byl": 0, "bez-tekstu": 0, "ponizej-progu": 0, "blad": 0}
    for eli in elis:
        pub, rok, poz = eli.split("/")
        galaz = "DzU" if pub == "DU" else "MP"
        cel = SKLAD / galaz / rok / f"{galaz}_{rok}_{poz}.txt"
        if cel.exists():
            liczniki["byl"] += 1
            continue
        tekst = ""
        b = pobierz(f"{BAZA}/{pub}/{rok}/{poz}/text.html")
        if b:
            tekst = z_html(b)
        if len(tekst) < PROG:
            b = pobierz(f"{BAZA}/{pub}/{rok}/{poz}/text.pdf")
            if b and b[:4] == b"%PDF":
                tekst = z_pdf(b)
        if not tekst:
            liczniki["bez-tekstu"] += 1
            print(f"BEZ-TEKSTU {eli}", flush=True)
            continue
        if len(re.sub(r"\s", "", tekst)) < PROG:
            liczniki["ponizej-progu"] += 1
            print(f"PONIZEJ-PROGU {eli} {len(tekst)}", flush=True)
            continue
        cel.parent.mkdir(parents=True, exist_ok=True)
        cel.write_text(tekst + "\n", encoding="utf-8")
        liczniki["zapisane"] += 1
        print(f"ZAPISANY {eli} -> {cel.name} {len(tekst)} B", flush=True)
    print("koniec ·", liczniki, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
