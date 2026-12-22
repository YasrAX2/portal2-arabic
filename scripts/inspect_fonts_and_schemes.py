import os, re, io
from fontTools.ttLib import TTFont

WS = os.environ.get("PORTAL2_AR_WS", ".")
GAME = os.environ.get("PORTAL2_DIR", r"C:\Program Files (x86)\Steam\steamapps\common\Portal 2")

def dump_name_table(label, path_or_bytes):
    tt = TTFont(path_or_bytes if isinstance(path_or_bytes, str) else io.BytesIO(path_or_bytes))
    names = {}
    for rec in tt['name'].names:
        if rec.nameID in (1, 2, 4, 6, 13, 14):
            try:
                names[rec.nameID] = rec.toUnicode()
            except Exception:
                pass
    cmap = tt.getBestCmap() or {}
    ar_base = sum(1 for cp in range(0x0621, 0x064B) if cp in cmap)
    ar_fb = sum(1 for cp in range(0xFE80, 0xFEFD) if cp in cmap)
    print(f"[{label}] UPM={tt['head'].unitsPerEm}, glyphs={tt['maxp'].numGlyphs}, ar_base={ar_base}, ar_formB={ar_fb}, names={names}")

def parse_vfont_header(path):
    raw = open(path, 'rb').read()
    print(f"VFONT {os.path.basename(path)}: size={len(raw)}, head={raw[:16].hex()}, tail={raw[-16:].hex()}")

def inspect_schemes():
    # Find all top-level font entries inside Fonts { ... }
    for fn in ['update_clientscheme.res', 'update_basemodui_scheme.res']:
        p = os.path.join(WS, 'extracted', fn)
        txt = open(p, 'r', encoding='utf-8', errors='replace').read()
        print(f"\n=== FONT BLOCKS IN {fn} ===")
        # find lines matching font block start inside Fonts
        in_fonts = False
        depth = 0
        blocks = []
        cur = None
        for i, line in enumerate(txt.splitlines(), 1):
            s = line.strip()
            if s.startswith('//'): continue
            if not in_fonts and s == 'Fonts':
                in_fonts = True
                continue
            if in_fonts:
                opens = s.count('{')
                closes = s.count('}')
                if depth == 1 and opens == 0 and s.startswith('"'):
                    cur = s.strip('"')
                if depth == 1 and opens > 0:
                    if cur:
                        blocks.append((i, cur))
                depth += opens - closes
                if depth <= 0 and (opens > 0 or closes > 0):
                    if depth == 0:
                        # check next lines; we finished Fonts block
                        break
        print(f"  Total blocks: {len(blocks)}")
        print("  Names:", [b[1] for b in blocks])

if __name__ == '__main__':
    dump_name_table("PortalArabic-Regular.ttf", os.path.join(GAME, r"portal2\resource\PortalArabic-Regular.ttf"))
    dump_name_table("DejaVuSans.ttf", os.path.join(GAME, r"platform\resource\linux_fonts\DejaVuSans.ttf"))
    dump_name_table("LiberationSans-Regular.ttf", os.path.join(GAME, r"platform\resource\linux_fonts\LiberationSans-Regular.ttf"))
    parse_vfont_header(os.path.join(GAME, r"platform\vgui\fonts\universc.vfont"))
    inspect_schemes()
