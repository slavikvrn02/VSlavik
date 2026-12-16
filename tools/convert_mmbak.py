"""Convert a Money Manager (.mmbak, SQLite) backup into data for the Budget app.

Usage: python3 -I tools/convert_mmbak.py path/to/file.mmbak out_dir
Writes out_dir/cats.json (category tree), out_dir/hist/YYYY-MM.json (one doc per month)
and out_dir/budgets.json (monthly limits).
"""
import sqlite3, json, sys, os, collections

src, out = sys.argv[1], sys.argv[2]
c = sqlite3.connect(f"file:{src}?mode=ro", uri=True)

def short(uid, used):
    k = ("x" + uid) if len(uid) <= 3 else uid[:4].lower()
    while k in used:
        k = k + "1"
    used.add(k)
    return k

used, ids = set(), {}
rows = c.execute("select ZUID,ZPUID,ZNAME,ZDOTYPE,ZORDER,ZSTATUS,ZISDEL from ZCATEGORY order by ZORDER").fetchall()
for uid, *_ in rows:
    ids[uid] = short(uid, used)
tops = [r for r in rows if r[5] != 2 and not r[6]]
cats = []
for kind, t in (("i", 0), ("e", 1)):
    for r in sorted([r for r in tops if r[3] == t], key=lambda r: r[4]):
        subs = [r2 for r2 in rows if r2[1] == r[0] and r2[5] == 2 and not r2[6]]
        cats.append({"id": ids[r[0]], "t": kind, "n": r[2].strip(),
                     "s": [{"id": ids[s[0]], "n": s[2].strip()} for s in sorted(subs, key=lambda s: s[4])]})
known = {x["id"] for x in cats} | {s["id"] for x in cats for s in x["s"]}
parent = {r[0]: r[1] for r in rows}

def cat_of(uid):
    k = ids.get(uid)
    while k not in known and uid in parent and parent[uid] not in (None, "0"):
        uid = parent[uid]; k = ids.get(uid)
    return k if k in known else ("x17" if "x17" in known else None)

acc = {"1": "cash"}
cur = {"PLN_PLN": "PLN", "PLN_USD": "USD", "PLN_UAH": "UAH"}
months = collections.defaultdict(list)
for (uid, d, typ, a, sub, cu, cat, n, m, asset) in c.execute(
        "select ZUID,ZTXDATESTR,ZDO_TYPE,ZAMOUNT,ZAMOUNTSUB,ZCURRENCYUID,ZCATEGORYUID,ZCONTENT,ZMEMO,ZASSETUID "
        "from ZINOUTCOME where ZISDEL=0 order by ZDATE"):
    if typ not in ("0", "1"):
        continue  # transfers are skipped
    it = {"i": "mm" + uid.replace("-", "")[:12].lower(), "d": d, "t": "e" if typ == "1" else "i",
          "a": round(a, 2), "c": cat_of(cat), "n": (n or "").strip(), "acc": acc.get(asset, "card")}
    if m and m.strip(): it["m"] = m.strip()
    if cur.get(cu, "PLN") != "PLN": it["cur"] = cur[cu]; it["oa"] = round(sub, 2)
    months[d[:7]].append(it)

os.makedirs(os.path.join(out, "hist"), exist_ok=True)
json.dump(cats, open(os.path.join(out, "cats.json"), "w"), ensure_ascii=False)
for k, v in months.items():
    json.dump({"month": k, "items": v}, open(os.path.join(out, "hist", k + ".json"), "w"), ensure_ascii=False)
bud = {}
for target, amt in c.execute("select b.ZTARGETUID, a.ZAMOUNT from ZBUDGET b join ZBUDGETAMOUNT a on a.ZBUDGETUID=b.ZUID "
                             "where a.ZBUDGETPERIOD=0"):  # also limits switched off in MM
    if cat_of(target): bud[cat_of(target)] = amt
json.dump(bud, open(os.path.join(out, "budgets.json"), "w"), ensure_ascii=False)
print(len(cats), "categories,", sum(map(len, months.values())), "transactions in", len(months), "months, budgets", bud)
