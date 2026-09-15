#!/usr/bin/env bash
# Kopia zapasowa Danaco LEX — rozdz. 15 planu budowy.
#
# Etapy (argument pierwszy):
#   przygotuj  — sprawdzenie miejsca i utworzenie katalogu pokolenia
#   manifesty  — manifesty i metryki (osobno, do wglądu bez rozpakowania dużych archiwów)
#   kod        — kod, dokumentacja, dzienniki, historia gita
#   qdrant     — migawki kolekcji lex_przepisy i lex_akty przez HTTP
#   zrodla     — materiał nieodtwarzalny ze `zrodla/` i produkty pośrednie `baza/dane-posrednie/`
#   baza       — pg_dump katalogowy, równolegle, kompresja zstd (czeka na ciszę ładowania)
#   sumy       — sumy kontrolne i metryka KOPIA.json
#   wszystko   — wszystko po kolei
#
# Nic nie trafia na dysk systemowy (decyzja 18). Nic w `zrodla/` nie jest kasowane.
set -uo pipefail

PROJEKT=/danaco/projekty/danaco-lex
KORZEN=${KOPIA_KORZEN:-/danaco/projekty/danaco-lex/bazy-danych/kopie}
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
# Ile najdłużej czekać na ciszę ładowania przed zrzutem bazy i ile ma trwać cisza (sekundy).
CZEKAJ_MAX=${CZEKAJ_MAX:-14400}
CISZA_SEK=${CISZA_SEK:-300}

. /danaco/programy/postgresql-18/srodowisko.sh 2>/dev/null || true
export PGPASSFILE="${PGPASSFILE:-$HOME/.pgpass}"

log() { printf '%s  %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }
blad() { log "BŁĄD: $*"; echo "$*" >>"$KOPIA/BLEDY.txt"; }

wolne_gb() { df -BG --output=avail /danaco | tail -1 | tr -dc '0-9'; }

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
# `zrodla/wyciag/...` to dowiązania do nowego drzewa — rozwinięcie zdublowałoby dane.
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
		find zrodla -maxdepth 4 \( -name 'MANIFEST*' -o -name 'METRYKA*' -o -name 'USTALENIA*' \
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
	# Całe repozytorium bez źródeł, bez produktów pośrednich i bez indeksu SQLite usługi.
	spakuj "$KOPIA" "kod-i-dokumentacja.tar.zst" "$PROJEKT" \
		--exclude='./zrodla' --exclude='./baza/dane-posrednie' --exclude='./uslugi/indeksy' .
}

etap_qdrant() {
	sprawdz_miejsce
	local kol nazwa rc=0
	for kol in lex_przepisy lex_akty; do
		log "migawka Qdrant: $kol"
		nazwa=$(curl -sS -X POST "$QDRANT/collections/$kol/snapshots?wait=true" |
			python3 -c 'import sys,json; print(json.load(sys.stdin)["result"]["name"])' 2>/dev/null)
		if [ -z "${nazwa:-}" ]; then
			blad "qdrant $kol: nie powstała migawka"
			rc=1
			continue
		fi
		if ! curl -sS -f -o "$KOPIA/qdrant/$nazwa" "$QDRANT/collections/$kol/snapshots/$nazwa"; then
			blad "qdrant $kol: pobranie $nazwa"
			rc=1
		else
			log "gotowe $nazwa: $(du -h "$KOPIA/qdrant/$nazwa" | cut -f1)"
		fi
		# Kasujemy migawkę po stronie serwera — inaczej zostaje drugi egzemplarz w /danaco/qdrant.
		curl -sS -X DELETE "$QDRANT/collections/$kol/snapshots/$nazwa" >/dev/null
		curl -sS "$QDRANT/collections/$kol" >"$KOPIA/qdrant/$kol-opis.json"
	done
	return $rc
}

etap_zrodla() {
	sprawdz_miejsce
	local Z="$KOPIA/zrodla-nieodtwarzalne"
	mkdir -p "$Z"

	# 1. Wyciąg z nieistniejącej już starej bazy lex.db (decyzja 34) — nie do pobrania.
	spakuj "$Z" "01-ze-starej-bazy.tar.zst" "$PROJEKT" \
		zrodla/03-orzecznictwo/korpus \
		zrodla/03-orzecznictwo/bez-pliku-zrodlowego \
		zrodla/03-orzecznictwo/standardyprawa-z-bazy \
		zrodla/02-przepisy \
		zrodla/01-akty-prawne/wykaz/akty

	# 2. Archiwa Danaco i materiał przepisany ręcznie — nie ma tego w sieci.
	spakuj "$Z" "02-archiwa-danaco.tar.zst" "$PROJEKT" \
		zrodla/03-orzecznictwo/archiwum-rtf-danaco \
		zrodla/01-akty-prawne/archiwum-rtf \
		zrodla/01-akty-prawne/rtf-import-20260914 \
		zrodla/01-akty-prawne/przepisane

	# 3. Tezy i autotezy — bieg GPU, którego na tym serwerze nie da się powtórzyć (brak karty).
	spakuj "$Z" "03-tezy-i-autotezy.tar.zst" "$PROJEKT" \
		zrodla/04-tezy

	# 4. Komentarze — 12 zakupionych ksiąg; odtworzenie znaczy ponowny zakup.
	spakuj "$Z" "04-komentarze-i-linie.tar.zst" "$PROJEKT" \
		zrodla/06-komentarze \
		zrodla/05-linie-orzecznicze

	# 5. Wynik napraw i wykazy kanoniczne — godziny pracy, nie pobranie.
	spakuj "$Z" "05-naprawy-i-wykazy.tar.zst" "$PROJEKT" \
		zrodla/03-orzecznictwo/naprawy \
		zrodla/03-orzecznictwo/wykaz \
		zrodla/03-orzecznictwo/graf-cytowan \
		zrodla/03-orzecznictwo/pomocnicze \
		zrodla/03-orzecznictwo/mapa-id-danaco.tsv \
		zrodla/01-akty-prawne/wykaz \
		zrodla/01-akty-prawne/wersje-tekstow \
		zrodla/01-akty-prawne/eli-O-tekst \
		zrodla/01-akty-prawne/eli-O-ocr \
		zrodla/01-akty-prawne/eli-O-ocr-strony

	# 6. Materiał poza bazą i wyciąg roboczy (etykiety wektorowe, indeks DanacoLex).
	spakuj "$Z" "06-poza-baza-i-wyciag.tar.zst" "$PROJEKT" \
		zrodla/90-poza-baza \
		zrodla/wyciag/wektory \
		zrodla/wyciag/baza-finalna \
		zrodla/wyciag/indeks-danacolex.tsv \
		zrodla/wyciag/MANIFEST-BAZY.json \
		zrodla/wyciag/HORYZONT-KOMPLETNOSCI.json \
		zrodla/DRZEWO.md

	# 7. Produkty pośrednie budowy — wsad ładowaczy rozdz. 8–9.
	spakuj "$Z" "07-produkty-posrednie-budowy.tar.zst" "$PROJEKT" \
		baza/dane-posrednie

	# 8. Reszta katalogów nieodtwarzalnych, których DRZEWO.md nie wymienia
	#    (powstały później albo są wynikiem rozdzielenia eli-T regułą S4).
	spakuj "$Z" "08-uzupelnienie.tar.zst" "$PROJEKT" \
		zrodla/03-orzecznictwo/powiazania \
		zrodla/03-orzecznictwo/tk-eli-t \
		zrodla/03-orzecznictwo/sokik-klauzule \
		zrodla/03-orzecznictwo/METRYKA.md \
		zrodla/01-akty-prawne/eli-T-stara-konwencja \
		zrodla/01-akty-prawne/METRYKA.md
}

# Czy trwa ładowanie? Zwraca 0, gdy cicho.
cicho() {
	local akt
	akt=$(psql -h $DSN_HOST -p $DSN_PORT -U "$DSN_UZYTKOWNIK" -d $DSN_BAZA -X -A -t \
		-c "select count(*) from pg_stat_activity
		     where datname='$DSN_BAZA' and pid <> pg_backend_pid()
		       and state <> 'idle' and usename <> 'lex_odczyt'" 2>/dev/null)
	[ "${akt:-9}" = "0" ] || return 1
	# Ładowacze uruchomione, ale chwilowo liczące poza bazą — patrzymy też na procesy.
	if ps -eo comm=,args= |
		awk '$1 ~ /^python/ && $0 ~ /(baza\/ladowanie\/|wstaw_89\.py)/ {znaleziono=1} END {exit !znaleziono}'; then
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
    rewizja = subprocess.run(["git", "-C", "/danaco/projekty/danaco-lex", "rev-parse", "HEAD"],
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
sumy) etap_sumy ;;
wszystko)
	etap_przygotuj
	etap_manifesty
	etap_kod
	etap_qdrant
	etap_zrodla
	etap_baza
	etap_sumy
	log "KONIEC. Błędy: $(cat "$KOPIA/BLEDY.txt" 2>/dev/null || echo brak)"
	;;
*)
	echo "nieznany etap: $1" >&2
	exit 2
	;;
esac
