#!/usr/bin/env python3
"""Odzyskanie skryptow orkiestracji podow (zloz_komplet, dokarmiaj_pody, uruchom_pody, ...)
z transkryptow innych sesji — inna sesja skasowala je nieodwracalnie z kosza.
Bierze KAZDY Write z file_path pod katalogowanie/autotezy/; ostatnia wersja wygrywa."""
import hashlib, json, os, sys
OUT = sys.argv[1]; pliki = {}
for T in sys.argv[2:]:
    for linia in open(T, encoding="utf-8", errors="replace"):
        try: d = json.loads(linia)
        except Exception: continue
        tresc = (d.get("message") or {}).get("content")
        if not isinstance(tresc, list): continue
        for el in tresc:
            if isinstance(el, dict) and el.get("type") == "tool_use" and el.get("name") == "Write":
                i = el.get("input") or {}; fp = i.get("file_path", ""); c = i.get("content")
                if "/katalogowanie/autotezy/" in fp and isinstance(c, str):
                    pliki[fp.split("/katalogowanie/autotezy/", 1)[1]] = (c, os.path.basename(T)[:8])
for rel, (c, sesja) in sorted(pliki.items()):
    cel = os.path.join(OUT, rel); os.makedirs(os.path.dirname(cel), exist_ok=True)
    open(cel, "w", encoding="utf-8").write(c)
    print(f"ODZYSKANO {rel} {len(c)} B sha {hashlib.sha256(c.encode()).hexdigest()[:12]} (sesja {sesja})")
print("razem:", len(pliki))
