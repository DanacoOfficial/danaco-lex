import Link from "next/link";
import { STOPKA } from "@/data/nawigacja";
import { STAN_BAZY } from "@/data/baza";
import { liczbaZ, ORZECZENIA, PRZEPISY } from "@/lib/odmiana";
import Znak from "./Znak";

export default function Stopka() {
  return (
    <footer className="stopka">
      <div className="lx-pojemnik lx-pojemnik--szeroki">
        <div className="stopka__siatka">
          <div>
            <div className="stopka__znak"><Znak wysokosc={34} naCiemnym /></div>
            <p className="stopka__opis">Baza polskiego prawa z wyszukiwarką, która układa zapytania za Ciebie.</p>
            <p className="stopka__liczby">
              {liczbaZ(STAN_BAZY.orzeczenia, ORZECZENIA)} · {liczbaZ(STAN_BAZY.artykuly, PRZEPISY)}
              <br />stan na {STAN_BAZY.data}
            </p>
          </div>
          {STOPKA.map((g) => (
            <div key={g.tytul}>
              <p className="stopka__grupa-tyt">{g.tytul}</p>
              <ul className="stopka__lista">{g.pozycje.map((p) => (<li key={p.href}><Link href={p.href} className="stopka__link">{p.nazwa}</Link></li>))}</ul>
            </div>
          ))}
        </div>
        <div className="stopka__dol">
          <p>Danaco LEX v1.0.0 / © Danaco Holding Group</p>
          <p className="stopka__zastrzezenie">Serwis udostępnia materiał źródłowy. Nie stanowi porady prawnej ani opinii i nie zastępuje pomocy adwokata lub radcy prawnego.</p>
        </div>
      </div>
    </footer>
  );
}
