"""Convert a Money Manager backup kept in UAH (main currency) into app history in PLN.

The original amount and currency stay on each entry (cur, oa); the PLN amount uses the
UAH/PLN rate implied by the backup's own PLN entries nearest in date.
Usage: python3 -I tools/convert_uah.py file.mmbak cats.json out_dir [rates_dir]
rates_dir holds YYYY-MM-DD.json files from the @fawazahmed0/currency-api npm package
(v1/currencies/pln.min.json); with it, daily market rates are used instead.
"""
import sqlite3, json, sys, os, collections, datetime
D = lambda x: datetime.date.fromisoformat(x)
src, catf, out = sys.argv[1:4]
rdir = sys.argv[4] if len(sys.argv) > 4 else None
FX = {f[:10]: json.load(open(os.path.join(rdir, f)))["pln"] for f in os.listdir(rdir) if os.path.getsize(os.path.join(rdir, f))} if rdir else {}
def pln_per(code, d):
    k = min(FX, key=lambda x: abs((D(x) - D(d)).days))
    return 1 / FX[k][code.lower()]
c = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
live = json.load(open(catf)); live = live.get("list", live) if isinstance(live, dict) else live
known = {x["id"] for x in live} | {s["id"] for x in live for s in x.get("s", [])}
rows = c.execute("select ZUID,ZPUID,ZORDER from ZCATEGORY order by ZORDER").fetchall()
used, ids, parent = set(), {}, {}
for uid, pu, _ in rows:
    k = ("x" + uid) if len(uid) <= 3 else uid[:4].lower()
    while k in used: k += "1"
    used.add(k); ids[uid] = k; parent[uid] = pu
MERGED = {"x27": "x26"}  # Metro was merged into public transport
def cat(uid):
    while uid:
        k = MERGED.get(ids.get(uid), ids.get(uid))
        if k in known: return k
        uid = parent.get(uid) if parent.get(uid) not in (None, "0") else None
    return "x17"
pts = sorted((d, a / s) for d, a, s in c.execute(
    "select ZTXDATESTR,ZAMOUNT,ZAMOUNTSUB from ZINOUTCOME where ZISDEL=0 and ZCURRENCYUID='UAH_PLN' and ZAMOUNTSUB>0"))
def uah_per_pln(d):
    near = sorted(pts, key=lambda p: abs((D(p[0]) - D(d)).days))[:5]
    return sorted(r for _, r in near)[len(near) // 2]
months, miss = collections.defaultdict(list), collections.Counter()
for uid, d, typ, a, sub, cu, ca, n, m, asset in c.execute(
        "select ZUID,ZTXDATESTR,ZDO_TYPE,ZAMOUNT,ZAMOUNTSUB,ZCURRENCYUID,ZCATEGORYUID,ZCONTENT,ZMEMO,ZASSETUID "
        "from ZINOUTCOME where ZISDEL=0 order by ZDATE"):
    if typ not in ("0", "1"): continue
    code = cu.split("_")[1]
    k = cat(ca)
    if k == "x17": miss[ca] += 1
    it = {"i": "mu" + uid.replace("-", "")[:12].lower(), "d": d, "t": "e" if typ == "1" else "i",
          "c": k, "n": (n or "").strip(), "acc": "cash" if asset == "1" else "card"}
    if code == "PLN":
        it["a"] = round(sub, 2)
    else:
        pln = round(sub * pln_per(code, d), 2) if FX else round(a / uah_per_pln(d), 2)
        it.update(a=pln, cur=code, oa=round(sub, 2), rate=round(pln / sub, 4))
    if m and m.strip(): it["m"] = m.strip()
    months[d[:7]].append(it)
os.makedirs(os.path.join(out, "hist"), exist_ok=True)
for k, v in months.items():
    json.dump({"month": k, "items": v}, open(os.path.join(out, "hist", k + ".json"), "w"), ensure_ascii=False)
print(sum(map(len, months.values())), "transactions in", len(months), "months; to Інше:", dict(miss))
print("UAH per PLN range:", round(min(r for _, r in pts), 3), round(max(r for _, r in pts), 3))
