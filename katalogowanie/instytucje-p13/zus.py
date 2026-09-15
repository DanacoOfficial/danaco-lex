"""Placówki ZUS z bazy jednostek zus.pl (HTML, ISO-8859-2) oraz adresy do doręczeń elektronicznych oddziałów."""
import io
import re
import urllib.request
import zipfile

from wspolne import UA, dziennik, tekst, zapisz

URL_BAZA = "https://www.zus.pl/documents/10182/0/Zus+jednostki/6cb7e5a5-dc99-48f2-847c-34d6c2b8c158"
URL_ADE = "https://www.zus.pl/documents/10182/0/ADE.xlsx/029c6f26-2d14-8f75-16c2-da984a37ace2"
PLIK = "zus_placowki.jsonl"


def bajty(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
        return r.read()


def ade():
    z = zipfile.ZipFile(io.BytesIO(bajty(URL_ADE)))
    ss = [tekst(s) for s in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S)]
    arkusz = z.read("xl/worksheets/sheet1.xml").decode()
    wynik = {}
    for wiersz in re.findall(r"<row[^>]*>(.*?)</row>", arkusz, re.S):
        kom = []
        for atr, v in re.findall(r"<c([^>]*)>(?:<v>(.*?)</v>)?", wiersz):
            kom.append(ss[int(v)] if 't="s"' in atr and v else (v or ""))
        nazwa = next((k for k in kom if k.startswith("Zakład")), None)
        adr = next((k for k in kom if k.startswith("AE:")), None)
        if nazwa and adr:
            wynik[nazwa] = adr
    return wynik


def main():
    h = bajty(URL_BAZA).decode("iso-8859-2", "replace")
    adresy_ade = ade()
    bloki = re.split(r'<td colspan="7" class="table-cell" style="text-align:left"><b>', h)[1:]
    n = 0
    for b in bloki:
        nazwa = tekst(b.split("</b>")[0])
        m = re.search(r"podlega pod:\s*([^)<]+)", b)
        kom = re.findall(r'<td class="table-cell" style="text-align:left"[^>]*>(.*?)</td>', b, re.S)
        adres = tekst(kom[0]).splitlines() if kom else []
        tel_blok = kom[1] if len(kom) > 1 else ""
        ukryte = " ".join(re.findall(r"<!--(.*?)-->", tel_blok, re.S))
        jawne = re.sub(r"<!--.*?-->", "", tel_blok, flags=re.S)
        def numery(s, prefiks):
            return [x.strip() for x in re.findall(prefiks + r"\.?:?\s*([()\d][\d ()\-/]{6,})", s, re.I)]
        zasieg = tekst(re.sub(r"<!--.*?-->", "", b, flags=re.S))
        zm = re.search(r"(Gminy:.*?)(?:\n|$)(Miasta:.*?)?(?:\n|$)", zasieg)
        pelna = "Zakład Ubezpieczeń Społecznych " + nazwa.replace("ZUS ", "", 1)
        rek = {"nazwa": nazwa, "nadrzedna": m.group(1).strip() if m else None,
               "kod_miejscowosc": adres[0] if adres else None, "ulica": adres[1] if len(adres) > 1 else None,
               "telefon_jawny": numery(jawne, r"tel") or None,
               "telefon_centrum_obslugi": "+48 22 560 16 00" if "560 16 00" in jawne else None,
               "telefon_placowki_z_komentarza_html": numery(ukryte, r"tel") or None,
               "faks_z_komentarza_html": numery(ukryte, r"fax") or None,
               "zasieg": " ".join(g for g in (zm.groups() if zm else []) if g) or None,
               "ade": adresy_ade.get(pelna),
               "uwaga": "Numery z komentarza HTML są w pliku ZUS ukryte przed wyświetleniem; ZUS kieruje klientów na COT. Mogą być nieaktualne.",
               "zrodlo": URL_BAZA}
        zapisz(PLIK, rek)
        n += 1
    dziennik(f"ZUS placowek: {n}, ADE oddzialow: {len(adresy_ade)}")


if __name__ == "__main__":
    main()
