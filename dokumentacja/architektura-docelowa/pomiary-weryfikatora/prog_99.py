"""Weryfikacja rachunku progu 99 %: liczebności A (Clopper–Pearson) i B (Wilson), efekt skupień,
moc wykazania progu, wpływ błędu oceniających i nakład pracy panelu. Rachunek, bez danych z dysku.
Wynik: wyniki/prog_99.json
"""
import json
import math
import os

from scipy.stats import beta, binom

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyniki", "prog_99.json")
wynik = {}


def cp_dolna(k_sukc, n, alfa=0.05):
    return 0.0 if k_sukc == 0 else float(beta.ppf(alfa, k_sukc, n - k_sukc + 1))


def wilson_dolna(k, n, z=1.959964):
    p = k / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def min_n_cp(bledy):
    n = bledy + 1
    while cp_dolna(n - bledy, n) < 0.99:
        n += 1
    return n


wynik["A_min_n_CP_jednostronnie_95"] = {str(b): min_n_cp(b) for b in (0, 1, 2, 3, 5, 10)}


def min_n_wilson(p):
    n = 50
    while wilson_dolna(math.floor(p * n + 1e-9), n) < 0.99:
        n += 1
        if n > 200000:
            return None
    return n


wynik["B_min_n_Wilson_dwustronnie_95"] = {str(p): min_n_wilson(p) for p in (0.992, 0.995, 0.997, 0.999, 1.0)}
wynik["B_dolna_Wilson_995_z_1000"] = round(wilson_dolna(995, 1000), 4)
wynik["B_dolna_Wilson_4975_z_5000"] = round(wilson_dolna(4975, 5000), 4)
wynik["CP_dolna_995_z_1000"] = round(cp_dolna(995, 1000), 4)


def max_bledow(n):
    """Największa liczba błędów, przy której dolna granica CP (jednostronnie 95 %) >= 0,99."""
    k = -1
    while cp_dolna(n - (k + 1), n) >= 0.99:
        k += 1
    return k


moc = {}
for n_nom, m in ((4200, 5), (6100, 4)):
    for rho in (0.0, 0.1, 0.3):
        deff = 1 + (m - 1) * rho
        n_eff = int(n_nom / deff)
        kmax = max_bledow(n_eff)
        moc[f"n={n_nom}_m={m}_rho={rho}"] = {
            "n_efektywne": n_eff, "dopuszczalnych_bledow": kmax,
            **{f"P_wykazania_przy_prawdziwej_{p}": round(float(binom.cdf(kmax, n_eff, 1 - p)), 3) if kmax >= 0 else 0.0
               for p in (0.99, 0.993, 0.995, 0.997, 0.999)}}
wynik["moc_wykazania_progu"] = moc

# błąd oceniających po rozjemstwie: e_fn — pozycja istotna oceniona jako nieistotna, e_fp — odwrotnie
szum = {}
for p in (0.995, 0.999):
    for e_fn, e_fp in ((0.005, 0.02), (0.01, 0.05), (0.02, 0.10)):
        obserw = p * (1 - e_fn) + (1 - p) * e_fp
        szum[f"prawdziwa={p}_fn={e_fn}_fp={e_fp}"] = round(obserw, 4)
wynik["precyzja_obserwowana_przy_bledzie_ocen"] = szum

# nakład pracy panelu: rachunki A i B oraz wrażliwość na czas jednej oceny
wynik["naklad_A_godzin"] = round((1200 * 20 * 2 * 1.5 + 1000 * 10 * 2 * 1.0) / 60)
wynik["naklad_B_godzin"] = round(990 * 25 * 2 * 1.5 / 60)
wynik["naklad_B_godzin_z_rozjemstwem_15proc"] = round(990 * 25 * 2 * 1.5 / 60 * 1.15)
wrazliwosc = {}
for minut in (1.5, 3.0, 5.0):
    pozycji = 1200 * 20 + 1000 * 10
    wrazliwosc[f"{minut}_min_na_ocene"] = round(pozycji * 2 * minut / 60 * 1.15)
wynik["naklad_wrazliwosc_godzin_pula_A_2_oceny_rozjemstwo_15proc"] = wrazliwosc
# plan weryfikatora: podwójna ocena wyłącznie pozycji zwróconych, rozjemstwo wszystkich negatywnych
zwrocone = 1540 * 4
wynik["plan_weryfikatora"] = {
    "pozycji_zwroconych_czesc_testowa": zwrocone,
    "godzin_3_min_2_oceny": round(zwrocone * 2 * 3 / 60),
    "godzin_pula_kompletnosci_10_proc_zapytan_20_pozycji_3_min": round(154 * 20 * 3 / 60),
    "godzin_kalibracja_100_zapytan_x_5_x_4_oceniajacych_3_min": round(100 * 5 * 4 * 3 / 60)}
with open(OUT, "w") as f:
    json.dump(wynik, f, ensure_ascii=False, indent=1)
print(json.dumps(wynik, ensure_ascii=False, indent=1))
