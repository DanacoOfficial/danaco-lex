"use client";
import { useState } from "react";
import { Bookmark, BookmarkCheck } from "lucide-react";

/** Przycisk „Zapisz” — jedna prośba do /api/konto/zapisane, stan trzymany lokalnie. */
export default function Zapisz({ rodzaj, klucz, tytul, href }: { rodzaj: "przepis" | "orzeczenie" | "akt"; klucz: string; tytul: string; href: string }) {
  const [stan, ustawStan] = useState<"nie" | "tak" | "praca">("nie");
  async function przelacz() {
    const nowy = stan === "tak" ? "nie" : "tak";
    ustawStan("praca");
    try {
      const odp = await fetch("/api/konto/zapisane", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dzialanie: nowy === "tak" ? "dodaj" : "usun", rodzaj, klucz, tytul, dane: { href } }),
      });
      ustawStan(odp.ok ? nowy : "nie");
    } catch {
      ustawStan("nie");
    }
  }
  return (
    <button type="button" className="lx-btn lx-btn--obrys repo-zapisz" onClick={przelacz} disabled={stan === "praca"} aria-pressed={stan === "tak"}>
      {stan === "tak" ? <BookmarkCheck size={15} aria-hidden="true" /> : <Bookmark size={15} aria-hidden="true" />}
      {stan === "tak" ? "Zapisane" : "Zapisz"}
    </button>
  );
}
