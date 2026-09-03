import Image from "next/image";

/**
 * Znak z pakietu identyfikacji Danaco LEX — plik produkcyjny ze `znak/svg/`,
 * nie rysowany od nowa. Wersja na ciemnym tle jest osobnym plikiem, bo znak
 * nie jest zwykłą inwersją barw.
 */
export default function Znak({
  wysokosc = 34,
  naCiemnym = false,
}: {
  wysokosc?: number;
  naCiemnym?: boolean;
}) {
  const plik = naCiemnym ? "/znak-poziomy-na-ciemnym.svg" : "/znak-poziomy.svg";
  return (
    <Image
      src={plik}
      alt="Danaco LEX"
      width={Math.round((wysokosc * 304) / 64)}
      height={wysokosc}
      priority
      style={{ height: wysokosc, width: "auto" }}
    />
  );
}
