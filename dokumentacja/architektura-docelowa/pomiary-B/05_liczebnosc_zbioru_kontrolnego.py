"""Liczebność próby ocenionych wyników potrzebna, by dolna granica 95 % przedziału Wilsona przekroczyła 0,99."""
import math, json, os
z = 1.959964
def wilson_dolna(k, n):
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - r) / d
wynik = {}
for p in (0.992, 0.995, 0.997, 0.999, 1.0):
    n = 50
    while True:
        k = math.floor(p * n + 1e-9)
        if wilson_dolna(k, n) >= 0.99:
            break
        n += 1
        if n > 200000:
            n = None; break
    wynik[str(p)] = n
wynik["dolna_granica_dla_1000_ocen_przy_0_995"] = round(wilson_dolna(995, 1000), 4)
wynik["dolna_granica_dla_5000_ocen_przy_0_995"] = round(wilson_dolna(4975, 5000), 4)
wynik["dolna_granica_dla_6000_ocen_przy_0_993"] = round(wilson_dolna(5958, 6000), 4)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyniki", "05_liczebnosc_zbioru_kontrolnego.json")
json.dump(wynik, open(out, "w"), indent=1)
print(wynik)
