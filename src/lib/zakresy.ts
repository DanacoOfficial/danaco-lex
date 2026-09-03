export const ZAKRESY = [
  { id: "wszystko", nazwa: "Wszystko", opis: "przepisy, orzecznictwo, komentarze i linie" },
  { id: "przepisy", nazwa: "Przepisy", opis: "artykuły aktów prawnych" },
  { id: "orzecznictwo", nazwa: "Orzecznictwo", opis: "orzeczenia sądów" },
  { id: "komentarze", nazwa: "Komentarze", opis: "komentarze do przepisów" },
] as const;

export type IdZakresu = (typeof ZAKRESY)[number]["id"];
