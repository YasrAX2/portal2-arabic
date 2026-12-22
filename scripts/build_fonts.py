import os, sys, re, io
from fontTools.ttLib import TTFont

REPO_TOOLKIT = r"C:\Users\YasrAX2\.gemini\antigravity\scratch\Arabic-localization-game\toolkit"
sys.path.insert(0, REPO_TOOLKIT)
from arabic_font_merger import merge_arabic_into_ttf, verify_merged_font_with_freetype

WS = r"C:\Users\YasrAX2\.gemini\antigravity\scratch\portal2_arabic"
GAME = r"E:\SteamLibrary\steamapps\common\Portal 2"

def check_font(label, path):
    tt = TTFont(path)
    cmap = tt.getBestCmap() or {}
    from arabic_reshaper.letters import LETTERS_ARABIC, ISOLATED
    missing_isol = [hex(ord(forms[ISOLATED])) for base_ch, forms in LETTERS_ARABIC.items() if forms[ISOLATED] and ord(forms[ISOLATED]) not in cmap]
    print(f"[{label}] UPM={tt['head'].unitsPerEm}, glyphs={tt['maxp'].numGlyphs}, missing_isol_formB={len(missing_isol)}")
    data = open(path, 'rb').read()
    ft_miss = verify_merged_font_with_freetype(data)
    print(f"  FreeType missing (raw): {len(ft_miss)} {ft_miss[:10]}")

def build_merged(base_path, ar_path, out_path, family_name, style_name, scale_factor=1.12):
    base_bytes = open(base_path, 'rb').read()
    merged_bytes = merge_arabic_into_ttf(base_bytes, ar_path, scale_factor=scale_factor)
    # Rename family/subfamily/fullName/PSName cleanly so Windows GDI + Source load it uniquely!
    tt = TTFont(io.BytesIO(merged_bytes))
    ps_name = f"{family_name.replace(' ', '')}-{style_name.replace(' ', '')}"
    full_name = f"{family_name} {style_name}"
    for rec in tt['name'].names:
        if rec.nameID == 1:
            rec.string = family_name
        elif rec.nameID == 2:
            rec.string = style_name
        elif rec.nameID == 3:
            rec.string = f"Portal2Arabic-{ps_name}"
        elif rec.nameID == 4:
            rec.string = full_name
        elif rec.nameID == 6:
            rec.string = ps_name
        elif rec.nameID == 16:
            rec.string = family_name
        elif rec.nameID == 17:
            rec.string = style_name
    # Expand ascender/descender slightly if needed so Arabic dots & descenders don't clip
    hhea = tt['hhea']
    os2 = tt['OS/2']
    if hhea.ascent < 1950:
        hhea.ascent = 1950
    if hhea.descent > -620:
        hhea.descent = -620
    if os2.sTypoAscender < 1950:
        os2.sTypoAscender = 1950
    if os2.sTypoDescender > -620:
        os2.sTypoDescender = -620
    if os2.usWinAscent < 2050:
        os2.usWinAscent = 2050
    if os2.usWinDescent < 680:
        os2.usWinDescent = 680
    out_buf = io.BytesIO()
    tt.save(out_buf)
    final_bytes = out_buf.getvalue()
    with open(out_path, 'wb') as f:
        f.write(final_bytes)
    ft_miss = verify_merged_font_with_freetype(final_bytes)
    print(f"BUILT {os.path.basename(out_path)} ({len(final_bytes)} B) | FreeType missing: {len(ft_miss)} {ft_miss[:10]}")
    assert len(ft_miss) == 0, f"Missing glyphs in {out_path}: {ft_miss}"

if __name__ == '__main__':
    check_font("Tajawal-Regular", os.path.join(WS, "fonts", "Tajawal-Regular.ttf"))
    check_font("Tajawal-Bold", os.path.join(WS, "fonts", "Tajawal-Bold.ttf"))
    base_reg = os.path.join(GAME, r"platform\resource\linux_fonts\LiberationSans-Regular.ttf")
    base_bld = os.path.join(GAME, r"platform\resource\linux_fonts\LiberationSans-Bold.ttf")
    build_merged(base_reg, os.path.join(WS, "fonts", "Tajawal-Regular.ttf"), os.path.join(WS, "fonts", "P2Arabic-Regular.ttf"), "P2 Arabic", "Regular", scale_factor=1.10)
    build_merged(base_bld, os.path.join(WS, "fonts", "Tajawal-Bold.ttf"), os.path.join(WS, "fonts", "P2Arabic-Bold.ttf"), "P2 Arabic Bold", "Regular", scale_factor=1.10)
