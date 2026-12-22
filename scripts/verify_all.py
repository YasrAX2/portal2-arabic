import hashlib, io, json, os, re, shutil, struct, subprocess, sys
import freetype
from fontTools.ttLib import TTFont

WS = os.environ.get("PORTAL2_AR_WS", ".")
GAME = os.environ.get("PORTAL2_DIR", r"C:\Program Files (x86)\Steam\steamapps\common\Portal 2")
PAYLOAD = os.path.join(WS, "package", "payload")
BAK_ROOT = os.path.join(WS, "backups", "originals")
ORIG_HASHES = json.load(open(os.path.join(WS, "backups", "original_hashes.json"), encoding="utf-8"))

sys.path.insert(0, os.path.join(WS, "scripts"))
from vfont_codec import decode_vfont
from source_arabic_shaper import HARAKAT_RE, measure_display_px

print("=== 1. VERIFY ALL 5 VCCD .DAT FILES ===")
for rel in [
    r"portal2\resource\closecaption_english.dat",
    r"portal2\resource\subtitles_english.dat",
    r"portal2_dlc1\resource\subtitles_english.dat",
    r"portal2_dlc2\resource\subtitles_english.dat",
    r"portal2_dlc2\resource\portal2dlc2_english.dat",
]:
    p = os.path.join(PAYLOAD, rel)
    d = open(p, "rb").read()
    magic, ver, nb, bs, ds, doff = struct.unpack("<4sIIIII", d[:24])
    assert magic == b"VCCD" and ver == 1, f"Bad header in {rel}"
    assert len(d) == doff + nb * bs, f"Size mismatch in {rel}"
    prev_crc = -1
    bad_utf16 = 0
    harakat_hits = 0
    stray_bs = 0
    mid_clr = 0
    over_550 = []
    for i in range(ds):
        crc, blk, off, ln = struct.unpack("<IIHH", d[24+i*12:36+i*12])
        assert crc > prev_crc, f"CRCs not strictly sorted in {rel}"
        prev_crc = crc
        raw_s = d[doff + blk * bs + off : doff + blk * bs + off + ln]
        assert raw_s.endswith(b"\x00\x00"), f"Missing null terminator in {rel}"
        try:
            s = raw_s[:-2].decode("utf-16-le")
        except Exception:
            bad_utf16 += 1
            continue
        if HARAKAT_RE.search(s):
            harakat_hits += 1
        if "\\" in s:
            stray_bs += 1
        if "<clr:" in s[1:]:
            mid_clr += 1
        # Split on <cr> and verify each line fits <= 550px (unless single unbreakable token)
        body = re.sub(r'^(?:<[^>]+>)+', '', s)
        for seg in body.split("<cr>"):
            if " " in seg.strip():
                px = measure_display_px(seg)
                if px > 550.0:
                    over_550.append((round(px, 1), seg[:60]))
    assert bad_utf16 == 0, f"Bad UTF-16 entries in {rel}: {bad_utf16}"
    assert harakat_hits == 0, f"Harakat found in {rel}: {harakat_hits}"
    assert stray_bs == 0, f"Stray backslashes in {rel}: {stray_bs}"
    assert mid_clr == 0, f"Mid-string <clr:> in {rel}: {mid_clr}"
    assert not over_550, f"Lines >550px in {rel}: {over_550[:5]}"
    print(f"  OK {rel:46s} | entries={ds:4d} blocks={nb:2d} harakat=0 over550=0 size={len(d):7d}B")

print("\n=== 2. VERIFY ALL 16 UTF-16 LE .TXT FILES, QUOTES, %var%, AND HARAKAT ===")
PCT_VAR_RE = re.compile(r'%[A-Za-z0-9_]+%')
for rel in sorted(ORIG_HASHES.keys()):
    if not rel.endswith(".txt") or "cheaptitles" in rel:
        continue
    p = os.path.join(PAYLOAD, rel)
    raw = open(p, "rb").read()
    assert raw.startswith(b"\xff\xfe"), f"Missing UTF-16 LE BOM in {rel}"
    txt = raw[2:].decode("utf-16-le")
    assert '"Tokens"' in txt, f"Missing Tokens header in {rel}"
    has_ar = any(("\u0600" <= c <= "\u06FF") or ("\uFE70" <= c <= "\uFEFF") for c in txt)
    harakat_hits = len(HARAKAT_RE.findall(txt))
    assert harakat_hits == 0, f"Harakat found in {rel}: {harakat_hits}"

    # Check unbalanced quote lines outside inline // comments
    bad_q_lines = []
    for lno, line in enumerate(txt.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("//") or s in ("{", "}") or s.startswith('"lang"') or s.startswith('"Tokens"'):
            continue
        # Strip trailing // comments only when preceded by whitespace and after the 4th quote
        code_part = re.sub(r'\s+//.*$', '', s)
        # Handle Valve's valid multi-line Spec_Help_Text / Spec_No_PIP in valve_english.txt
        if rel.endswith("valve_english.txt") and ('Spec_No_PIP' in s or 'Spec_Help_Text' in s or s == '"' or not s.startswith('"')):
            continue
        q = len(re.findall(r'(?<!\\)"', code_part))
        if q not in (0, 4):
            bad_q_lines.append((lno, q, s[:100]))
    assert not bad_q_lines, f"Malformed quote lines in {rel}: {bad_q_lines[:5]}"

    # Verify %server% and %framerate% intact in gameui_english.txt
    if rel.endswith("gameui_english.txt"):
        assert "%server%" in txt, "%server% missing or mangled in gameui_english.txt!"
        assert "%framerate%" in txt, "%framerate% missing or mangled in gameui_english.txt!"
        assert "%erver%" not in txt, "%erver% mangled remnant found!"
        assert "%ramerate%" not in txt, "%ramerate% mangled remnant found!"

    # Verify PORTAL2_PuzzleEditor_Hint_Puzzlecraft_31 is fixed in portal2_dlc2 basemodui
    if rel.endswith(r"portal2_dlc2\resource\basemodui_english.txt"):
        assert "chambers within chambers" not in txt, "Malformed Puzzlecraft_31 English remnant still present!"

    print(f"  OK {rel:46s} | bom=UTF16LE arabic={has_ar} harakat=0 badQ=0 size={len(raw):7d}B")

print("\n=== 3. VERIFY SCHEMES (NO ACTIVE P2 ARABIC RANGE LIMITS + DROPSHADOWS) ===")
for fn in ["basemodui_scheme.res", "clientscheme.res", "sourcescheme.res"]:
    txt = open(os.path.join(PAYLOAD, r"update\resource", fn), encoding="utf-8").read()
    stack = []
    active_p2_ranges = 0
    for line in txt.splitlines():
        s = line.strip()
        if s.startswith("//"):
            continue
        code = s.split("//", 1)[0]
        mn = re.match(r'"name"\s+"([^"]+)"', code, re.I)
        if mn and mn.group(1) in ("P2 Arabic", "P2 Arabic Bold") and stack:
            stack[-1]["p2"] = True
        if re.match(r'"range"\s+"', code, re.I) and stack:
            stack[-1]["has_range"] = True
        for ch in code:
            if ch == "{":
                stack.append({"p2": False, "has_range": False})
            elif ch == "}" and stack:
                b = stack.pop()
                if b["p2"] and b["has_range"]:
                    active_p2_ranges += 1
    assert active_p2_ranges == 0, f"Active P2 Arabic ranges in {fn}: {active_p2_ranges}"
    if fn == "basemodui_scheme.res":
        ds_count = len(re.findall(r'"dropshadow"\s+"1"', txt))
        assert ds_count >= 4, f"Expected >=4 dropshadow entries in {fn}, got {ds_count}"
        print(f"  OK {fn:46s} | active_p2_ranges=0 dropshadows={ds_count}")
    else:
        print(f"  OK {fn:46s} | active_p2_ranges=0")

print("\n=== 4. VERIFY VFONT1 PAYLOAD FILES ===")
for rel in [r"update\resource\P2Arabic-Regular.vfont", r"update\resource\P2Arabic-Bold.vfont"]:
    dec = decode_vfont(open(os.path.join(PAYLOAD, rel), "rb").read())
    tt = TTFont(io.BytesIO(dec))
    print(f"  OK {rel:46s} | family={tt['name'].getDebugName(1)!r} glyphs={tt['maxp'].numGlyphs}")

print("\n=== 5. VERIFY PACKAGE SIZE ===")
pkg_dir = os.path.join(WS, "package")
total_sz = sum(os.path.getsize(os.path.join(r, fn)) for r, _, fns in os.walk(pkg_dir) for fn in fns)
print(f"  Total package size: {total_sz / (1024*1024):.2f} MB ({total_sz} bytes)")

print("\n=== 6. VERIFY DEPLOYED GAME FILES MATCH MANIFEST SHA-256 ===")
manifest = json.load(open(os.path.join(PAYLOAD, "manifest.json"), encoding="utf-8"))
dep_ok = 0
for pf in manifest["payload_files"]:
    gp = os.path.join(GAME, pf["rel"])
    assert os.path.exists(gp), f"Missing deployed file: {pf['rel']}"
    gh = hashlib.sha256(open(gp, "rb").read()).hexdigest().upper()
    assert gh == pf["sha256"], f"Deployed SHA-256 mismatch: {pf['rel']}"
    dep_ok += 1
print(f"  OK Deployed game check: {dep_ok}/{len(manifest['payload_files'])} SHA-256 exact match")

print("\n=== 7. TEST CLEAN INSTALL / UPDATE / UNINSTALL IN ISOLATED SANDBOX ===")
sb = os.path.join(WS, "_sandbox_test_game")
if os.path.exists(sb):
    shutil.rmtree(sb)
os.makedirs(sb, exist_ok=True)
shutil.copytree(BAK_ROOT, sb, dirs_exist_ok=True)
open(os.path.join(sb, "portal2.exe"), "wb").write(b"MZ")
os.makedirs(os.path.join(sb, "portal2"), exist_ok=True)
open(os.path.join(sb, "portal2", "steam.inf"), "w").write("PatchVersion=2.0.0.1\nProductName=portal2\nappID=620\n")
os.makedirs(os.path.join(sb, "portal2", "SAVE"), exist_ok=True)
save_sentinel = os.path.join(sb, "portal2", "SAVE", "keep_me.sav")
open(save_sentinel, "wb").write(b"USER_SAVE_DATA_123")

inst = os.path.join(pkg_dir, "Install-Arabic.ps1")
uninst = os.path.join(pkg_dir, "Uninstall-Arabic.ps1")
r1 = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", inst, "-GameDir", sb], capture_output=True, text=True)
assert r1.returncode == 0, f"Install failed: {r1.stdout}\n{r1.stderr}"
r2 = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", inst, "-GameDir", sb], capture_output=True, text=True)
assert r2.returncode == 0, f"Re-install failed: {r2.stdout}\n{r2.stderr}"
assert os.path.exists(os.path.join(sb, r"update\resource\P2Arabic-Regular.vfont"))
r3 = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", uninst, "-GameDir", sb], capture_output=True, text=True)
assert r3.returncode == 0, f"Uninstall failed: {r3.stdout}\n{r3.stderr}"
assert open(save_sentinel, "rb").read() == b"USER_SAVE_DATA_123", "SAVE file corrupted!"
assert not os.path.exists(os.path.join(sb, r"update\resource\P2Arabic-Regular.vfont")), "Added font not removed!"
restored_ok = 0
for rel, info in ORIG_HASHES.items():
    fp = os.path.join(sb, rel)
    if os.path.exists(fp):
        h = hashlib.sha256(open(fp, "rb").read()).hexdigest().upper()
        assert h == info["sha256"], f"SHA-256 mismatch after uninstall on {rel}: {h} != {info['sha256']}"
        restored_ok += 1
shutil.rmtree(sb)
print(f"  OK Clean install + re-install/update + uninstall passed! Restored {restored_ok}/{len(ORIG_HASHES)} exact SHA-256 hashes! Saves untouched!")
