import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, adresAktu, dataPl, naglowekJednostki, STATUS_KLASA, type Akt, type Jednostka, type WezelStruktury } from "@/lib/repo";
import { NaglowekRepo, Niedostepne, StanAktu } from "@/components/repo/Repo";
import Zapisz from "@/components/repo/Zapisz";
import { liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Akt prawny", robots: { index: false, follow: false } };

const NAZWA_POZIOMU: Record<string, string> = {
  ksiega: "Księga", czesc: "Część", tytul: "Tytuł", dzial: "Dział", rozdzial: "Rozdział", oddzial: "Oddział", podrozdzial: "Podrozdział",
};

/** Spis jednostek jednego węzła: numer bez skrótu aktu, tytuł obok (§ 7). */
function SpisJednostek({ jednostki, href }: { jednostki: Jednostka[]; href: string }) {
  if (jednostki.length === 0) return null;
  return (
    <ol className="lista-czysta repo-spis">
      {jednostki.map((j) => (
        <li key={`${j.numer}-${j.pozycja}`} className={j.uchylony ? "repo-spis__poz repo-spis__poz--uchylona" : "repo-spis__poz"}>
          <Link href={`${href}/${encodeURIComponent(j.numer_kanon || j.numer)}`}>
            <span className="repo-spis__ozn">{naglowekJednostki(j)}</span>
            <span className="repo-spis__tytul">{j.tytul || ""}</span>
          </Link>
        </li>
      ))}
    </ol>
  );
}

/**
 * Akt prawny z wewnętrznym drzewem: księga → tytuł → dział → rozdział →
 * artykuł (§ 6). Gałęzie są zwinięte, otwiera je `details` — bez skryptu,
 * więc spis działa też przy wyłączonym JavaScripcie.
 */
export default async function Strona({ params }: { params: Promise<{ skrot: string }> }) {
  const { skrot } = await params;
  const b = await bramkaRepozytorium(`/repo/akty/${skrot}`);
  if (!b.ok) return b.element;
  const klucz = encodeURIComponent(decodeURIComponent(skrot));
  const [d, st] = await Promise.all([
    repo<{ akt: Akt; jednostki: Jednostka[]; komentarze: number; orzeczen: number }>(`/akty/${klucz}`),
    repo<{ ma_hierarchie: boolean; wezly: WezelStruktury[]; bez_podzialu: Jednostka[]; jednostek: number }>(`/struktura/${klucz}`),
  ]);
  if (!d.ok) return d.kod === "brak_aktu" ? notFound() : <Niedostepne kod={d.kod} />;
  const a = d.akt;
  const href = `/repo/akty/${adresAktu(a.skrot)}`;
  const hierarchia = st.ok && st.ma_hierarchie && st.wezly.length > 0;
  const korzenie = hierarchia ? st.wezly.filter((w) => w.rodzic_id === null) : [];
  const dzieci = (id: number) => (hierarchia ? st.wezly.filter((w) => w.rodzic_id === id) : []);

  function Wezel({ w, stopien }: { w: WezelStruktury; stopien: number }) {
    const pod = dzieci(w.id);
    // Nagłówek gałęzi bierzemy z bazy (ostatni człon ścieżki), bo tam stoi
    // forma redakcyjna aktu. Złożenie z poziomu i numeru jest tylko zapasem.
    const zBazy = (w.sciezka_tekst || "").split("›").pop()?.trim() || "";
    const etykieta = zBazy || `${NAZWA_POZIOMU[w.poziom] || w.poziom}${w.numer ? ` ${w.numer}` : ""}${w.tytul ? `. ${w.tytul}` : ""}`;
    return (
      <li>
        <details className="repo-wezel" open={stopien === 0 && korzenie.length <= 3}>
          <summary className={`repo-wezel__tytul repo-wezel__tytul--${w.poziom}`}>{etykieta}</summary>
          <div className="repo-wezel__wnetrze">
            <SpisJednostek jednostki={w.jednostki} href={href} />
            {pod.length > 0 && (
              <ul className="lista-czysta repo-wezel__dzieci">
                {pod.map((x) => <Wezel key={x.id} w={x} stopien={stopien + 1} />)}
              </ul>
            )}
          </div>
        </details>
      </li>
    );
  }

  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo
        sciezka={[{ href: "/repo/drzewo", nazwa: "Drzewo aktów" }, { href: "/repo/akty", nazwa: "Akty prawne" }, { nazwa: a.nazwa }]}
        tytul={a.nazwa}
        narzedzia={<Zapisz rodzaj="akt" klucz={a.skrot} tytul={a.nazwa} href={href} />}
      >
        <dl className="repo-metryka">
          {a.publikator && <div><dt>Publikator</dt><dd>{a.publikator}</dd></div>}
          {a.data_aktu && <div><dt>Data aktu</dt><dd>{dataPl(a.data_aktu)}</dd></div>}
          {a.wejscie_w_zycie && <div><dt>Wejście w życie</dt><dd>{dataPl(a.wejscie_w_zycie)}</dd></div>}
          {a.wersja_od && <div><dt>Brzmienie od</dt><dd>{dataPl(a.wersja_od)}{a.wersja_do ? ` do ${dataPl(a.wersja_do)}` : " (aktualne)"}</dd></div>}
          <div><dt>Stan</dt><dd><StanAktu grupa={a.status_grupa} surowy={a.status} klasa={STATUS_KLASA[a.status_grupa] || "lx-stan"} /></dd></div>
          <div><dt>Jednostek</dt><dd>{liczba(d.jednostki.length)}</dd></div>
          <div><dt>Powiązań z orzeczeniami</dt><dd>{liczba(d.orzeczen)}</dd></div>
          {d.komentarze > 0 && <div><dt>Komentarzy</dt><dd><Link href={`/repo/komentarze?kodeks=${a.skrot}`}>{liczba(d.komentarze)}</Link></dd></div>}
        </dl>
      </NaglowekRepo>
      {d.jednostki.length === 0 ? (
        <p className="repo__opis">Ten akt nie ma w bazie rozbioru na jednostki redakcyjne — jest znany z metryki i powiązań.</p>
      ) : hierarchia ? (
        <>
          <p className="repo__opis">Spis w układzie aktu. Rozwiń gałąź, żeby zejść do artykułów; podgląd otwiera jeden artykuł naraz.</p>
          <ul className="lista-czysta repo-struktura">
            {korzenie.map((w) => <Wezel key={w.id} w={w} stopien={0} />)}
          </ul>
          {st.ok && st.bez_podzialu.length > 0 && (
            <>
              <h2 className="sekcja__tytul sekcja__tytul--maly">Poza podziałem</h2>
              <SpisJednostek jednostki={st.bez_podzialu} href={href} />
            </>
          )}
        </>
      ) : (
        <SpisJednostek jednostki={d.jednostki} href={href} />
      )}
    </section>
  );
}
