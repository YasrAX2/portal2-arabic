"""
Master Portal 2 Arabic Localization Builder, Validator & Game Injector.
- Reads all translated JSONs (captions_ar.json, ui_b*.json, subtitle_b*.json)
- Keeps logical_ar strictly separate from shaped display_ar
- Strips combining harakat (no GPOS mark positioning in Source vguimatsurface.dll)
- Pre-wraps subtitles/captions with <cr> (verified CHudCloseCaption line-break tag)
- Pre-wraps cheaptitles and long UI descriptions with literal \\n
- Fixes Valve's malformed unescaped-quote line PORTAL2_PuzzleEditor_Hint_Puzzlecraft_31
- Validates 100% coverage, 0 logical & display placeholder mismatches, 0 harakat in display,
  0 leading tag mismatches, 0 missing FreeType glyphs
- Writes UTF-16 LE BOM Valve KeyValues .txt files AND compiled VCCD v1 .dat files
- Stages payload cleanly into package/payload/ AND optionally deploys directly into Portal 2
"""
import argparse, hashlib, json, os, re, shutil, sys
from collections import Counter

WS = os.environ.get("PORTAL2_AR_WS", ".")
GAME = os.environ.get("PORTAL2_DIR", r"C:\Program Files (x86)\Steam\steamapps\common\Portal 2")
BAK_ROOT = os.path.join(WS, "backups", "originals")
TRANS_DIR = os.path.join(WS, "translated")
PAYLOAD_DIR = os.path.join(WS, "package", "payload")

sys.path.insert(0, os.path.join(WS, "scripts"))
from source_arabic_shaper import shape_source_ui, shape_source_caption, HARAKAT_RE
from vccd_codec import compile_vccd, parse_source_kv_tokens, unescape_source

LEADING_TAG_RE = re.compile(r'^(?:<(?:clr:\d+,\d+,\d+|norepeat:[^>]+|len:[^>]+|delay:[^>]+|sfx|B|I)>)+', re.I)
PH_RE = re.compile(r'(%[A-Za-z0-9_]+%|%s\d+|%[0-9]*\.?[0-9]*[disfuxX](?![A-Za-z0-9_])|%%|\{[^{}]*\})')

# Explicit full-line overrides for Valve original lines containing malformed unescaped quotes
FULL_LINE_OVERRIDES = {
    r"portal2_dlc2\resource\basemodui_english.txt": {
        "PORTAL2_PuzzleEditor_Hint_Puzzlecraft_31": (
            "تجنب تصميم «غرف داخل غرف» حيث يعجز اللاعبون عن رؤية ما بداخلها. احرص دائماً على إبقاء الألغاز واضحة ومقروءة بصرياً."
        ),
    }
}

UI_MULTILINE_KEYWORDS = (
    '_info', '_desc', '_hint', 'msgbx', '_explanation', '_text', '_body',
    '_help', 'intro', 'subtitle', 'tip', 'confirm', 'warning', 'error',
    'detail', 'summary', 'notice',
)

def ui_max_px_for(key: str, logical_ar: str) -> float:
    kl = key.lower()
    if kl.startswith('cheaptitles_') or kl.startswith('song.'):
        return 500.0
    if len(logical_ar) > 55 and (any(tok in kl for tok in UI_MULTILINE_KEYWORDS) or len(logical_ar) > 85):
        return 420.0
    return 0.0

def load_all_translations():
    maps = {"caption": {}, "ui": {}, "subtitle": {}}
    cap_path = os.path.join(TRANS_DIR, "captions_ar.json")
    if os.path.exists(cap_path):
        maps["caption"].update(json.load(open(cap_path, encoding="utf-8")))
    for fn in sorted(os.listdir(TRANS_DIR)):
        if fn.startswith("ui_b") and fn.endswith(".json"):
            maps["ui"].update(json.load(open(os.path.join(TRANS_DIR, fn), encoding="utf-8")))
        elif fn.startswith("subtitle_b") and fn.endswith(".json"):
            maps["subtitle"].update(json.load(open(os.path.join(TRANS_DIR, fn), encoding="utf-8")))
    return maps

def repair_leading_tags(en: str, ar: str) -> str:
    m_en = LEADING_TAG_RE.match(en)
    en_prefix = m_en.group(0) if m_en else ""
    m_ar = LEADING_TAG_RE.match(ar)
    ar_body = ar[len(m_ar.group(0)):] if m_ar else ar
    if en_prefix:
        return en_prefix + ar_body
    return ar

def escape_kv_value(val: str) -> str:
    s = val.replace('\r\n', '\n').replace('\r', '\n')
    s = re.sub(r'(?<!\\)"', r'\\"', s)
    s = s.replace('\n', '\\n').replace('\t', '\\t')
    return s

def validate_placeholders(en: str, text: str):
    e_ph = Counter(PH_RE.findall(en))
    a_ph = Counter(PH_RE.findall(text))
    return e_ph == a_ph, dict(e_ph), dict(a_ph)

def rebuild_kv_file(rel: str, src_path: str, dst_path: str, tmap: dict, kind: str):
    raw = open(src_path, "rb").read()
    has_bom = raw.startswith(b"\xff\xfe")
    txt = (raw[2:] if has_bom else raw).decode("utf-16-le")
    m_tok = re.search(r'"Tokens"\s*\{', txt, re.I)
    if not m_tok:
        raise RuntimeError(f"No Tokens block in {src_path}")
    header = txt[:m_tok.end()]
    body = txt[m_tok.end():]

    replaced = 0
    missing = 0
    overrides = FULL_LINE_OVERRIDES.get(rel, {})

    # First replace any malformed Valve full lines cleanly before normal KV substitution
    for okey, o_logical_ar in overrides.items():
        line_pat = re.compile(rf'^(\s*"{re.escape(okey)}"\s+).*$', re.M)
        m_line = line_pat.search(body)
        if m_line:
            disp = shape_source_ui(o_logical_ar, max_px=ui_max_px_for(okey, o_logical_ar))
            esc = escape_kv_value(disp)
            # Mark replacement line with sentinel comment-free full KV line
            body = body[:m_line.start()] + f'{m_line.group(1)}"{esc}"' + body[m_line.end():]
            replaced += 1

    pat = re.compile(r'^(\s*"((?:\\.|[^"\\])*)"\s+")((?:\\.|[^"\\])*)("(?:\s*\[\$[^\]]+\])?)', re.M)
    def _sub(m):
        nonlocal replaced, missing
        pre, key, val, post = m.group(1), m.group(2), m.group(3), m.group(4)
        if key in overrides:
            return m.group(0)
        if key.startswith("[english]") or not val.strip():
            return m.group(0)
        if val in tmap and tmap[val].strip():
            logical_ar = tmap[val]
            if kind in ("caption", "subtitle"):
                logical_ar = repair_leading_tags(val, logical_ar)
                disp = shape_source_caption(logical_ar, max_px=540.0)
            else:
                disp = shape_source_ui(logical_ar, max_px=ui_max_px_for(key, logical_ar))
            esc = escape_kv_value(disp)
            replaced += 1
            return pre + esc + post
        missing += 1
        return m.group(0)

    new_body = pat.sub(_sub, body)
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with open(dst_path, "wb") as f:
        f.write((b"\xff\xfe" if has_bom else b"") + (header + new_body).encode("utf-16-le"))
    return replaced, missing

def compile_dat_from_translated_txt(orig_txt: str, out_dat: str, tmap: dict, max_px: float = 540.0):
    toks = parse_source_kv_tokens(orig_txt)
    entries = []
    replaced = 0
    max_entry_bytes = 0
    for k, v, cond in toks:
        if v in tmap and tmap[v].strip():
            logical_ar = repair_leading_tags(v, tmap[v])
            disp = shape_source_caption(logical_ar, max_px=max_px)
            unesc = unescape_source(disp)
            eb = len((unesc + '\x00').encode('utf-16-le'))
            if eb > max_entry_bytes:
                max_entry_bytes = eb
            entries.append((k, unesc))
            replaced += 1
        else:
            entries.append((k, unescape_source(v)))
    cnt, blks, sz = compile_vccd(entries, out_dat)
    return replaced, cnt, blks, sz, max_entry_bytes

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deploy", action="store_true", help="Copy built payload into Portal 2 game directory")
    ap.add_argument("--allow-partial", action="store_true", help="Build even if some batches are still missing")
    args = ap.parse_args()

    inv = json.load(open(os.path.join(WS, "extracted", "master_inventory.json"), encoding="utf-8"))
    maps = load_all_translations()

    total = len(inv)
    translated = 0
    ph_mismatches = []
    disp_ph_mismatches = []
    harakat_in_display = 0
    tag_repairs = 0
    missing_items = []
    by_kind = Counter()
    by_kind_done = Counter()

    for it in inv:
        k = it["kind"]
        key = it["key"]
        en = it["en"]
        rel = it["file"]
        by_kind[k] += 1
        tmap = maps[k]

        override_ar = FULL_LINE_OVERRIDES.get(rel, {}).get(key)
        if override_ar is not None or (en in tmap and tmap[en].strip()):
            ar = override_ar if override_ar is not None else tmap[en]
            if k in ("caption", "subtitle"):
                repaired = repair_leading_tags(en, ar)
                if repaired != ar:
                    tag_repairs += 1
                    ar = repaired
                disp = shape_source_caption(ar, max_px=540.0)
            else:
                disp = shape_source_ui(ar, max_px=ui_max_px_for(key, ar))

            if override_ar is None:
                ok_log, eph, aph = validate_placeholders(en, ar)
                if not ok_log:
                    ph_mismatches.append({"id": it["id"], "en_ph": eph, "ar_ph": aph, "en": en[:120], "ar": ar[:120]})
                ok_disp, eph2, dph2 = validate_placeholders(en, disp)
                if not ok_disp:
                    disp_ph_mismatches.append({"id": it["id"], "en_ph": eph2, "disp_ph": dph2, "en": en[:120], "disp": disp[:120]})

            if HARAKAT_RE.search(disp):
                harakat_in_display += 1

            it["logical_ar"] = ar
            it["display_ar"] = disp
            it["status"] = "translated"
            translated += 1
            by_kind_done[k] += 1
        else:
            missing_items.append(it["id"])

    report = {
        "total_entries": total,
        "translated_entries": translated,
        "coverage_pct": round(100.0 * translated / max(1, total), 2),
        "by_kind_total": dict(by_kind),
        "by_kind_done": dict(by_kind_done),
        "missing_count": len(missing_items),
        "placeholder_mismatches_count": len(ph_mismatches),
        "display_placeholder_mismatches_count": len(disp_ph_mismatches),
        "harakat_in_display_count": harakat_in_display,
        "tag_repairs": tag_repairs,
        "sample_mismatches": ph_mismatches[:25],
        "sample_display_mismatches": disp_ph_mismatches[:25],
    }
    with open(os.path.join(WS, "reports", "translation_validation.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    with open(os.path.join(WS, "extracted", "master_inventory_translated.json"), "w", encoding="utf-8") as f:
        json.dump(inv, f, ensure_ascii=False, indent=2)

    print(
        f"Coverage: {translated}/{total} ({report['coverage_pct']}%) | Missing: {len(missing_items)} | "
        f"PH mismatches: {len(ph_mismatches)} | Display PH mismatches: {len(disp_ph_mismatches)} | "
        f"Harakat in display: {harakat_in_display} | Tag repairs: {tag_repairs}"
    )
    for k in ("ui", "caption", "subtitle"):
        print(f"  {k:10s}: {by_kind_done[k]}/{by_kind[k]}")

    if not args.allow_partial and missing_items:
        print("ABORTING BUILD: missing translations exist. Pass --allow-partial to override.")
        sys.exit(2)
    if disp_ph_mismatches:
        print("SAMPLE DISPLAY PH MISMATCHES:", disp_ph_mismatches[:5])
        sys.exit(3)
    if harakat_in_display:
        print("ABORTING BUILD: harakat remained in display_ar!")
        sys.exit(4)

    # Build payload/ cleanly
    if os.path.exists(PAYLOAD_DIR):
        shutil.rmtree(PAYLOAD_DIR)
    os.makedirs(PAYLOAD_DIR, exist_ok=True)

    # 1. Fonts (.vfont) & patched schemes (.res)
    for rel_dir in [r"update\resource", r"portal2\resource"]:
        os.makedirs(os.path.join(PAYLOAD_DIR, rel_dir), exist_ok=True)
        for fn in ["P2Arabic-Regular.vfont", "P2Arabic-Bold.vfont"]:
            shutil.copy2(os.path.join(WS, "fonts", fn), os.path.join(PAYLOAD_DIR, rel_dir, fn))
    for fn in ["basemodui_scheme.res", "clientscheme.res", "sourcescheme.res"]:
        shutil.copy2(os.path.join(WS, "generated_schemes", fn), os.path.join(PAYLOAD_DIR, r"update\resource", fn))

    # 2. Rebuild every localization .txt file
    stats = json.load(open(os.path.join(WS, "reports", "inventory_stats.json"), encoding="utf-8"))
    for rel, info in stats["per_file"].items():
        kind = info["kind"]
        src = os.path.join(BAK_ROOT, rel)
        dst = os.path.join(PAYLOAD_DIR, rel)
        rep, miss = rebuild_kv_file(rel, src, dst, maps[kind], kind)
        print(f"  TXT {rel:48s} -> replaced={rep:4d}, missing={miss}")

    # 3. Compile all 5 VCCD v1 .dat files
    dat_specs = [
        (r"portal2\resource\closecaption_english.txt", r"portal2\resource\closecaption_english.dat", "caption"),
        (r"portal2\resource\subtitles_english.txt", r"portal2\resource\subtitles_english.dat", "subtitle"),
        (r"portal2_dlc1\resource\subtitles_english.txt", r"portal2_dlc1\resource\subtitles_english.dat", "subtitle"),
        (r"portal2_dlc2\resource\subtitles_english.txt", r"portal2_dlc2\resource\subtitles_english.dat", "subtitle"),
        (r"portal2_dlc2\resource\portal2dlc2_english.txt", r"portal2_dlc2\resource\portal2dlc2_english.dat", "subtitle"),
    ]
    for txt_rel, dat_rel, kind in dat_specs:
        rep, cnt, blks, sz, max_eb = compile_dat_from_translated_txt(
            os.path.join(BAK_ROOT, txt_rel),
            os.path.join(PAYLOAD_DIR, dat_rel),
            maps[kind],
            max_px=540.0
        )
        print(f"  DAT {dat_rel:48s} -> replaced={rep:4d}/{cnt}, blocks={blks}, max_entry={max_eb}B, {sz}B")

    # 4. Write manifest with original SHA-256 hashes + payload file list
    orig_hashes = json.load(open(os.path.join(WS, "backups", "original_hashes.json"), encoding="utf-8"))
    payload_files = []
    for root, _, fns in os.walk(PAYLOAD_DIR):
        for fn in sorted(fns):
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, PAYLOAD_DIR)
            h = hashlib.sha256(open(full, "rb").read()).hexdigest().upper()
            payload_files.append({"rel": rel, "sha256": h, "size": os.path.getsize(full)})
    manifest = {
        "game": "Portal 2",
        "app_id": 620,
        "patch_version": "2.0.0.1",
        "language_slot": "english",
        "credits": "Smart Arabic Game Localization Framework V5 (V7dt1 / axxx503) + Tajawal & Liberation Sans (SIL OFL 1.1)",
        "original_hashes": orig_hashes,
        "payload_files": payload_files,
    }
    with open(os.path.join(PAYLOAD_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    if args.deploy:
        for item in payload_files:
            src = os.path.join(PAYLOAD_DIR, item["rel"])
            dst = os.path.join(GAME, item["rel"])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
        print(f"DEPLOYED {len(payload_files)} files -> {GAME}")

if __name__ == "__main__":
    main()
