-- ---------------------------------------------------------------------------
-- danaco-lex · naprawa 18 · wszystkie zawody zaufania publicznego
--
-- Gałąź `SamorzadZaw` objęła trzy samorządy — adwokacki, lekarski i aptekarski —
-- a ograniczenie tabeli utrwaliło ten zakres. Rozstrzygnięciem Operatora z
-- 16.09.2026 zbiór obejmuje wszystkie zawody zaufania publicznego, czyli te,
-- których samorząd utworzono ustawą (art. 17 ust. 1 Konstytucji).
--
-- Lista nie pochodzi z pamięci, tylko z ustaw ustrojowych stojących w akty.akt:
--
--   nra    adwokaci                  DU/1982/124  Prawo o adwokaturze
--   kirp   radcowie prawni           DU/1982/145  o radcach prawnych
--   krn    notariusze                DU/1991/91   Prawo o notariacie
--   krk    komornicy sądowi          DU/2018/771  o komornikach sądowych
--   kidp   doradcy podatkowi         DU/1996/475  o doradztwie podatkowym
--   pibr   biegli rewidenci          DU/2017/1089 o biegłych rewidentach
--   iarp   architekci                DU/2001/42   o samorządach zawodowych
--   piib   inżynierowie budownictwa  DU/2001/42     architektów oraz inżynierów
--   nil    lekarze i dentyści        DU/2009/1708 o izbach lekarskich
--   kilw   lekarze weterynarii       DU/1991/27   o zawodzie lekarza weterynarii
--   nia    farmaceuci                DU/1991/179  o izbach aptekarskich
--   kidl   diagności laboratoryjni   DU/2022/2280 o medycynie laboratoryjnej
--   pirp   rzecznicy patentowi       DU/2001/509  o rzecznikach patentowych
--   nipip  pielęgniarki i położne    DU/2011/1038 o samorządzie pielęgniarek
--   kif    fizjoterapeuci            DU/2015/1994 o zawodzie fizjoterapeuty
--   kirm   ratownicy medyczni        DU/2022/2705 o zawodzie ratownika medycznego
--
-- Dwóch pozycji na liście nie ma i to jest rozstrzygnięcie, nie przeoczenie:
--
--   urbaniści   — samorządu nie ma. Ustawa deregulacyjna DU/2014/768 wykreśliła
--                 urbanistów z ustawy z 15.12.2000, izby zniesiono 10.08.2014,
--                 a tytuł ustawy brzmi dziś „architektów oraz inżynierów
--                 budownictwa". To nie luka w zbiorze.
--   psycholodzy — samorząd utworzony ustawą DU/2026/187, ale dopiero się
--                 organizuje: Komitet Organizacyjny Izb Psychologów powołano
--                 8.05.2026, I Krajowego Zjazdu jeszcze nie było, organów nie
--                 ma i nie ma czego zbierać. Kod dopisać wtedy, gdy samorząd
--                 zacznie ogłaszać akty — nie wcześniej.
--
-- Na żywej bazie ograniczenie wymieniamy w dwóch krokach: DROP + ADD NOT VALID
-- nie czyta tabeli, a VALIDATE CONSTRAINT bierze tylko blokadę współbieżną.
-- Przepisania tabeli nie ma.
-- ---------------------------------------------------------------------------

SET lock_timeout = '5s';

ALTER TABLE samorzady_budowa.akt DROP CONSTRAINT IF EXISTS akt_samorzad_chk;

ALTER TABLE samorzady_budowa.akt
  ADD CONSTRAINT akt_samorzad_chk
  CHECK (samorzad IN ('nra', 'kirp', 'krn', 'krk', 'kidp', 'pibr',
                      'iarp', 'piib', 'nil', 'kilw', 'nia', 'kidl',
                      'pirp', 'nipip', 'kif', 'kirm')) NOT VALID;

ALTER TABLE samorzady_budowa.akt VALIDATE CONSTRAINT akt_samorzad_chk;
