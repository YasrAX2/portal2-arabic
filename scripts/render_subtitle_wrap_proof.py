"""
Renders a visual proof of the EXACT 4 user screenshot subtitle lines
read directly out of the compiled package/payload/portal2/resource/subtitles_english.dat,
splitting on <cr> just like Source's CHudCloseCaption!
"""
import os, re, struct, sys
from PIL import Image, ImageDraw, ImageFont

WS = r"C:\Users\YasrAX2\.gemini\antigravity\scratch\portal2_arabic"
DAT_PATH = os.path.join(WS, "package", "payload", r"portal2\resource\subtitles_english.dat")
FONT_PATH = os.path.join(WS, "fonts", "P2Arabic-Regular.ttf")
OUT_PNG = os.path.join(WS, "reports", "subtitle_wrap_proof.png")

sys.path.insert(0, os.path.join(WS, "scripts"))
from vccd_codec import decode_vccd_crc, parse_source_kv_tokens
from source_arabic_shaper import measure_display_px

def read_dat_map(dat_path):
    d = open(dat_path, "rb").read()
    magic, ver, nb, bs, ds, doff = struct.unpack("<4sIIIII", d[:24])
    assert magic == b"VCCD" and ver == 1
    m = {}
    for i in range(ds):
        crc, blk, off, ln = struct.unpack("<IIHH", d[24+i*12:36+i*12])
        s = d[doff + blk*bs + off : doff + blk*bs + off + ln][:-2].decode("utf-16-le")
        m[crc] = s
    return m

def find_matching_tokens(en_substrings):
    toks = parse_source_kv_tokens(os.path.join(WS, "backups", "originals", r"portal2\resource\subtitles_english.txt"))
    found = []
    for label, needle in en_substrings:
        hit = None
        for k, v, _ in toks:
            if needle.lower() in v.lower():
                hit = (label, k, v)
                break
        found.append(hit)
    return found

def parse_clr(s):
    m = re.match(r'^<clr:(\d+),(\d+),(\d+)>', s)
    if m:
        return (int(m.group(1)), int(m.group(2)), int(m.group(3))), re.sub(r'^(?:<[^>]+>)+', '', s)
    return (240, 240, 240), re.sub(r'^(?:<[^>]+>)+', '', s)

def main():
    dat_map = read_dat_map(DAT_PATH)
    targets = [
        ("Image 1 (GLaDOS long line)", "generous"),
        ("Image 2 (GLaDOS faith plate)", "distress signal"),
        ("Image 3 (GLaDOS short line)", "Go ahead. Try it"),
        ("Image 4 (Wheatley long line)", "never believe what happened"),
    ]
    matches = find_matching_tokens(targets)

    # Also fallback-match Image 1/2/3/4 by searching Arabic logical_ar if EN wording differs slightly
    if any(m is None for m in matches):
        import json
        inv = json.load(open(os.path.join(WS, "extracted", "master_inventory_translated.json"), encoding="utf-8"))
        ar_fallbacks = {
            "Image 1 (GLaDOS long line)": "أصفار إلى الحد الأقصى",
            "Image 2 (GLaDOS faith plate)": "إشارة استغاثة",
            "Image 3 (GLaDOS short line)": "جربيها الآن",
            "Image 4 (Wheatley long line)": "مستلقيا فحسب",
        }
        new_matches = []
        for idx, (label, needle) in enumerate(targets):
            if matches[idx] is not None:
                new_matches.append(matches[idx])
            else:
                ar_n = ar_fallbacks[label].replace("أ", "ا").replace("إ", "ا")
                hit = None
                for x in inv:
                    if x["kind"] == "subtitle":
                        clean = re.sub(r'[\u064B-\u065F\u0670]', '', x["logical_ar"])
                        clean_norm = clean.replace("أ", "ا").replace("إ", "ا")
                        if ar_n in clean_norm:
                            hit = (label, x["key"], x["en"])
                            break
                new_matches.append(hit)
        matches = new_matches

    font = ImageFont.truetype(FONT_PATH, 20)
    lbl_font = ImageFont.truetype(FONT_PATH, 14)

    img = Image.new("RGB", (760, 620), (38, 44, 52))
    draw = ImageDraw.Draw(img, "RGBA")

    y = 20
    box_w = 660
    box_x = 50
    for item in matches:
        if not item:
            continue
        label, key, en_val = item
        crc = decode_vccd_crc(key)
        raw_dat = dat_map.get(crc, "")
        color, body = parse_clr(raw_dat)
        lines = body.split("<cr>")
        px_widths = [round(measure_display_px(l), 1) for l in lines]

        draw.text((box_x, y), f"{label}  |  key={key}  |  lines={len(lines)}  widths={px_widths}", font=lbl_font, fill=(160, 210, 250))
        y += 22
        box_h = 18 + len(lines) * 30
        # Simulated Portal 2 HudCloseCaption dark translucent box
        draw.rounded_rectangle([box_x, y, box_x + box_w, y + box_h], radius=6, fill=(12, 12, 12, 170))
        ty = y + 9
        for ln in lines:
            # Measure actual Pillow width to center or right-align inside 660px box
            bb = draw.textbbox((0, 0), ln, font=font)
            tw = bb[2] - bb[0]
            # Right-align or left-align (Source draws LTR inside box, so draw centered to match visual inspection)
            tx = box_x + (box_w - tw) / 2
            # Dropshadow (matching basemodui_scheme.res "dropshadow" "1")
            draw.text((tx + 1, ty + 1), ln, font=font, fill=(0, 0, 0, 230))
            draw.text((tx, ty), ln, font=font, fill=color + (255,))
            ty += 30
        y += box_h + 24

    img.save(OUT_PNG)
    print(f"Saved visual proof -> {OUT_PNG}")

if __name__ == "__main__":
    main()
