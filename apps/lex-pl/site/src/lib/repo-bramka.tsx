import { redirect } from "next/navigation";
import { sesja } from "@/lib/sesja";
import type { Dostep, Uzytkownik } from "@/lib/konta";
import OknoPro from "@/components/konto/OknoPro";
import Bramka from "@/components/konto/Bramka";

/**
 * Bramka repozytorium: jedno miejsce dla wszystkich stron /repo. Bez sesji —
 * zaproszenie; po okresie bezpłatnym — okno Pro; usługa kont nie odpowiada —
 * komunikat. Zwraca sesję albo gotowy element do wyrenderowania.
 */
export async function bramkaRepozytorium(powrot: string): Promise<
  { ok: true; uzytkownik: Uzytkownik; dostep: Dostep } | { ok: false; element: React.ReactElement }
> {
  const s = await sesja();
  if (!s.ok) {
    return {
      ok: false,
      element: (
        <section className="sekcja lx-pojemnik">
          <h1 className="sekcja__tytul">Repozytorium chwilowo niedostępne</h1>
          <p className="sekcja__lead">Usługa kont nie odpowiada. Strony tematyczne działają normalnie.</p>
        </section>
      ),
    };
  }
  if (!s.zalogowany) {
    return { ok: false, element: <Bramka co="Repozytorium prawa" powrot={powrot} tytul="Repozytorium działa po zalogowaniu" /> };
  }
  if (!s.dostep.repozytorium) {
    return { ok: false, element: <OknoPro dostep={s.dostep} co="Repozytorium" /> };
  }
  return { ok: true, uzytkownik: s.uzytkownik, dostep: s.dostep };
}

export function przekierujDoLogowania(powrot: string): never {
  redirect(`/zaloguj?powrot=${encodeURIComponent(powrot)}`);
}
