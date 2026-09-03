"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { NAWIGACJA_GLOWNA } from "@/data/nawigacja";
import Znak from "./Znak";

export default function Naglowek() {
  const sciezka = usePathname();
  const [otwarte, ustawOtwarte] = useState(false);

  return (
    <header
      style={{
        position: "sticky",
        top: 0,
        zIndex: "var(--z-sticky)" as unknown as number,
        background: "color-mix(in srgb, var(--color-bg-page) 92%, transparent)",
        backdropFilter: "blur(8px)",
        borderBottom: "1px solid var(--color-border-subtle)",
      }}
    >
      <div
        className="kontener"
        style={{
          height: "var(--navbar-h)",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "1.5rem",
        }}
      >
        <Link
          href="/"
          style={{ display: "flex", alignItems: "center", gap: "0.625rem", color: "inherit" }}
        >
          <Znak />
          <span
            style={{
              fontFamily: "var(--font-display)",
              fontSize: "1.375rem",
              fontWeight: 700,
              letterSpacing: "-0.01em",
            }}
          >
            Danaco <span style={{ color: "var(--color-brand-gold)" }}>LEX</span>
          </span>
        </Link>

        <nav
          aria-label="Nawigacja główna"
          className="nawigacja-desktop"
          style={{ display: "flex", alignItems: "center", gap: "1.75rem" }}
        >
          {NAWIGACJA_GLOWNA.map((p) => {
            const aktywna = sciezka === p.href || sciezka.startsWith(p.href + "/");
            return (
              <Link
                key={p.href}
                href={p.href}
                aria-current={aktywna ? "page" : undefined}
                style={{
                  fontSize: "0.9375rem",
                  fontWeight: aktywna ? 600 : 500,
                  color: aktywna ? "var(--color-brand-primary)" : "var(--color-text-secondary)",
                }}
              >
                {p.nazwa}
              </Link>
            );
          })}
        </nav>

        <button
          type="button"
          onClick={() => ustawOtwarte((v) => !v)}
          aria-expanded={otwarte}
          aria-label={otwarte ? "Zamknij menu" : "Otwórz menu"}
          className="przycisk-menu"
          style={{
            display: "none",
            background: "none",
            border: "1px solid var(--color-border-default)",
            borderRadius: "var(--radius-input)",
            padding: "0.5rem 0.75rem",
            color: "var(--color-text-primary)",
            cursor: "pointer",
          }}
        >
          Menu
        </button>
      </div>

      {otwarte && (
        <nav
          aria-label="Nawigacja główna, widok wąski"
          className="kontener"
          style={{ paddingBottom: "1rem", display: "grid", gap: "0.75rem" }}
        >
          {NAWIGACJA_GLOWNA.map((p) => (
            <Link key={p.href} href={p.href} onClick={() => ustawOtwarte(false)}>
              {p.nazwa}
            </Link>
          ))}
        </nav>
      )}

      <style>{`
        @media (max-width: 900px) {
          .nawigacja-desktop { display: none !important; }
          .przycisk-menu { display: block !important; }
        }
      `}</style>
    </header>
  );
}
