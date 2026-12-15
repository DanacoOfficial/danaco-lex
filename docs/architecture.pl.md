# Danaco LEX: Przegląd architektury

Schemat pokazuje główne części produktu i kierunek żądań. Pomija hosty, adresy i szczegóły realizacji. Opis części zawiera [wersja angielska](architecture.md).

```mermaid
flowchart LR
    U([Użytkownik])
    C0["Biblioteka źródeł"]
    C1["Budowa bazy"]
    C2["Usługa zapytań"]
    C3["Witryna"]
    U --> C0
    C0 --> C1
    C0 --> C2
    C0 --> C3
```

Części produktu:

- Biblioteka źródeł
- Budowa bazy
- Usługa zapytań
- Witryna
