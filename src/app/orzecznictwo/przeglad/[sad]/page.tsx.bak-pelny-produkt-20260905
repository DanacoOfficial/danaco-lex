import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import HeroPodstrony from "@/components/layout/HeroPodstrony";
import { OKRES_PROBNY_DNI } from "@/data/cennik";

const SADY: Record<string, { nazwa: string; dopelniacz: string; n: string; opis: string; przyklad: string; zakres: string }> = {
  sn: { nazwa: "Sąd Najwyższy", dopelniacz: "Sądu Najwyższego", n: "201 732", opis: "Uchwały, wyroki i postanowienia Izby Cywilnej, Karnej, Pracy i Ubezpieczeń Społecznych oraz Kontroli Nadzwyczajnej. Najczęściej cytowany zbiór w bazie — wejście do każdej linii orzeczniczej.", przyklad: "III CZP 42/04", zakres: "uchwały składu siedmiu sędziów, zagadnienia prawne, kasacje" },
  sa: { nazwa: "Sądy apelacyjne", dopelniacz: "sądów apelacyjnych", n: "89 424", opis: "Orzeczenia jedenastu sądów apelacyjnych w sprawach cywilnych, karnych, pracy i ubezpieczeń — druga instancja dla spraw okręgowych.", przyklad: "I ACa 1043/21", zakres: "apelacje, zażalenia, sprawy o dużej wartości przedmiotu sporu" },
  so: { nazwa: "Sądy okręgowe", dopelniacz: "sądów okręgowych", n: "158 629", opis: "Pierwsza instancja w sprawach większych i druga dla rejonowych: rozwody, odszkodowania, spory gospodarcze, apelacje od nakazów zapłaty.", przyklad: "II Ca 456/24", zakres: "sprawy cywilne, gospodarcze, rodzinne, pracy" },
  sr: { nazwa: "Sądy rejonowe", dopelniacz: "sądów rejonowych", n: "30 645", opis: "Wybór orzeczeń pierwszej instancji: nakazy zapłaty, drobne roszczenia, sprawy rodzinne i karne. Zbiór wyrywkowy — nie każde orzeczenie trafia do publikacji.", przyklad: "I C 273/25", zakres: "sprawy codzienne: zapłata, najem, alimenty, wykroczenia" },
  nsa: { nazwa: "Naczelny Sąd Administracyjny", dopelniacz: "Naczelnego Sądu Administracyjnego", n: "445 957", opis: "Skargi kasacyjne od wyroków WSA: podatki, budownictwo, cudzoziemcy, dostęp do informacji publicznej, samorząd.", przyklad: "II FSK 1234/22", zakres: "uchwały siedmiu sędziów, skargi kasacyjne" },
  wsa: { nazwa: "Wojewódzkie sądy administracyjne", dopelniacz: "wojewódzkich sądów administracyjnych", n: "1 802 482", opis: "Największy zbiór w bazie: szesnaście sądów, kontrola decyzji administracyjnych i interpretacji podatkowych w pierwszej instancji.", przyklad: "III SA/Wa 1500/24", zakres: "decyzje podatkowe, budowlane, planistyczne, administracyjne" },
  tk: { nazwa: "Trybunał Konstytucyjny", dopelniacz: "Trybunału Konstytucyjnego", n: "13 377", opis: "Wyroki i postanowienia w sprawach zgodności ustaw z Konstytucją, skargi konstytucyjne, pytania prawne sądów.", przyklad: "K 45/07", zakres: "kontrola konstytucyjności, skargi konstytucyjne" },
  kio: { nazwa: "Krajowa Izba Odwoławcza", dopelniacz: "Krajowej Izby Odwoławczej", n: "22 094", opis: "Odwołania w zamówieniach publicznych: opis przedmiotu zamówienia, wykluczenia, rażąco niska cena, unieważnienie postępowania.", przyklad: "KIO 1234/24", zakres: "zamówienia publiczne" },
  interpretacje: { nazwa: "Interpretacje podatkowe", dopelniacz: "interpretacji podatkowych", n: "198 254", opis: "Indywidualne interpretacje Dyrektora Krajowej Informacji Skarbowej: VAT, PIT, CIT, podatek od czynności cywilnoprawnych.", przyklad: "0111-KDIB1-1", zakres: "podatki dochodowe, VAT, PCC" },
};

export async function generateStaticParams() { return Object.keys(SADY).map((sad) => ({ sad })); }

export async function generateMetadata({ params }: { params: Promise<{ sad: string }> }): Promise<Metadata> {
  const { sad } = await params; const s = SADY[sad];
  if (!s) return {};
  return { title: `Orzecznictwo ${s.dopelniacz}`, description: `${s.n} orzeczeń ${s.dopelniacz} w bazie Danaco LEX. ${s.opis}`, alternates: { canonical: `https://danaco-lex.pl/orzecznictwo/przeglad/${sad}` } };
}

export default async function Strona({ params }: { params: Promise<{ sad: string }> }) {
  const { sad } = await params; const s = SADY[sad];
  if (!s) notFound();
  const kod = sad === "interpretacje" ? "interpretacja" : sad.toUpperCase();
  return (
    <>
      <HeroPodstrony nadtytul="Orzecznictwo · przegląd" tytul={s.nazwa} wyrozniony={`${s.n} orzeczeń`} lead={<>{s.opis}</>} dzialania={[{ href: `/repo/orzeczenia?sad=${kod}`, nazwa: <>Otwórz zbiór w repozytorium &rarr;</>, glowne: true }, { href: "/szukaj", nazwa: "Zapytaj wyszukiwarkę" }]} />
      <section className="sekcja lx-pojemnik">
        <div className="siatka siatka--3">
          <div className="lx-karta repo__karta"><p className="repo__jednostka">Zakres</p><p className="repo__opis">{s.zakres}</p></div>
          <div className="lx-karta repo__karta"><p className="repo__jednostka">Przykład sygnatury</p><p className="repo__opis"><span className="lx-kotwica">{s.przyklad}</span> — po sygnaturze szukasz w <Link href="/repo/orzeczenia">orzecznictwie</Link>.</p></div>
          <div className="lx-karta repo__karta"><p className="repo__jednostka">Co dalej</p><p className="repo__opis">Orzeczenie w repozytorium pokazuje powołane przepisy, orzeczenia cytujące i cytowane oraz pobranie do PDF. Dostęp: {OKRES_PROBNY_DNI} dni bezpłatnie.</p></div>
        </div>
        <p className="sekcja__wiecej">Inne zbiory: {Object.entries(SADY).filter(([k]) => k !== sad).map(([k, v], i) => <span key={k}>{i > 0 ? " · " : ""}<Link href={`/orzecznictwo/przeglad/${k}`}>{v.nazwa}</Link></span>)}</p>
      </section>
    </>
  );
}
