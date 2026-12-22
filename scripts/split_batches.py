import os, json, math

WS = r"C:\Users\YasrAX2\.gemini\antigravity\scratch\portal2_arabic"
BATCH_DIR = os.path.join(WS, "extracted", "batches")
os.makedirs(BATCH_DIR, exist_ok=True)

def split_batches(kind: str, chunk_size: int):
    items = json.load(open(os.path.join(WS, "extracted", f"unique_{kind}.json"), encoding="utf-8"))
    n_chunks = math.ceil(len(items) / chunk_size)
    for i in range(n_chunks):
        chunk = [{"idx": i * chunk_size + j, "en": it["en"], "key": it["sample_key"], "file": it["file"]}
                 for j, it in enumerate(items[i*chunk_size : (i+1)*chunk_size])]
        out = os.path.join(BATCH_DIR, f"{kind}_b{i:02d}.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(chunk, f, ensure_ascii=False, indent=2)
    print(f"{kind}: {len(items)} items -> {n_chunks} batches (size <= {chunk_size})")

split_batches("ui", 250)
split_batches("subtitle", 160)
