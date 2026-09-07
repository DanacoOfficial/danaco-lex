#!/usr/bin/env python3
"""Szablony listów serwisowych danaco-lex.pl — HTML z wersją tekstową.

W liście zmienna CSS nie działa, więc barwy są brane z wygenerowanego
tokeny.py (ten sam wyjątek, co obraz do udostępnień i manifest witryny).
Język: prosty, dla klienta — bez „kredytów", „repozytorium", „biegów".
"""
import html
from tokeny import KOLOR

WITRYNA = "https://danaco-lex.pl"
NADAWCA_NAZWA = "Danaco LEX"


def _uklad(tytul: str, tresc_html: str, przycisk: tuple | None, stopka: str = "") -> str:
    k = KOLOR
    przycisk_html = ""
    if przycisk:
        etykieta, adres = przycisk
        przycisk_html = (
            f'<div style="margin:28px 0 12px;"><a href="{html.escape(adres)}" '
            f'style="display:inline-block;padding:14px 28px;background:{k["brandPrimary"]};'
            f'color:{k["textOnBrand"]};text-decoration:none;font-weight:600;border-radius:10px;">'
            f'{html.escape(etykieta)}</a></div>'
            f'<p style="font-size:13px;color:{k["textMuted"]};margin:8px 0 0;">Albo skopiuj adres do przeglądarki:<br>'
            f'<a href="{html.escape(adres)}" style="color:{k["brandPrimary"]};word-break:break-all;">{html.escape(adres)}</a></p>'
        )
    return f"""<!DOCTYPE html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(tytul)}</title></head>
<body style="margin:0;padding:0;background:{k['bgPage']};font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:{k['textPrimary']};line-height:1.55;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{k['bgPage']};padding:32px 16px;">
  <tr><td align="center">
    <table role="presentation" width="560" cellpadding="0" cellspacing="0" style="max-width:560px;width:100%;background:{k['bgSurface']};border-radius:16px;overflow:hidden;border:1px solid {k['borderSubtle']};">
      <tr><td style="background:{k['bgHero']};padding:20px 32px;">
        <div style="font-size:20px;font-weight:700;color:{k['textLight']};">Danaco <span style="color:{k['brandGold']};">LEX</span></div>
        <div style="font-size:12px;color:{k['textLightMuted']};">Baza polskiego prawa online</div>
      </td></tr>
      <tr><td style="padding:32px;">
        <h1 style="margin:0 0 16px;font-size:24px;font-weight:700;color:{k['textPrimary']};">{html.escape(tytul)}</h1>
        <div style="font-size:15px;color:{k['textPrimary']};">{tresc_html}</div>
        {przycisk_html}
      </td></tr>
      <tr><td style="padding:20px 32px;background:{k['bgSurface2']};border-top:1px solid {k['borderSubtle']};font-size:12px;color:{k['textMuted']};">
        {stopka}
        <p style="margin:8px 0 0;">Danaco LEX · {WITRYNA} · Serwis pokazuje treść przepisów i wyroków, nie jest poradą prawną.</p>
        <p style="margin:4px 0 0;">Danaco Holding Group sp. z o.o., ul. gen. J. Hallera 81, 43-400 Cieszyn</p>
      </td></tr>
    </table>
  </td></tr>
</table>
</body></html>"""


def _tekst(tytul: str, akapity: list, przycisk: tuple | None, stopka: str = "") -> str:
    linie = [tytul, "=" * len(tytul), ""] + [a for a in akapity]
    if przycisk:
        linie += ["", f"{przycisk[0]}: {przycisk[1]}"]
    linie += ["", "--", stopka, "Danaco LEX · https://danaco-lex.pl", "Serwis pokazuje treść przepisów i wyroków, nie jest poradą prawną.",
              "Danaco Holding Group sp. z o.o., ul. gen. J. Hallera 81, 43-400 Cieszyn"]
    return "\n".join(x for x in linie if x is not None)


def _akapity_html(akapity: list) -> str:
    return "".join(f"<p style=\"margin:0 0 12px;\">{html.escape(a)}</p>" for a in akapity)


def zbuduj(szablon: str, dane: dict) -> dict:
    """Zwraca {temat, html, tekst} dla nazwanego szablonu."""
    adres = dane.get("adres", WITRYNA)
    dni = dane.get("dni", 7)
    if szablon == "potwierdzenie":
        tytul = "Potwierdź adres i zacznij korzystać"
        akapity = [
            "Ten adres został podany przy zakładaniu konta w Danaco LEX.",
            f"Kliknij, żeby go potwierdzić. Od tej chwili masz {dni} dni bezpłatnego dostępu do biblioteki prawa i wyszukiwarki.",
            "Link jest jednorazowy i ważny przez 24 godziny.",
        ]
        przycisk = ("Potwierdzam adres", adres)
        stopka = "Jeśli to nie Ty zakładasz konto, zignoruj tę wiadomość — bez potwierdzenia konto nie powstanie."
    elif szablon == "logowanie":
        tytul = "Twój link do logowania"
        akapity = ["Kliknij, żeby zalogować się do Danaco LEX bez hasła.", "Link jest jednorazowy i ważny przez 30 minut."]
        przycisk = ("Zaloguj mnie", adres)
        stopka = "Jeśli nie prosiłeś o logowanie, zignoruj tę wiadomość. Nikt nie wejdzie na konto bez tego linku."
    elif szablon == "koniec_probnego_5":
        tytul = "Zostały dwa dni bezpłatnego dostępu"
        akapity = [
            f"Okres bezpłatny w Danaco LEX kończy się {dane.get('data','za dwa dni')}.",
            "Po tym dniu biblioteka i wyszukiwarka wymagają pakietu Pro. Strony tematyczne, słownik i dokumenty zostają otwarte.",
            "Zapisane przepisy, wyroki i historia pytań czekają na koncie.",
        ]
        przycisk = ("Zobacz pakiet Pro", f"{WITRYNA}/cennik")
        stopka = "Nie pobieramy żadnej opłaty bez Twojej decyzji."
    elif szablon == "koniec_probnego_7":
        tytul = "Okres bezpłatny dobiegł końca"
        akapity = [
            "Bezpłatne dni w Danaco LEX minęły. Konto zostaje, ale biblioteka i wyszukiwarka są od dziś dostępne w pakiecie Pro.",
            "Wszystko, co zapisałeś, jest nadal na koncie.",
        ]
        przycisk = ("Przejdź na Pro", f"{WITRYNA}/panel/subskrypcja")
        stopka = "Nie pobieramy żadnej opłaty bez Twojej decyzji."
    elif szablon == "subskrypcja_potwierdzona":
        tytul = "Pakiet Pro jest aktywny"
        akapity = [
            f"Płatność przyjęta. Pakiet Pro działa do {dane.get('data','końca okresu rozliczeniowego')} i odnowi się automatycznie, o ile go nie wyłączysz w panelu.",
            "Faktura jest dostępna w panelu w zakładce Subskrypcja.",
        ]
        przycisk = ("Otwórz panel", f"{WITRYNA}/panel")
        stopka = ""
    elif szablon == "platnosc_nieudana":
        tytul = "Nie udało się pobrać opłaty"
        akapity = [
            "Operator płatności odrzucił próbę pobrania opłaty za pakiet Pro.",
            "Spróbujemy ponownie w ciągu kilku dni. Jeśli karta wygasła albo zmieniły się dane, zaktualizuj je w panelu.",
        ]
        przycisk = ("Sprawdź płatność", f"{WITRYNA}/panel/subskrypcja")
        stopka = ""
    elif szablon == "rezygnacja":
        tytul = "Subskrypcja została wyłączona"
        akapity = [
            f"Pakiet Pro działa jeszcze do {dane.get('data','końca opłaconego okresu')}, potem nie pobierzemy kolejnej opłaty.",
            "Konto i zapisane materiały zostają. Możesz wrócić w każdej chwili.",
        ]
        przycisk = ("Otwórz panel", f"{WITRYNA}/panel")
        stopka = ""
    elif szablon == "kredyty_wyczerpane":
        tytul = "Wyczerpany limit pytań w tym miesiącu"
        akapity = [
            f"Zadałeś już wszystkie pytania z miesięcznego limitu. Kolejny limit: {dane.get('data','początek następnego okresu')}.",
            "Biblioteka działa bez ograniczeń — czytanie przepisów i wyroków nie zużywa limitu.",
        ]
        przycisk = ("Otwórz bibliotekę", f"{WITRYNA}/repo")
        stopka = ""
    else:
        raise ValueError("nieznany szablon: " + szablon)
    return {
        "temat": tytul + " — Danaco LEX",
        "html": _uklad(tytul, _akapity_html(akapity), przycisk, stopka),
        "tekst": _tekst(tytul, akapity, przycisk, stopka),
    }


SZABLONY = ("potwierdzenie", "logowanie", "koniec_probnego_5", "koniec_probnego_7",
            "subskrypcja_potwierdzona", "platnosc_nieudana", "rezygnacja", "kredyty_wyczerpane")
