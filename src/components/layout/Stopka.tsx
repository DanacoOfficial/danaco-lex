import Link from "next/link";
import { STOPKA } from "@/data/nawigacja";
import { STAN_BAZY, liczba } from "@/data/baza";
import Znak from "./Znak";

export default function Stopka() {
  return (
    <footer className="stopka">
      <div className="lx-pojemnik lx-pojemnik--szeroki">
        <div className="stopka__siatka">
          <div>
            <div style={{ marginBottom:".875rem" }}><Znak wysokosc={34} naCiemnym /></div>
            <p style={{ fontSize:".875rem", color:"var(--color-text-light-secondary)", margin:"0 0 .875rem", maxWidth:"26ch" }}>Baza polskiego prawa z wyszukiwarką, która układa zapytania za Ciebie.</p>
            <p style={{ fontSize:".8125rem", color:"var(--color-text-light-muted)", margin:0 }}>{liczba(STAN_BAZY.orzeczenia)} orzeczeń · {liczba(STAN_BAZY.artykuly)} przepisów<br />stan na {STAN_BAZY.data}</p>
          </div>
          {STOPKA.map((g) => (
            <div key={g.tytul}>
              <p className="stopka__grupa-tyt">{g.tytul}</p>
              <ul className="stopka__lista">{g.pozycje.map((p) => (<li key={p.href}><Link href={p.href} className="stopka__link">{p.nazwa}</Link></li>))}</ul>
            </div>
          ))}
        </div>
        <div className="stopka__dol">
          <p style={{ margin:0 }}>Danaco LEX v1.0.0 / © Danaco Holding Group</p>
          <p style={{ margin:0, maxWidth:"60ch" }}>Serwis udostępnia materiał źródłowy. Nie stanowi porady prawnej ani opinii i nie zastępuje pomocy adwokata lub radcy prawnego.</p>
        </div>
      </div>
    </footer>
  );
}
