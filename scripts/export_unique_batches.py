import os, json
from collections import OrderedDict

WS = r"C:\Users\YasrAX2\.gemini\antigravity\scratch\portal2_arabic"
inv = json.load(open(os.path.join(WS, "extracted", "master_inventory.json"), encoding="utf-8"))

by_kind = {"caption": OrderedDict(), "ui": OrderedDict(), "subtitle": OrderedDict()}
for it in inv:
    k = it["kind"]
    en = it["en"]
    if en not in by_kind[k]:
        by_kind[k][en] = {"en": en, "sample_key": it["key"], "file": it["file"], "count": 0}
    by_kind[k][en]["count"] += 1

for k, od in by_kind.items():
    items = list(od.values())
    out = os.path.join(WS, "extracted", f"unique_{k}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    print(f"unique_{k}.json: {len(items)} unique strings")
