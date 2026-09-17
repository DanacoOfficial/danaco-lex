#!/usr/bin/env python3
"""Etykiety wektorów dla lex_przepisy i lex_akty (decyzje 28, 37, 38).

lex_przepisy: „art. X · Nazwa aktu · <tytuł jednostki ≤150>” — jednostki otytułowane
aktów normatywnych; nazwa aktu rozwiązana przez skrót → ELI → wykaz, bez formuły
„Ustawa z dnia … r.”. Wyłączone: nienormatywne, nowelizacyjne, bez tytułu.
lex_akty: pełna nazwa aktu w całości — limit 150 jest umowny i nazwy aktu nie tnie.
"""
import glob
import json
import re
import subprocess
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
W = KORZEN / "zrodla" / "wyciag" / "wektory"
NORM = {"Ustawa", "Rozporządzenie", "Dekret", "Kodeks"}
RXZM = re.compile(r"\bo\s+zmianie\b|zmieniaj[ąa]c", re.I)
RXTRESC_ZM = re.compile(r"^\s*(?:art\.|§)\s*[\w]+\.?\s*\n?\s*W\s+(?:ustawie|rozporz[ąa]dzeniu)\b", re.I)
RXWEJSCIE = re.compile(r"wchodzi\s+w\s+życie", re.I)
# formuła identyfikacyjna na początku tytułu aktu — usuwana z członu 2 przepisu
RXFORMULA = re.compile(
    r"^(?:Ustawa|Rozporządzenie|Dekret|Obwieszczenie|Uchwała|Zarządzenie|Postanowienie)"
    r"(?:\s+[^,]{0,80}?)?\s+z\s+dnia\s+\d{1,2}\s+\w+\s+\d{4}\s*r\.\s*[-–—]?\s*", re.I)
RXNUMER = re.compile(r"^((?:art\.|§)\s*[\w§ .]*?)(?:\s+[A-ZĄĆĘŁŃÓŚŹŻ][\w-]*)?$")


def skroc(s: str, n: int = 150) -> str:
    s = " ".join((s or "").split())
    if len(s) <= n:
        return s
    ciete = s[:n]
    spacja = ciete.rfind(" ")
    return (ciete[:spacja] if spacja > 40 else ciete).rstrip(" ,;–-")


def nazwa_aktu(tytul: str, typ: str = "") -> str:
    """Zdejmuje formulę identyfikacyjną, zostawia to, czym akt sie nazywa.

    Gdy po zdjeciu formuly zostaje sama tresc dopelniacza ("o Strazy Granicznej"),
    dokleja rodzaj aktu, zeby czlon 2 czytal sie jak nazwa: "ustawa o Strazy Granicznej".
    """
    bez = RXFORMULA.sub("", tytul or "").strip().rstrip(".").strip()
    if bez.lower().startswith("w sprawie"):
        bez = bez[len("w sprawie"):].strip()
    if bez.lower().startswith("o ") and typ:
        bez = f"{typ.lower()} {bez}"
    return bez or (tytul or "").rstrip(".")


def czlon1(oznaczenie: str, numer: str, skrot: str) -> str:
    """Zostawia sam numer jednostki; skrót aktu z oznaczenia odpada (jest w członie 2)."""
    o = (oznaczenie or "").strip()
    if skrot and o.endswith(" " + skrot):
        o = o[: -len(skrot) - 1].strip()
    return o or f"art. {numer}"


def main() -> None:
    W.mkdir(parents=True, exist_ok=True)
    skrot_eli = json.loads((W / "skrot-eli.json").read_text(encoding="utf-8"))
    meta = {}
    akty = 0
    with (W / "etykiety-akty.jsonl").open("w", encoding="utf-8") as wa:
        for linia in (KORZEN / "zrodla/01-akty-prawne/wykaz/akty-wykaz.jsonl").open(encoding="utf-8"):
            if not linia.strip():
                continue
            r = json.loads(linia)
            tytul = (r.get("tytul") or "").strip()
            eli = r.get("eli") or (f"DU/{r.get('rok')}/{r.get('pozycja')}" if r.get("rok") else None)
            # Klucz wyłącznie z ELI. Składanie „DU/rok/pozycja" dla wszystkich publikatorów
            # zderzało akty (np. DU/1964/93 = Kodeks cywilny nadpisywane uchwałą z MP).
            klucze = [r.get("eli")]
            if not r.get("eli") and r.get("publikator") == "DU" and r.get("rok"):
                klucze.append(f"DU/{r.get('rok')}/{r.get('pozycja')}")
            for k in klucze:
                if k and k not in meta:
                    meta[k] = (r.get("typ") or "?", tytul, bool(r.get("w_mocy")))
            if not (tytul and eli):
                continue
            wa.write(json.dumps({"eli": eli, "typ": r.get("typ"), "rok": r.get("rok"),
                                 "w_mocy": bool(r.get("w_mocy")), "etykieta": tytul,
                                 "znakow": len(tytul)}, ensure_ascii=False) + "\n")
            akty += 1
    st = {"przepisy": 0, "bez_tytulu": 0, "nowelizacyjne": 0, "nienormatywne": 0, "bez_nazwy_aktu": 0}
    with (W / "etykiety-przepisy.jsonl").open("w", encoding="utf-8") as wp:
        for plik in sorted(glob.glob(str(KORZEN / "zrodla/02-przepisy/artykuly/artykuly.000[1-5].jsonl.zst"))):
            proc = subprocess.Popen(["zstdcat", plik], stdout=subprocess.PIPE)
            for bajty in proc.stdout:
                if not bajty.strip():
                    continue
                r = json.loads(bajty)
                skrot = r.get("akt_skrot") or ""
                tytul_j = (r.get("tytul") or "").strip()
                if not tytul_j:
                    st["bez_tytulu"] += 1
                    continue
                eli = skrot if skrot.startswith("DU/") else skrot_eli.get(skrot)
                typ, tytul_a, _ = meta.get(eli, ("?", "", False))
                tekst = r.get("tekst") or ""
                if RXZM.search(tytul_a) or RXTRESC_ZM.search(tekst) or RXWEJSCIE.search(tekst[:400]):
                    st["nowelizacyjne"] += 1
                    continue
                if typ != "?" and typ not in NORM:
                    st["nienormatywne"] += 1
                    continue
                nazwa = nazwa_aktu(tytul_a, typ)
                if not nazwa:
                    st["bez_nazwy_aktu"] += 1
                    continue
                etykieta = (f"{czlon1(r.get('oznaczenie'), r.get('numer'), skrot)} · "
                            f"{skroc(nazwa, 120)} · {skroc(tytul_j)}")
                wp.write(json.dumps({"id": r.get("id"), "akt": skrot, "eli": eli,
                                     "oznaczenie": r.get("oznaczenie"), "numer_kanon": r.get("numer_kanon"),
                                     "uchylony": r.get("uchylony"), "etykieta": etykieta,
                                     "znakow": len(etykieta)}, ensure_ascii=False) + "\n")
                st["przepisy"] += 1
            proc.wait()
    print(json.dumps({"etykiet_akty": akty, **st}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
