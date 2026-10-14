"use client";
import Link from "next/link";
import { useState } from "react";
import { Mail, CheckCircle2 } from "lucide-react";

/**
 * Jeden formularz do rejestracji i logowania: adres poczty, list z linkiem.
 * Bez hasła. Odpowiedź serwera jest taka sama dla znanego i nieznanego adresu.
 */
export default function FormularzLinku({
  cel,
  powrot,
  etykieta,
}: {
  cel: "rejestracja" | "logowanie";
  powrot?: string;
  etykieta?: string;
}) {
  const [email, ustawEmail] = useState("");
  const [zgoda, ustawZgode] = useState(false);
  const [stan, ustawStan] = useState<"pusty" | "wysylanie" | "wyslano" | "blad">("pusty");
  const [blad, ustawBlad] = useState("");

  async function wyslij(e: React.FormEvent) {
    e.preventDefault();
    ustawStan("wysylanie");
    ustawBlad("");
    try {
      const odp = await fetch("/api/konto/link", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, cel, zgoda_regulamin: zgoda, powrot }),
      });
      const tresc = await odp.json();
      if (!odp.ok) {
        ustawBlad(tresc.blad || "Nie udało się wysłać listu.");
        ustawStan("blad");
        return;
      }
      ustawStan("wyslano");
    } catch {
      ustawBlad("Nie udało się połączyć z serwerem.");
      ustawStan("blad");
    }
  }

  if (stan === "wyslano") {
    return (
      <div className="konto__potwierdzenie" role="status">
        <CheckCircle2 size={22} strokeWidth={2} aria-hidden="true" />
        <div>
          <p className="konto__potwierdzenie-tytul">Sprawdź skrzynkę</p>
          <p className="konto__potwierdzenie-tresc">
            Jeśli adres <strong>{email}</strong> jest poprawny, za chwilę przyjdzie na niego
            list z linkiem. {cel === "rejestracja" ? "Link jest ważny 24 godziny." : "Link jest ważny 30 minut."}
            {" "}Zajrzyj też do folderu niechcianej poczty.
          </p>
        </div>
      </div>
    );
  }

  return (
    <form className="konto__formularz" onSubmit={wyslij} noValidate>
      <div className="lx-pole">
        <label className="lx-pole__etykieta" htmlFor="konto-email">Adres poczty</label>
        <input
          id="konto-email"
          className="lx-pole__wejscie"
          type="email"
          name="email"
          autoComplete="email"
          inputMode="email"
          required
          maxLength={254}
          value={email}
          onChange={(e) => ustawEmail(e.target.value)}
          placeholder="imie@kancelaria.pl"
        />
      </div>
      {cel === "rejestracja" && (
        <label className="konto__zgoda">
          <input type="checkbox" checked={zgoda} onChange={(e) => ustawZgode(e.target.checked)} required />
          <span>
            Akceptuję <Link href="/regulamin">regulamin</Link> i przyjmuję do wiadomości{" "}
            <Link href="/polityka-prywatnosci">politykę prywatności</Link>.
          </span>
        </label>
      )}
      {blad && <p className="lx-pole__blad" role="alert">{blad}</p>}
      <button
        type="submit"
        className="btn-hero btn-hero--glowny konto__przycisk"
        disabled={stan === "wysylanie" || !email || (cel === "rejestracja" && !zgoda)}
      >
        <Mail size={17} aria-hidden="true" />
        {stan === "wysylanie" ? "Wysyłanie…" : etykieta || (cel === "rejestracja" ? "Wyślij link i zacznij 7 dni" : "Wyślij link do logowania")}
      </button>
      <p className="konto__drobne">
        Bez hasła: logowanie odbywa się jednorazowym linkiem wysyłanym na Twój adres.
      </p>
    </form>
  );
}
