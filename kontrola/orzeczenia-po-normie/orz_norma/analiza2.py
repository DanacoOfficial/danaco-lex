import json, collections, sys
sys.argv = ["x", "lib"]
exec(open("/tmp/orz_norma/analiza.py").read().split('if __name__ == "__main__" and len(sys.argv) > 1')[0])
exec("def kod_z_aktu_prawnego(akt):" + open("/tmp/orz_norma/analiza.py").read().split("def kod_z_aktu_prawnego(akt):")[1].split("def main():")[0])
import psycopg
from psycopg.rows import dict_row
con = psycopg.connect("host=127.0.0.1 dbname=lex user=lex_budowa", row_factory=dict_row)
cur = con.cursor(); cur.execute("SET statement_timeout='120s'"); cur.execute("SET default_transaction_read_only = on")
cur.execute("SELECT orzeczenie_nr, norma FROM pismiennictwo.teza WHERE norma IS NOT NULL AND norma<>''")
T = cur.fetchall()
cur.execute("SELECT orzeczenie_nr, norma, akt_prawny, do_publikacji FROM pismiennictwo.autoteza WHERE norma IS NOT NULL")
A = cur.fetchall()
out = {}
for zap, plik, akt, num, jid in CEL:
    NT = {t["orzeczenie_nr"] for t in T if (num, akt) in set(pary(t["norma"]))}
    NA = set()
    for a in A:
        kap = kod_z_aktu_prawnego(a["akt_prawny"])
        if any(n == num and (k or kap) == akt for n, k in pary(a["norma"])):
            NA.add(a["orzeczenie_nr"])
    U = NT | NA
    cur.execute(f"""WITH q AS (SELECT o.nr, o.stan_tezy, row_number() OVER (ORDER BY
            CASE o.stan_tezy WHEN 'z-teza' THEN 0 WHEN 'z-autoteza' THEN 1 ELSE 2 END,
            CASE o.organ WHEN 'TK' THEN 1 WHEN 'SN' THEN 2 WHEN 'NSA' THEN 3 WHEN 'TSUE' THEN 4 WHEN 'ETPCz' THEN 5 WHEN 'SA' THEN 6 WHEN 'WSA' THEN 7 WHEN 'SO' THEN 8 WHEN 'SR' THEN 9 WHEN 'KIO' THEN 10 WHEN 'inny' THEN 11 WHEN 'powszechny' THEN 12 ELSE 99 END,
            o.cytowan DESC, o.data_orzeczenia DESC, o.nr) AS pozycja,
            EXISTS (SELECT 1 FROM pismiennictwo.teza t WHERE t.orzeczenie_nr=o.nr) AS ma_wiersz_teza,
            EXISTS (SELECT 1 FROM pismiennictwo.teza t WHERE t.orzeczenie_nr=o.nr AND t.postac='teza') AS ma_teze
          FROM orzecznictwo.orzeczenie o WHERE o.przepis_glowny_id=%(j)s)
        SELECT count(*) razem,
               count(*) FILTER (WHERE ma_teze) z_teza_postac_teza,
               count(*) FILTER (WHERE stan_tezy='z-autoteza' AND NOT ma_wiersz_teza) z_autoteza_pusta_w_usludze,
               count(*) FILTER (WHERE stan_tezy='z-teza') z_teza,
               count(*) FILTER (WHERE nr = ANY(%(u)s)) u_pod_pg,
               min(pozycja) FILTER (WHERE nr = ANY(%(u)s)) u_pierwsza_pozycja,
               count(*) FILTER (WHERE nr = ANY(%(u)s) AND pozycja<=20) u_str1,
               count(*) FILTER (WHERE nr = ANY(%(u)s) AND NOT ma_wiersz_teza) u_pod_pg_tezy_puste
        FROM q""", {"j": jid, "u": list(U)})
    r = cur.fetchone()
    cur.execute("""SELECT count(*) FILTER (WHERE o.przepis_glowny_id IS NULL) pg_brak,
                          count(*) FILTER (WHERE o.przepis_glowny_id IS NOT NULL AND o.przepis_glowny_id<>%(j)s) pg_inny,
                          count(*) FILTER (WHERE EXISTS (SELECT 1 FROM orzecznictwo.powolanie p WHERE p.orzeczenie_nr=o.nr AND p.jednostka_id=%(j)s)) z_powolaniem,
                          count(*) FILTER (WHERE o.duplikat_do IS NOT NULL) duplikaty
                   FROM orzecznictwo.orzeczenie o WHERE o.nr = ANY(%(u)s)""", {"j": jid, "u": list(U)})
    r2 = cur.fetchone()
    out[zap] = {"NT": len(NT), "NA": len(NA), "U": len(U), **r, **r2}
    print(zap, out[zap])
json.dump(out, open("/tmp/orz_norma/wynik2.json","w"), ensure_ascii=False, indent=1, default=str)
