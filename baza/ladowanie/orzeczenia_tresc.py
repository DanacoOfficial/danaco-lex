"""Odczyt pełnej treści orzeczenia z siedmiu rodzajów źródeł (rozdz. 6.1).

Pole `plik` wykazu v4 wskazuje źródło treści. Pierwszy człon rozstrzyga postać:

| Pierwszy człon `plik`            | Postać źródła                      | Skąd treść            |
|----------------------------------|------------------------------------|-----------------------|
| `WSA/`, `NSA/`, `SN/`, …         | `korpus/<organ>/<rocznik>.jsonl.zst` | pole `tekst`        |
| `portal-ms-indeks/<RRRR-MM>.jsonl` | `portal-ms-tresc/<RRRR-MM>.jsonl` | pole `tresc` (XML xPart) |
| `sn/<RRRR-MM>.jsonl`             | ten sam plik                       | pole `tresc` (HTML)   |
| `tk-ipo/<plik>.html`             | plik HTML                          | tekst z HTML          |
| `tsue-cellar/<plik>.html`        | plik HTML                          | tekst z HTML          |
| `etpcz-hudoc/tekst/<id>.txt`     | plik tekstowy                       | wprost                |
| `kio-uzp/<rok>/<plik>.pdf`       | plik PDF                           | `pdftotext`           |

Treść bierzemy pełną, bez skracania. Brak treści to `tresc IS NULL` z powodem
w `wady` — nigdy pusty napis udający treść.
"""

from __future__ import annotations

import html
import re
import subprocess
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

from orzeczenia_wspolne import NOWY_MATERIAL

# --- Oczyszczanie -----------------------------------------------------------

_SKRYPTY = re.compile(r"(?is)<(script|style|head)\b.*?</\1\s*>")
_ZNACZNIKI = re.compile(r"(?s)<[^>]+>")
_ODSTEPY = re.compile(r"[ \t ]+")
_PUSTE_WIERSZE = re.compile(r"\n{3,}")
# U+0085, U+2028, U+2029 rozrywają wiersz JSON przy zapisie i łamią rekord —
# sprowadzamy je do zwykłego końca wiersza, zanim treść trafi do bazy.
_LAMACZE = {0x0085: "\n", 0x2028: "\n", 0x2029: "\n", 0x0000: ""}


def sprzataj(tekst: str | None) -> str | None:
    if not tekst:
        return None
    tekst = unicodedata.normalize("NFC", tekst.translate(_LAMACZE))
    tekst = tekst.replace("\r\n", "\n").replace("\r", "\n")
    tekst = _ODSTEPY.sub(" ", tekst)
    tekst = "\n".join(w.strip() for w in tekst.split("\n"))
    tekst = _PUSTE_WIERSZE.sub("\n\n", tekst).strip()
    return tekst or None


def z_html(surowy: str) -> str | None:
    bez = _SKRYPTY.sub(" ", surowy)
    bez = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</h\d>", "\n", bez)
    return sprzataj(html.unescape(_ZNACZNIKI.sub(" ", bez)))


def z_xpart(surowy: str) -> str | None:
    """Treść Portalu Orzeczeń w formacie xPart. Parsujemy jako XML, bo tekst
    siedzi w zagnieżdżonych `xText`/`xBlock` i zwykłe zdejmowanie znaczników
    sklejałoby wyrazy z sąsiednich węzłów."""
    try:
        korzen = ET.fromstring(surowy)
    except ET.ParseError:
        return z_html(surowy)
    czesci: list[str] = []
    for wezel in korzen.iter():
        nazwa = wezel.tag.rsplit("}", 1)[-1]
        if wezel.text and wezel.text.strip():
            czesci.append(wezel.text)
        if nazwa in ("xText", "xName", "xBlock", "xUnit") :
            czesci.append("\n")
        if wezel.tail and wezel.tail.strip():
            czesci.append(wezel.tail)
    return sprzataj(" ".join(czesci))


def z_pdf(sciezka: Path, sekundy: int = 60) -> str | None:
    try:
        wynik = subprocess.run(
            ["pdftotext", "-layout", "-enc", "UTF-8", "-q", str(sciezka), "-"],
            capture_output=True, timeout=sekundy,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    if wynik.returncode != 0 and not wynik.stdout:
        return None
    return sprzataj(wynik.stdout.decode("utf-8", "replace"))


# --- Źródła plikowe ---------------------------------------------------------


def tresc_z_pliku(plik: str) -> tuple[str | None, str]:
    """Dla źródeł „jeden plik = jedno orzeczenie". Zwraca (treść, powód)."""
    czlon = plik.split("/", 1)[0]
    katalog = NOWY_MATERIAL.get(czlon)
    if katalog is None:
        return None, "zrodlo-nieznane"
    sciezka = katalog.parent / plik if czlon != "portal-ms-indeks" else None
    if czlon == "tk-ipo":
        sciezka = katalog / plik.split("/", 1)[1]
    elif czlon == "tsue-cellar":
        sciezka = katalog / plik.split("/", 1)[1]
    elif czlon == "etpcz-hudoc":
        sciezka = katalog / plik.split("/", 1)[1]
    elif czlon == "kio-uzp":
        sciezka = katalog / plik.split("/", 1)[1]
    else:
        return None, "zrodlo-nie-plikowe"
    if sciezka is None or not sciezka.exists():
        return None, "brak-u-zrodla"
    if sciezka.suffix.lower() == ".pdf":
        tekst = z_pdf(sciezka)
        return (tekst, "ok") if tekst else (None, "pdf-bez-warstwy-tekstowej")
    if sciezka.suffix.lower() in (".html", ".htm"):
        tekst = z_html(sciezka.read_text(encoding="utf-8", errors="replace"))
        return (tekst, "ok") if tekst else (None, "html-bez-tresci")
    tekst = sprzataj(sciezka.read_text(encoding="utf-8", errors="replace"))
    return (tekst, "ok") if tekst else (None, "plik-pusty")


# --- Źródła strumieniowe ----------------------------------------------------


def pary_z_korpusu(sciezka: Path, mapa_id: dict[int, int] | None):
    """(danaco_id, treść) z pliku korpusu wyciągu starej bazy.

    Rekord korpusu niesie stare `id`; `danaco_id` bywa dopisany, ale nie jest
    gwarantowany — gdy go nie ma, klucz bierzemy z mapy S3, nigdy z `id`
    wprost, bo `id` i `danaco_id` to różne przestrzenie numerów.
    """
    from orzeczenia_wspolne import wiersze_jsonl

    for rekord in wiersze_jsonl(sciezka):
        klucz = rekord.get("danaco_id")
        sposob = "danaco_id-w-rekordzie"
        if klucz is None:
            stary = rekord.get("id")
            klucz = (mapa_id or {}).get(stary)
            sposob = "mapa-S3" if klucz is not None else "bez-klucza"
        yield klucz, sprzataj(rekord.get("tekst")), sposob


def pary_z_portalu(sciezka: Path):
    """(portal_id, treść) z `portal-ms-tresc/<RRRR-MM>.jsonl`."""
    from orzeczenia_wspolne import wiersze_jsonl

    for rekord in wiersze_jsonl(sciezka):
        surowy = rekord.get("tresc")
        yield rekord.get("id"), (z_xpart(surowy) if surowy else None)


def pary_z_sn(sciezka: Path):
    """(id_zrodla, treść) z `sn/<RRRR-MM>.jsonl`."""
    from orzeczenia_wspolne import wiersze_jsonl

    for rekord in wiersze_jsonl(sciezka):
        metryka = rekord.get("metryka") or {}
        surowy = rekord.get("tresc")
        yield metryka.get("id"), (z_html(surowy) if surowy else None)
