"""Convert a second person's Money Manager backup, mapping their categories onto the app's ids by name.

Usage: python3 -I tools/convert_lila.py file.mmbak out_dir who_id
"""
import sqlite3, json, sys, os, collections
src, out, who = sys.argv[1:4]
c = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
MAP = {  # MM category uid (prefix) -> app category id
 '1': 'x1', '2': 'x2', '3': 'x5', '4': 'x4', '5': 'x5',
 '6': 'x6', '18': 'x6', '19': 'x18', '20': '98f7', '21': 'x6', '155df09e': 'x20', '815efe61': '98f7', 'edef6b5c': 'e5fa',
 '7': 'x7', '22': 'x22', '23': 'x22', '24': 'x24', '25': 'x7',
 '9': 'x9', '26': 'x26', '27': 'x26', '28': 'x28', '29': 'x9',
 '10': 'x10', '30': 'x30', '31': 'x31', '32': 'x32', '33': 'x33',
 '11': 'x11', '34': 'x34', '35': 'x35', '36': 'x36', '37': 'x37', '38': 'x38', 'b7d47f08': 'x37', 'dcac958f': 'x36', '9ed31da6': 'x38', 'b5891c61': 'b6e5',
 '12': 'x12', '39': 'x39', '40': 'x39', '41': 'x41', '42': 'x39', '1c12394f': 'x12',
 '13': 'x13', '43': 'x43', '44': 'x43', '45': '2ee6', '46': 'x46',
 '14': 'x14', '47': 'x14', '48': 'x47', '49': 'x49', '50': 'x48', '9ae20d01': 'd36f',
 '15': 'x15', '51': 'x15', '52': 'x52', '53': 'x52', '54': 'x15',
 '16': 'x16', '17': 'x17', '3b6806eb': '1b2b', '6da40812': '2255', '08fc9c7f': 'home', '7cf1dd40': '5928',
}
def cat(uid):
    k = uid if len(uid) <= 3 else uid[:8].lower()
    if k not in MAP: raise SystemExit('unmapped category ' + uid)
    return MAP[k]
cur = {"PLN_PLN": "PLN", "PLN_USD": "USD", "PLN_UAH": "UAH"}
months = collections.defaultdict(list)
for (uid, d, typ, a, sub, cu, ca, n, m, asset) in c.execute(
        "select ZUID,ZTXDATESTR,ZDO_TYPE,ZAMOUNT,ZAMOUNTSUB,ZCURRENCYUID,ZCATEGORYUID,ZCONTENT,ZMEMO,ZASSETUID "
        "from ZINOUTCOME where ZISDEL=0 order by ZDATE"):
    if typ not in ("0", "1"): continue
    it = {"i": "ml" + uid.replace("-", "")[:12].lower(), "d": d, "t": "e" if typ == "1" else "i",
          "a": round(a, 2), "c": cat(ca), "n": (n or "").strip(), "acc": "cash" if asset == "1" else "card"}
    if m and m.strip(): it["m"] = m.strip()
    if cur.get(cu, "PLN") != "PLN": it["cur"] = cur[cu]; it["oa"] = round(sub, 2)
    months[d[:7]].append(it)
os.makedirs(os.path.join(out, "hist"), exist_ok=True)
for k, v in months.items():
    json.dump({"month": k, "who": who, "items": v}, open(os.path.join(out, "hist", who + "_" + k + ".json"), "w"), ensure_ascii=False)
print(sum(map(len, months.values())), "transactions in", len(months), "months")
