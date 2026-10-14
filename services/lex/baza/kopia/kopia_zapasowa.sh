#!/usr/bin/env bash
# Kopia zapasowa Danaco LEX — rozdz. 15 planu budowy.
#
# Etapy (argument pierwszy):
#   przygotuj  — sprawdzenie miejsca i utworzenie katalogu pokolenia
#   manifesty  — manifesty i metryki (osobno, do wglądu bez rozpakowania dużych archiwów)
#   kod        — kod, dokumentacja, dzienniki, historia gita
#   qdrant     — migawki kolekcji lex_przepisy i lex_akty przez HTTP
#   zrodla     — cała biblioteka `zrodla_biblioteka/` wedle gałęzi
#   baza-fizyczna — pg_basebackup klastra: podstawa odtworzenia do punktu w czasie
#   baza       — pg_dump katalogowy, równolegle, kompresja zstd (czeka na ciszę ładowania)
#   sumy       — sumy kontrolne i metryka KOPIA.json
#   wszystko   — wszystko po kolei
#
# Nic nie trafia na dysk systemowy (decyzja 18). Nic w bibliotece nie jest kasowane.
set -uo pipefail

PROJEKT=/danaco-server/danaco-projects/danaco-lex
KORZEN=${KOPIA_KORZEN:-/danaco-server/danaco-projects/danaco-lex/environments/production/databases/backups}
STEMPEL=${KOPIA_STEMPEL:-$(date -u +%Y%m%dT%H%M%SZ)}
KOPIA="$KORZEN/$STEMPEL"
# Minimalny zapas wolnego miejsca na /danaco, poniżej którego etap się nie zaczyna.
MIN_WOLNE_GB=${MIN_WOLNE_GB:-80}
ZSTD_POZIOM=${ZSTD_POZIOM:-3}
ZSTD_WATKI=${ZSTD_WATKI:-6}
PG_ZADAN=${PG_ZADAN:-8}
DSN_HOST=127.0.0.1
DSN_PORT=5432
DSN_BAZA="lex"
DSN_UZYTKOWNIK=${PGUSER_KOPIA:-lex_budowa}
QDRANT=http://127.0.0.1:6333
# Klucz API Qdranta z pliku sekretu (ten sam czyta kontener); nagłówek idzie do curl przez deskryptor, nie przez argumenty procesu.
PLIK_KLUCZA_QDRANT=${LEX_QDRANT_KLUCZ_PLIK:-/danaco-server/danaco-config/secrets/danaco-lex/qdrant.env}
qcurl() {
	local klucz
	klucz=$(sed -n 's/^QDRANT__SERVICE__API_KEY=//p' "$PLIK_KLUCZA_QDRANT" 2>/dev/null)
	if [ -n "$klucz" ]; then
		curl -H @<(printf 'api-key: %s\n' "$klucz") "$@"
	else
		curl "$@"
	fi
}
# Ile najdłużej czekać na ciszę ładowania przed zrzutem bazy i ile ma trwać cisza (sekundy).
CZEKAJ_MAX=${CZEKAJ_MAX:-14400}
CISZA_SEK=${CISZA_SEK:-300}

. /danaco-server/danaco-services/postgresql/app/srodowisko.sh 2>/dev/null || true
export PGPASSFILE="${PGPASSFILE:-$HOME/.pgpass}"

log() { printf '%s  %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }
blad() { log "BŁĄD: $*"; echo "$*" >>"$KOPIA/BLEDY.txt"; }

wolne_gb() { df -BG --output=avail /danaco-server/danaco-projects | tail -1 | tr -dc '0-9'; }

sprawdz_miejsce() {
	local w
	w=$(wolne_gb)
	log "wolne na /danaco: ${w} GB (próg ${MIN_WOLNE_GB} GB)"
	if [ "$w" -lt "$MIN_WOLNE_GB" ]; then
		log "PRZERWANE: za mało miejsca — ${w} GB < ${MIN_WOLNE_GB} GB"
		exit 3
	fi
}

# spakuj <katalog-wyjsciowy> <nazwa-archiwum> <katalog-bazowy> <ścieżka...>
# Ścieżki względne wobec katalogu bazowego. Dowiązań NIE rozwijamy: stare ścieżki
# Biblioteka nie ma dowiązań — kopia bierze pliki wprost z zrodla_biblioteka/.
spakuj() {
	local wyjscie=$1 nazwa=$2 baza=$3
	shift 3
	local cel="$wyjscie/$nazwa" rc
	log "pakuję $nazwa  <- $*"
	tar --create --file "$cel" \
		--use-compress-program "zstd -${ZSTD_POZIOM} -T${ZSTD_WATKI}" \
		--directory "$baza" \
		--exclude='__pycache__' --exclude='.ruff_cache' --exclude='*.pyc' \
		--exclude='.mypy_cache' --exclude='.pytest_cache' \
		--warning=no-file-changed --warning=no-file-removed \
		"$@"
	rc=$?
	# 1 = pliki zmieniły się w trakcie czytania (inni agenci dopisują); archiwum jest użyteczne.
	if [ $rc -eq 1 ]; then
		log "UWAGA $nazwa: część plików zmieniła się w trakcie pakowania (kod 1) — archiwum zapisane"
		rc=0
	fi
	if [ $rc -ne 0 ]; then
		blad "$nazwa: tar kod $rc"
		return $rc
	fi
	log "gotowe $nazwa: $(du -h "$cel" | cut -f1)"
}

etap_przygotuj() {
	sprawdz_miejsce
	mkdir -p "$KOPIA"/{baza,qdrant,zrodla-nieodtwarzalne} || exit 3
	log "katalog pokolenia: $KOPIA"
}

etap_manifesty() {
	sprawdz_miejsce
	local lista="$KOPIA/manifesty-lista.txt"
	(
		cd "$PROJEKT" || exit 1
		find zrodla_biblioteka -maxdepth 4 \( -name 'MANIFEST*' -o -name 'METRYKA*' -o -name 'USTALENIA*' \
			-o -name 'POKRYCIE*' -o -name 'HORYZONT*' -o -name 'WIDOK-*' -o -name 'DRZEWO.md' \
			-o -name 'README.md' -o -name 'KONTROLA.md' \) -size -64M -print0 |
			sort -z >"$lista.z"
		tr '\0' '\n' <"$lista.z" >"$lista"
		tar --create --file "$KOPIA/manifesty-i-metryki.tar.zst" \
			--use-compress-program "zstd -${ZSTD_POZIOM} -T${ZSTD_WATKI}" \
			--null --files-from "$lista.z" --warning=no-file-changed
		rm -f "$lista.z"
	)
	log "manifesty: $(wc -l <"$lista") plików, $(du -h "$KOPIA/manifesty-i-metryki.tar.zst" | cut -f1)"
}

etap_kod() {
	sprawdz_miejsce
	# Całe repozytorium bez biblioteki — kod, opisy i warstwa produkcyjna to kilka MB.
	spakuj "$KOPIA" "kod-i-dokumentacja.tar.zst" "$PROJEKT" \
		--exclude='./zrodla_biblioteka' --exclude='./.git' .
}

etap_qdrant() {
	sprawdz_miejsce
	local kol nazwa rc=0
	# Kolekcje czytamy z serwera. Wpisane na sztywno „lex_przepisy lex_akty" pomijały
	# cztery z sześciu kolekcji — kopia obejmuje majątek, nie wybrane szuflady.
	local kolekcje
	kolekcje=$(qcurl -sS "$QDRANT/collections" |
		python3 -c 'import sys,json; print(" ".join(sorted(k["name"] for k in json.load(sys.stdin)["result"]["collections"])))' 2>/dev/null)
	if [ -z "${kolekcje:-}" ]; then
		blad "qdrant: nie udało się odczytać wykazu kolekcji"
		return 1
	fi
	log "kolekcje do zabezpieczenia: $kolekcje"
	for kol in $kolekcje; do
		log "migawka Qdrant: $kol"
		nazwa=$(qcurl -sS -X POST "$QDRANT/collections/$kol/snapshots?wait=true" |
			python3 -c 'import sys,json; print(json.load(sys.stdin)["result"]["name"])' 2>/dev/null)
		if [ -z "${nazwa:-}" ]; then
			blad "qdrant $kol: nie powstała migawka"
			rc=1
			continue
		fi
		if ! qcurl -sS -f -o "$KOPIA/qdrant/$nazwa" "$QDRANT/collections/$kol/snapshots/$nazwa"; then
			blad "qdrant $kol: pobranie $nazwa"
			rc=1
		else
			log "gotowe $nazwa: $(du -h "$KOPIA/qdrant/$nazwa" | cut -f1)"
		fi
		# Kasujemy migawkę po stronie serwera — inaczej zostaje drugi egzemplarz w environments/production/databases/qdrant/storage.
		qcurl -sS -X DELETE "$QDRANT/collections/$kol/snapshots/$nazwa" >/dev/null
		qcurl -sS "$QDRANT/collections/$kol" >"$KOPIA/qdrant/$kol-opis.json"
	done
	return $rc
}

etap_zrodla() {
	sprawdz_miejsce
	local Z="$KOPIA/zrodla"
	mkdir -p "$Z"
	# Układ z 21.09.2026: `zrodla_biblioteka/` to majątek — wyłącznie dokumenty .txt ułożone
	# wedle gałęzi repozytorium wydawcy. Każda gałąź idzie osobnym archiwum, żeby odtworzenie
	# jednej nie wymagało rozpakowania całości.

	# 1. Orzeczenia z tezami i autotezami — treść ze starej bazy i z biegów GPU; nie do pobrania ponownie.
	spakuj "$Z" "01-orzeczenia.tar.zst" "$PROJEKT" zrodla_biblioteka/orzeczenia

	# 2. Piśmiennictwo — komentarze kupione, linie redakcyjne, wzory pism, pozostałe zbiory redakcyjne.
	spakuj "$Z" "02-pismiennictwo.tar.zst" "$PROJEKT" \
		zrodla_biblioteka/komentarze zrodla_biblioteka/linie-orzecznicze zrodla_biblioteka/wzory-pism zrodla_biblioteka/pismiennictwo

	# 3. Interpretacje podatkowe.
	spakuj "$Z" "03-interpretacje.tar.zst" "$PROJEKT" zrodla_biblioteka/interpretacje-podatkowe

	# 4. Akty prawne — skład wedle publikatora (pobierania wstrzymane, więc to też majątek).
	spakuj "$Z" "04-akty.tar.zst" "$PROJEKT" zrodla_biblioteka/akty

	# Kontrola kompletności: każda gałąź biblioteki musi trafić do któregoś archiwum.
	local k
	for k in "$PROJEKT"/zrodla_biblioteka/*/; do
		case "$(basename "$k")" in
			orzeczenia|komentarze|linie-orzecznicze|wzory-pism|pismiennictwo|interpretacje-podatkowe|akty) ;;
			*) blad "zrodla_biblioteka/$(basename "$k") nie jest objęty żadnym archiwum kopii" ;;
		esac
	done
}

# Czy trwa ładowanie? Zwraca 0, gdy cicho.
cicho() {
	local akt
	akt=$(psql -h $DSN_HOST -p $DSN_PORT -U "$DSN_UZYTKOWNIK" -d $DSN_BAZA -X -A -t \
		-c "select count(*) from pg_stat_activity
		     where datname='$DSN_BAZA' and pid <> pg_backend_pid()
		       and state <> 'idle' and usename <> 'lex_odczyt'" 2>/dev/null)
	[ "${akt:-9}" = "0" ] || return 1
	# Biegi budowy uruchomione, ale chwilowo liczące poza bazą — patrzymy też na procesy.
	if ps -eo comm=,args= |
		awk '$1 ~ /^python/ && $0 ~ /baza\/(naprawy|segmentacja|wektory|biblioteka)\// {znaleziono=1} END {exit !znaleziono}'; then
		return 1
	fi
	return 0
}

etap_baza() {
	sprawdz_miejsce
	local start teraz cisza_od=0 w_trakcie=tak
	start=$(date +%s)
	log "czekam na ciszę ładowania (cisza ${CISZA_SEK} s, najdłużej ${CZEKAJ_MAX} s)"
	while :; do
		teraz=$(date +%s)
		if cicho; then
			if [ "$cisza_od" = 0 ]; then
				cisza_od=$teraz
				log "cisza od $(date -u +%H:%M:%SZ)"
			fi
			if [ $((teraz - cisza_od)) -ge "$CISZA_SEK" ]; then
				w_trakcie=nie
				log "ładowanie ucichło — zrzut spójny"
				break
			fi
		else
			[ "$cisza_od" != 0 ] && log "ładowanie wróciło — licznik ciszy od nowa"
			cisza_od=0
		fi
		if [ $((teraz - start)) -ge "$CZEKAJ_MAX" ]; then
			log "UWAGA: upłynął czas oczekiwania — zrzut jako MIGAWKA W TRAKCIE BUDOWY"
			break
		fi
		sleep 20
	done
	echo "$w_trakcie" >"$KOPIA/baza/W-TRAKCIE-BUDOWY.txt"

	log "role i uprawnienia klastra"
	pg_dumpall -h $DSN_HOST -p $DSN_PORT -U "$DSN_UZYTKOWNIK" --globals-only \
		>"$KOPIA/baza/role-klastra.sql" 2>"$KOPIA/baza/role-klastra.err"

	local proba rc=1
	for proba in 1 2 3; do
		log "pg_dump próba $proba (katalogowy, -j $PG_ZADAN, zstd:$ZSTD_POZIOM)"
		rm -rf "$KOPIA/baza/lex-dump"
		pg_dump -h $DSN_HOST -p $DSN_PORT -U "$DSN_UZYTKOWNIK" -d $DSN_BAZA \
			--format=directory --jobs="$PG_ZADAN" --compress="zstd:$ZSTD_POZIOM" \
			--verbose --file="$KOPIA/baza/lex-dump" \
			2>"$KOPIA/baza/pg_dump-proba-$proba.log"
		rc=$?
		[ $rc -eq 0 ] && break
		log "pg_dump kod $rc — patrz baza/pg_dump-proba-$proba.log"
		tail -5 "$KOPIA/baza/pg_dump-proba-$proba.log"
		sleep 120
	done
	if [ $rc -ne 0 ]; then
		blad "pg_dump kod $rc po trzech próbach"
		return $rc
	fi
	log "zrzut gotowy: $(du -sh "$KOPIA/baza/lex-dump" | cut -f1)"

	# Spis zawartości zrzutu — sprawdzenie czytelności bez odtwarzania.
	if pg_restore --list "$KOPIA/baza/lex-dump" >"$KOPIA/baza/SPIS-ZRZUTU.txt" 2>&1; then
		log "spis zrzutu: $(wc -l <"$KOPIA/baza/SPIS-ZRZUTU.txt") pozycji"
	else
		blad "pg_restore --list nie czyta zrzutu"
	fi

	# Liczby z produkcji do porównania po odtworzeniu.
	psql -h $DSN_HOST -p $DSN_PORT -U "$DSN_UZYTKOWNIK" -d $DSN_BAZA -X -A -F$'\t' -t \
		-c "select n.nspname||'.'||c.relname, c.reltuples::bigint, pg_total_relation_size(c.oid)
		      from pg_class c join pg_namespace n on n.oid = c.relnamespace
		     where c.relkind = 'r' and n.nspname not in ('pg_catalog','information_schema')
		     order by 1" >"$KOPIA/baza/LICZBY-PRODUKCJI.tsv" 2>/dev/null
	log "liczby produkcji: $(wc -l <"$KOPIA/baza/LICZBY-PRODUKCJI.tsv") tabel"

	# Majątek gałąź po gałęzi — liczone dokładnie, nie z reltuples.
	# Powód: „akty.akt" to WYŁĄCZNIE akty centralne (Dz.U., M.P.), a prawo
	# miejscowe, unijne, resortowe, nadzór i samorządy zawodowe stoją w osobnych
	# schematach. Kopia sprawdzona po samym `akty.akt` mówiłaby, że wszystko jest,
	# gdy brakuje 82 % zbioru.
	psql -h $DSN_HOST -p $DSN_PORT -U "$DSN_UZYTKOWNIK" -d $DSN_BAZA -X -A -F$'\t' -t -c "
		select 'akty centralne (Dz.U., M.P.)', count(*) from akty.akt
		union all select 'prawo miejscowe', count(*) from prawo_miejscowe_budowa.akt_miejscowy
		union all select 'prawo UE', count(*) from prawo_ue_budowa.akt_ue
		union all select 'nadzor i RIO', count(*) from nadzor_budowa.akt_nadzoru
		union all select 'dzienniki resortowe', count(*) from dzienniki_resortowe_budowa.akt_resortowy
		union all select 'samorzady zawodowe', count(*) from samorzady_budowa.akt
		union all select 'orzeczenia', count(*) from orzecznictwo.orzeczenie
		union all select 'tezy', count(*) from pismiennictwo.teza
		union all select 'komentarze', count(*) from pismiennictwo.komentarz
		union all select 'linie orzecznicze', count(*) from pismiennictwo.linia
		" >"$KOPIA/baza/MAJATEK.tsv" 2>"$KOPIA/baza/MAJATEK-bledy.txt"
	if [ -s "$KOPIA/baza/MAJATEK.tsv" ]; then
		log "majątek objęty kopią:"
		awk -F'\t' '{printf "    %-32s %12s\n", $1, $2; suma+=$2}
		     END {printf "    %-32s %12s\n", "RAZEM (bez orzeczen i pismiennictwa)", "patrz wyzej"}' \
			"$KOPIA/baza/MAJATEK.tsv"
	else
		blad "nie udało się policzyć majątku — patrz baza/MAJATEK-bledy.txt"
	fi

	# Czy zrzut logiczny objął KAŻDY schemat, który jest w bazie.
	psql -h $DSN_HOST -p $DSN_PORT -U "$DSN_UZYTKOWNIK" -d $DSN_BAZA -X -A -t \
		-c "select nspname from pg_namespace where nspname !~ '^pg_'
		     and nspname <> 'information_schema' order by 1" >"$KOPIA/baza/SCHEMATY-BAZY.txt" 2>/dev/null
	local brak=""
	while read -r sch; do
		[ -z "$sch" ] && continue
		grep -q " $sch\." "$KOPIA/baza/SPIS-ZRZUTU.txt" 2>/dev/null || brak="$brak $sch"
	done <"$KOPIA/baza/SCHEMATY-BAZY.txt"
	if [ -n "$brak" ]; then
		blad "zrzut logiczny pomija schematy:$brak"
	else
		log "zrzut logiczny obejmuje wszystkie schematy bazy"
	fi
}

# --- kopia fizyczna klastra (podstawa odtworzenia do punktu w czasie) --------
# pg_dump daje zrzut logiczny — odtwarza stan z chwili zrzutu i nic ponadto.
# Dopiero kopia fizyczna klastra plus archiwum WAL pozwala cofnąć bazę do
# dowolnej minuty po niej. Dlatego od 18.09.2026 robimy oba: fizyczną jako
# podstawę odtworzenia, logiczną jako drugą drogę (czytelną, przenośną między
# wersjami serwera).
etap_baza_fizyczna() {
	log "--- kopia fizyczna klastra (pg_basebackup) ---"
	# Katalog celu musi być pusty, więc dziennik biegu leży OBOK niego, nie w nim.
	mkdir -p "$KOPIA"
	rm -rf "$KOPIA/baza-fizyczna"

	# Segment, od którego WAL będzie potrzebny do odtworzenia tej kopii.
	# Zapisany PRZED kopią, więc jest zachowawczy — nigdy nie za późny.
	local od_segmentu
	od_segmentu=$(psql -h $DSN_HOST -p $DSN_PORT -U "$DSN_UZYTKOWNIK" -d $DSN_BAZA -X -A -t \
		-c "select pg_walfile_name(pg_current_wal_lsn())" 2>/dev/null)
	log "WAL potrzebny od segmentu: ${od_segmentu:-?}"

	local rc
	pg_basebackup -h $DSN_HOST -p $DSN_PORT -U "$DSN_UZYTKOWNIK" \
		-D "$KOPIA/baza-fizyczna" -Ft -Xstream -R \
		--compress=zstd:$ZSTD_POZIOM --checkpoint=fast --progress \
		>"$KOPIA/pg_basebackup.log" 2>&1
	rc=$?
	if [ $rc -ne 0 ]; then
		blad "pg_basebackup kod $rc — patrz pg_basebackup.log"
		tail -5 "$KOPIA/pg_basebackup.log"
		return 1
	fi

	# Od tej chwili przycinanie archiwum WAL ma trzymać wszystko od tego segmentu,
	# a nie ostatnie szesnaście — inaczej odtworzenie do punktu w czasie nie ma
	# z czego odtwarzać. Czyta to `baza/kopia/przycinaj_wal.sh`.
	if [ -n "$od_segmentu" ]; then
		echo "$od_segmentu" >"$PROJEKT/environments/production/databases/wal-archive/PUNKT-ODCIECIA"
		log "punkt odcięcia archiwum WAL ustawiony na $od_segmentu"
	fi

	log "kopia fizyczna: $(du -sh "$KOPIA/baza-fizyczna" | cut -f1)"
}

etap_sumy() {
	log "sumy kontrolne"
	(
		cd "$KOPIA" || exit 1
		find . -type f ! -name 'SUMY.sha256' ! -name 'KOPIA.json' -print0 |
			sort -z | xargs -0 -P 4 -n 16 sha256sum >SUMY.sha256
	)
	python3 - "$KOPIA" "$STEMPEL" <<'PY'
import json, os, subprocess, sys, datetime
kopia, stempel = sys.argv[1], sys.argv[2]
pozycje, razem = [], 0
for k, _, pliki in os.walk(kopia):
    for p in pliki:
        s = os.path.join(k, p)
        try:
            b = os.path.getsize(s)
        except OSError:
            continue
        razem += b
        pozycje.append({"plik": os.path.relpath(s, kopia), "bajty": b})
pozycje.sort(key=lambda x: -x["bajty"])
try:
    rewizja = subprocess.run(["git", "-C", "/danaco-server/danaco-projects/danaco-lex/repositories/danaco-lex", "rev-parse", "HEAD"],
                             capture_output=True, text=True).stdout.strip()
except Exception:
    rewizja = ""
sc = os.path.join(kopia, "baza", "W-TRAKCIE-BUDOWY.txt")
w_trakcie = open(sc).read().strip() if os.path.exists(sc) else ""
json.dump({
    "pokolenie": stempel,
    "sporzadzono": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    "korzen": kopia,
    "rewizja_gita": rewizja,
    "zrzut_bazy_w_trakcie_budowy": w_trakcie,
    "bajty_razem": razem,
    "gib_razem": round(razem / 2**30, 2),
    "plikow": len(pozycje),
    "najwieksze": pozycje[:40],
}, open(os.path.join(kopia, "KOPIA.json"), "w"), ensure_ascii=False, indent=2)
print("KOPIA.json: %.2f GiB w %d plikach" % (razem / 2**30, len(pozycje)))
PY
}

case "${1:-wszystko}" in
przygotuj) etap_przygotuj ;;
manifesty) etap_manifesty ;;
kod) etap_kod ;;
qdrant) etap_qdrant ;;
zrodla) etap_zrodla ;;
baza) etap_baza ;;
baza-fizyczna) etap_baza_fizyczna ;;
sumy) etap_sumy ;;
wszystko)
	etap_przygotuj
	etap_manifesty
	etap_kod
	etap_qdrant
	etap_zrodla
	etap_baza_fizyczna
	etap_baza
	etap_sumy
	log "KONIEC. Błędy: $(cat "$KOPIA/BLEDY.txt" 2>/dev/null || echo brak)"
	;;
*)
	echo "nieznany etap: $1" >&2
	exit 2
	;;
esac
