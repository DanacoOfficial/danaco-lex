"""Dopasowanie przyblizone tekstu po OCR — normalizacja i bitap Wu-Manbera.

Sluzy tam, gdzie porownujemy zapis z metryki wydawcy z tekstem ze skanu: OCR
przekreca litery, gubi je i lamie wyraz przenoszeniem wiersza, wiec dopasowanie
scisle nie dziala, a samo skrocenie klucza lapie cudze cytaty.
"""
import unicodedata


def znormalizuj(tekst):
    """(tekst bez znakow nieliterowych, indeks -> offset w oryginale)."""
    wyn, mapa = [], []
    for i, znak in enumerate(tekst):
        c = unicodedata.normalize('NFKD', znak)
        c = ''.join(x for x in c if not unicodedata.combining(x)).lower()
        c = c.replace('ł', 'l').replace('đ', 'd')
        for y in c:
            if y.isalnum():
                wyn.append(y)
                mapa.append(i)
    return ''.join(wyn), mapa


def _bitap(tekst, wzor, k):
    """Poczatki dopasowan wzoru w tekscie z co najwyzej k podstawieniami,
    wstawieniami i usunieciami (Wu-Manber, rownolegly na bitach)."""
    m = len(wzor)
    if m == 0 or m > 63:
        return []
    maski = {}
    for i, znak in enumerate(wzor):
        maski[znak] = maski.get(znak, 0) | (1 << i)
    kon = 1 << (m - 1)
    R = [(1 << i) - 1 for i in range(k + 1)]
    trafienia = []
    for poz, znak in enumerate(tekst):
        maska = maski.get(znak, 0)
        stary = R[0]
        R[0] = ((R[0] << 1) | 1) & maska
        for j in range(1, k + 1):
            nowy = ((R[j] << 1) | 1) & maska
            nowy |= (stary | R[j - 1]) << 1
            nowy |= stary
            nowy |= 1
            stary = R[j]
            R[j] = nowy
        if R[k] & kon:
            trafienia.append(poz)
    return trafienia
