import re, sys, collections
src = open("/tmp/orz_norma/analiza.py").read().split('if __name__ == "__main__" and len(sys.argv) > 1')[0]
exec(src)
import psycopg
from psycopg.rows import dict_row
con = psycopg.connect("host=127.0.0.1 dbname=lex user=lex_budowa", row_factory=dict_row)
cur = con.cursor(); cur.execute("SET statement_timeout='120s'")
cur.execute("SELECT id, norma FROM pismiennictwo.teza WHERE norma IS NOT NULL AND norma<>''")
T = cur.fetchall()
LUZ = {"KC": r"k\.?\s?c\b|\bKC\b|cywiln", "KPC": r"k\.?\s?p\.?\s?c\b|\bKPC\b|postępowania cywiln", "KPK": r"k\.?\s?p\.?\s?k\b|\bKPK\b|postępowania karn",
       "KK": r"\bk\.?\s?k\b|\bKK\b|kodeks\w* karn", "KPA": r"k\.?\s?p\.?\s?a\b|\bKPA\b|administracyjn", "KP": r"\bk\.?\s?p\b\.?(?!\s?[a-z]\.)|\bKP\b|kodeks\w* pracy"}
for zap, plik, akt, num, jid in CEL:
    rx_num = re.compile(rf"art\.?\s*{num}(?![0-9a-z])", re.I)
    luz = [t for t in T if rx_num.search(t["norma"]) and re.search(LUZ[akt], t["norma"], re.I)]
    parser = {t["id"] for t in T if (num, akt) in set(pary(t["norma"]))}
    luz_ids = {t["id"] for t in luz}
    tylko_luz = [t["norma"] for t in luz if t["id"] not in parser]
    tylko_parser = [t["norma"] for t in T if t["id"] in parser and t["id"] not in luz_ids]
    print(f"{zap}: parser {len(parser)} tez, luźny regex {len(luz_ids)}, tylko luźny {len(tylko_luz)}, tylko parser {len(tylko_parser)}")
    for x in collections.Counter(tylko_luz).most_common(6): print("    luz:", x)
    for x in collections.Counter(tylko_parser).most_common(3): print("    parser:", x)
