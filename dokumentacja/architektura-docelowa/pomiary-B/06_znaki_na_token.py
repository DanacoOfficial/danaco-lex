"""Pomiar zastępczy: liczba znaków na token w treści polskich orzeczeń (tokenizer XLM-R modelu BGE-M3).

Służy wyłącznie do rzędu wielkości kosztu generowania tez modelem otwartym; tokenizery innych modeli
różnią się i koszt dla wybranego modelu wymaga pomiaru pilotażowego.
Wejście: pierwsze 400 orzeczeń z plików SN/2022, SO/2019, SA/2018, WSA/2016, SR/2020.
"""
import os, json, subprocess, statistics, itertools
os.environ["OMP_NUM_THREADS"] = "2"
from transformers import AutoTokenizer
W = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/korpus"
tok = AutoTokenizer.from_pretrained("/danaco/programy/modele/embedder")
wyn = {}
wszystkie = []
for org, rok in (("SN", 2022), ("SO", 2019), ("SA", 2018), ("WSA", 2016), ("SR", 2020)):
    p = subprocess.Popen(["zstd", "-dcq", f"{W}/{org}/{rok}.jsonl.zst"], stdout=subprocess.PIPE)
    r = []
    for l in itertools.islice(p.stdout, 400):
        t = json.loads(l).get("tekst") or ""
        if len(t) < 500:
            continue
        n = len(tok(t, add_special_tokens=False)["input_ids"])
        r.append((len(t), n))
    p.kill()
    wszystkie += r
    wyn[org] = {"orzeczen": len(r), "znakow_na_token_mediana": round(statistics.median(a / b for a, b in r), 3),
                "tokenow_mediana": statistics.median(b for _, b in r)}
wyn["razem_znakow_na_token"] = round(sum(a for a, _ in wszystkie) / sum(b for _, b in wszystkie), 3)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyniki", "06_znaki_na_token.json")
json.dump(wyn, open(out, "w"), ensure_ascii=False, indent=1)
print(wyn)
