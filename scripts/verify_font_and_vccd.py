import os, sys, struct, zlib
from PIL import Image, ImageDraw, ImageFont

REPO_TOOLKIT = r"C:\Users\YasrAX2\.gemini\antigravity\scratch\Arabic-localization-game\toolkit"
sys.path.insert(0, REPO_TOOLKIT)
from safe_arabic_shaper import shape_arabic_text

WS = r"C:\Users\YasrAX2\.gemini\antigravity\scratch\portal2_arabic"

def render_font_proof():
    img = Image.new("RGB", (1280, 620), (24, 28, 34))
    draw = ImageDraw.Draw(img)
    f_reg_28 = ImageFont.truetype(os.path.join(WS, "fonts", "P2Arabic-Regular.ttf"), 28)
    f_bld_34 = ImageFont.truetype(os.path.join(WS, "fonts", "P2Arabic-Bold.ttf"), 34)
    f_reg_20 = ImageFont.truetype(os.path.join(WS, "fonts", "P2Arabic-Regular.ttf"), 20)

    samples = [
        ("Heading (Bold 34):", f_bld_34, "مختبرات أبرشر ساينس — بورتال 2"),
        ("Menu (Bold 34):", f_bld_34, "لعب طور القصة | لعب تعاوني | الإعدادات | خروج"),
        ("Mixed + % + $:", f_reg_28, "نسبة النجاح 99.5% في غرفة الاختبار #12 ($100) — Portal 2"),
        ("Hamzas & Lam-Alef:", f_reg_28, "أحمد إسلام آمن مسؤول شاطئ شيء لا لأ لإ لآ — ء ئ ؤ أ إ آ"),
        ("Dialogue (GLaDOS):", f_reg_28, "أهلاً بك مجدداً في مركز التطوير. الاختبار التالي سيتضمن القليل من القتل."),
        ("Placeholders & Tags:", f_reg_20, "<clr:250,231,181>المُذيع: تحذير! تلوث النواة وصل إلى %s1% في غرفة %s2."),
    ]
    y = 30
    for label, font, logical in samples:
        draw.text((30, y), label, font=f_reg_20, fill=(110, 195, 245))
        y += 28
        vis = shape_arabic_text(logical, wrap_width=70)
        draw.text((30, y), vis, font=font, fill=(240, 244, 248))
        y += 66
    out = os.path.join(WS, "reports", "font_proof.png")
    img.save(out)
    print("Saved", out)

def check_vccd_structure(path):
    data = open(path, 'rb').read()
    magic, version, num_blocks, block_size, dir_size, data_offset = struct.unpack('<4sIIIII', data[:24])
    print(f"VCCD {os.path.basename(path)}: magic={magic}, ver={version}, blocks={num_blocks}, blkSize={block_size}, dirSize={dir_size}, dataOff={data_offset}, fileSize={len(data)}")
    # read first 3 directory entries
    for i in range(min(3, dir_size)):
        off = 24 + i * 12
        crc, block_idx, boff, length = struct.unpack('<IIHH', data[off:off+12])
        raw_str = data[data_offset + block_idx * block_size + boff : data_offset + block_idx * block_size + boff + length]
        print(f"  [{i}] crc=0x{crc:08X} blk={block_idx} off={boff} len={length} text={raw_str.decode('utf-16-le', 'replace')!r}")

if __name__ == '__main__':
    render_font_proof()
    check_vccd_structure(r"E:\SteamLibrary\steamapps\common\Portal 2\portal2\resource\closecaption_english.dat")
    check_vccd_structure(r"E:\SteamLibrary\steamapps\common\Portal 2\portal2\resource\subtitles_arabic.dat")
