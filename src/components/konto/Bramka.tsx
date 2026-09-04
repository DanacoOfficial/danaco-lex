import Link from "next/link";
import FormularzLinku from "./FormularzLinku";
import { OKRES_PROBNY_DNI, PRO } from "@/data/cennik";

/** Zaproszenie do konta dla kogoś, kto wszedł do strefy zamkniętej bez sesji. */
export default function Bramka({ co, powrot, tytul }: { co: string; powrot: string; tytul: string }) {
  return (
    <section className="sekcja lx-pojemnik">
      <div className="bramka">
        <div className="bramka__tresc">
          <p className="sekcja__nad">Konto</p>
          <h1 className="sekcja__tytul">{tytul}</h1>
          <p className="sekcja__lead">
            {co} jest dostępna po zalogowaniu. Rejestracja to jeden adres poczty — bez hasła
            i bez karty — i otwiera {OKRES_PROBNY_DNI} dni bezpłatnego dostępu do repozytorium
            i wyszukiwarki. Potem {PRO.cena} miesięcznie, albo nic, jeśli nie zdecydujesz się zostać.
          </p>
          <p className="konto__drobne">
            Masz już konto? <Link href={`/zaloguj?powrot=${encodeURIComponent(powrot)}`}>Zaloguj się</Link>.
          </p>
        </div>
        <div className="lx-karta bramka__karta">
          <h2 className="karta__tytul">Zacznij {OKRES_PROBNY_DNI} dni bezpłatnie</h2>
          <FormularzLinku cel="rejestracja" powrot={powrot} />
        </div>
      </div>
    </section>
  );
}
