"use client";
import { useState } from "react";
import { FileDown } from "lucide-react";

/**
 * Zaznaczanie orzeczeń na liście i pobranie ich jako jednego dokumentu PDF
 * ze spisem treści. Stan tylko w tym widoku; adres pakietu buduje się z id.
 */
export default function WyborPakietu({ ids }: { ids: number[] }) {
  const [wybrane, ustawWybrane] = useState<number[]>([]);
  const limit = 10;
  function przelacz(id: number) {
    ustawWybrane((w) => (w.includes(id) ? w.filter((x) => x !== id) : w.length < limit ? [...w, id] : w));
  }
  return (
    <div className="pakiet">
      <div className="pakiet__pasek">
        <span className="pakiet__opis">
          {wybrane.length === 0 ? `Zaznacz do ${limit} orzeczeń, żeby pobrać je jako jeden dokument PDF ze spisem treści.` : `Zaznaczono ${wybrane.length} z ${limit}.`}
        </span>
        <a
          className={`lx-btn lx-btn--glowny pakiet__przycisk${wybrane.length === 0 ? " pakiet__przycisk--wyl" : ""}`}
          href={wybrane.length ? `/repo/pakiet?ids=${wybrane.join(",")}` : undefined}
          aria-disabled={wybrane.length === 0}
        >
          <FileDown size={15} aria-hidden="true" /> Pobierz pakiet PDF
        </a>
      </div>
      <div className="pakiet__pola">
        {ids.map((id) => (
          <label key={id} className="pakiet__pole" htmlFor={`pak-${id}`}>
            <input id={`pak-${id}`} type="checkbox" checked={wybrane.includes(id)} onChange={() => przelacz(id)} />
          </label>
        ))}
      </div>
    </div>
  );
}
