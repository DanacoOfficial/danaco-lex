#!/usr/bin/env python3
"""Pomiar M3 (rachunek): ile ocenionych pozycji trzeba, zeby z ufnoscia 95 % (jednostronnie)
twierdzic, ze trafnosc >= 99 %. Przedzial Clopper-Pearsona liczony dokladnie z rozkladu
dwumianowego (bisekcja), bez bibliotek zewnetrznych."""
import json, math

def binom_cdf(k, n, p):
    if p <= 0: return 1.0
    if p >= 1: return 0.0 if k < n else 1.0
    s = 0.0
    lp, lq = math.log(p), math.log1p(-p)
    for i in range(0, k + 1):
        s += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return s

def dolna_granica(sukcesy, n, alfa=0.05):
    """Jednostronna dolna granica CP: najmniejsze p, dla ktorego P(X >= sukcesy | p) >= alfa."""
    if sukcesy == 0: return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        p_ge = 1 - binom_cdf(sukcesy - 1, n, mid)
        if p_ge < alfa: lo = mid
        else: hi = mid
    return lo

def min_n(bledy, prog=0.99):
    n = bledy + 1
    while True:
        if dolna_granica(n - bledy, n) >= prog: return n
        n += 1 if n < 2000 else 10

wynik = {"minimalne_n_dla_dolnej_granicy_99proc": {str(b): min_n(b) for b in (0, 1, 2, 3, 5, 10)}}
wynik["dolna_granica_przy_obserwowanej_trafnosci"] = {}
for n in (300, 500, 1000, 2000, 5000):
    wynik["dolna_granica_przy_obserwowanej_trafnosci"][str(n)] = {
        f"{p}": round(dolna_granica(round(p * n), n), 4) for p in (0.99, 0.995, 0.998)}
# efekt skupien: m pozycji na zapytanie, korelacja wewnatrzgrupowa rho
wynik["efekt_skupien"] = {f"m={m}_rho={r}": round(1 + (m - 1) * r, 2) for m in (3, 5, 10) for r in (0.1, 0.3)}
print(json.dumps(wynik, ensure_ascii=False, indent=1))
