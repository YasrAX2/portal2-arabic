import os, re, json
from collections import OrderedDict, defaultdict

WS = r"C:\Users\YasrAX2\.gemini\antigravity\scratch\portal2_arabic"
BAK_ROOT = os.path.join(WS, "backups", "originals")

def read_text_auto(path):
    raw = open(path, 'rb').read()
    if raw.startswith(b'\xff\xfe'):
        return raw[2:].decode('utf-16-le'), 'utf-16-le-bom'
    elif raw.startswith(b'\xfe\xff'):
        return raw[2:].decode('utf-16-be'), 'utf-16-be-bom'
    elif raw.startswith(b'\xef\xbb\xbf'):
        return raw[3:].decode('utf-8'), 'utf-8-bom'
    return raw.decode('utf-8', errors='replace'), 'utf-8'

KV_PAIR_RE = re.compile(r'^\s*"((?:\\.|[^"\\])*)"\s+"((?:\\.|[^"\\])*)"(?:\s*(\[\$[^\]]+\]))?', re.M)
PLACEHOLDER_RE = re.compile(r'(\{[^{}]*\}|<[^>]+>|%s\d+|%[0-9]*\.?[0-9]*[disfuxX]|%%|\\[ntr"\\])')

def parse_file(rel_path):
    full = os.path.join(BAK_ROOT, rel_path)
    txt, enc = read_text_auto(full)
    m = re.search(r'"Tokens"\s*\{', txt, re.I)
    if not m:
        return [], enc
    body = txt[m.end():]
    entries = []
    for km in KV_PAIR_RE.finditer(body):
        k, v, cond = km.group(1), km.group(2), km.group(3) or ""
        if k.startswith('[english]'):
            continue
        if cond and not any(t in cond for t in ('WIN32', 'PC', '!$GAMECONSOLE', '!$X360', '!$PS3', '!$OSX', '!$LINUX')):
            # still record it, just note cond
            pass
        entries.append((k, v, cond))
    return entries, enc

def classify_file(rel):
    r = rel.lower().replace('\\', '/')
    if 'subtitle' in r or 'portal2dlc2' in r:
        return 'subtitle'
    if 'closecaption' in r:
        return 'caption'
    return 'ui'

def main():
    files = []
    for root, _, fns in os.walk(BAK_ROOT):
        for fn in sorted(fns):
            if not fn.endswith('.txt'): continue
            rel = os.path.relpath(os.path.join(root, fn), BAK_ROOT)
            if 'cheaptitles' in rel: continue
            files.append(rel)

    inventory = []
    per_file = OrderedDict()
    unique_en = OrderedDict()
    skipped_empty = 0

    for rel in sorted(files):
        entries, enc = parse_file(rel)
        kind = classify_file(rel)
        cnt = 0
        for idx, (k, v, cond) in enumerate(entries):
            if not v.strip():
                skipped_empty += 1
                continue
            item_id = f"{rel}::{k}" + (f"||{cond}" if cond else "")
            ph = PLACEHOLDER_RE.findall(v)
            inventory.append({
                "id": item_id,
                "file": rel,
                "key": k,
                "cond": cond,
                "kind": kind,
                "en": v,
                "placeholders": ph,
                "logical_ar": "",
                "display_ar": "",
                "status": "pending",
            })
            unique_en.setdefault(v, []).append(item_id)
            cnt += 1
        per_file[rel] = {"encoding": enc, "kind": kind, "count": cnt}

    # Check exact unique strings by category
    by_kind_total = defaultdict(int)
    by_kind_unique = defaultdict(set)
    for it in inventory:
        by_kind_total[it['kind']] += 1
        by_kind_unique[it['kind']].add(it['en'])

    stats = {
        "total_entries": len(inventory),
        "skipped_empty": skipped_empty,
        "unique_en_strings": len(unique_en),
        "by_kind_total": dict(by_kind_total),
        "by_kind_unique": {k: len(v) for k, v in by_kind_unique.items()},
        "per_file": per_file,
    }

    with open(os.path.join(WS, "extracted", "master_inventory.json"), "w", encoding="utf-8") as f:
        json.dump(inventory, f, ensure_ascii=False, indent=2)
    with open(os.path.join(WS, "reports", "inventory_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

    print(f"Total entries: {len(inventory)} (skipped empty: {skipped_empty})")
    print(f"Unique English strings across ALL files: {len(unique_en)}")
    print("By kind (total):", dict(by_kind_total))
    print("By kind (unique EN):", {k: len(v) for k, v in by_kind_unique.items()})
    for rel, info in per_file.items():
        print(f"  {rel:52s} | {info['kind']:8s} | {info['count']:5d}")

if __name__ == '__main__':
    main()
