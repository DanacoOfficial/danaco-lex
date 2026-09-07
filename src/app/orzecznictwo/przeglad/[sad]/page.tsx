import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import HeroPodstrony from "@/components/layout/HeroPodstrony";
import { OKRES_PROBNY_DNI } from "@/data/cennik";
import { ZBIORY_SADOW, liczba, type KluczZbioru } from "@/data/baza";
import { ogStrony } from "@/lib/meta";

// Liczba orzeczeń i przykładowa sygnatura pochodzą z `data/baza.ts` — pomiaru bazy,
// nie z literału wpisanego w stronę. Opis, dopełniacz i zakres to redakcja własna.
const OPISY: Record<KluczZbioru, { dopelniacz: string; opis: string; zakres: string }> = {
  sn: { dopelniacz: "Sądu Najwyższego", opis: "Uchwały, wyroki i postanowienia Izby Cywilnej, Karnej, Pracy i Ubezpieczeń Społecznych oraz Kontroli Nadzwyczajnej. Najczęściej cytowany zbiór w bazie — wejście do każdej linii orzeczniczej.", zakres: "uchwały składu siedmiu sędziów, zagadnienia prawne, kasacje" },
  sa: { dopelniacz: "sądów apelacyjnych", opis: "Orzeczenia jedenastu sądów apelacyjnych w sprawach cywilnych, karnych, pracy i ubezpieczeń — druga instancja dla spraw okręgowych.", zakres: "apelacje, zażalenia, sprawy o dużej wartości przedmiotu sporu" },
  so: { dopelniacz: "sądów okręgowych", opis: "Pierwsza instancja w sprawach większych i druga dla rejonowych: rozwody, odszkodowania, spory gospodarcze, apelacje od nakazów zapłaty.", zakres: "sprawy cywilne, gospodarcze, rodzinne, pracy" },
  sr: { dopelniacz: "sądów rejonowych", opis: "Wybór orzeczeń pierwszej instancji: nakazy zapłaty, drobne roszczenia, sprawy rodzinne i karne. Zbiór wyrywkowy — nie każde orzeczenie trafia do publikacji.", zakres: "sprawy codzienne: zapłata, najem, alimenty, wykroczenia" },
  nsa: { dopelniacz: "Naczelnego Sądu Administracyjnego", opis: "Skargi kasacyjne od wyroków wojewódzkich sądów administracyjnych: podatki, budownictwo, cudzoziemcy, dostęp do informacji publicznej, samorząd.", zakres: "uchwały siedmiu sędziów, skargi kasacyjne" },
  wsa: { dopelniacz: "wojewódzkich sądów administracyjnych", opis: "Największy zbiór w bazie: szesnaście sądów, kontrola decyzji administracyjnych i interpretacji podatkowych w pierwszej instancji.", zakres: "decyzje podatkowe, budowlane, planistyczne, administracyjne" },
  tk: { dopelniacz: "Trybunału Konstytucyjnego", opis: "Wyroki i postanowienia w sprawach zgodności ustaw z Konstytucją, skargi konstytucyjne, pytania prawne sądów.", zakres: "kontrola konstytucyjności, skargi konstytucyjne" },
  kio: { dopelniacz: "Krajowej Izby Odwoławczej", opis: "Odwołania w zamówieniach publicznych: opis przedmiotu zamówienia, wykluczenia, rażąco niska cena, unieważnienie postępowania.", zakres: "zamówienia publiczne" },
  interpretacje: { dopelniacz: "interpretacji podatkowych", opis: "Indywidualne interpretacje Dyrektora Krajowej Informacji Skarbowej: VAT, PIT, CIT, podatek od czynności cywilnoprawnych.", zakres: "podatki dochodowe, VAT, podatek od czynności cywilnoprawnych" },
};

function zbior(klucz: string) {
  if (!(klucz in ZBIORY_SADOW)) return null;
  const k = klucz as KluczZbioru;
  return { klucz: k, ...ZBIORY_SADOW[k], ...OPISY[k] };
}

export async function generateStaticParams() { return Object.keys(ZBIORY_SADOW).map((sad) => ({ sad })); }

export async function generateMetadata({ params }: { params: Promise<{ sad: string }> }): Promise<Metadata> {
  const { sad } = await params; const s = zbior(sad);
  if (!s) return {};
  const tytul = `Orzecznictwo ${s.dopelniacz}`;
  const opis = `${liczba(s.n)} orzeczeń ${s.dopelniacz} w bazie Danaco LEX. ${s.opis}`;
  return { title: tytul, description: opis, ...ogStrony(tytul, opis, `/orzecznictwo/przeglad/${sad}`) };
}

export default async function Strona({ params }: { params: Promise<{ sad: string }> }) {
  const { sad } = await params; const s = zbior(sad);
  if (!s) notFound();
  const kod = s.klucz === "interpretacje" ? "interpretacja" : s.klucz.toUpperCase();
  return (
    <>
      <HeroPodstrony nadtytul="Orzecznictwo · przegląd" tytul={s.nazwa} wyrozniony={`${liczba(s.n)} orzeczeń`} lead={<>{s.opis}</>} dzialania={[{ href: `/repo/orzeczenia?sad=${kod}`, nazwa: <>Otwórz zbiór w repozytorium &rarr;</>, glowne: true }, { href: "/szukaj", nazwa: "Zapytaj wyszukiwarkę" }]} />
      <section className="sekcja lx-pojemnik">
        <ul className="lista-czysta siatka siatka--3">
          <li className="lx-karta repo__karta"><h2 className="repo__jednostka">Zakres</h2><p className="repo__opis">{s.zakres}</p></li>
          <li className="lx-karta repo__karta"><h2 className="repo__jednostka">Przykład sygnatury</h2><p className="repo__opis"><span className="lx-kotwica">{s.przyklad}</span> — sygnatura z tego zbioru, sprawdzona w bazie. Po sygnaturze szukasz w <Link href="/repo/orzeczenia">orzecznictwie</Link>.</p></li>
          <li className="lx-karta repo__karta"><h2 className="repo__jednostka">Co dalej</h2><p className="repo__opis">Orzeczenie w repozytorium pokazuje powołane przepisy, orzeczenia cytujące i cytowane oraz pobranie do PDF. Dostęp: {OKRES_PROBNY_DNI} dni bezpłatnie.</p></li>
        </ul>
        <p className="sekcja__wiecej">Inne zbiory: {Object.entries(ZBIORY_SADOW).filter(([k]) => k !== s.klucz).map(([k, v], i) => <span key={k}>{i > 0 ? " · " : ""}<Link href={`/orzecznictwo/przeglad/${k}`}>{v.nazwa}</Link></span>)}</p>
      </section>
    </>
  );
}
