#!/usr/bin/env python3
"""Odzyskanie promptu Operatora i generuj_autotezy.py z transkryptu tej sesji.
Kosz został opróżniony przez inną sesję zanim zdążyłem skopiować pliki; jedyna kopia
jest w zapisach wywołań Write/Edit oraz w wiadomości Operatora z promptem."""
import hashlib, json, sys
T = sys.argv[1]; OUT = sys.argv[2]
CELE = {"prompt_systemowy.txt": None, "generuj_autotezy.py": None, "popraw_tezy.py": None,
        "przygotuj_pod.sh": None, "NOWY-POD.md": None, "podsumuj_wyniki.py": None, "probka_do_oceny.py": None}
prompt_user = ""
for linia in open(T, encoding="utf-8", errors="replace"):
    try: d = json.loads(linia)
    except Exception: continue
    m = d.get("message") or {}
    tresc = m.get("content")
    if isinstance(tresc, str):
        if d.get("type") == "user" and "liczba_znakow_tezy" in tresc and "BRAK_PODSTAWY" in tresc and len(tresc) > len(prompt_user):
            prompt_user = tresc
        continue
    if not isinstance(tresc, list): continue
    for el in tresc:
        if not isinstance(el, dict): continue
        if el.get("type") == "text" and d.get("type") == "user":
            t = el.get("text", "")
            if "liczba_znakow_tezy" in t and "BRAK_PODSTAWY" in t and len(t) > len(prompt_user): prompt_user = t
        if el.get("type") == "tool_use" and el.get("name") == "Write":
            fp = (el.get("input") or {}).get("file_path", ""); c = (el.get("input") or {}).get("content")
            for nazwa in CELE:
                if fp.endswith("/" + nazwa) and isinstance(c, str): CELE[nazwa] = c  # ostatnia wersja wygrywa
for nazwa, c in CELE.items():
    if c:
        open(f"{OUT}/{nazwa}", "w", encoding="utf-8").write(c)
        print("ODZYSKANO", nazwa, len(c), "B sha", hashlib.sha256(c.encode()).hexdigest()[:12])
    else: print("BRAK w transkrypcie:", nazwa)
if prompt_user:
    open(f"{OUT}/prompt_z_wiadomosci_Operatora.txt", "w", encoding="utf-8").write(prompt_user)
    print("ODZYSKANO wiadomosc Operatora z promptem", len(prompt_user), "B")
else: print("BRAK wiadomosci Operatora z promptem")
