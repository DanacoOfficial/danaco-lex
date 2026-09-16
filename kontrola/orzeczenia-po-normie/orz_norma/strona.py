import json, sys, collections
sys.argv = ["x", "lib"]
src = open("/tmp/orz_norma/analiza.py").read()
exec(src.split('if __name__ == "__main__" and len(sys.argv) > 1')[0])
exec("def kod_z_aktu_prawnego(akt):" + src.split("def kod_z_aktu_prawnego(akt):")[1].split("def main():")[0])
import psycopg
from psycopg.rows import dict_row
con = psycopg.connect("host=127.0.0.1 dbname=lex user=lex_budowa", row_factory=dict_row)
cur = con.cursor(); cur.execute("SET statement_timeout='120s'")
wynik = json.load(open("/tmp/orz_norma/wynik.json"))
tab = []
for zap, plik, akt, num, jid in CEL:
    nry = [s["nr"] for s in wynik[zap]["strona"]]
    cur.execute("SELECT orzeczenie_nr, norma, pochodzenie, postac FROM pismiennictwo.teza WHERE orzeczenie_nr = ANY(%(n)s)", {"n": nry})
    tz = collections.defaultdict(list)
    for x in cur.fetchall(): tz[x["orzeczenie_nr"]].append(x)
    cur.execute("SELECT orzeczenie_nr, norma, akt_prawny, do_publikacji FROM pismiennictwo.autoteza WHERE orzeczenie_nr = ANY(%(n)s)", {"n": nry})
    at = collections.defaultdict(list)
    for x in cur.fetchall(): at[x["orzeczenie_nr"]].append(x)
    d = json.load(open(f"/tmp/orz_norma/{plik.replace('art_','art__',1)}.json"))["wyniki"][0]
    c = collections.Counter()
    for o in d["orzeczenia"]:
        nr = int(o["adres"].rsplit("/",1)[1])
        rows = tz[nr]
        c["orz"] += 1
        if o["tezy"]: c["z_tezami_w_odp"] += 1
        if any(r["postac"] == "teza" for r in rows): c["z_teza_postac_teza"] += 1
        if rows and all(r["postac"] == "fragment-uzasadnienia" for r in rows): c["tylko_fragment"] += 1
        pokazana_z_norma = any(r["norma"] for r in rows)
        if pokazana_z_norma: c["pokazana_teza_ma_jakakolwiek_norme"] += 1
        pokazana_ten = any((num, akt) in set(pary(r["norma"] or "")) for r in rows)
        auto_ten = any(any(n == num and (k or kod_z_aktu_prawnego(a["akt_prawny"])) == akt for n, k in pary(a["norma"] or "")) for a in at[nr])
        if pokazana_ten: c["pokazana_teza_norma_ten"] += 1
        if auto_ten: c["autoteza_tab_norma_ten"] += 1
        if pokazana_ten or auto_ten: c["norma_ten_gdziekolwiek"] += 1
        if at[nr]: c["ma_autoteze_tab_niepokazana"] += 1
        c["stan_" + o["stan_tezy"]] += 1
    sygn = collections.Counter(o["sygnatura"] for o in d["orzeczenia"])
    c["powtorzone_sygnatury"] = sum(v - 1 for v in sygn.values() if v > 1)
    print(zap, dict(c))
